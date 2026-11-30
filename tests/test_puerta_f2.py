"""Puerta F2→F3: nodos fuera del árbol y narración concentrada (F2-006).

La propuesta del LLM no escribe en el grafo: el motor la valida. Una
combinación del catálogo se delega a `Grafo.descubrir`; un cruce nuevo solo
entra si sus dos requisitos están activos —la puerta es local, sin adyacencia de
ramas desde RAMAS-EMERGENTES—. El cruce del modelo nace con `origen="llm"` y un
`comb_*` de la regla de plausibilidad con `origen="combinacion"`; ambos son nivel
1 de §8b. Un `comb_*` no puede encadenarse con otro `comb_*` ni con un `llm_*`.
La narración se concentra porque el cronista sale del peso de saliencia, no del
censo.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from tribal.cli import main
from tribal.config import SimConfig
from tribal.culture import ramas
from tribal.culture.arbol import Nodo
from tribal.culture.grafo import Grafo
from tribal.culture.propuestas import Propuesta, PropuestaInvalida, parsear, validar
from tribal.gate_f2 import (
    CONCENTRACION_MINIMA,
    K_NODOS_FUERA,
    ORIGENES_FUERA,
    backend_guionizado,
    medir_semilla,
)
from tribal.llm.cliente import ClienteLLM
from tribal.llm.cola import ColaLLM
from tribal.sim import run


def _grafo(*nodos: str) -> Grafo:
    grafo = Grafo()
    for tick, nodo in enumerate(nodos, start=1):
        grafo.descubrir(nodo, autor=1, tick=tick)
    return grafo


def test_una_propuesta_nueva_plausible_nace_como_llm() -> None:
    grafo = _grafo("guijarro", "lasca", "bifaz", "observar_rayo", "conservar_brasas")
    propuesta = Propuesta(
        id="hacha_de_mano",
        requisitos=("bifaz", "conservar_brasas"),
        titulo="Hacha de mano",
        contenido="El bifaz atado a un mango de madera golpea con más fuerza.",
    )

    nodo = validar(propuesta, grafo, autor=7, tick=99)

    assert nodo.origen == "llm", "nivel 1 de §8b: el modelo une dos nodos activos"
    assert (nodo.autor, nodo.tick) == (7, 99)
    assert nodo.requisitos == ("bifaz", "conservar_brasas")
    # La rama no viaja en la propuesta: se deriva del clúster de los padres.
    assert nodo.rama in {grafo.nodos["bifaz"].rama, grafo.nodos["conservar_brasas"].rama}
    assert "Bifaz" in nodo.contenido and "Conservar brasas" in nodo.contenido
    # Bifaz es nivel 2; el cruce nuevo un escalón por encima.
    assert nodo.nivel == 3
    assert grafo.nodos["hacha_de_mano"] is nodo

    with pytest.raises(PropuestaInvalida, match="duplicado"):
        validar(propuesta, grafo, autor=7, tick=100)


def test_una_combinacion_comb_no_puede_encadenarse() -> None:
    grafo = _grafo("guijarro", "lasca")
    grafo.agregar(
        Nodo(
            "comb_base",
            "litica",
            2,
            "Base",
            "Una combinación de la regla de plausibilidad.",
            requisitos=("guijarro", "lasca"),
            origen="combinacion",
            autor=1,
            tick=3,
        )
    )
    grafo.agregar(
        Nodo(
            "llm_base",
            "litica",
            1,
            "LlM base",
            "Un nodo del modelo.",
            requisitos=("guijarro",),
            origen="llm",
            autor=1,
            tick=4,
        )
    )

    for requisitos in (("comb_base", "lasca"), ("llm_base", "lasca")):
        propuesta = Propuesta(
            id="comb_nueva",
            requisitos=requisitos,
            titulo="Cadena",
            contenido="No puede apoyarse en otro nodo emergente.",
        )
        with pytest.raises(PropuestaInvalida, match="cadena"):
            validar(propuesta, grafo, autor=7, tick=99)

    # Con requisitos del árbol sí se acepta: el problema es la cadena.
    aceptada = validar(
        Propuesta(
            id="comb_nueva",
            requisitos=("guijarro", "lasca"),
            titulo="Cruce limpio",
            contenido="Dos nodos del árbol y nada más.",
        ),
        grafo,
        autor=7,
        tick=100,
    )
    assert aceptada.origen == "combinacion"


def test_una_propuesta_con_un_padre_apagado_se_rechaza() -> None:
    """La puerta es local: el requisito tiene que existir **y** estar activo.

    Antes de RAMAS-EMERGENTES este hueco lo cubría la regla de adyacencia de
    ramas (`rama`: dos ramas lejanas no se cruzaban). Esa regla era el guion
    hecho código; lo que de verdad no puede pasar es cruzar algo que la tribu
    ya perdió.
    """
    grafo = _grafo("guijarro", "lasca", "bifaz", "arte_rupestre")
    grafo.apagar("arte_rupestre", tick=5, motivo="sin portadores")

    propuesta = Propuesta(
        id="piedra_que_canta",
        requisitos=("bifaz", "arte_rupestre"),
        titulo="Piedra que canta",
        contenido="Cuelga de una técnica que la tribu ya no tiene.",
    )

    with pytest.raises(PropuestaInvalida, match="prerrequisito"):
        validar(propuesta, grafo, autor=7, tick=99)
    assert "piedra_que_canta" not in grafo.nodos


def test_una_propuesta_con_prerrequisito_inactivo_se_rechaza() -> None:
    grafo = _grafo("guijarro", "lasca")
    propuesta = Propuesta(
        id="canto_que_habla",
        requisitos=("lasca", "gestos"),
        titulo="Canto que habla",
        contenido="Combina una lasca con algo que la tribu todavía no sabe.",
    )

    with pytest.raises(PropuestaInvalida, match="prerrequisito"):
        validar(propuesta, grafo, autor=7, tick=99)
    assert "canto_que_habla" not in grafo.nodos


def test_una_combinacion_del_catalogo_nace_con_origen_combinacion() -> None:
    grafo = _grafo("guijarro", "lasca", "bifaz")
    propuesta = Propuesta(
        id="raedera",
        requisitos=("lasca", "bifaz"),
        titulo="Raedera",
        contenido="La lasca ancha raspada con el filo del bifaz limpia la piel.",
    )

    nodo = validar(propuesta, grafo, autor=3, tick=12)

    assert nodo.origen == "combinacion"
    assert (nodo.autor, nodo.tick) == (3, 12)

    otra = Propuesta(
        id="raedera",
        requisitos=("lasca", "guijarro"),
        titulo="Raedera",
        contenido="Requisitos cambiados a mano.",
    )
    with pytest.raises(PropuestaInvalida, match="catalogo"):
        validar(otra, _grafo("guijarro", "lasca", "bifaz"), autor=3, tick=13)


def test_parsear_rechaza_un_id_inventado() -> None:
    with pytest.raises(PropuestaInvalida, match="id"):
        parsear(
            {
                "id": "NO VALE",
                "requisitos": ["lasca", "bifaz"],
                "titulo": "Mala",
                "contenido": "La forma no vale.",
            }
        )


def test_parsear_ignora_la_rama_que_el_modelo_insista_en_mandar() -> None:
    """El modelo ya no elige categoría: si manda `rama`, se ignora.

    Lo que discrimina: la propuesta se acepta sin que su `rama` tenga nada que
    ver con el clúster al que acaba perteneciendo el nodo.
    """
    propuesta = parsear(
        {
            "id": "llm_canto",
            "rama": "simbolico",
            "requisitos": ["lasca", "conservar_brasas"],
            "titulo": "Canto al fuego",
            "contenido": "La lasca golpea la brasa y el grupo canta lo que ve arder.",
        }
    )
    grafo = _grafo("guijarro", "lasca", "observar_rayo", "conservar_brasas")

    nodo = validar(propuesta, grafo, autor=1, tick=9)

    assert nodo.rama != "simbolico"
    assert nodo.rama in {grafo.nodos["lasca"].rama, grafo.nodos["conservar_brasas"].rama}


def test_gate_f2_e2e_crea_nodos_y_rechaza_los_imposibles() -> None:
    """Una semilla fija con el backend guionizado: válidos entran, inválidos no."""
    fila = medir_semilla(1, ticks=3000, crisis=True, llm="script", sincrono=True)

    assert fila.por_origen["combinacion"] + fila.por_origen["llm"] >= K_NODOS_FUERA
    # El canal acepta cruces nuevos, que son nodos `llm` (nivel 1). Las cinco
    # del catálogo pueden llegar por el divergente; las imposibles se cuentan
    # por motivo, no se inscriben.
    assert fila.por_origen["llm"] >= 1
    assert fila.propuestas["por_origen"]["llm"] >= 1
    assert fila.propuestas["aceptadas"] == sum(fila.propuestas["por_origen"].values())
    assert fila.propuestas["rechazadas"] >= 1
    assert {"prerrequisito", "duplicado"} <= set(fila.propuestas["rechazos"])

    ids = {nodo["id"] for nodo in fila.fuera_arbol}
    assert all(nodo["origen"] in ORIGENES_FUERA for nodo in fila.fuera_arbol)
    assert all(isinstance(nodo["autor"], int) for nodo in fila.fuera_arbol)
    assert not any(
        nodo_id.startswith(("propuesta_imposible_", "propuesta_lejana_")) for nodo_id in ids
    )
    assert fila.veredicto()["success"]


@pytest.mark.parametrize("seed", (1, 3))
def test_los_tres_con_mas_saliencia_concentran_la_narracion(seed: int) -> None:
    fila = medir_semilla(seed, ticks=3000, crisis=True, llm="script", sincrono=True)

    assert fila.lineas_narradas > 0
    assert len(fila.top3) == 3
    assert all(saliencia > 0.0 for _, saliencia in fila.top3)
    assert [saliencia for _, saliencia in fila.top3] == sorted(
        (saliencia for _, saliencia in fila.top3), reverse=True
    )
    assert fila.concentracion >= CONCENTRACION_MINIMA


def test_backend_diverso_funda_un_cluster_en_partida_real() -> None:
    """El guion diverso nace un clúster fuera de las cinco familias del catálogo.

    La partida es real (`run`, no un unit test): semilla 1, 500 ticks, crisis
    (sin crisis el motor no pide propuestas). En el grafo del tick 101 solo
    cinco pares quedan por debajo de `ramas.UMBRAL`, y el guion solo llega a
    proponer dos: `bifaz`+`ritual` funda en el tick 101 y `bifaz`+`friccion` en
    el 301. Los otros tres nunca se proponen.

    Golden frágil, conocido: esos pares puntúan 0.241-0.249, a menos de 0.01 del
    umbral. Un cambio mínimo en `ramas.etiquetar` o en el léxico mueve el
    resultado y este test cae. No se arregla moviendo `UMBRAL`: hay que remedir
    el censo de pares y actualizar `PARES_E2E` y el escenario a la vez.
    """

    def corrida() -> tuple[dict[str, Any], tuple[str, ...]]:
        simulacion = run(
            500,
            1,
            headless=True,
            config=SimConfig(seed=1, individuos=12, crisis=True),
            cola=ColaLLM(ClienteLLM(transporte=backend_guionizado(diverso=True)), sincrona=True),
        )
        return simulacion.grafo.a_json(), ramas.ramas_del_grafo(simulacion.grafo)

    uno, etiquetas_uno = corrida()
    otro, etiquetas_otro = corrida()

    # Reproducible byte a byte con la misma semilla y el mismo backend.
    assert json.dumps(uno, sort_keys=True) == json.dumps(otro, sort_keys=True)
    assert etiquetas_uno == etiquetas_otro

    derivadas = [etiqueta for etiqueta in etiquetas_uno if etiqueta not in ramas.FAMILIAS]
    assert "llm_2542a0be2be7" in derivadas
    nodos = {nodo["id"]: nodo for nodo in uno["nodos"]}
    fundado = nodos["llm_2542a0be2be7"]
    assert fundado["rama"] == "llm_2542a0be2be7"
    assert fundado["titulo"] == "Cruce de bifaz y ritual"
    assert fundado["origen"] == "llm"


def test_gate_f2_sincrono_es_determinista() -> None:
    primera = medir_semilla(1, ticks=600, crisis=True, llm="script", sincrono=True)
    segunda = medir_semilla(1, ticks=600, crisis=True, llm="script", sincrono=True)

    # `llm_latencia_ms` se excluye porque es reloj de pared, no una garantía de
    # determinismo: con `script` síncrono las latencias coinciden por redondeo,
    # pero no por contrato. Todo lo demás debe coincidir byte a byte.
    uno = primera.a_json()
    otro = segunda.a_json()
    uno.pop("llm_latencia_ms")
    otro.pop("llm_latencia_ms")
    assert uno == otro


def test_report_culture_json_muestra_fuera_arbol_con_origen_y_autor(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["report", "culture", "--json", "--crisis", "--ticks", "3000"]) == 0

    datos = json.loads(capsys.readouterr().out)
    assert datos["fuera_arbol"]
    assert all(nodo["origen"] in ORIGENES_FUERA for nodo in datos["fuera_arbol"])
    assert all(
        isinstance(nodo["autor"], int) and isinstance(nodo["tick"], int)
        for nodo in datos["fuera_arbol"]
    )
    assert any(nodo["origen"] == "combinacion" for nodo in datos["fuera_arbol"])
