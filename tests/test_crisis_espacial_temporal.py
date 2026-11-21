"""PAPER-003: Deffner et al. (2020) — crisis espacial frente a temporal.

El paper separa dos cambios del entorno: el **temporal** (lo que conviene
cambia en el sitio) y el **espacial** (lo que conviene se ha movido y hay que
migrar). Tras migrar sube el uso de información social, pero copiar no
garantiza acertar: depende de la experiencia local del demostrador y de que su
información siga siendo cierta.

Los tests fijan cuatro cosas:

- la copia del paper se cita solo con metadatos verificados en el propio PDF;
- los dos regímenes son independientes en `SimConfig` y en `resumen()`;
- la fiabilidad de la información social es un dato medido (copias útiles /
  copias), no una constante, y la experiencia local del demostrador viaja con
  cada copia;
- el régimen no impone que suba la proporción de divergentes: se publica lo que
  salga y se reproduce con la semilla.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import pytest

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
    texto = (RAIZ / "docs/papers/md/deffner-2020.md").read_text(encoding="utf-8")
    copia = " ".join(texto.split())

    assert "Dynamic social learning in temporally and spatially variable environments" in copia
    assert "Dominik Deffner" in copia
    assert "Vivien Kleinow" in copia
    assert "Richard McElreath" in copia
    assert "2020" in copia
    assert "10.1098/rsos.200734" in copia

    # Además de estar en algún sitio, cada dato tiene que estar donde la cita
    # dice: buscar solo substrings no detecta referencias de línea equivocadas.
    lineas = texto.splitlines()
    assert "Dynamic social learning in" in lineas[31]  # L32
    assert "temporally and spatially" in lineas[32]  # L33
    assert "variable environments" in lineas[33]  # L34
    assert "Dominik Deffner, Vivien Kleinow and Richard McElreath" in lineas[35]  # L36
    assert "10.1098/rsos.200734" in lineas[8]  # L9

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "deffner-2020")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L32-34" in verificados["fuente"]
    assert "L36" in verificados["fuente"]
    assert "L9" in verificados["fuente"]
    assert entrada["veredicto_crisis"]["veredicto"] == "encaja"


# --- 2. Crisis espacial frente a crisis temporal -------------------------


def _mundo_con_un_parche(
    cantidad: int,
    capacidad: int,
    tick_migracion: int = 0,
    tipo: TipoRecurso = TipoRecurso.CAZA,
) -> tuple[Mundo, Recurso]:
    tiles = [[TipoTile.HIERBA for _ in range(30)] for _ in range(20)]
    caza = Recurso(
        id=1,
        tipo=tipo,
        x=4,
        y=4,
        cantidad=cantidad,
        capacidad=capacidad,
        regeneracion=1500,
        alcance=1.5,
    )
    mundo = Mundo(
        ancho=30,
        alto=20,
        tiles=tiles,
        recursos=[caza],
        individuos=[],
        azar=random.Random(0),
    )
    mundo.parches = [
        Parche(
            id=1,
            tipo=tipo,
            x=4.0,
            y=4.0,
            radio=0.0,
            fuentes=[1],
            tick_migracion=tick_migracion,
        )
    ]
    return mundo, caza


def _config(**extra: Any) -> SimConfig:
    return SimConfig(
        seed=0,
        individuos=1,
        depredadores=0,
        crisis=True,
        ticks_migracion=600,
        **extra,
    )


def test_la_crisis_temporal_recorta_el_sitio_y_no_mueve_el_parche() -> None:
    # Las bayas son el recurso que la sequía recorta (el agua es terreno y la
    # caza no se toca); el test mide el recorte temporal, no la migración.
    mundo, bayas = _mundo_con_un_parche(cantidad=10, capacidad=10, tipo=TipoRecurso.BAYAS)
    simulacion = Simulacion(mundo, _config(crisis_espacial=False))

    for _ in range(10):
        simulacion.step()

    assert simulacion.migraciones == 0, "la crisis temporal no reubica recursos"
    assert bayas.cantidad <= bayas.capacidad / 2, "el techo del sitio no se recortó"
    assert (bayas.x, bayas.y) == (4, 4)
    assert simulacion._en_crisis_temporal() is True
    assert simulacion._en_crisis_espacial() is False


def test_la_crisis_espacial_mueve_el_parche_sin_recortar_el_sitio() -> None:
    mundo, caza = _mundo_con_un_parche(cantidad=0, capacidad=10)
    simulacion = Simulacion(mundo, _config(crisis_temporal=False))

    for _ in range(700):
        simulacion.step()

    assert simulacion.migraciones > 0, "un parche agotado no migró en crisis espacial"
    assert (caza.x, caza.y) != (4, 4)
    # Si la crisis temporal estuviera encendida, la capacidad habría caído a 5.
    assert caza.capacidad == 10
    assert simulacion._en_crisis_temporal() is False
    assert simulacion._en_crisis_espacial() is True


def test_el_resumen_publica_cada_crisis_con_su_propia_medida() -> None:
    temporal = run(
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
    espacial = run(
        TICKS,
        SEMILLA,
        headless=True,
        config=SimConfig(
            seed=SEMILLA,
            individuos=12,
            crisis=True,
            crisis_temporal=False,
            ticks_migracion=600,
        ),
    ).resumen()

    assert temporal["crisis"]["temporal"] is True
    assert temporal["crisis"]["espacial"] is False
    assert temporal["crisis"]["ticks_temporal"] == TICKS
    assert temporal["crisis"]["ticks_espacial"] == 0
    assert temporal["migraciones"] == 0

    assert espacial["crisis"]["temporal"] is False
    assert espacial["crisis"]["espacial"] is True
    assert espacial["crisis"]["ticks_espacial"] == TICKS
    assert espacial["crisis"]["ticks_temporal"] == 0
    assert espacial["migraciones"] > 0


def test_sin_copias_la_fiabilidad_no_se_publica_como_cero() -> None:
    """Sin denominador el dato es «no disponible» (`None`), no 0 aciertos."""
    calma = run(
        TICKS,
        SEMILLA,
        headless=True,
        config=SimConfig(seed=SEMILLA, individuos=12),
    ).resumen()
    temporal = run(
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

    for datos in (calma, temporal):
        social = datos["social"]
        assert social["copias"] == 0
        assert social["utiles"] == 0
        assert social["fiabilidad"] is None
        assert social["experiencia_media_demostrador"] is None
        assert social["ticks_tras_migracion"] == 0
        assert social["tasa_tras_migracion"] is None


# --- 3. Experiencia local y fiabilidad de la información social ----------


def _escenario_de_copia(*, vigente: bool) -> tuple[Individuo, Individuo, Mundo]:
    """Conformista con memoria caducada y un vecino que recuerda el parche.

    `vigente` decide si la memoria del demostrador sigue siendo cierta: con
    `True` el parche no ha migrado y tiene comida; con `False`, ya no.
    """
    mundo, _ = _mundo_con_un_parche(cantidad=10, capacidad=10, tick_migracion=0 if vigente else 9)
    conformista = Individuo(
        id=1,
        sexo="m",
        genoma=Genoma(divergencia=0.1),
        necesidades=Necesidades(energia=40.0, sed=0.0),
        x=10.0,
        y=10.0,
        habilidades=Habilidades(),
        ultimo_recurso=(4.0, 4.0),
        ultimo_parche=1,
        ultimo_parche_migracion=-1,
    )
    referente = Individuo(
        id=2,
        sexo="m",
        genoma=Genoma(divergencia=0.1),
        necesidades=Necesidades(energia=90.0, sed=0.0),
        x=10.5,
        y=10.0,
        habilidades=Habilidades(),
        ultimo_recurso=(4.0, 4.0),
        ultimo_parche=1,
        ultimo_parche_migracion=0,
        experiencia_local=7,
    )
    mundo.individuos = [conformista, referente]
    return conformista, referente, mundo


def test_la_fiabilidad_social_mide_si_la_copia_era_cierta() -> None:
    conformista, referente, mundo = _escenario_de_copia(vigente=True)
    assert instinto._buscar_comida(conformista, mundo) is not None

    assert conformista.copias_sociales == 1
    assert conformista.copias_utiles == 1
    assert conformista.experiencia_demostradores == referente.experiencia_local
    assert conformista.experiencia_local == 0, "copiar no es haber visitado el sitio"

    caduco, _, mundo_caduco = _escenario_de_copia(vigente=False)
    assert instinto._buscar_comida(caduco, mundo_caduco) is not None

    assert caduco.copias_sociales == 1
    assert caduco.copias_utiles == 0, "copiar una memoria vieja no puede contar como acierto"


def test_la_experiencia_local_crece_al_volver_al_mismo_parche_y_se_reinicia_al_cambiar() -> None:
    mundo, caza = _mundo_con_un_parche(cantidad=10, capacidad=10)
    individuo = Individuo(
        id=1,
        sexo="m",
        genoma=Genoma(),
        necesidades=Necesidades(energia=40.0),
        x=4.0,
        y=4.0,
        habilidades=Habilidades(),
    )

    for _ in range(3):
        instinto._recordar(individuo, mundo, caza)
    assert individuo.experiencia_local == 3

    otro = Recurso(
        id=2,
        tipo=TipoRecurso.BAYAS,
        x=20,
        y=10,
        cantidad=4,
        capacidad=4,
        regeneracion=300,
        alcance=1.5,
    )
    mundo.recursos.append(otro)
    mundo.parches.append(
        Parche(id=2, tipo=TipoRecurso.BAYAS, x=20.0, y=10.0, radio=0.0, fuentes=[2])
    )
    instinto._recordar(individuo, mundo, otro)
    assert individuo.experiencia_local == 1, "la experiencia es del sitio, no del individuo"


def test_el_resumen_publica_fiabilidad_y_experiencia_del_demostrador() -> None:
    espacial = run(
        TICKS,
        SEMILLA,
        headless=True,
        config=SimConfig(
            seed=SEMILLA,
            individuos=12,
            crisis=True,
            crisis_temporal=False,
            ticks_migracion=600,
        ),
    ).resumen()

    social = espacial["social"]
    assert social["copias"] > 0, "sin copias no hay nada que medir"
    assert social["utiles"] <= social["copias"]
    assert 0.0 <= social["fiabilidad"] <= 1.0
    assert social["fiabilidad"] == pytest.approx(social["utiles"] / social["copias"], abs=1e-3)
    assert social["experiencia_media_demostrador"] > 0.0
    assert social["tras_migracion"] == social["copias"]


def test_tras_migrar_sube_el_uso_de_informacion_social() -> None:
    """La crisis que mueve recursos dispara la copia; la que cambia el sitio, no."""
    temporal = run(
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
    espacial = run(
        TICKS,
        SEMILLA,
        headless=True,
        config=SimConfig(
            seed=SEMILLA,
            individuos=12,
            crisis=True,
            crisis_temporal=False,
            ticks_migracion=600,
        ),
    ).resumen()

    assert temporal["social"]["copias"] == 0
    assert espacial["social"]["copias"] > 0
    assert espacial["social"]["tasa_tras_migracion"] > espacial["social"]["tasa_fuera_migracion"]


# --- 4. La crisis no impone el signo de la divergencia -------------------


def test_los_dos_regimenes_no_imponen_que_suba_la_proporcion_de_divergentes() -> None:
    """Se mide y se publica; el test no exige que la crisis favorezca al divergente.

    Con semilla fija los números se reproducen, pero la dirección no se
    impone: si la crisis espacial deja la proporción igual o la baja, se
    documenta y el motor no la empuja por decreto.
    """

    def resumen(**extra: Any) -> dict[str, Any]:
        return run(
            TICKS,
            SEMILLA,
            headless=True,
            config=SimConfig(
                seed=SEMILLA, individuos=12, crisis=True, ticks_migracion=600, **extra
            ),
        ).resumen()

    temporal = resumen(crisis_espacial=False)
    espacial = resumen(crisis_temporal=False)

    for datos in (temporal, espacial):
        assert 0 <= datos["n_divergentes"] <= datos["poblacion_final"]
        assert isinstance(datos["S"], float)
        assert datos["crisis"]["migraciones"] == datos["migraciones"]

    # El resultado es el que sale, no el que el test querría: misma semilla,
    # mismo número, sin una regla que fuerce el signo.
    assert espacial["n_divergentes"] == resumen(crisis_temporal=False)["n_divergentes"]
    assert temporal["n_divergentes"] == resumen(crisis_espacial=False)["n_divergentes"]
