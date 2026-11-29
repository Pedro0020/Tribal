"""PAPER-005: Larooij & Törnberg (2025/2026) — validar el mecanismo, no el texto.

La revisión no da una métrica: da un criterio (propósito, anclaje externo y
robustez) y separa el realismo del diálogo de la validez del mecanismo social.
Estos tests fijan cuatro cosas:

- los metadatos se citan solo si están en la copia (título, autores, DOI, año);
- el veredicto vive en `vault/` y en el manifiesto;
- el inventario de afirmaciones está completo y no finge ablaciones que no hay;
- el documento separa explícitamente realismo de mecanismo.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
MD = RAIZ / "docs/papers/md/larooij-tornberg-2025.md"
MANIFIESTO = RAIZ / "docs/papers/manifest.json"
INVENTARIO = RAIZ / "vault/01_PROYECTO/afirmaciones-llm-cultura.json"
VEREDICTO = RAIZ / "vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md"

CAMPOS = {
    "id",
    "afirmacion",
    "donde",
    "tipo",
    "afirma_cultura",
    "baseline",
    "replicas",
    "ablacion",
    "metrica_conductual",
    "sostenida_como_realismo",
    "sostenida_como_mecanismo",
    "sostenida",
    "falta",
}


def _entrada_manifiesto() -> dict[str, Any]:
    manifiesto = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    entrada: dict[str, Any] = next(
        item for item in manifiesto if item["id"] == "larooij-tornberg-2025"
    )
    return entrada


def _inventario() -> dict[str, Any]:
    datos: dict[str, Any] = json.loads(INVENTARIO.read_text(encoding="utf-8"))
    return datos


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI leídos en la copia, no en una ficha."""
    lineas = MD.read_text(encoding="utf-8").splitlines()

    assert "Artificial Intelligence Review (2026) 59:15" in lineas[0]  # L1
    assert "10.1007/s10462-025-11412-6" in lineas[1]  # L2
    assert "Validation is the central challenge for generative social" in lineas[3]  # L4
    assert "simulation: a critical review of LLMs in agent-based modeling" in lineas[4]  # L5
    # La copia usa espacios duros: se comprueban las partes, no el espaciado.
    assert "Maik" in lineas[6] and "Larooij" in lineas[6]  # L7
    assert "Petter" in lineas[6] and "rnberg" in lineas[6]  # L7
    assert "Published online: 18 November 2025" in lineas[8]  # L9

    entrada = _entrada_manifiesto()
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert verificados["doi_copia"] == "10.1007/s10462-025-11412-6"
    assert "2025" in verificados["anio_copia"] and "2026" in verificados["anio_copia"]
    assert "L4-5" in verificados["fuente"]
    assert "L7" in verificados["fuente"]
    assert "L9" in verificados["fuente"]
    assert entrada["status"] == "descargado"


def test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault() -> None:
    """Criterio 5: encaja como marco, con motivo y con lo que no sostiene."""
    veredicto = _entrada_manifiesto()["veredicto_validacion_llm"]
    assert veredicto["veredicto"] == "encaja_como_marco"
    assert veredicto["motivo"].strip()
    assert veredicto["como_encaja"].strip()
    assert veredicto["no_sostiene"].strip()

    texto = VEREDICTO.read_text(encoding="utf-8")
    assert "encaja como marco" in texto
    assert "vault/01_PROYECTO/afirmaciones-llm-cultura.json" in texto
    assert "11 afirmaciones inventariadas, 8 sobre cultura" in texto
    assert "ya tienen una ablación medida" in texto
    assert "siguen sin ablación" in texto
    assert "0 sostenidas como mecanismo social" in texto


def test_el_veredicto_separa_realismo_de_mecanismo_social() -> None:
    """Criterio 3: el texto prueba que el modelo habla; no que la cultura se transmita."""
    texto = VEREDICTO.read_text(encoding="utf-8")
    assert "Realismo del diálogo ≠ validez del mecanismo social" in texto
    assert "El relato prueba realismo del diálogo, no validez del mecanismo social" in (
        RAIZ / "README.md"
    ).read_text(encoding="utf-8")


def test_el_inventario_esta_completo_y_no_finge_ablaciones() -> None:
    """Criterio 2: cada afirmación declara baseline, réplicas, ablación y métrica."""
    datos = _inventario()
    afirmaciones = datos["afirmaciones"]
    assert datos["paper"] == "larooij-tornberg-2025"
    assert datos["regla"].strip()
    assert len(afirmaciones) == 11
    assert len({fila["id"] for fila in afirmaciones}) == 11

    for fila in afirmaciones:
        assert set(fila) >= CAMPOS, fila["id"]
        assert fila["afirmacion"].strip()
        assert fila["donde"].strip()
        assert fila["falta"].strip()
        assert isinstance(fila["afirma_cultura"], bool)
        assert isinstance(fila["sostenida_como_realismo"], bool)
        assert isinstance(fila["sostenida_como_mecanismo"], bool)
        assert isinstance(fila["sostenida"], bool)
        assert {"canal", "semillas", "ticks", "kpi_antes", "kpi_despues", "delta", "fecha"} <= set(
            fila["ablacion"]
        )

    cultura = [fila for fila in afirmaciones if fila["afirma_cultura"]]
    assert len(cultura) == 8

    # ABLACION-001 (2026-11-29): las 8 de cultura ya tienen su canal apagado y
    # el KPI antes/después medido. A4, A5 y A9 no son de cultura y siguen sin
    # la ablación que su afirmación pediría.
    con_ablacion = [fila for fila in afirmaciones if fila["ablacion"]["canal"] is not None]
    sin_ablacion = [fila for fila in afirmaciones if fila["ablacion"]["canal"] is None]
    assert {fila["id"] for fila in con_ablacion} == {
        "A1",
        "A2",
        "A3",
        "A6",
        "A7",
        "A8",
        "A10",
        "A11",
    }
    assert {fila["id"] for fila in sin_ablacion} == {"A4", "A5", "A9"}
    assert all(not fila["sostenida_como_mecanismo"] for fila in afirmaciones)
    # La regla exige también métrica conductual: la ablación sola no sostiene.
    assert all(fila["sostenida"] is False for fila in afirmaciones)
    assert all(fila["metrica_conductual"].startswith("no") for fila in cultura)

    # Solo A3 (el texto del mito/rito) se sostiene como realismo del diálogo.
    assert [fila["id"] for fila in cultura if fila["sostenida_como_realismo"]] == ["A3"]

    # El documento cita cada afirmación del inventario: no hay dos fuentes.
    texto = VEREDICTO.read_text(encoding="utf-8")
    for fila in afirmaciones:
        assert f"| {fila['id']} |" in texto
