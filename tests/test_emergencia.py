"""EMERGENCIA-MEDIDA: las tres dimensiones, con su definición y su número.

Fijan lo que el documento `vault/01_PROYECTO/kpi-emergencia.md` pide medir:

- la novedad estructural es reproducible con la misma semilla de nulos y
  cambia si se cambia la semilla (los nulos no consumen el RNG de la partida);
- la retención cuenta vivos, portadores y vida activa, y declara el límite de
  `transmision.portadores` para los nodos sin habilidad;
- el efecto conductual es una asociación portadores/no portadores cuando hay
  contraparte y `n/a` con motivo cuando no la hay;
- `report emergencia` es un informe aparte: no añade claves a `run --json`.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, cast

import pytest

from tribal.cli import main
from tribal.core.modelos import Mundo
from tribal.culture.arbol import ARBOL, Nodo
from tribal.culture.emergencia import (
    asociacion,
    huella,
    novedad_estructural,
    retencion,
)
from tribal.culture.grafo import Grafo, PrerequisitoFaltante
from tribal.culture.ramas import nodos_semilla


def _grafo_catalogo() -> Grafo:
    """El catálogo entero: suficientes aristas para que los nulos barajen."""
    grafo = Grafo(nodos_semilla())
    pendientes = list(ARBOL)
    while pendientes:
        progreso = False
        for nodo_id in list(pendientes):
            try:
                grafo.descubrir(nodo_id, autor=0, tick=0)
            except PrerequisitoFaltante:
                continue
            pendientes.remove(nodo_id)
            progreso = True
        if not progreso:
            break
    return grafo


def _individuo(habilidades: list[str], energia: float) -> Any:
    return SimpleNamespace(
        vivo=True,
        habilidades=SimpleNamespace(sabe=lambda habilidad: habilidad in habilidades),
        necesidades=SimpleNamespace(energia=energia),
    )


def test_novedad_estructural_es_reproducible_con_la_misma_semilla() -> None:
    """Misma partida y misma `rng_semilla` → mismo número; otra semilla, otro."""
    grafo = _grafo_catalogo()
    semilla = nodos_semilla()
    primera = novedad_estructural(grafo, semilla, nulos=5, rng_semilla=7)
    segunda = novedad_estructural(grafo, semilla, nulos=5, rng_semilla=7)
    otra = novedad_estructural(grafo, semilla, nulos=5, rng_semilla=11)

    assert primera == segunda
    assert primera["rng_semilla"] == 7
    assert primera["nulos"] == 5
    # La semilla se usa de verdad: dos nulos distintos dan otra media. Si se
    # ignorara (por ejemplo con `random.Random()` sin argumento), serían iguales.
    assert primera["media_nulos"] != otra["media_nulos"]


def test_retencion_separa_nodos_con_y_sin_habilidad() -> None:
    """Solo el nodo con habilidad se mide; el resto va aparte con su motivo.

    Dos nodos con habilidad, uno con portador y otro sin él: la retención
    verificable es 1/2. Un caso con portador para todos no distingue «medido» de
    «devuelve True siempre», que es la mutación que sobrevivió en la ronda 1.
    """
    grafo = Grafo()
    grafo.agregar(Nodo("viejo", "x", 0, "Viejo", "", estado="apagado", tick=10, tick_apagado=40))
    grafo.agregar(Nodo("raedera", "litica", 2, "Raedera", "Raspa.", tick=20))
    grafo.agregar(Nodo("cuchillo_al_fuego", "fuego", 2, "Cuchillo", "Corta.", tick=30))
    grafo.agregar(Nodo("sitio", "x", 0, "Sitio", "", tick=0))

    poblacion = [
        SimpleNamespace(estado="vivo", habilidades=["fabricar"]),
        SimpleNamespace(estado="muerto", habilidades=[]),
    ]
    datos = retencion(grafo, 100, poblacion=poblacion)

    assert datos["nodos_totales"] == 4
    assert datos["vivos"] == 3
    assert datos["nodos_con_habilidad"] == 2
    assert datos["portadores_verificables"] == 2
    assert datos["con_portador_verificable"] == 1
    assert datos["pct_retenidos_verificable"] == 50.0
    assert datos["sin_habilidad"] == {
        "nodos": 1,
        "pct_retenidos": None,
        "motivo": "sin HABILIDAD_POR_NODO",
    }
    assert datos["vida_media"] == 70.0
    assert datos["pct_retenidos"] == 75.0
    assert "HABILIDAD_POR_NODO" in datos["limite"]
    assert "por construccion" in datos["nota_retencion"]


def test_retencion_sin_nodos_con_habilidad_publica_na() -> None:
    """Una corrida sin HABILIDAD_POR_NODO no mide retención: n/a, no 100 %."""
    grafo = Grafo()
    grafo.agregar(Nodo("sitio", "x", 0, "Sitio", "", tick=0))

    datos = retencion(grafo, 100, poblacion=[SimpleNamespace(estado="vivo", habilidades=[])])

    assert datos["nodos_con_habilidad"] == 0
    assert datos["portadores_verificables"] == 0
    assert datos["con_portador_verificable"] == 0
    assert datos["pct_retenidos_verificable"] is None
    assert datos["sin_habilidad"]["nodos"] == 1
    assert "pct_retenidos_verificable es n/a" in datos["motivo_sin_habilidad"]


def test_efecto_no_medible_sin_portadores_devuelve_motivo() -> None:
    """Sin nadie que sepa la habilidad no hay contraparte: n/a, no cero."""
    grafo = Grafo()
    grafo.agregar(Nodo("raedera", "litica", 2, "Raedera", "Raspa.", tick=0))
    mundo = cast(Mundo, SimpleNamespace(individuos=[_individuo([], 50.0)]))

    datos = asociacion(grafo, mundo)

    assert datos["medible"] is False
    assert datos["tipo"] == "asociacion"
    assert datos["causal"] is False
    assert "motivo" in datos
    assert datos["por_nodo"]["raedera"]["portadores"] == 0


def test_efecto_publica_la_asociacion_energia_portadores_frente_al_resto() -> None:
    """Con portadores y no portadores publica la diferencia, como asociación."""
    grafo = Grafo()
    grafo.agregar(Nodo("raedera", "litica", 2, "Raedera", "Raspa.", tick=0))
    mundo = cast(
        Mundo,
        SimpleNamespace(
            individuos=[
                _individuo(["fabricar"], 80.0),
                _individuo(["fabricar"], 60.0),
                _individuo([], 40.0),
                _individuo([], 20.0),
            ]
        ),
    )

    datos = asociacion(grafo, mundo)
    raedera = datos["por_nodo"]["raedera"]

    assert datos["medible"] is True
    assert datos["causal"] is False
    assert raedera["portadores"] == 2
    assert raedera["energia_media_portadores"] == 70.0
    assert raedera["energia_media_no_portadores"] == 30.0
    assert raedera["diferencia_energia"] == 40.0


def test_report_emergencia_no_cambia_run_json(capsys: pytest.CaptureFixture[str]) -> None:
    """El informe nuevo vive aparte: `run --json` conserva su conjunto de claves."""
    assert main(["report", "emergencia", "--json", "--ticks", "120"]) == 0
    emergencia = json.loads(capsys.readouterr().out)
    assert set(emergencia) == {
        "seed",
        "ticks",
        "llm",
        "crisis",
        "novedad_estructural",
        "retencion",
        "efecto_conductual",
        "huella",
    }

    assert main(["run", "--headless", "--json", "--ticks", "120"]) == 0
    resumen = json.loads(capsys.readouterr().out)
    assert "novedad_estructural" not in resumen
    assert "retencion" not in resumen
    assert "efecto_conductual" not in resumen
    assert resumen["pct_fuera_seed"] >= 0.0


def test_huella_cubre_solo_contenido_estable() -> None:
    """La ruta de la base no cambia la huella; una cifra distinta sí."""
    base = {
        "seed": 42,
        "novedad_estructural": {"media": 0.019345},
        "retencion": {"vivos": 28},
    }

    assert huella({**base, "db": "una.db"}) == huella({**base, "db": "otra.db"})
    assert huella({**base, "db": "una.db", "huella": "VIEJA"}) == huella(base)
    assert huella(base) != huella({**base, "seed": 43})


def test_report_emergencia_es_reproducible_byte_a_byte(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Dos corridas seguidas: mismos bytes, misma huella y misma talla."""
    assert main(["report", "emergencia", "--json", "--ticks", "120"]) == 0
    primera = capsys.readouterr().out
    assert main(["report", "emergencia", "--json", "--ticks", "120"]) == 0
    segunda = capsys.readouterr().out

    informe = json.loads(primera)
    assert primera == segunda
    assert informe["huella"] == huella(informe)
