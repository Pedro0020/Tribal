"""PAPER-019: De Visscher et al. (2024) — ABC contra varios patrones.

El paper revisa cómo se aplica ABC a los ABM y señala dos cosas que Tribal
puede usar: la distancia se calcula sobre un vector de estadísticas resumen, no
sobre un solo número, y las estadísticas poco informativas sesgan la inferencia
(L202-205, L423-429 de la copia). Aquí no hay datos empíricos, así que la
referencia es pseudo-observada por el propio motor y el informe lo dice.

Estos tests fijan cuatro cosas:

- los metadatos se leen en la copia antes de citarla;
- la calibración puntúa **todos** los patrones a la vez, no uno;
- la puerta rechaza una candidata que solo reproduce `pct_fuera_seed` y acepta
  una equilibrada;
- `report calibracion` publica el resultado y es reproducible.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tribal.calibracion import (
    PATRONES,
    PATRONES_ESTRUCTURALES,
    PCT_FUERA_SEED,
    Calibracion,
    calibrar,
    evaluar,
    muestrear_candidatos,
)
from tribal.cli import main

RAIZ = Path(__file__).resolve().parents[1]


def _observado() -> dict[str, float]:
    return {
        "poblacion_final": 12.0,
        "muertes": 1.0,
        PCT_FUERA_SEED: 80.0,
        "pct_emergentes": 25.0,
        "div_pct": 35.0,
        "nodos_activos": 50.0,
    }


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI antes de citar el paper."""
    lineas = (RAIZ / "docs/papers/md/de-visscher-2024.md").read_text(encoding="utf-8").splitlines()

    assert "A critical review of common pitfalls and guidelines to effectively" in lineas[0]  # L1
    assert "infer parameters of agent-based models using Approximate" in lineas[1]  # L2
    assert "Bayesian Computation" in lineas[2]  # L3
    assert "Lander De Visschera,b, Bernard De Baetsa and Jan M. Baetensb" in lineas[4]  # L5

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "de-visscher-2024")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L1" in verificados["fuente"] and "L5" in verificados["fuente"]
    # La copia es el preprint: el año sale del PDF y el DOI de la ficha del
    # editor, y la fuente lo dice en vez de fingir que está impreso.
    assert "CreationDate" in verificados["fuente"]
    assert "Crossref" in verificados["fuente"]
    assert entrada["veredicto_abc"]["veredicto"] == "encaja"
    assert entrada["status"] == "descargado"

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-de-visscher-2024.md").read_text(
        encoding="utf-8"
    )
    assert "De Visscher" in veredicto
    assert "varios patrones" in veredicto
    assert "pct_fuera_seed" in veredicto


def test_los_patrones_son_varios_y_tienen_tolerancia() -> None:
    """Criterio 2: seis patrones, con escala relativa o absoluta declarada."""
    nombres = {patron.nombre for patron in PATRONES}
    assert nombres == {
        "poblacion_final",
        "muertes",
        PCT_FUERA_SEED,
        "pct_emergentes",
        "div_pct",
        "nodos_activos",
    }
    assert len(PATRONES) == 6
    assert set(PATRONES_ESTRUCTURALES) <= nombres
    assert all(patron.tolerancia > 0 for patron in PATRONES)
    assert any(patron.relativa for patron in PATRONES)
    assert any(not patron.relativa for patron in PATRONES)


def test_el_diccionario_exacto_de_tolerancias() -> None:
    """Criterio 2: las tolerancias publicadas no pueden moverse en silencio."""
    tolerancias = {patron.nombre: (patron.tolerancia, patron.relativa) for patron in PATRONES}
    assert tolerancias == {
        "poblacion_final": (0.15, True),
        "muertes": (1.0, False),
        PCT_FUERA_SEED: (8.0, False),
        "pct_emergentes": (8.0, False),
        "div_pct": (8.0, False),
        "nodos_activos": (0.20, True),
    }


def test_la_distancia_es_la_media_no_el_maximo() -> None:
    """Criterio 2: un patrón fuera no domina la distancia conjunta."""
    observado = _observado()
    valores = dict(observado)
    valores["nodos_activos"] = 65.0

    evaluacion = evaluar(observado, valores)

    assert evaluacion.distancia == pytest.approx(0.25)
    assert evaluacion.cumplidos_n == 5
    assert evaluacion.aceptada


def test_el_umbral_conjunto_es_uno() -> None:
    """Criterio 2: con la media por encima de 1, la candidata se rechaza."""
    observado = _observado()
    valores = dict(observado)
    valores["nodos_activos"] = 130.0

    evaluacion = evaluar(observado, valores)

    assert evaluacion.cumplidos_n == 5
    assert not evaluacion.aceptada
    assert "distancia conjunta" in (evaluacion.motivo or "")


def test_el_umbral_esta_clavado_en_uno() -> None:
    """Criterio 2: 0.95 se acepta y 1.05 se rechaza; ni 0.5 ni 1.2 pasan."""
    observado = _observado()

    dentro = dict(observado)
    dentro["nodos_activos"] = 107.0
    evaluacion_dentro = evaluar(observado, dentro)
    assert evaluacion_dentro.distancia == pytest.approx(0.95)
    assert evaluacion_dentro.cumplidos_n == 5
    assert evaluacion_dentro.aceptada

    fuera = dict(observado)
    fuera["nodos_activos"] = 113.0
    evaluacion_fuera = evaluar(observado, fuera)
    assert evaluacion_fuera.distancia == pytest.approx(1.05)
    assert evaluacion_fuera.cumplidos_n == 5
    assert not evaluacion_fuera.aceptada
    assert "distancia conjunta" in (evaluacion_fuera.motivo or "")


def test_el_minimo_son_tres_de_seis() -> None:
    """Criterio 2: dos patrones no bastan aunque la distancia media sea < 1."""
    observado = _observado()
    valores = dict(observado)
    valores.update(
        pct_fuera_seed=91.2,
        pct_emergentes=36.2,
        div_pct=46.2,
        nodos_activos=67.5,
    )

    evaluacion = evaluar(observado, valores)

    assert evaluacion.distancia == pytest.approx(0.9917, abs=1e-4)
    assert not evaluacion.aceptada
    assert evaluacion.motivo == "solo 2/6 patrones"


def test_una_candidata_equilibrada_se_acepta() -> None:
    """Criterio 2: coincidir en todos los patrones acepta la candidata."""
    observado = _observado()
    evaluacion = evaluar(observado, dict(observado))

    assert evaluacion.aceptada
    assert evaluacion.motivo is None
    assert evaluacion.cumplidos_n == len(PATRONES)
    assert evaluacion.distancia == pytest.approx(0.0)


def test_la_candidata_tramposa_se_rechaza_por_el_solo_porcentaje() -> None:
    """Criterio 3: subir `pct_fuera_seed` con población/muertes/div% fuera no vale.

    La candidata acierta el porcentaje de nodos no previstos y otros dos
    patrones no estructurales, así que supera el mínimo de 3/6. La puerta la
    rechaza igual porque ningún patrón estructural —población, muertes o
    `div%`— está dentro de tolerancia.
    """
    observado = _observado()
    tramposa = dict(observado)
    tramposa["poblacion_final"] = 3.0  # -75 %
    tramposa["muertes"] = 30.0  # +29
    tramposa["div_pct"] = 90.0  # +55 puntos

    evaluacion = evaluar(observado, tramposa)

    assert evaluacion.cumplidos_n >= 3
    assert not evaluacion.aceptada
    assert evaluacion.motivo is not None
    assert "porcentaje final de nodos no previstos" in evaluacion.motivo
    assert not any(evaluacion.cumplidos[nombre] for nombre in PATRONES_ESTRUCTURALES)


def test_el_muestreo_es_determinista_y_sin_repetidos() -> None:
    """Criterio 2: el prior se puede repetir y no muestrea dos veces lo mismo."""
    primera = muestrear_candidatos(8, semilla=7)
    segunda = muestrear_candidatos(8, semilla=7)

    assert primera == segunda
    assert len(primera) == 8
    assert len({tuple(sorted(candidato.items())) for candidato in primera}) == 8
    assert primera[0] == {"individuos": 12, "movilidad": 1.0, "familias": 0}


def test_calibrar_mide_contra_todos_los_patrones_y_es_reproducible() -> None:
    """Criterios 2 y 5: la corrida publica aceptadas, coste y motivos."""
    primera = calibrar((1,), candidatas=2, ticks_f1=20, ticks_f2=20)
    segunda = calibrar((1,), candidatas=2, ticks_f1=20, ticks_f2=20)

    assert isinstance(primera, Calibracion)
    assert primera.a_json() == segunda.a_json()
    datos = primera.a_json()
    assert datos["alcance"]["corridas"] == 9
    assert datos["alcance"]["candidatas"] == 2
    assert len(datos["candidatas"]) == 2
    assert datos["aceptadas_n"] >= 1
    assert "NO es ABC completo" in primera.texto()
    assert f"aceptadas: {datos['aceptadas_n']}/{len(datos['candidatas'])}" in primera.texto()


def test_calibrar_rechaza_alcances_imposibles() -> None:
    """Los límites del presupuesto son errores, no resultados silenciosos."""
    with pytest.raises(ValueError):
        calibrar((), candidatas=2, ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        calibrar((1, 1), candidatas=2, ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        calibrar((1,), candidatas=0, ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        calibrar((1,), candidatas=101, ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        calibrar((1,), candidatas=2, ticks_f1=0, ticks_f2=10)
    with pytest.raises(ValueError):
        muestrear_candidatos(0)


def test_el_cli_publica_la_calibracion(capsys: pytest.CaptureFixture[str]) -> None:
    """Criterio 5: el método vive en el arnés y no en un script ad hoc."""
    argv = [
        "report",
        "calibracion",
        "--seeds",
        "1",
        "--candidatas",
        "2",
        "--ticks-f1",
        "20",
        "--ticks-f2",
        "20",
        "--json",
    ]

    assert main(argv) == 0
    primera = capsys.readouterr().out
    assert main(argv) == 0
    segunda = capsys.readouterr().out

    assert primera == segunda
    datos: dict[str, Any] = json.loads(primera)
    assert set(datos) >= {"patrones", "observado", "candidatas", "aceptadas", "alcance"}
    assert datos["alcance"]["semillas"] == [1]
    assert len(datos["patrones"]) == len(PATRONES)
    assert datos["aceptadas_n"] >= 1
