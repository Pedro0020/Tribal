"""DIFUSION: alcance y velocidad de un nodo por la red (Garg et al., 2021).

El nodo que se sigue es el primero con habilidad de la partida, por
`(tick, id)`; la serie se muestrea cada `TICKS_MUESTREO` ticks y no consume
azar, así que la trayectoria no depende de que la instrumentación esté puesta.
"""

from __future__ import annotations

import random

import pytest

from tribal.config import SimConfig
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.culture import difusion
from tribal.culture.arbol import Nodo
from tribal.culture.grafo import Grafo
from tribal.sim import run

SEMILLA = 42
TICKS = 300


def _individuo(id_: int, habilidades: set[str]) -> Individuo:
    return Individuo(
        id=id_,
        sexo="m" if id_ % 2 else "f",
        necesidades=Necesidades(energia=10.0),
        genoma=Genoma(),
        x=2.0,
        y=2.0,
        edad=300,
        habilidades=Habilidades(habilidades),
    )


def _mundo(individuos: list[Individuo]) -> Mundo:
    tiles = [[TipoTile.HIERBA for _ in range(12)] for _ in range(12)]
    return Mundo(
        ancho=12,
        alto=12,
        tiles=tiles,
        recursos=[],
        individuos=individuos,
        azar=random.Random(1),
    )


def _grafo(nodos: list[tuple[str, int]]) -> Grafo:
    """Grafo con nodos puestos a mano: el selector solo lee id y tick."""
    grafo = Grafo()
    for nodo_id, tick in nodos:
        grafo.nodos[nodo_id] = Nodo(nodo_id, "litica", 2, nodo_id, "", tick=tick)
    return grafo


def test_la_serie_se_llena_y_sigue_al_primer_nodo_descubierto() -> None:
    # `cuchillo_al_fuego` nace después: el selector no cambia a mitad de serie.
    grafo = _grafo([("raedera", 3), ("cuchillo_al_fuego", 10)])
    mundo = _mundo([_individuo(1, {"fabricar"})])
    serie = difusion.Difusion()

    assert serie.observar(_grafo([("guijarro", 0)]), mundo, 25) is None  # sin habilidad
    assert serie.observar(grafo, mundo, 50) is not None
    serie.observar(grafo, mundo, 75)

    datos = serie.a_json()
    assert datos["nodo"] == "raedera"
    assert datos["nodo_tick"] == 3
    assert datos["serie"] == [[50, 1], [75, 1]]
    assert datos["muestras"] == 2


def test_alcance_y_tick_50_con_un_grafo_controlado() -> None:
    grafo = _grafo([("raedera", 3)])
    uno, dos, tres, cuatro = (
        _individuo(1, {"fabricar"}),
        _individuo(2, set()),
        _individuo(3, set()),
        _individuo(4, set()),
    )
    mundo = _mundo([uno, dos, tres, cuatro])
    serie = difusion.Difusion()

    serie.observar(grafo, mundo, 25)  # 1/4: aún no llega a la mitad
    dos.habilidades.aprender("fabricar")
    tres.habilidades.aprender("fabricar")
    serie.observar(grafo, mundo, 50)  # 3/4: cruza el 50 %

    datos = serie.a_json()
    assert datos["alcance_max"] == 0.75
    assert datos["tick_primer_portador"] == 25
    assert datos["tick_50"] == 50
    # (3 - 1) portadores en 25 ticks = 8 por 100 ticks.
    assert datos["velocidad"] == 8.0


def test_sin_nodo_con_habilidad_publica_null_no_cero() -> None:
    grafo = _grafo([("guijarro", 0), ("lasca", 1)])  # ninguna exige habilidad
    mundo = _mundo([_individuo(1, set())])
    serie = difusion.Difusion()

    assert serie.observar(grafo, mundo, 25) is None
    datos = serie.a_json()

    assert datos["nodo"] is None
    assert datos["alcance_max"] is None
    assert datos["tick_primer_portador"] is None
    assert datos["tick_50"] is None
    assert datos["velocidad"] is None
    assert datos["serie"] == []
    assert datos["muestras"] == 0


def test_ida_y_vuelta_conserva_la_serie_y_las_medidas() -> None:
    grafo = _grafo([("raedera", 3)])
    uno, dos, tres, cuatro = (
        _individuo(1, {"fabricar"}),
        _individuo(2, set()),
        _individuo(3, set()),
        _individuo(4, set()),
    )
    mundo = _mundo([uno, dos, tres, cuatro])
    serie = difusion.Difusion()

    serie.observar(grafo, mundo, 25)
    dos.habilidades.aprender("fabricar")
    tres.habilidades.aprender("fabricar")
    serie.observar(grafo, mundo, 50)

    guardado = serie.a_contadores()
    reabierta = difusion.Difusion.desde_contadores(guardado)
    datos = reabierta.a_json()

    assert datos["nodo"] == "raedera"
    assert datos["nodo_tick"] == 3
    assert datos["serie"] == [[25, 1], [50, 3]]
    assert datos["alcance_max"] == 0.75
    assert datos["tick_50"] == 50
    assert reabierta.a_contadores() == guardado
    assert difusion.Difusion.desde_contadores(None).a_json()["serie"] == []


def test_el_intervalo_de_muestreo_esta_fijado() -> None:
    serie = difusion.Difusion()
    ticks = [tick for tick in range(0, TICKS + 1) if serie.toca(tick)]

    # Cada 25 ticks desde 0: ceil(300 / 25) + 1 = 13 muestras.
    assert ticks == list(range(0, TICKS + 1, 25))
    assert len(ticks) == 13
    assert serie.a_json()["intervalo"] == 25


def test_la_serie_esta_acotada_y_descarta_por_fifo() -> None:
    grafo = _grafo([("raedera", 3)])
    mundo = _mundo([_individuo(1, {"fabricar"})])
    serie = difusion.Difusion()

    for tick in range(1, difusion.TOPE_MUESTRAS + 51):
        serie.observar(grafo, mundo, tick)

    assert len(serie.muestras) == difusion.TOPE_MUESTRAS == 400
    assert serie.muestras[0].tick == 51  # las 50 primeras salieron
    assert serie.muestras[-1].tick == difusion.TOPE_MUESTRAS + 50


def test_el_muestreo_no_cambia_la_trayectoria(monkeypatch: pytest.MonkeyPatch) -> None:
    config = SimConfig(
        seed=SEMILLA,
        individuos=12,
        crisis=True,
        crisis_espacial=True,
        crisis_temporal=False,
    )
    con = run(TICKS, SEMILLA, headless=True, config=config)
    datos_con = con.resumen()

    monkeypatch.setattr(difusion.Difusion, "observar", lambda self, *args, **kwargs: None)
    sin = run(TICKS, SEMILLA, headless=True, config=config).resumen()

    # La instrumentación sí estaba leyendo: hay serie que quitar.
    assert datos_con["red"]["difusion"]["muestras"] > 0

    datos_con["red"].pop("difusion")
    sin["red"].pop("difusion")
    assert datos_con == sin
