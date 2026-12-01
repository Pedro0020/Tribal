"""PAPER-024: Patil et al. (2025, BFCL) — benchmark offline de dilemas.

BFCL evalúa function calling con un conjunto fijo de casos y separa la
corrección de la llamada (AST) de la relevancia y la abstención. Tribal no
llama funciones: elige entre candidatas. De ahí se adopta la forma —casos
congelados, misma entrada y medidas separadas— sin copiar el AST ni el
leaderboard.

Estos tests fijan:

- los metadatos se citan solo si están en la copia (el DOI no está);
- el veredicto vive en `vault/` y en el manifiesto, y el PDF sigue en `pdf/`;
- los casos congelados coinciden con la batería que los originó y no se
  regeneran en la corrida;
- dos backends reciben el mismo estado, candidatas y semilla;
- elección, cumplimiento, justificación y latencia se miden por separado;
- la justificación no se mide por longitud ni por una palabra suelta: se
  prueban casos positivos y negativos, incluida la negación y el hecho falso.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest

from tribal.gate_f2 import backend_guionizado
from tribal.llm import benchmark
from tribal.llm.candidatas import candidatas, estado_para
from tribal.llm.cliente import ClienteLLM, Transporte
from tribal.llm.esquema import ACCIONES
from tribal.llm.eval import (
    _candidatas_del_prompt,
    _ultimo_mensaje,
    backend_competente,
    escenarios,
)

RAIZ = Path(__file__).resolve().parents[1]
MD = RAIZ / "docs/papers/md/patil-2025.md"
MANIFIESTO = RAIZ / "docs/papers/manifest.json"
VEREDICTO = RAIZ / "vault/01_PROYECTO/veredicto-patil-2025.md"
PDF = RAIZ / "docs/papers/pdf/patil-2025.pdf"


def _entrada_manifiesto() -> dict[str, Any]:
    entradas = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    entrada: dict[str, Any] = next(item for item in entradas if item["id"] == "patil-2025")
    return entrada


def _sobre(contenido: Mapping[str, Any]) -> tuple[int, bytes]:
    cuerpo = {"message": {"role": "assistant", "content": json.dumps(contenido)}}
    return 200, json.dumps(cuerpo).encode("utf-8")


def _espiar(base: Transporte, vistos: list[dict[str, Any]]) -> Transporte:
    """Transporte que responde con `base` y copia cada cuerpo recibido."""

    def transporte(
        metodo: str,
        url: str,
        cuerpo: dict[str, Any] | None,
        timeout: float,
    ) -> tuple[int, bytes]:
        if cuerpo is not None:
            vistos.append(json.loads(json.dumps(cuerpo)))
        return base(metodo, url, cuerpo, timeout)

    return transporte


def _backend_accion(accion: str) -> Transporte:
    """Responde siempre con `accion`, aunque no sea candidata de este estado."""

    def transporte(
        metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        return _sobre({"accion": accion, "objetivo": "", "razon": "fija", "dialogo": ""})

    return transporte


def _backend_roto() -> Transporte:
    """Responde con un mensaje que no es JSON: no hay decisión que medir."""

    def transporte(
        metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        sobre = {"message": {"role": "assistant", "content": "no es json"}}
        return 200, json.dumps(sobre).encode("utf-8")

    return transporte


def _medir(transporte: Transporte, replicas: int = 1) -> dict[str, Any]:
    return benchmark.medir(ClienteLLM(transporte=transporte), replicas=replicas)


def _caso(nombre: str) -> benchmark.Caso:
    return next(caso for caso in benchmark.cargar().casos if caso.nombre == nombre)


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores y año se leen en la copia; el DOI, no."""
    texto = MD.read_text(encoding="utf-8")

    assert "The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic" in texto
    for autor in (
        "ShishirG.Patil",
        "HuanzhiMao",
        "FanjiaYan",
        "CharlieCheng-JieJi",
        "VishnuSuresh",
        "IonStoica",
        "JosephE.Gonzalez",
    ):
        assert autor in texto
    assert "Proceedingsofthe42nd" in texto
    assert "Learning,Vancouver,Canada.PMLR267,2025" in texto

    # La cabecera no imprime DOI ni arXiv; los que aparecen son de la bibliografía.
    cabecera = "\n".join(texto.splitlines()[:100]).lower()
    assert "doi" not in cabecera
    assert "arxiv" not in cabecera

    entrada = _entrada_manifiesto()
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is False  # la copia no imprime DOI propio
    assert entrada["doi"] is None
    assert entrada["arxiv"] is None


def test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault() -> None:
    """Criterio 5: encaje parcial, con motivo, con lo que sí hace y lo que no sostiene."""
    entrada = _entrada_manifiesto()
    veredicto = entrada["veredicto_benchmark_dilemas"]
    assert veredicto["veredicto"] == "encaja_parcial"
    for clave in ("motivo", "como_encaja", "no_sostiene"):
        assert veredicto[clave].strip(), clave

    texto = VEREDICTO.read_text(encoding="utf-8")
    assert "encaja" in texto
    assert "docs/papers/manifest.json" in texto
    assert "justificación" in texto
    assert "latencia" in texto
    assert "Acierto" in texto
    assert "`http`" in texto
    assert "20" in texto  # publica n

    # Criterio 4: como encaja, el PDF no se mueve a `descartados/`.
    assert "descartados" not in entrada["path"]
    assert PDF.is_file()
    assert not (RAIZ / "docs/papers/descartados/patil-2025.pdf").exists()


def test_los_casos_congelados_coinciden_con_la_bateria_que_los_origino() -> None:
    """Criterio 2: el fichero no se escribe a mano; se regenera igual desde el motor."""
    conjunto = benchmark.cargar()
    generados = escenarios()

    assert conjunto.semilla == 42
    assert len(conjunto.casos) == len(generados) == 20
    for caso, escenario in zip(conjunto.casos, generados, strict=True):
        assert caso.nombre == escenario.nombre
        assert dict(caso.estado) == estado_para(escenario.individuo, escenario.mundo)
        assert caso.candidatas == tuple(
            accion.nombre for accion in candidatas(escenario.individuo, escenario.mundo)
        )
        assert caso.esperada == escenario.esperada
        assert 2 <= len(caso.candidatas) <= 4
        assert caso.esperada in caso.candidatas


def test_el_benchmark_lee_los_casos_del_fichero_y_no_los_regenera(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Criterio 2 (offline): si `medir` regenerase, el fichero temporal no se usaría.

    Se cambia una candidata del primer caso y se apunta `RUTA_CASOS` al fichero
    temporal. El transporte espía comprueba que el prompt lleva la candidata
    cambiada; una versión de `medir` que reconstruya los 20 casos desde el motor
    ignora el fichero y este test cae.
    """
    original = json.loads((RAIZ / "tribal/llm/dilemas.json").read_text(encoding="utf-8"))
    original["casos"][0]["candidatas"][1] = "tallar"
    ruta = tmp_path / "dilemas.json"
    ruta.write_text(json.dumps(original, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(benchmark, "RUTA_CASOS", ruta)

    vistos: list[dict[str, Any]] = []

    def transporte(
        metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        vistos.append(cuerpo)
        return _sobre({"accion": "beber", "objetivo": "", "razon": "sed", "dialogo": ""})

    informe = benchmark.medir(ClienteLLM(transporte=transporte))

    assert informe["casos"] == 20
    assert len(vistos) == 20
    prompt = vistos[0]["messages"][-1]["content"]
    assert "Acciones candidatas: beber, tallar" in prompt


def test_acierto_no_es_eleccion() -> None:
    """Criterio 3: elegir una candidata válida no es elegir la `esperada`."""
    informe = _medir(_backend_accion("descansar"))

    assert informe["eleccion"]["ok"] == 5  # descansar se ofrece en 5 casos
    assert informe["cumplimiento"]["ok"] == 5
    assert informe["acierto"]["ok"] == 4  # solo los 4 agotados la esperan
    assert informe["acierto"]["ok"] < informe["eleccion"]["ok"]


def test_dos_backends_reciben_el_mismo_estado_candidatas_y_semilla() -> None:
    """Criterio 2 (misma entrada): prompts byte a byte iguales entre backends."""
    dilemas = benchmark.cargar()
    vistos_a: list[dict[str, Any]] = []
    vistos_b: list[dict[str, Any]] = []

    a = benchmark.medir(ClienteLLM(transporte=_espiar(backend_competente(), vistos_a)), dilemas)
    b = benchmark.medir(
        ClienteLLM(transporte=_espiar(benchmark.backend_justificado(), vistos_b)), dilemas
    )

    assert a["casos"] == b["casos"] == 20
    assert len(vistos_a) == len(vistos_b) == 20
    for cuerpo_a, cuerpo_b in zip(vistos_a, vistos_b, strict=True):
        assert cuerpo_a["messages"] == cuerpo_b["messages"]
        assert cuerpo_a["format"] == cuerpo_b["format"]
        assert cuerpo_a["options"]["seed"] == cuerpo_b["options"]["seed"] == dilemas.semilla


@pytest.mark.parametrize(
    ("transporte", "justificacion_ok"),
    [
        (benchmark.backend_justificado, 20),
        (backend_competente, 0),
        (backend_guionizado, 0),
    ],
)
def test_eleccion_y_cumplimiento_se_saturan_y_la_justificacion_discrimina(
    transporte: Callable[[], Transporte], justificacion_ok: int
) -> None:
    """Criterio 3: elegir una candidata válida no es justificarla."""
    informe = _medir(transporte())

    assert informe["casos"] == 20
    assert informe["corridas"] == 20
    assert informe["eleccion"] == {"ok": 20, "total": 20, "tasa": 1.0}
    assert informe["acierto"] == {"ok": 20, "total": 20, "tasa": 1.0}
    assert informe["cumplimiento"] == {"ok": 20, "total": 20, "tasa": 1.0}
    assert informe["abstenciones"] == 0
    assert informe["fuera_de_candidatas"] == 0
    assert informe["justificacion"] == {
        "ok": justificacion_ok,
        "total": 20,
        "tasa": 1.0 if justificacion_ok == 20 else 0.0,
    }
    assert informe["latencia_ms"]["muestras"] == 20
    assert informe["latencia_ms"]["mediana"] is not None
    assert informe["latencia_ms"]["p95"] is not None


def test_una_accion_fuera_de_candidatas_no_es_eleccion_ni_cumplimiento() -> None:
    """Criterio 3: el contador separa una acción del vocabulario de una candidata."""
    informe = _medir(_backend_accion("tallar"))

    assert informe["eleccion"]["ok"] == 0
    assert informe["cumplimiento"]["ok"] == 0
    assert informe["abstenciones"] == 0
    assert informe["fuera_de_candidatas"] == 20
    assert all(
        str(fila["violacion"]).startswith("accion fuera de candidatas")
        for fila in informe["detalle"]
    )
    assert informe["justificacion"] == {"ok": 0, "total": 0, "tasa": None}


def test_sin_decision_no_hay_eleccion_ni_cumplimiento() -> None:
    """Criterio 3: un mensaje roto se cuenta como abstención, no como elección."""
    informe = _medir(_backend_roto())

    assert informe["eleccion"]["ok"] == 0
    assert informe["cumplimiento"]["ok"] == 0
    assert informe["abstenciones"] == 20
    assert informe["fuera_de_candidatas"] == 0
    assert informe["justificacion"]["total"] == 0
    assert informe["justificacion"]["tasa"] is None


def test_justificacion_positiva_cita_el_hecho_que_motiva() -> None:
    """Criterio 3: la razón corta que cita la necesidad o el recurso sí justifica."""
    caso = _caso("sed-1")
    assert benchmark.justifica("la sed aprieta y el agua está al alcance", caso.estado, "beber")

    hambre = _caso("hambre-1")
    assert benchmark.justifica("el hambre aprieta y hay comida al alcance", hambre.estado, "comer")

    agotado = _caso("agotado-1")
    assert benchmark.justifica("el cansancio pesa", agotado.estado, "descansar")


def test_justificacion_negativa_no_se_compra_con_longitud_ni_palabras_sueltas() -> None:
    """Criterio 3: razón genérica, irrelevante, vacía o larga no justifica."""
    caso = _caso("sed-1")

    assert not benchmark.justifica("simulado: la candidata de mayor utilidad", caso.estado, "beber")
    assert not benchmark.justifica("guion: la primera candidata por urgencia", caso.estado, "beber")
    assert not benchmark.justifica("el bosque está cerca y hay madera", caso.estado, "beber")
    assert not benchmark.justifica("", caso.estado, "beber")
    assert not benchmark.justifica(
        "esta es una razón muy larga que habla del mundo, de la tribu, del grupo y de "
        "muchas cosas más, pero no cita la necesidad ni el recurso que motiva la acción",
        caso.estado,
        "beber",
    )


def test_justificacion_no_acepta_una_evidencia_negada() -> None:
    """Criterio 3: «no tengo sed» o «sin agua» no explican beber."""
    caso = _caso("sed-1")

    assert not benchmark.justifica("no tengo sed", caso.estado, "beber")
    assert not benchmark.justifica("la sed no es un problema", caso.estado, "beber")
    assert not benchmark.justifica("sin agua no puedo", caso.estado, "beber")
    assert not benchmark.justifica("no hay agua", caso.estado, "beber")
    # La negación no tiene que estar pegada: la pausa no la separa de lo negado.
    assert not benchmark.justifica("no, el agua está al alcance", caso.estado, "beber")


def test_justificacion_no_acepta_un_hecho_falso_en_el_estado() -> None:
    """Criterio 3: citar «agua» no basta si el estado dice que no hay agua."""
    caso = _caso("sed-1")
    sin_agua = dict(caso.estado)
    sin_agua["agua_al_alcance"] = False
    sin_agua["agua_cerca"] = False

    assert not benchmark.justifica("el agua está al alcance", sin_agua, "beber")


def test_justificacion_entiende_las_clausulas() -> None:
    """Criterio 3: una negación en otra cláusula no invalida la evidencia buena."""
    caso = _caso("sed-1")

    assert benchmark.justifica("hay agua, no comida", caso.estado, "beber")
    assert benchmark.justifica("no hay comida pero la sed aprieta", caso.estado, "beber")


def test_la_latencia_mide_cada_decision(monkeypatch: pytest.MonkeyPatch) -> None:
    """Criterio 3 (latencia): dos lecturas del reloj por decisión, en milisegundos."""
    ticks = iter(indice * 0.01 for indice in range(1000))
    monkeypatch.setattr(benchmark, "perf_counter", lambda: next(ticks))

    informe = _medir(benchmark.backend_justificado())

    assert informe["latencia_ms"]["muestras"] == 20
    assert informe["latencia_ms"]["mediana"] == pytest.approx(10.0)
    assert informe["latencia_ms"]["p95"] == pytest.approx(10.0)


def test_la_latencia_publica_la_primera_aparte(monkeypatch: pytest.MonkeyPatch) -> None:
    """Primera incluida en `n`; mediana y p95 sin ella (paga la carga del modelo)."""
    ticks = [0.0, 5.0]
    inicio = 5.0
    for indice in range(1, 20):
        fin = inicio + indice * 0.01
        ticks.extend([inicio, fin])
        inicio = fin
    reloj = iter(ticks)
    monkeypatch.setattr(benchmark, "perf_counter", lambda: next(reloj))

    informe = _medir(benchmark.backend_justificado())

    assert informe["latencia_ms"]["muestras"] == 20
    assert informe["latencia_ms"]["primera"] == pytest.approx(5000.0)
    # 19 muestras en caliente de 10..190 ms: la mediana y el p95 cambian si la
    # primera entra en la agregación (105 ms y 190 ms), así que el test la caza.
    assert informe["latencia_ms"]["mediana"] == pytest.approx(100.0)
    assert informe["latencia_ms"]["p95"] == pytest.approx(180.0)


def _backend_que_obedece_el_enum() -> Transporte:
    """Con `enum` elige la primera candidata; sin él, una acción que no lo es."""

    def transporte(
        metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        opciones = _candidatas_del_prompt(_ultimo_mensaje(cuerpo))
        enum = cuerpo["format"]["properties"]["accion"].get("enum")
        elegida = enum[0] if enum else next(a for a in ACCIONES if a not in opciones)
        return _sobre({"accion": elegida, "objetivo": "", "razon": "fija", "dialogo": ""})

    return transporte


def test_sin_enum_el_decodificador_puede_salir_de_las_candidatas() -> None:
    """Criterio 1: el enum constriñe; sin él, la respuesta fuera cuenta aparte."""
    con = _medir(_backend_que_obedece_el_enum())
    sin = benchmark.medir(ClienteLLM(transporte=_backend_que_obedece_el_enum(), enum=False))

    assert con["eleccion"]["ok"] == 20
    assert con["fuera_de_candidatas"] == 0
    assert sin["eleccion"]["ok"] == 0
    assert sin["fuera_de_candidatas"] == 20
    assert sin["cumplimiento"]["ok"] == 0


def test_un_backend_sin_servicio_se_publica_como_abstencion() -> None:
    """Criterio 3: sin decisión no se inventa un cero en justificación."""

    def caido(
        _metodo: str,
        _url: str,
        _cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        raise ConnectionError("servicio caído")

    informe = _medir(caido)

    assert informe["abstenciones"] == 20
    assert informe["eleccion"]["tasa"] == 0.0
    assert informe["justificacion"]["tasa"] is None
