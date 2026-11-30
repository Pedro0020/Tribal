"""PAPER-007: Morgan, Suchow & Griffiths (2022) — conformidad y cambio temporal.

El paper muestra que la transmisión conformista —adoptar lo que hace la
mayoría— bloquea los rasgos raros y puede **agravar** el descenso de aptitud
cuando el entorno cambia: muchos individuos copian información que ya no sirve
en vez de probar por su cuenta.

Los tests fijan cuatro cosas:

- los metadatos se citan solo si están en la copia (título, autores, año y DOI);
- la copia social es **por frecuencia del grupo**, no por prestigio;
- el resumen publica por separado la copia social, la experimentación
  individual y el cambio ambiental;
- con cambio temporal, el test fija el comportamiento observado con semilla:
  cuando la mayoría recuerda un parche ya vacío, la copia obsoleta puede
  superar a la experimentación. Ésa es la demostración del paper y se publica
  como tal, sin forzar el signo contrario.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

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
from tribal.sim import Simulacion, run

RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 42
TICKS = 1200


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI leídos en la copia, no en una ficha."""
    texto = (RAIZ / "docs/papers/md/morgan-2022.md").read_text(encoding="utf-8")
    lineas = texto.splitlines()

    assert "The" in lineas[0]  # L1
    assert "experimental" in lineas[0]
    assert "evolution" in lineas[0]
    assert "culture:" in lineas[2]  # L3
    assert "fidelity" in lineas[2]
    assert "environmental" in lineas[4]  # L5
    assert "instability" in lineas[4]

    assert "Morgan" in lineas[6]  # L7
    assert "Suchow" in lineas[6]
    assert "Thomas" in lineas[7]  # L8
    assert "Jordan" in lineas[7]
    assert "Griffiths" in lineas[7]

    assert "2022" in lineas[15]  # L16
    assert "Proc. R. Soc. B 289:" in lineas[21]  # L22
    assert "20221614" in lineas[22]  # L23
    assert "10.1098/rspb.2022.1614" in lineas[24]  # L25

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "morgan-2022")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L1-5" in verificados["fuente"]
    assert "L7-8" in verificados["fuente"]
    assert "L16" in verificados["fuente"]
    assert "L25" in verificados["fuente"]
    assert entrada["veredicto_conformidad"]["veredicto"] == "encaja"
    assert entrada["status"] == "descargado"


# --- La copia es por frecuencia, no por prestigio ------------------------


def _mundo_de_dos_parches() -> Mundo:
    tiles = [[TipoTile.HIERBA for _ in range(40)] for _ in range(30)]
    vieja = Recurso(
        id=1,
        tipo=TipoRecurso.BAYAS,
        x=4,
        y=4,
        cantidad=10,
        capacidad=10,
        regeneracion=100000,
        alcance=1.5,
    )
    nueva = Recurso(
        id=2,
        tipo=TipoRecurso.BAYAS,
        x=30,
        y=20,
        cantidad=10,
        capacidad=10,
        regeneracion=100000,
        alcance=1.5,
    )
    mundo = Mundo(
        ancho=40,
        alto=30,
        tiles=tiles,
        recursos=[vieja, nueva],
        individuos=[],
        azar=random.Random(0),
        seed=0,
    )
    mundo.parches = [
        Parche(id=1, tipo=TipoRecurso.BAYAS, x=4.0, y=4.0, radio=0.0, fuentes=[1]),
        Parche(id=2, tipo=TipoRecurso.BAYAS, x=30.0, y=20.0, radio=0.0, fuentes=[2]),
    ]
    return mundo


def _individuo(
    id: int,
    *,
    divergencia: float,
    energia: float,
    x: float,
    y: float,
    parche: int | None = None,
    migracion: int = -1,
) -> Individuo:
    return Individuo(
        id=id,
        sexo="m",
        genoma=Genoma(divergencia=divergencia),
        necesidades=Necesidades(energia=energia, sed=0.0),
        x=x,
        y=y,
        habilidades=Habilidades(),
        ultimo_recurso=(4.0, 4.0) if parche == 1 else ((30.0, 20.0) if parche == 2 else None),
        ultimo_parche=parche,
        ultimo_parche_migracion=migracion,
    )


def test_la_copia_sigue_a_la_mayoria_y_no_al_vecino_mas_energetico() -> None:
    """Criterio 2: conformidad es frecuencia del grupo, no prestigio."""
    mundo = _mundo_de_dos_parches()
    actor = _individuo(1, divergencia=0.1, energia=40.0, x=10.0, y=10.0, parche=1)

    # Dos vecinos recuerdan el parche 1; uno recuerda el 2 con mucha más
    # energía. La mayoría manda: el actor copia el 1, no al más prestigioso.
    mundo.individuos = [
        actor,
        _individuo(2, divergencia=0.1, energia=40.0, x=10.2, y=10.0, parche=1, migracion=0),
        _individuo(3, divergencia=0.1, energia=40.0, x=10.4, y=10.0, parche=1, migracion=0),
        _individuo(4, divergencia=0.1, energia=99.0, x=10.6, y=10.0, parche=2, migracion=0),
    ]

    assert instinto._buscar_comida(actor, mundo) == ((4.0, 4.0), False)
    assert actor.ultimo_parche == 1
    assert actor.copias_sociales == 1


# --- Tres medidas separadas y cambio temporal ----------------------------


def test_sin_copias_ni_experimentos_la_comparacion_no_se_inventa() -> None:
    """Sin denominador el resultado es `None`, no un `True` de conveniencia.

    Mutación comprobada: sustituir la rama `None` por
    `copias_obsoletas <= experimentos` hace caer este test (`True is None`).
    """
    datos = run(40, 42, headless=True).resumen()
    conformidad = datos["conformidad"]

    assert conformidad["copia_social"]["eventos"] == 0
    assert conformidad["experimentacion_individual"]["total"] == 0
    assert conformidad["obsoletas_no_superan_experimentacion"] is None


def test_el_resumen_publica_copia_social_experimentacion_y_cambio_ambiental() -> None:
    """Criterio 2: las tres medidas van por separado en `resumen()["conformidad"]`."""
    datos = run(
        TICKS,
        SEMILLA,
        headless=True,
        config=SimConfig(
            seed=SEMILLA,
            individuos=12,
            crisis=True,
            crisis_espacial=False,
            ticks_migracion=600,
        ),
    ).resumen()

    conformidad = datos["conformidad"]
    assert set(conformidad) == {
        "copia_social",
        "experimentacion_individual",
        "cambio_ambiental",
        "obsoletas_no_superan_experimentacion",
        # CONFORMIDAD (2026-11-30): la fuerza de la mayoría se publica aparte,
        # al lado de las copias; es la única clave añadida a propósito.
        "fuerza_mayoria",
    }
    assert conformidad["copia_social"] == {"eventos": 0, "utiles": 0, "obsoletas": 0}
    assert conformidad["experimentacion_individual"] == {
        "intentos": 16,
        "exploraciones": 0,
        "descubrimientos": 5,
        "total": 16,
    }
    assert conformidad["cambio_ambiental"] == {
        "temporal": True,
        "espacial": False,
        "ticks_temporal": TICKS,
        "ticks_espacial": 0,
        "migraciones": 0,
    }
    # Comportamiento observado con semilla 42: sin cambio espacial no hay copia
    # de memoria ajena, así que la información obsoleta (0) no supera a la
    # experimentación (16). El test se actualiza si el motor cambia.
    assert conformidad["obsoletas_no_superan_experimentacion"] is True


def test_un_empate_de_mayoria_lo_decide_la_energia_y_es_determinista() -> None:
    """Dos memorias empatadas a dos vecinos: gana el de 95 de energía, siempre."""
    for _ in range(5):
        mundo = _mundo_de_dos_parches()
        actor = _individuo(1, divergencia=0.1, energia=40.0, x=10.0, y=10.0, parche=1)
        mundo.individuos = [
            actor,
            _individuo(2, divergencia=0.1, energia=40.0, x=10.2, y=10.0, parche=1, migracion=0),
            _individuo(3, divergencia=0.1, energia=40.0, x=10.4, y=10.0, parche=1, migracion=0),
            _individuo(4, divergencia=0.1, energia=95.0, x=10.6, y=10.0, parche=2, migracion=0),
            _individuo(5, divergencia=0.1, energia=40.0, x=10.8, y=10.0, parche=2, migracion=0),
        ]

        referente = instinto._referente_mayoritario(mundo, actor)
        assert referente is not None
        assert referente.id == 4


def _escenario_de_bloqueo_temporal() -> Simulacion:
    """Cuatro conformistas copian un parche vacío; un divergente explora.

    El parche 1 se ha quedado sin comida (capacidad recortada por la sequía
    temporal) y la mayoría lo recuerda: la copia social es obsoleta. El parche 2
    tiene comida, pero está fuera del radio de percepción; solo el divergente
    lo busca por su cuenta.
    """
    mundo = _mundo_de_dos_parches()
    mundo.recursos[0].cantidad = 0
    mundo.parches[0].tick_migracion = 9

    conformistas = [
        _individuo(i, divergencia=0.1, energia=40.0, x=10.0 + i / 10.0, y=10.0, parche=1)
        for i in range(1, 5)
    ]
    divergente = _individuo(5, divergencia=0.9, energia=40.0, x=10.0, y=10.0)
    mundo.individuos = [*conformistas, divergente]
    return Simulacion(
        mundo,
        SimConfig(
            seed=0,
            individuos=5,
            depredadores=0,
            crisis=True,
            crisis_temporal=True,
            crisis_espacial=False,
            ticks_migracion=600,
        ),
    )


def test_bajo_cambio_temporal_la_copia_obsoleta_puede_superar_a_la_experimentacion() -> None:
    """Criterio 3: se fija lo observado; si la copia vieja gana, es el paper.

    Con la semilla y el escenario fijados, los cuatro conformistas copian la
    memoria vacía del grupo (información social obsoleta) y el divergente hace
    una sola exploración propia: 4 > 1. Morgan et al. (2022) leen justamente
    eso como el bloqueo conformista que agrava el descenso de aptitud. No se
    invierte el resultado para que el test «pase» en el sentido contrario.
    """
    simulacion = _escenario_de_bloqueo_temporal()
    simulacion.step()
    conformidad = simulacion.resumen()["conformidad"]

    assert conformidad["cambio_ambiental"]["temporal"] is True
    assert conformidad["cambio_ambiental"]["espacial"] is False
    assert conformidad["copia_social"] == {"eventos": 4, "utiles": 0, "obsoletas": 4}
    assert conformidad["experimentacion_individual"] == {
        "intentos": 0,
        "exploraciones": 1,
        "descubrimientos": 0,
        "total": 1,
    }
    assert conformidad["obsoletas_no_superan_experimentacion"] is False
