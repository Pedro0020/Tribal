"""PAPER-004: Garg et al. (2021) — red de interacción, movilidad y escala.

El paper mide la red que emerge cuando los grupos se encuentran al moverse:
no basta con contar individuos, hay que medir cuántas parejas interactúan
sobre cuántas podrían. También separa el efecto de la **movilidad** del de la
**heterogeneidad** del entorno.

Estos tests fijan cuatro cosas:

- los metadatos se citan solo si están en la copia; el DOI publicado no está
  (la copia es el preprint de bioRxiv) y se marca como no verificado;
- `resumen()["red"]` publica densidad por pareja posible, aristas y
  heterogeneidad, no solo población;
- la densidad cambia con las posiciones aunque la población sea la misma;
- movilidad y heterogeneidad dejan huella medible en la red con la semilla.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tribal.config import SimConfig
from tribal.core import mundo as modulo_mundo
from tribal.sim import Simulacion, run

RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 42
TICKS = 1200


def _red(**cambios: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"seed": SEMILLA, "individuos": 12}
    base.update(cambios)
    datos: dict[str, Any] = run(TICKS, SEMILLA, headless=True, config=SimConfig(**base)).resumen()[
        "red"
    ]
    return datos


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI leídos en la copia, no en una ficha."""
    texto = (RAIZ / "docs/papers/md/garg-2021.md").read_text(encoding="utf-8")
    lineas = texto.splitlines()

    assert "HUNTER-GATHERER FORAGING NETWORKS PROMOTE" in lineas[19]  # L20
    assert "INFORMATION TRANSMISSION" in lineas[20]  # L21
    assert "Ketika Garg" in lineas[22]  # L23
    assert "Cecilia Padilla-Iglesias" in lineas[24]  # L25
    assert "Nicolás Restrepo Ochoa" in lineas[26]  # L27
    assert "V. Bleu Knight" in lineas[26]  # L27
    assert "2021" in lineas[8]  # L9: versión posteada el 6 de octubre de 2021
    assert "10.1101/2021.04.29.442031" in lineas[4]  # L5: DOI del preprint

    # La copia es el preprint: el DOI de la versión publicada NO está en ella.
    assert "10.1098/rsos.211324" not in texto

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "garg-2021")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is False
    assert "10.1101/2021.04.29.442031" in verificados["fuente"]
    assert "L20-21" in verificados["fuente"]
    assert "L23-27" in verificados["fuente"]
    assert "L9" in verificados["fuente"]
    assert entrada["veredicto_red"]["veredicto"] == "encaja_parcial"
    assert entrada["status"] == "descargado"


def test_el_resumen_publica_la_red_con_denominador() -> None:
    """Criterio 2: densidad por pareja posible, aristas y heterogeneidad."""
    red = _red(crisis=False)
    assert red["nodos"] == 19
    assert red["poblacion_media"] > 0
    assert red["aristas"] > 0
    assert red["pares_posibles"] == red["nodos"] * (red["nodos"] - 1) // 2
    assert red["aristas_por_individuo"] == pytest.approx(red["aristas"] / red["nodos"], abs=1e-4)
    assert red["densidad_global"] == pytest.approx(red["aristas"] / red["pares_posibles"], abs=1e-4)
    assert 0.0 <= red["densidad"] <= 1.0
    assert red["contactos"] > 0
    assert red["heterogeneidad"] >= 0.0

    # Sin dos vivos no hay denominador: `densidad` es None, no 0.0.
    vacia = Simulacion(modulo_mundo.crear(SEMILLA, 1), SimConfig(seed=SEMILLA, individuos=1))
    vacia.mundo.individuos.clear()
    vacia._medir_red()
    assert vacia.resumen()["red"]["densidad"] is None


def test_la_densidad_cambia_con_las_posiciones_a_igual_poblacion() -> None:
    """La red no es la población: mismas tres personas, otra densidad."""
    mundo = modulo_mundo.crear(SEMILLA, 3)
    simulacion = Simulacion(mundo, SimConfig(seed=SEMILLA, individuos=3))
    cerca, vecina, lejos = mundo.individuos
    cerca.x, cerca.y = 5.0, 5.0
    vecina.x, vecina.y = 5.5, 5.0
    lejos.x, lejos.y = 30.0, 20.0

    simulacion._medir_red()
    assert simulacion._poblacion_suma == 3
    assert simulacion._densidad_suma == pytest.approx(1 / 3)

    lejos.x, lejos.y = 5.2, 5.2
    simulacion._medir_red()
    assert simulacion._poblacion_suma == 6  # la misma gente, dos medidas
    assert simulacion._densidad_suma == pytest.approx(1 / 3 + 1.0)


def test_movilidad_y_heterogeneidad_dejan_huella_en_la_red() -> None:
    """Criterio 2: los dos regímenes del paper, medidos y distintos."""
    movil = _red(
        crisis=True,
        crisis_temporal=False,
        crisis_espacial=True,
        migracion=True,
        ticks_migracion=600,
    )
    quieto = _red(
        crisis=True,
        crisis_temporal=False,
        crisis_espacial=True,
        migracion=False,
        ticks_migracion=600,
    )
    temporal = _red(
        crisis=True,
        crisis_temporal=True,
        crisis_espacial=False,
        migracion=False,
        ticks_migracion=600,
    )

    # La densidad se mide en los dos regímenes, no se supone.
    for red in (movil, quieto, temporal):
        assert 0.0 <= red["densidad"] <= 1.0
        assert red["aristas"] > 0
        assert red["contactos"] > 0

    # Con semilla 42 la movilidad cambia la red, no solo el censo: más aristas
    # y más cobertura global con migración que sin ella.
    assert movil["aristas"] > quieto["aristas"]
    assert movil["densidad_global"] > quieto["densidad_global"]

    # Los parches fijos y mermados (temporal) quedan más heterogéneos que los
    # que se reubican llenos (espacial): la heterogeneidad también se mide.
    assert temporal["heterogeneidad"] > movil["heterogeneidad"]


def test_la_red_es_determinista_y_sobrevive_a_reanudar() -> None:
    """Criterio 2: misma semilla, misma red; reanudar no reinicia la cuenta."""
    config = SimConfig(
        seed=SEMILLA,
        individuos=12,
        crisis=True,
        crisis_temporal=False,
        crisis_espacial=True,
        ticks_migracion=600,
    )
    primera = run(600, SEMILLA, headless=True, config=config).resumen()["red"]
    segunda = run(600, SEMILLA, headless=True, config=config).resumen()["red"]
    assert primera == segunda

    # Reanudar conserva aristas, contactos y medias (claves con `.get`).
    simulacion = Simulacion(modulo_mundo.crear(SEMILLA, 12, config=config), config)
    for _ in range(300):
        simulacion.step()
    guardado = simulacion._contadores_a_json()
    reabierta = Simulacion(modulo_mundo.crear(SEMILLA, 12, config=config), config)
    reabierta._aplicar_contadores(guardado)
    assert reabierta._pares_contacto == simulacion._pares_contacto
    assert reabierta._contactos == simulacion._contactos
    assert reabierta._densidad_suma == pytest.approx(simulacion._densidad_suma)
    assert reabierta._ticks_red == simulacion._ticks_red
