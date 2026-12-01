"""Cliente LLM: transporte inyectable, degradación sin excepciones y selfcheck."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

import pytest

from tribal.cli import main
from tribal.llm import benchmark
from tribal.llm.cliente import (
    MAX_TOKENS,
    TIMEOUT_PRECALENTADO,
    Calentamiento,
    ClienteLLM,
    Servicio,
    backend_falso,
)
from tribal.llm.esquema import Decision, esquema_para

CANDIDATAS = ("beber", "comer", "descansar")


class _Respuesta:
    """Respuesta mínima de `urlopen` para el transporte real sin abrir socket."""

    status = 200

    def __enter__(self) -> _Respuesta:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def read(self) -> bytes:
        return b'{"models": []}'


def _urlopen_ok(*_args: Any, **_kwargs: Any) -> _Respuesta:
    return _Respuesta()


def _urlopen_caido(*_args: Any, **_kwargs: Any) -> Any:
    raise urllib.error.URLError("connection refused")


def _ollama(contenido: object) -> dict[str, Any]:
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
    return {"message": {"role": "assistant", "content": texto}}


def _valida() -> dict[str, Any]:
    return {
        "accion": "beber",
        "objetivo": "la orilla",
        "razon": "la sed aprieta",
        "dialogo": "",
    }


class _ServicioFrio:
    """Transporte falso con cold start: cargar el modelo cuesta `carga_s`.

    Solo una petición con un timeout mayor que la carga lo consigue; después el
    servicio responde al momento. Reproduce lo medido el 2026-12-01 (GPU):
    2,8-3,7 s de carga frente al timeout de decisión de 3 s.
    """

    def __init__(self, carga_s: float = 3.5) -> None:
        self.carga_s = carga_s
        self.cargado = False
        self.llamadas: list[tuple[dict[str, Any] | None, float]] = []

    def __call__(
        self,
        _metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        timeout: float,
    ) -> tuple[int, bytes]:
        self.llamadas.append((cuerpo, timeout))
        if not self.cargado:
            if timeout < self.carga_s:
                raise TimeoutError("timed out")
            self.cargado = True
            return 200, b'{"message": {"role": "assistant", "content": ""}}'
        return 200, json.dumps(_ollama(_valida())).encode()


def test_sin_warmup_el_cold_start_cuesta_la_primera_decision() -> None:
    """El fallo que arregla LLM-COLD-START: la carga no cabe en los 3 s."""
    resultado = ClienteLLM(transporte=_ServicioFrio()).decidir({"sed": 80}, CANDIDATAS)
    assert resultado.estado == "degradado"
    assert "timed out" in (resultado.motivo or "")


def test_el_warmup_absorbe_el_cold_start_y_la_decision_no_se_pierde() -> None:
    cliente = ClienteLLM(transporte=_ServicioFrio())
    calentado = cliente.precalentar()
    assert isinstance(calentado, Calentamiento)
    assert calentado.ok is True
    assert calentado.latencia_ms is not None
    resultado = cliente.decidir({"sed": 80}, CANDIDATAS)
    assert resultado.estado == "ok"


def test_precalentar_es_una_inferencia_trivial_con_su_propio_timeout() -> None:
    servicio = _ServicioFrio(carga_s=1.0)
    calentado = ClienteLLM(timeout=3.0, transporte=servicio).precalentar()
    assert len(servicio.llamadas) == 1
    cuerpo, timeout = servicio.llamadas[0]
    assert timeout == TIMEOUT_PRECALENTADO
    assert timeout > ClienteLLM().timeout
    assert cuerpo is not None
    assert cuerpo["stream"] is False
    assert cuerpo["options"]["num_predict"] == 1
    assert calentado.ok is True


def test_precalentar_no_lanza_si_el_servicio_esta_caido() -> None:
    cliente = ClienteLLM(transporte=backend_falso([urllib.error.URLError("connection refused")]))
    calentado = cliente.precalentar()
    assert calentado.ok is False
    assert "connection refused" in (calentado.motivo or "")


def test_la_suite_no_abre_red() -> None:
    # `tests/conftest.py` parchea urlopen para toda la suite.
    with pytest.raises(AssertionError, match="no debe abrir red"):
        urllib.request.urlopen("http://127.0.0.1:11434/api/tags")


def test_disponible_consulta_api_tags() -> None:
    visto: dict[str, Any] = {}

    def transporte(
        metodo: str, url: str, _cuerpo: dict[str, Any] | None, _timeout: float
    ) -> tuple[int, bytes]:
        visto.update(metodo=metodo, url=url)
        return 200, b'{"models": []}'

    cliente = ClienteLLM(endpoint="http://127.0.0.1:11434/", transporte=transporte)
    servicio = cliente.disponible()
    assert isinstance(servicio, Servicio)
    assert servicio.disponible is True
    assert servicio.error is None
    assert visto == {"metodo": "GET", "url": "http://127.0.0.1:11434/api/tags"}


def test_disponible_true_con_el_transporte_real(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", _urlopen_ok)
    servicio = ClienteLLM().disponible()
    assert servicio.disponible is True
    assert servicio.latencia_ms is not None


def test_disponible_false_si_el_servicio_esta_caido(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", _urlopen_caido)
    servicio = ClienteLLM().disponible()
    assert servicio.disponible is False
    assert servicio.error is not None
    assert "connection refused" in servicio.error


def test_disponible_false_con_http_no_200() -> None:
    servicio = ClienteLLM(transporte=backend_falso([(503, "no")])).disponible()
    assert servicio.disponible is False
    assert servicio.latencia_ms is not None
    assert servicio.error == "http 503"


def test_decidir_manda_modelo_formato_y_timeout() -> None:
    visto: dict[str, Any] = {}

    def transporte(
        metodo: str, url: str, cuerpo: dict[str, Any] | None, timeout: float
    ) -> tuple[int, bytes]:
        visto.update(metodo=metodo, url=url, cuerpo=cuerpo, timeout=timeout)
        return 200, json.dumps(_ollama(_valida())).encode()

    resultado = ClienteLLM(timeout=2.5, transporte=transporte).decidir({"sed": 80}, CANDIDATAS)
    assert resultado.estado == "ok"
    assert visto["metodo"] == "POST"
    assert visto["url"] == "http://127.0.0.1:11434/api/chat"
    assert visto["timeout"] == 2.5
    assert visto["cuerpo"]["model"] == "tribal-llm"
    # El enum se restringe a las candidatas de esta petición, no al vocabulario
    # completo: `format` guía el decodificador y el cliente revalida después.
    assert visto["cuerpo"]["format"] == esquema_para(CANDIDATAS)


def test_decidir_ok_devuelve_la_decision() -> None:
    transporte = backend_falso([_ollama(_valida())])
    resultado = ClienteLLM(transporte=transporte).decidir({"sed": 80}, CANDIDATAS)
    assert resultado.estado == "ok"
    assert isinstance(resultado.decision, Decision)
    assert resultado.decision.accion == "beber"


def test_decidir_json_roto_es_error_sin_excepcion() -> None:
    transporte = backend_falso([_ollama("{no es json")])
    resultado = ClienteLLM(transporte=transporte).decidir({}, CANDIDATAS)
    assert resultado.estado == "error"
    assert resultado.decision is None
    assert resultado.motivo == "el contenido no es JSON"


def test_decidir_cuerpo_http_no_json_es_error_sin_excepcion() -> None:
    resultado = ClienteLLM(transporte=backend_falso([(200, "no json")])).decidir({}, CANDIDATAS)
    assert resultado.estado == "error"
    assert resultado.motivo == "la respuesta HTTP no es JSON"


def test_decidir_accion_fuera_del_vocabulario_es_error() -> None:
    datos = {**_valida(), "accion": "volar"}
    resultado = ClienteLLM(transporte=backend_falso([_ollama(datos)])).decidir({}, CANDIDATAS)
    assert resultado.estado == "error"
    assert "volar" in (resultado.motivo or "")


def test_decidir_accion_fuera_de_candidatas_es_error() -> None:
    transporte = backend_falso([_ollama(_valida())])
    resultado = ClienteLLM(transporte=transporte).decidir({}, ("comer", "descansar"))
    assert resultado.estado == "error"
    assert "beber" in (resultado.motivo or "")


def test_sin_enum_el_format_no_restriñe_la_accion() -> None:
    """`enum=False`: el contrato viaja, la lista no. El motor sigue validando."""
    visto: dict[str, Any] = {}

    def transporte(
        metodo: str, url: str, cuerpo: dict[str, Any] | None, timeout: float
    ) -> tuple[int, bytes]:
        visto.update(cuerpo=cuerpo)
        return 200, json.dumps(_ollama(_valida())).encode()

    cliente = ClienteLLM(transporte=transporte, enum=False)
    candidatas = ("comer", "descansar")
    resultado = cliente.decidir({}, candidatas)

    assert visto["cuerpo"]["format"] == esquema_para(candidatas, enum=False)
    assert "enum" not in visto["cuerpo"]["format"]["properties"]["accion"]
    assert visto["cuerpo"]["format"]["properties"]["accion"]["type"] == "string"
    assert visto["cuerpo"]["format"]["required"] == ["accion", "objetivo", "razon", "dialogo"]
    # El cliente revalida contra las candidatas aunque el decodificador no lo haga.
    assert resultado.estado == "error"
    assert "beber" in (resultado.motivo or "")


def test_decidir_con_enum_sigue_igual() -> None:
    """El default no cambia: `enum=True` es el esquema de siempre."""
    visto: dict[str, Any] = {}

    def transporte(
        metodo: str, url: str, cuerpo: dict[str, Any] | None, timeout: float
    ) -> tuple[int, bytes]:
        visto.update(cuerpo=cuerpo)
        return 200, json.dumps(_ollama(_valida())).encode()

    ClienteLLM(transporte=transporte).decidir({}, CANDIDATAS)

    assert visto["cuerpo"]["format"]["properties"]["accion"] == {
        "type": "string",
        "enum": list(CANDIDATAS),
    }


def test_el_cli_benchmark_pasa_no_enum_y_publica_por_caso(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    formatos: list[dict[str, Any]] = []
    base = benchmark.backend_justificado()

    def espia(
        metodo: str, url: str, cuerpo: dict[str, Any] | None, timeout: float
    ) -> tuple[int, bytes]:
        if cuerpo is not None:
            formatos.append(cuerpo["format"])
        return base(metodo, url, cuerpo, timeout)

    monkeypatch.setattr(benchmark, "backend_justificado", lambda: espia)
    assert main(["llm", "benchmark", "--backend", "stub", "--no-enum", "--json"]) == 0

    informe = json.loads(capsys.readouterr().out)
    assert informe["backend"] == "stub"
    assert informe["enum"] is False
    assert len(informe["detalle"]) == 20
    assert len(formatos) == 20
    assert all("enum" not in formato["properties"]["accion"] for formato in formatos)


def test_el_cli_benchmark_sin_json_imprime_una_linea_por_caso(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["llm", "benchmark", "--backend", "stub"]) == 0
    salida = capsys.readouterr().out.splitlines()
    assert salida[0].startswith("backend stub  enum True  casos 20")
    assert sum(1 for linea in salida if linea.startswith("  ")) == 20
    assert "fuera_de_candidatas" in salida[-2]
    assert "primera" in salida[-1]


@pytest.mark.parametrize(
    "fallo",
    [TimeoutError("timeout"), urllib.error.URLError("connection refused")],
)
def test_decidir_fallo_de_transporte_degrada_sin_excepcion(fallo: Exception) -> None:
    resultado = ClienteLLM(transporte=backend_falso([fallo])).decidir({}, CANDIDATAS)
    assert resultado.estado == "degradado"
    assert resultado.decision is None


def test_decidir_http_no_200_degrada() -> None:
    resultado = ClienteLLM(transporte=backend_falso([(500, "boom")])).decidir({}, CANDIDATAS)
    assert resultado.estado == "degradado"
    assert resultado.motivo == "http 500"


def test_decidir_sin_candidatas_es_error_y_no_llama_al_transporte() -> None:
    resultado = ClienteLLM(transporte=backend_falso([])).decidir({}, [])
    assert resultado.estado == "error"
    assert resultado.motivo == "sin acciones candidatas"


def test_backend_falso_es_determinista_y_secuencial() -> None:
    transporte = backend_falso([_ollama(_valida()), (500, "boom")])
    cliente = ClienteLLM(transporte=transporte)
    assert cliente.decidir({}, CANDIDATAS).estado == "ok"
    assert cliente.decidir({}, CANDIDATAS).estado == "degradado"


def test_num_predict_cabe_en_lo_medido_contra_el_modelo() -> None:
    """Presupuesto de stack §8, medido: 32 trunca el JSON, 64 no.

    Contra `tribal-llm`, una decisión llega a 51 tokens y el relato a 112 (máximos
    observados en una muestra pequeña, con `persona` y `memoria` completas); con
    32 el modelo corta a media cadena (`done_reason: length`) y el cliente devuelve
    `error`. Fija la reconciliación: decisión/narración/diálogo a 64 y
    relato/era/propuesta al doble. Es un pin de constantes: la prueba del
    truncamiento es la medición de stack §8, no este test.
    """
    cuerpos: list[dict[str, Any]] = []

    def transporte(
        metodo: str, url: str, cuerpo: dict[str, Any] | None, timeout: float
    ) -> tuple[int, bytes]:
        cuerpos.append(dict(cuerpo or {}))
        return 200, json.dumps(_ollama(_valida())).encode()

    cliente = ClienteLLM(transporte=transporte)
    cliente.decidir({"sed": 80}, CANDIDATAS)
    cliente.narrar("primer_fuego", {"tick": 1})
    cliente.conversar(1, 2, 2, "", {"tick": 1})
    cliente.relatar({"tick": 1})
    cliente.resumir_era({"tick": 1})
    cliente.proponer({"tick": 1})

    presupuestos = [cuerpo["options"]["num_predict"] for cuerpo in cuerpos]
    assert MAX_TOKENS == 64
    assert presupuestos == [64, 64, 64, 128, 128, 128]


def test_selfcheck_json_sin_servicio_sale_cero(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", _urlopen_caido)
    assert main(["llm", "selfcheck", "--json"]) == 0
    informe = json.loads(capsys.readouterr().out)
    assert informe["disponible"] is False
    assert informe["endpoint"] == "http://127.0.0.1:11434"
    assert informe["modelo"] == "tribal-llm"
    assert informe["latencia_ms"] is None
    assert "connection refused" in informe["error"]


def test_selfcheck_json_con_servicio(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", _urlopen_ok)
    assert main(["llm", "selfcheck", "--json"]) == 0
    informe = json.loads(capsys.readouterr().out)
    assert informe["disponible"] is True
    assert informe["error"] is None
    assert informe["latencia_ms"] is not None
