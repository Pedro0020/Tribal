"""CONFORMIDAD: fuerza de la mayoría antes y después de migrar.

PAPER-003 (Deffner et al., 2020) predice que tras migrar sube el uso de
información social. PAPER-007 ya dejó la conformidad por frecuencia en el motor;
aquí se mide **su fuerza**: qué mayoría había en el momento de copiar (tamaño
del grupo mayoritario menos el segundo), no cuántas copias hubo.

Los tests fijan tres cosas:

- la fuerza se mide sin tocar la decisión ni consumir azar;
- sin eventos el resultado es `None`, nunca 0.0;
- con semilla fija se publica el valor observado, y el control sin migrar
  (`migracion=False`) se publica tal cual: si no hay copias, no hay fuerza.
"""

from __future__ import annotations

import random

from tribal.agents import instinto
from tribal.config import SimConfig
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import (
    Individuo,
    Mundo,
    Necesidades,
    Parche,
    Recurso,
    TipoRecurso,
    TipoTile,
)
from tribal.sim import run

SEMILLA = 42
TICKS = 1200


def _mundo_de_dos_parches() -> Mundo:
    tiles = [[TipoTile.HIERBA for _ in range(40)] for _ in range(30)]
    mundo = Mundo(
        ancho=40,
        alto=30,
        tiles=tiles,
        recursos=[
            Recurso(
                id=1,
                tipo=TipoRecurso.BAYAS,
                x=4,
                y=4,
                cantidad=10,
                capacidad=10,
                regeneracion=100000,
                alcance=1.5,
            ),
            Recurso(
                id=2,
                tipo=TipoRecurso.BAYAS,
                x=30,
                y=20,
                cantidad=10,
                capacidad=10,
                regeneracion=100000,
                alcance=1.5,
            ),
        ],
        individuos=[],
        azar=random.Random(0),
        seed=0,
    )
    mundo.parches = [
        Parche(id=1, tipo=TipoRecurso.BAYAS, x=4.0, y=4.0, radio=0.0, fuentes=[1]),
        Parche(id=2, tipo=TipoRecurso.BAYAS, x=30.0, y=20.0, radio=0.0, fuentes=[2]),
    ]
    return mundo


def _individuo(id: int, *, x: float, parche: int, migracion: int = 0) -> Individuo:
    return Individuo(
        id=id,
        sexo="m",
        genoma=Genoma(divergencia=0.1),
        necesidades=Necesidades(energia=40.0, sed=0.0),
        x=x,
        y=10.0,
        habilidades=Habilidades(),
        ultimo_recurso=(4.0, 4.0) if parche == 1 else (30.0, 20.0),
        ultimo_parche=parche,
        ultimo_parche_migracion=migracion,
    )


def test_el_margen_se_mide_al_copiar_y_no_cambia_la_decision() -> None:
    """Dos vecinos contra uno: margen 1, y se sigue copiando al mayoritario."""
    mundo = _mundo_de_dos_parches()
    actor = _individuo(1, x=10.0, parche=1, migracion=-1)
    mundo.individuos = [
        actor,
        _individuo(2, x=10.2, parche=1),
        _individuo(3, x=10.4, parche=1),
        _individuo(4, x=10.6, parche=2),
    ]

    referente, margen = instinto._mayoria(mundo, actor)

    assert referente is not None
    assert referente.ultimo_parche == 1
    assert margen == 1
    assert instinto._referente_mayoritario(mundo, actor) is referente
    # La copia apunta el margen en el mundo para que el tick lo publique.
    assert instinto._buscar_comida(actor, mundo) == ((4.0, 4.0), False)
    assert mundo.margenes_copia == [1]


def test_un_empate_deja_margen_cero() -> None:
    """Dos contra dos: no hay mayoría estricta y el margen es 0."""
    mundo = _mundo_de_dos_parches()
    actor = _individuo(1, x=10.0, parche=1, migracion=-1)
    mundo.individuos = [
        actor,
        _individuo(2, x=10.2, parche=1),
        _individuo(3, x=10.4, parche=1),
        _individuo(4, x=10.6, parche=2),
        _individuo(5, x=10.8, parche=2),
    ]

    assert instinto._mayoria(mundo, actor)[1] == 0


def test_la_fuerza_solo_aparece_tras_migrar() -> None:
    """Criterio 1 y 3: semilla 42, con migración y su control sin migrar.

    Mutación comprobada: quitar `anotar_margenes` deja
    `eventos_con_mayoria_estricta` en 0 y este test cae.
    """
    migra = run(
        TICKS,
        SEMILLA,
        headless=True,
        config=SimConfig(
            seed=SEMILLA,
            individuos=12,
            crisis=True,
            crisis_espacial=True,
            crisis_temporal=False,
            ticks_migracion=600,
        ),
    ).resumen()
    control = run(
        TICKS,
        SEMILLA,
        headless=True,
        config=SimConfig(
            seed=SEMILLA,
            individuos=12,
            crisis=True,
            crisis_espacial=True,
            crisis_temporal=False,
            migracion=False,
            ticks_migracion=600,
        ),
    ).resumen()

    fuerza = migra["conformidad"]["fuerza_mayoria"]
    assert fuerza == {
        "eventos_con_mayoria_estricta": 4,
        "eventos_con_empate": 0,
        "margen_medio": 3.25,
        "pct_mayoria_estricta": 1.0,
    }
    assert migra["social"]["copias"] == 4
    assert migra["social"]["ticks_tras_migracion"] == 244
    assert migra["social"]["tasa_fuera_migracion"] == 0.0
    assert migra["social"]["tasa_tras_migracion"] == 0.0164

    # Sin migración no hay memoria obsoleta que copiar: la fuerza no se inventa.
    sin_fuerza = control["conformidad"]["fuerza_mayoria"]
    assert sin_fuerza == {
        "eventos_con_mayoria_estricta": 0,
        "eventos_con_empate": 0,
        "margen_medio": None,
        "pct_mayoria_estricta": None,
    }
    assert control["social"]["copias"] == 0
