"""Willard & Louf (2023): el `format` guía el decodificador y el motor valida.

El paper propone forzar la estructura del texto con un autómata sobre el
vocabulario (JSON entre los formatos que menciona). Tribal usa el `format` de
Ollama, que es una guía del decodificador y **no** una garantía: puede ignorarse
o no cubrir todos los campos. Por eso la petición lleva el `enum` de las
candidatas, el cliente revalida el enum y el motor sigue comprobando la
viabilidad. Un JSON roto no es una elección: se rechaza y el bucle continúa.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tribal.llm.cliente import ClienteLLM, Transporte, backend_falso
from tribal.llm.cola import ColaLLM, Peticion
from tribal.sim import crear

CANDIDATAS = ("beber", "descansar")
RAIZ = Path(__file__).resolve().parents[1]
MD = RAIZ / "docs/papers/md/willard-louf-2023.md"
MANIFIESTO = RAIZ / "docs/papers/manifest.json"
VEREDICTO = RAIZ / "vault/01_PROYECTO/veredicto-willard-louf-2023.md"


def _entrada_manifiesto() -> dict[str, Any]:
    entradas = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    return next(entrada for entrada in entradas if entrada["id"] == "willard-louf-2023")


def _sobre(contenido: object) -> dict[str, Any]:
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
    return {"message": {"role": "assistant", "content": texto}}


def _valida(accion: str) -> dict[str, str]:
    return {"accion": accion, "objetivo": "", "razon": "test", "dialogo": ""}


def _transporte(contenido: object, visto: dict[str, Any] | None = None) -> Transporte:
    def transporte(
        metodo: str,
        url: str,
        cuerpo: dict[str, Any] | None,
        timeout: float,
    ) -> tuple[int, bytes]:
        if visto is not None:
            visto.update(metodo=metodo, url=url, cuerpo=cuerpo, timeout=timeout)
        return 200, json.dumps(_sobre(contenido)).encode()

    return transporte


def _siempre(contenido: object) -> Transporte:
    return _transporte(contenido)


def _peticion(
    contexto: dict[str, Any] | None = None,
    candidatas: tuple[str, ...] = CANDIDATAS,
    tick: int = 0,
) -> Peticion:
    return Peticion(
        id=1,
        tick=tick,
        individuo_id=1,
        contexto=contexto or {},
        candidatas=candidatas,
        valida_hasta=tick + 180,
    )


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores y año se leen en la copia; el DOI no está."""
    lineas = MD.read_text(encoding="utf-8").splitlines()

    assert lineas[0] == "Efficient Guided Generation for Large Language"
    assert lineas[1] == "Models"
    assert "Brandon T. Willard" in lineas[2]
    assert "Louf" in lineas[2]
    assert lineas[5] == "2023-07-14"

    entrada = _entrada_manifiesto()
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is False  # la copia no imprime DOI
    assert verificados["arxiv"] == "2307.09702"
    assert entrada["doi"] is None
    assert entrada["status"] == "descargado"


def test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault() -> None:
    """Criterio 5: encaja, con motivo, con lo que sí hace y lo que no sostiene."""
    entrada = _entrada_manifiesto()
    veredicto = entrada["veredicto_generacion_guiada"]
    assert veredicto["veredicto"] == "encaja"
    assert veredicto["motivo"].strip()
    assert veredicto["como_encaja"].strip()
    assert veredicto["no_sostiene"].strip()

    texto = VEREDICTO.read_text(encoding="utf-8")
    assert "encaja" in texto
    assert "docs/papers/manifest.json" in texto

    # Criterio 4: como encaja, el PDF no se mueve a `descartados/`.
    assert "descartados" not in entrada["path"]
    assert (RAIZ / "docs/papers/pdf/willard-louf-2023.pdf").is_file()
    assert not (RAIZ / "docs/papers/descartados/willard-louf-2023.pdf").exists()


def test_la_peticion_exige_el_enum_de_las_candidatas() -> None:
    visto: dict[str, Any] = {}
    ClienteLLM(transporte=_transporte(_valida("beber"), visto)).decidir({"sed": 80}, CANDIDATAS)

    formato = visto["cuerpo"]["format"]
    assert formato["properties"]["accion"]["enum"] == list(CANDIDATAS)
    assert formato["required"] == ["accion", "objetivo", "razon", "dialogo"]
    assert formato["additionalProperties"] is False


@pytest.mark.parametrize("contenido", ["{no es json", _valida("volar"), _valida("comer")])
def test_respuesta_rechazada_no_rompe_el_bucle(contenido: object) -> None:
    """JSON malformado, acción fuera del vocabulario o fuera de candidatas."""
    cola = ColaLLM(ClienteLLM(transporte=backend_falso([_sobre(contenido)])), sincrona=True)
    assert cola.encolar(_peticion()) is True

    respuestas = cola.drenar(tick_actual=0)
    assert len(respuestas) == 1
    assert respuestas[0].corregida is True
    assert respuestas[0].decision is not None
    assert respuestas[0].decision.accion == "beber"  # primera candidata por reglas
    assert cola.estadisticas["corregidas"] == 1
    assert cola.drenar(tick_actual=0) == []  # la cola sigue vacía, no atascada
    cola.cerrar()


def test_json_valido_pero_inviable_lo_corrige_el_motor() -> None:
    """El esquema no conoce la semántica: `huir` sin amenaza lo rechaza el motor."""
    cola = ColaLLM(ClienteLLM(transporte=backend_falso([_sobre(_valida("huir"))])), sincrona=True)
    assert cola.encolar(_peticion({"amenaza": False}, ("huir", "beber"))) is True

    respuestas = cola.drenar(tick_actual=0)
    assert len(respuestas) == 1
    assert respuestas[0].corregida is True
    assert respuestas[0].decision is not None
    assert respuestas[0].decision.accion == "beber"
    assert respuestas[0].decision.razon.startswith("corrección del motor")
    assert cola.estadisticas["corregidas"] == 1
    cola.cerrar()


def test_un_backend_que_solo_devuelve_json_roto_no_rompe_la_partida() -> None:
    cola = ColaLLM(ClienteLLM(transporte=_siempre("{no es json")), sincrona=True)
    simulacion = crear(42, 12, cola=cola)

    for _ in range(400):
        simulacion.step()

    assert simulacion.mundo.tick == 400
    assert cola.estadisticas["corregidas"] >= 1
    assert cola.estadisticas["fallos"] == 0  # se corrigió, no se perdió la respuesta
    assert simulacion.resumen()["llm"]["en_vuelo"] == 0

    cola.cerrar()
