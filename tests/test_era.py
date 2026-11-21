"""La era (RAMAS-EMERGENTES, F3): un resumen narrativo, no una etapa impuesta.

El canal es el de `relato.py`: el motor pide, el modelo contesta y al aplicar se
valida. Los tests discriminan un resumen de una etapa impuesta:

- `test_la_era_sale_de_los_clusters_del_grafo`: la frase publicada cita el
  clúster dominante que calcula `era.clusters`; si la era dejara de derivarse
  del grafo, cae;
- `test_una_era_vacia_no_cambia_nada`: el motor no se inventa la frase;
- `test_sin_llm_no_hay_era`: no hay etapa por defecto.
"""

from __future__ import annotations

import pytest

from tribal.config import SimConfig
from tribal.culture import era
from tribal.culture.grafo import Grafo
from tribal.gate_f2 import backend_guionizado
from tribal.llm.cliente import ClienteLLM
from tribal.llm.cola import ColaLLM, TextoEra
from tribal.sim import Simulacion, run


def _correr(ticks: int = 1200, *, llm: bool = True) -> Simulacion:
    cola = ColaLLM(ClienteLLM(transporte=backend_guionizado()), sincrona=True) if llm else None
    return run(
        ticks,
        1,
        headless=True,
        config=SimConfig(seed=1, individuos=12, crisis=True),
        cola=cola,
    )


def test_validar_recorta_y_rechaza_lo_vacio() -> None:
    assert era.validar("  la era   de la piedra ") == "la era de la piedra"
    assert len(era.validar("x" * (era.MAX_TEXTO + 50))) == era.MAX_TEXTO
    with pytest.raises(era.EraInvalida):
        era.validar("   ")


def test_clusters_ordena_por_tamano_y_etiqueta() -> None:
    grafo = Grafo()
    grafo.descubrir("guijarro", autor=1, tick=1)
    grafo.descubrir("lasca", autor=1, tick=2)
    grafo.descubrir("gestos", autor=1, tick=3)

    filas = era.clusters(grafo)

    assert [fila["rama"] for fila in filas] == ["litica", "lenguaje"]
    assert filas[0] == {"rama": "litica", "nodos": 2, "nivel_max": 1}


def test_la_era_sale_de_los_clusters_del_grafo() -> None:
    simulacion = _correr()
    resumen = simulacion.resumen()

    assert simulacion.eras_llm["solicitadas"] >= 1
    assert simulacion.eras_llm["aplicadas"] >= 1
    assert resumen["era"]["texto"]
    dominante = resumen["era"]["clusters"][0]["rama"]
    assert dominante in resumen["era"]["texto"]
    assert resumen["era"]["tick"] > 0
    # La vista de la era es la del grafo, no un estado aparte.
    assert resumen["era"]["clusters"] == era.clusters(simulacion.grafo)


def test_sin_llm_no_hay_era_pero_el_resumen_la_trae_vacia() -> None:
    simulacion = _correr(llm=False)
    resumen = simulacion.resumen()

    assert resumen["era"]["texto"] == ""
    assert resumen["era"]["tick"] == 0
    assert resumen["era"]["clusters"], "los clústeres sí se derivan sin LLM"
    assert simulacion.eras_llm == {"solicitadas": 0, "aplicadas": 0, "rechazadas": 0}


def test_una_era_vacia_no_cambia_nada() -> None:
    simulacion = _correr(ticks=600)
    antes = dict(simulacion._era)
    antes_grafo = simulacion.grafo.a_json()

    simulacion._aplicar_era(TextoEra(id=999, tick=601, texto="   "))

    assert simulacion.eras_llm["rechazadas"] == 1
    assert simulacion._era == antes
    assert simulacion.grafo.a_json() == antes_grafo, "la era no toca el grafo"


def test_la_era_persistida_es_la_ultima_que_llego() -> None:
    simulacion = _correr(ticks=600)
    simulacion._aplicar_era(TextoEra(id=997, tick=601, texto="la era de la piedra"))

    assert simulacion._era == {"texto": "la era de la piedra", "tick": 601}
    assert simulacion.resumen()["era"]["texto"] == "la era de la piedra"
