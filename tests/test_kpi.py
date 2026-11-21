"""
El criterio de hecho de `objetivo.md` §3, medido sobre una partida guardada.

La partida se produce de punta a punta con una semilla fija y el backend
guionizado de la puerta F2 (`tribal.gate_f2.backend_guionizado`): decisiones,
narración y propuestas de nodo deterministas, sin red. Sobre esa base:

- se comprueban los cuatro hitos de §3.1;
- se ejecuta **literalmente** el SQL de §3.2 —el que mide contra el seed
  persistido en `mundo.nodos_semilla`— y se compara con `kpi.evaluar`;
- se exige el umbral del 50 % con nodos reales: combinaciones y nodos `llm`
  (nivel 1) y un máximo de una tradición por rama, ninguna copiada de `llm`;
- se comprueba que medir contra el árbol fijo (`origen != 'arbol'`) daría otro
  número, para que el cambio quede anclado;
- la era que publica el KPI es la frase del canal del modelo (F3);
- las tradiciones se apagan si dejan de imitarse (`test_tradiciones.py`).
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from tribal.cli import main
from tribal.config import SimConfig
from tribal.culture import ramas
from tribal.culture.kpi import UMBRAL_PCT, evaluar
from tribal.gate_f2 import backend_guionizado
from tribal.llm.cliente import ClienteLLM
from tribal.llm.cola import ColaLLM
from tribal.sim import run

SEMILLA = 1
TICKS = 3000

#: El SQL literal de `objetivo.md` §3.2 tras RAMAS-EMERGENTES: el seed que la
#: partida trae en `mundo.nodos_semilla` y la procedencia por origen, los dos
#: umbrales del criterio. Se ejecuta tal cual, sin tocar la base a mano.
SQL_OBJETIVO = """
SELECT
    ROUND(100.0 * SUM(CASE WHEN n.id NOT IN (
               SELECT value FROM json_each(
                   (SELECT nodos_semilla FROM mundo ORDER BY tick DESC LIMIT 1)
               )
           ) THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_fuera_seed,
    ROUND(100.0 * SUM(CASE WHEN n.origen IN ('combinacion', 'interaccion', 'llm')
           THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_emergentes
FROM nodos n
WHERE n.estado = 'activo';
"""


@pytest.fixture(scope="module")
def partida(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Una partida de punta a punta, guardada, con backend guionizado y semilla fija."""
    ruta = tmp_path_factory.mktemp("kpi") / "tribu.db"
    config = replace(SimConfig(seed=SEMILLA, individuos=12), crisis=True)
    cola = ColaLLM(ClienteLLM(transporte=backend_guionizado()), sincrona=True)
    run(TICKS, SEMILLA, headless=True, config=config, cola=cola, db=ruta)
    return ruta


def _consulta(ruta: Path, sql: str) -> sqlite3.Row:
    with sqlite3.connect(ruta) as conexion:
        conexion.row_factory = sqlite3.Row
        fila = conexion.execute(sql).fetchone()
    assert fila is not None
    return cast(sqlite3.Row, fila)


def test_el_e2e_llega_a_fuego_herramienta_lenguaje_y_mito(partida: Path) -> None:
    kpi = evaluar(partida)

    assert kpi.hitos.todos(), kpi.a_json()
    assert kpi.hitos.fuego is True
    assert kpi.hitos.herramienta_compuesta is True
    assert kpi.hitos.proto_lenguaje is True
    assert kpi.hitos.mito is True


def test_la_consulta_literal_de_objetivo_coincide_con_evaluar(partida: Path) -> None:
    kpi = evaluar(partida)
    fila = _consulta(partida, SQL_OBJETIVO)
    numerador = _consulta(
        partida,
        "SELECT SUM(CASE WHEN n.id NOT IN (SELECT value FROM json_each("
        "(SELECT nodos_semilla FROM mundo ORDER BY tick DESC LIMIT 1))) "
        "THEN 1 ELSE 0 END), COUNT(*) FROM nodos n WHERE n.estado = 'activo'",
    )

    assert float(fila["pct_fuera_seed"]) == kpi.pct_fuera_seed
    assert float(fila["pct_emergentes"]) == kpi.pct_emergentes
    assert int(numerador[0]) == kpi.fuera_seed
    assert int(numerador[1]) == kpi.activos
    assert (
        _consulta(partida, "SELECT COUNT(*) FROM nodos WHERE origen = 'llm' AND estado = 'activo'")[
            0
        ]
        > 0
    ), "el e2e debe tener nodos llm para que el cambio esté anclado"


def test_la_procedencia_por_origen_y_el_seed_son_medidas_distintas(partida: Path) -> None:
    """El ancla de F4: la medida por origen es el segundo umbral, no el primero."""
    kpi = evaluar(partida)
    del_arbol = _consulta(
        partida,
        "SELECT ROUND(100.0 * SUM(CASE WHEN origen IN ('combinacion','interaccion','llm') "
        "THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct FROM nodos WHERE estado = 'activo'",
    )

    assert float(del_arbol["pct"]) == kpi.pct_emergentes
    assert float(del_arbol["pct"]) != kpi.pct_fuera_seed


def test_ninguna_tradicion_copia_un_nodo_llm_ni_pasa_el_tope_por_rama(partida: Path) -> None:
    with sqlite3.connect(partida) as conexion:
        conexion.row_factory = sqlite3.Row
        tradiciones = conexion.execute(
            "SELECT id, tipo, requisitos, estado FROM nodos WHERE origen = 'interaccion'"
        ).fetchall()
        origenes = {
            fila["id"]: fila["origen"] for fila in conexion.execute("SELECT id, origen FROM nodos")
        }

    assert tradiciones
    por_rama: dict[str, int] = {}
    for fila in tradiciones:
        assert fila["id"].startswith("tradicion_")
        requisitos = json.loads(fila["requisitos"])
        assert len(requisitos) == 1
        assert origenes.get(requisitos[0]) != "llm", "tradición copiada de un nodo llm"
        por_rama[fila["tipo"]] = por_rama.get(fila["tipo"], 0) + 1
    assert max(por_rama.values()) <= 1, por_rama


def _copia_sin_seed(origen: Path, destino: Path, *, vaciar: bool) -> None:
    """Copia la partida y le quita el seed, como una base anterior al cambio."""
    with sqlite3.connect(origen) as fuente, sqlite3.connect(destino) as copia:
        fuente.backup(copia)
    with sqlite3.connect(destino) as conexion:
        if vaciar:
            conexion.execute("UPDATE mundo SET nodos_semilla = '[]'")
        else:
            conexion.execute("ALTER TABLE mundo DROP COLUMN nodos_semilla")


@pytest.mark.parametrize("vaciar", (False, True), ids=("sin-columna", "seed-vacio"))
def test_una_base_sin_seed_se_migra_al_arranque_del_catalogo(
    partida: Path, tmp_path: Path, vaciar: bool
) -> None:
    """RAMAS-EMERGENTES: abrir una base vieja le devuelve el seed, no un 100 % falso."""
    vieja = tmp_path / "vieja.db"
    _copia_sin_seed(partida, vieja, vaciar=vaciar)

    kpi = evaluar(vieja)  # abrir la base es lo que la migra

    fila = _consulta(vieja, "SELECT nodos_semilla FROM mundo ORDER BY tick DESC LIMIT 1")
    assert json.loads(fila["nodos_semilla"]) == list(ramas.nodos_semilla())
    # El SQL literal de objetivo.md §3.2 ya se ejecuta tal cual y coincide.
    fila_kpi = _consulta(vieja, SQL_OBJETIVO)
    assert float(fila_kpi["pct_fuera_seed"]) == kpi.pct_fuera_seed
    assert float(fila_kpi["pct_emergentes"]) == kpi.pct_emergentes
    # Con el seed vacío todo activo contaría como aprendido: 100 % por construcción.
    assert kpi.pct_fuera_seed < 100.0, "la migración tiene que recuperar el seed"
    # La misma partida mide lo mismo: el backfill devuelve el arranque que tuvo.
    original = evaluar(partida)
    assert (kpi.fuera_seed, kpi.activos) == (original.fuera_seed, original.activos)
    assert kpi.pct_fuera_seed == original.pct_fuera_seed
    assert kpi.pct_emergentes == original.pct_emergentes


def test_la_partida_cumple_el_criterio_doble_de_objetivo(partida: Path) -> None:
    kpi = evaluar(partida)

    assert kpi.pct_fuera_seed >= UMBRAL_PCT
    assert kpi.pct_emergentes >= UMBRAL_PCT
    assert kpi.veredicto is True


def test_el_kpi_publica_la_era_del_modelo(partida: Path) -> None:
    """F3: la era llega al informe guardado, y es un resumen, no una etapa."""
    kpi = evaluar(partida)

    assert kpi.era
    assert kpi.a_json()["era"] == kpi.era


def test_report_kpi_json_publica_hitos_porcentaje_y_veredicto(
    partida: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["report", "kpi", "--db", str(partida), "--json"]) == 0

    datos = json.loads(capsys.readouterr().out)
    assert set(datos["hitos"]) == {
        "fuego",
        "herramienta_compuesta",
        "proto_lenguaje",
        "mito",
    }
    assert datos["pct_fuera_seed"] == evaluar(partida).pct_fuera_seed
    assert datos["pct_emergentes"] == evaluar(partida).pct_emergentes
    assert datos["umbral"] == UMBRAL_PCT
    assert datos["era"] == evaluar(partida).era
    assert datos["veredicto"] is True


def test_report_kpi_texto_muestra_los_cuatro_hitos(
    partida: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["report", "kpi", "--db", str(partida)]) == 0

    salida = capsys.readouterr().out
    for hito in ("fuego", "herramienta_compuesta", "proto_lenguaje", "mito"):
        assert hito in salida
    assert "veredicto" in salida


def test_report_kpi_de_un_fichero_que_no_es_partida_sale_con_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ruta = tmp_path / "no-es-tribu.db"
    ruta.write_bytes(b"no soy sqlite")

    assert main(["report", "kpi", "--db", str(ruta)]) == 2
    assert "error:" in capsys.readouterr().err
