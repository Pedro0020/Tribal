"""PAPER-023: Geng et al. (2025) — conformidad, cobertura y latencia del esquema.

El paper (JSONSchemaBench, arXiv:2501.10868) evalúa la decodificación
restringida en tres dimensiones: eficiencia, cobertura de las restricciones del
JSON Schema y calidad de la salida. Aquí se replican las dos primeras sobre los
esquemas reales de `tribal/llm/esquema.py` —cada uno con su caso válido y sus
violaciones típicas— y se mide el coste de validar la respuesta, no el del
modelo.

El paper separa explícitamente conformidad de calidad (Q1–Q3). Tribal mantiene
esa separación: que un JSON cumpla el esquema no dice que la elección sea buena;
la viabilidad la decide el motor (`test_paper_willard_louf_2023.py` cubre el
rechazo de una respuesta malformada).
"""

from __future__ import annotations

import json
import statistics
import time
from collections.abc import Callable, Mapping
from inspect import signature
from pathlib import Path
from typing import Any

import pytest

from tribal.llm import esquema
from tribal.llm.cliente import ClienteLLM, _mensaje_json, _texto_de, backend_falso
from tribal.llm.eval import evaluar

RAIZ = Path(__file__).resolve().parents[1]
MD = RAIZ / "docs/papers/md/geng-2025.md"
MANIFIESTO = RAIZ / "docs/papers/manifest.json"
VEREDICTO = RAIZ / "vault/01_PROYECTO/veredicto-geng-2025.md"
PDF = RAIZ / "docs/papers/pdf/geng-2025.pdf"

#: Los esquemas que Tribal envía en `format`, con un nombre estable por canal.
ESQUEMAS: dict[str, dict[str, Any]] = {
    "respuesta": esquema.ESQUEMA_RESPUESTA,
    "candidatas": esquema.esquema_para(("beber", "descansar")),
    "narracion": esquema.ESQUEMA_NARRACION,
    "dialogo": esquema.ESQUEMA_DIALOGO,
    "relato": esquema.ESQUEMA_RELATO,
    "era": esquema.ESQUEMA_ERA,
    "propuesta": esquema.ESQUEMA_PROPUESTA,
}


def _entrada_manifiesto() -> dict[str, Any]:
    entradas = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    entrada: dict[str, Any] = next(item for item in entradas if item["id"] == "geng-2025")
    return entrada


def _valor_de_otro_tipo(propiedad: Mapping[str, Any]) -> Any:
    """Un valor del tipo contrario al declarado: texto ↔ número/lista."""
    return "no-es-lista" if propiedad.get("type") == "array" else 123


def _instancia_valida(esquema_json: Mapping[str, Any]) -> dict[str, Any]:
    """Construye la instancia típica que el esquema declara válida."""
    datos: dict[str, Any] = {}
    for campo, propiedad in esquema_json["properties"].items():
        tipo = propiedad.get("type")
        if tipo == "string":
            datos[campo] = propiedad["enum"][0] if "enum" in propiedad else "texto"
        elif tipo == "array":
            minimo = propiedad.get("minItems", 1)
            datos[campo] = [f"elemento-{indice}" for indice in range(minimo)]
        else:  # pragma: no cover - los esquemas reales solo usan string y array
            raise AssertionError(f"tipo no cubierto por la tabla: {tipo!r}")
    return datos


def _casos(esquema_json: Mapping[str, Any]) -> list[tuple[str, Any, bool]]:
    """Tabla por esquema: un válido y las violaciones de cada campo declarado.

    Cada caso es `(nombre, instancia, conforme)`. Se generan campos faltantes,
    tipos erróneos, valores fuera del `enum` y longitudes fuera de
    `minItems`/`maxItems`, más una propiedad extra.
    """
    valido = _instancia_valida(esquema_json)
    casos: list[tuple[str, Any, bool]] = [("valido", valido, True)]
    propiedades = esquema_json["properties"]

    for campo in esquema_json.get("required", []):
        sin_campo = {clave: valor for clave, valor in valido.items() if clave != campo}
        casos.append((f"falta-{campo}", sin_campo, False))

        otro_tipo = dict(valido)
        otro_tipo[campo] = _valor_de_otro_tipo(propiedades[campo])
        casos.append((f"tipo-{campo}", otro_tipo, False))

        if "enum" in propiedades[campo]:
            fuera = dict(valido)
            fuera[campo] = "__fuera_del_enum__"
            casos.append((f"enum-{campo}", fuera, False))

        if propiedades[campo].get("type") == "array":
            corto = dict(valido)
            corto[campo] = valido[campo][:1]
            casos.append((f"minItems-{campo}", corto, False))

            largo = dict(valido)
            largo[campo] = valido[campo] + valido[campo][:1]
            casos.append((f"maxItems-{campo}", largo, False))

    extra = dict(valido)
    extra["__campo_extra__"] = "x"
    casos.append(("propiedad-extra", extra, False))
    return casos


def _conforme(esquema_json: Mapping[str, Any], datos: Any) -> bool:
    """Validador de referencia del subconjunto de JSON Schema que usa Tribal.

    Soporta `type` (object/string/array), `properties`, `required`,
    `additionalProperties: false`, `enum`, `items`, `minItems` y `maxItems`.
    Es el mismo contrato que viaja en `format`, interpretado aquí sin depender
    de `jsonschema`.
    """
    tipo = esquema_json.get("type")
    if tipo == "object":
        if not isinstance(datos, Mapping):
            return False
        propiedades = esquema_json.get("properties", {})
        if not set(esquema_json.get("required", ())).issubset(datos):
            return False
        if esquema_json.get("additionalProperties") is False and set(datos) - set(propiedades):
            return False
        return all(
            _conforme(subesquema, datos[campo])
            for campo, subesquema in propiedades.items()
            if campo in datos
        )

    if "enum" in esquema_json and datos not in esquema_json["enum"]:
        return False
    if tipo == "string":
        return isinstance(datos, str)
    if tipo == "array":
        if not isinstance(datos, list):
            return False
        if len(datos) < esquema_json.get("minItems", 0):
            return False
        if "maxItems" in esquema_json and len(datos) > esquema_json["maxItems"]:
            return False
        item = esquema_json.get("items", {})
        return all(_conforme(item, valor) for valor in datos)
    return True


def _campos_cubiertos(esquema_json: Mapping[str, Any]) -> set[str]:
    """Campos con al menos un caso dirigido (faltante, tipo, enum o longitud).

    El caso `valido` no cuenta: si un campo nuevo aparece en `properties` sin
    un caso que lo ataque, su nombre no entra aquí y el test de cobertura cae.
    """
    cubiertos: set[str] = set()
    for nombre, _, _ in _casos(esquema_json):
        if "-" not in nombre:  # `valido` recorre todos, pero no ataca ninguno
            continue
        campo = nombre.split("-", 1)[1]
        if campo in esquema_json["properties"]:
            cubiertos.add(campo)
    return cubiertos


def _sobre(datos: Mapping[str, Any]) -> bytes:
    """Sobre de `/api/chat` con el JSON de la respuesta, ya serializado."""
    return json.dumps({"message": {"role": "assistant", "content": json.dumps(datos)}}).encode()


def _validador_real(nombre: str, esquema_json: Mapping[str, Any]) -> Callable[[], object]:
    """El validador que el motor usa de verdad para este canal.

    Decisión pasa por `esquema.validar`; los canales de texto y la propuesta
    pasan por `_texto_de` / `_mensaje_json` con el sobre ya construido, que es
    exactamente lo que hace `ClienteLLM` después del transporte. No incluye
    red, modelo ni construcción del prompt.
    """
    if nombre in ("respuesta", "candidatas"):
        valido = _instancia_valida(esquema_json)
        return lambda: esquema.validar(valido)

    bruto = _sobre(_instancia_valida(esquema_json))
    if nombre == "era":
        return lambda: _texto_de(bruto, campo="era")
    if nombre == "propuesta":

        def validar_propuesta() -> object:
            datos = _mensaje_json(bruto)
            if isinstance(datos, Mapping):
                return datos
            return esquema.ErrorValidacion("la propuesta no es un objeto JSON")

        return validar_propuesta
    return lambda: _texto_de(bruto)


def _medir_latencia(validar: Callable[[], object], repeticiones: int = 500) -> tuple[float, float]:
    """Mediana y p95 en milisegundos de ejecutar el validador real, sin LLM."""
    tiempos: list[float] = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        validar()
        tiempos.append((time.perf_counter() - inicio) * 1000.0)
    tiempos.sort()
    p95 = tiempos[max(0, int(len(tiempos) * 0.95) - 1)]
    return statistics.median(tiempos), p95


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores y año se leen en la copia; el DOI no está."""
    lineas = MD.read_text(encoding="utf-8").splitlines()

    assert lineas[0] == "JSONSchemaBench: A Rigorous Benchmark"
    assert lineas[1] == "of Structured Outputs for Language Models"
    assert "Saibo Geng" in lineas[2]
    assert "Hudson Cooper" in lineas[2]
    assert "Julian Berman" in lineas[3]
    assert "Eric Horvitz" in lineas[4]
    # El sello lateral del PDF está girado: L40-44 invertidas dan
    # "arXiv:2501.10868v3 [cs.CL] 27 Feb 2025".
    assert lineas[39] == "5202"
    assert lineas[40] == "beF"
    assert "3v86801.1052:viXra" in lineas[43]
    assert lineas[38] == "Preprint. Underreview."

    entrada = _entrada_manifiesto()
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is False  # la copia no imprime DOI
    assert verificados["arxiv"] == "2501.10868"
    assert entrada["doi"] is None


def test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault() -> None:
    """Criterio 5: encaja, con motivo, con lo que sí hace y lo que no sostiene."""
    entrada = _entrada_manifiesto()
    veredicto = entrada["veredicto_conformidad_esquema"]
    assert veredicto["veredicto"] == "encaja"
    assert veredicto["motivo"].strip()
    assert veredicto["como_encaja"].strip()
    assert veredicto["no_sostiene"].strip()

    texto = VEREDICTO.read_text(encoding="utf-8")
    assert "encaja" in texto
    assert "docs/papers/manifest.json" in texto

    # Criterio 4: como encaja, el PDF no se mueve a `descartados/`.
    assert "descartados" not in entrada["path"]
    assert PDF.is_file()
    assert not (RAIZ / "docs/papers/descartados/geng-2025.pdf").exists()


@pytest.mark.parametrize("nombre", ESQUEMAS)
def test_conformidad_del_esquema_real(nombre: str) -> None:
    """Criterio 2: válido pasa; faltante, tipo, enum, longitud y extra fallan."""
    esquema_json = ESQUEMAS[nombre]
    for caso, instancia, esperado in _casos(esquema_json):
        assert _conforme(esquema_json, instancia) is esperado, f"{nombre}/{caso}"


@pytest.mark.parametrize("nombre", ESQUEMAS)
def test_la_tabla_cubre_todos_los_campos_del_esquema(nombre: str) -> None:
    """Criterio 2 (cobertura): cada propiedad declarada tiene al menos un caso."""
    esquema_json = ESQUEMAS[nombre]
    campos = set(esquema_json["properties"])
    assert _campos_cubiertos(esquema_json) == campos
    assert esquema_json.get("additionalProperties") is False


def test_un_campo_nuevo_sin_caso_rompe_la_cobertura() -> None:
    """La cobertura no es decorativa: un campo sin caso dirigido no cuenta."""
    mutado = dict(esquema.ESQUEMA_NARRACION)
    mutado["properties"] = {
        **esquema.ESQUEMA_NARRACION["properties"],
        "nuevo_campo": {"type": "string"},
    }

    assert _campos_cubiertos(mutado) != set(mutado["properties"])
    assert "nuevo_campo" not in _campos_cubiertos(mutado)
    assert not any("nuevo_campo" in nombre for nombre, _, _ in _casos(mutado))


def test_el_validador_del_motor_coincide_con_el_esquema_de_decision() -> None:
    """La tabla no es autorreferencial: los mismos casos pasan por `validar`."""
    for caso, instancia, esperado in _casos(esquema.ESQUEMA_RESPUESTA):
        resultado = esquema.validar(instancia)
        conforme = isinstance(resultado, esquema.Decision)
        assert conforme is esperado, f"decision/{caso}: {resultado!r}"


def test_el_cliente_no_revalida_el_esquema_entero() -> None:
    """El esquema viaja en `format`; el cliente solo comprueba su campo.

    Se documenta el límite de la tabla: la conformidad probada es la del
    esquema, no una segunda pasada completa en el cliente. En los canales de
    texto una propiedad extra se acepta y en la propuesta solo se exige que sea
    un objeto; el motor valida después lo que le importa.
    """
    narracion = {"message": {"role": "assistant", "content": '{"texto": "frase", "extra": 1}'}}
    assert ClienteLLM(transporte=backend_falso([narracion])).narrar("hito", {}).estado == "ok"

    propuesta = {"message": {"role": "assistant", "content": '{"id": "solo-id"}'}}
    assert ClienteLLM(transporte=backend_falso([propuesta])).proponer({}).estado == "ok"


@pytest.mark.parametrize("nombre", ESQUEMAS)
def test_latencia_de_validacion(nombre: str) -> None:
    """Criterio 2 (latencia): camino real de validación, sin LLM ni red."""
    mediana, p95 = _medir_latencia(_validador_real(nombre, ESQUEMAS[nombre]))
    assert mediana < 1.0, f"{nombre}: mediana {mediana:.4f} ms"
    assert p95 < 5.0, f"{nombre}: p95 {p95:.4f} ms"


def test_la_latencia_usa_500_repeticiones_por_defecto() -> None:
    """El número publicado y el del código no se separan."""
    assert signature(_medir_latencia).parameters["repeticiones"].default == 500


def test_la_latencia_mide_el_validador_real(monkeypatch: pytest.MonkeyPatch) -> None:
    """La medición pasa por `esquema.validar`, no por el validador del test."""
    llamadas: list[object] = []
    original = esquema.validar

    def espia(datos: object) -> object:
        llamadas.append(datos)
        return original(datos)

    monkeypatch.setattr(esquema, "validar", espia)
    mediana, p95 = _medir_latencia(_validador_real("respuesta", ESQUEMAS["respuesta"]))

    assert len(llamadas) == 500  # si midiera `_conforme`, no habría ninguna
    assert mediana >= 0.0
    assert p95 >= 0.0


def test_un_json_conforme_no_es_una_buena_decision() -> None:
    """Criterio 3: la conformidad no se usa como proxy de calidad.

    Un backend que siempre devuelve un JSON impecable pero elige la misma
    candidata no produce ni un rechazo de esquema (`sin_decision=0`) y, aun
    así, falla escenarios que el instinto sin LLM acierta.
    """

    def transporte(
        metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        propiedades = (cuerpo.get("format") or {}).get("properties", {})
        if "accion" not in propiedades:
            frase = json.dumps({"texto": "una frase"})
            return 200, json.dumps({"message": {"role": "assistant", "content": frase}}).encode()
        candidatas = propiedades["accion"]["enum"]
        elegida = "descansar" if "descansar" in candidatas else candidatas[0]
        contenido = {"accion": elegida, "objetivo": "", "razon": "siempre la misma", "dialogo": ""}
        return (
            200,
            json.dumps(
                {"message": {"role": "assistant", "content": json.dumps(contenido)}}
            ).encode(),
        )

    informe = evaluar(ClienteLLM(transporte=transporte))
    assert informe["sin_decision"] == 0  # ninguna respuesta rompió el esquema
    assert informe["acierto"] < 1.0  # y aun así no acierta todas
    assert informe["baseline"]["acierto"] == 1.0  # el instinto sin LLM sí


def test_el_veredicto_no_presenta_json_valido_como_calidad() -> None:
    """Criterio 3 (documentación): el veredicto separa forma de decisión."""
    texto = VEREDICTO.read_text(encoding="utf-8").lower()
    assert "no mide la calidad" in texto
    assert "json válido" in texto
