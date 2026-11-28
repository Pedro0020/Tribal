"""
test_rubric.py — La rúbrica de la puerta: umbral fijo y criterios con id.

Portado de la plantilla MeshHarmes (commit 7a0d8fa). El umbral es política
fijada por una persona: si alguien lo cambia, este test lo dice, y `finish`
(que lo importa) cambia de comportamiento con él.
"""

from __future__ import annotations

from agents import rubric


def test_el_umbral_de_certeza_es_el_fijado():
    assert rubric.UMBRAL_CERTEZA == 0.6
    assert 0.0 < rubric.UMBRAL_CERTEZA <= 1.0


def test_los_criterios_de_puerta_tienen_id_unico_y_pregunta():
    ids = [cid for cid, _ in rubric.CRITERIOS_PUERTA]

    assert ids == ["GATE-1", "GATE-2", "GATE-3", "GATE-4", "GATE-5"]
    assert len(ids) == len(set(ids))
    assert all(pregunta.strip() for _, pregunta in rubric.CRITERIOS_PUERTA)


def test_gate_4_es_el_de_la_certeza():
    criterios = dict(rubric.CRITERIOS_PUERTA)

    assert "certeza" in criterios["GATE-4"].lower()
    assert "umbral" in criterios["GATE-4"].lower()


def test_gate_3_nombra_el_informe_del_reviewer():
    criterios = dict(rubric.CRITERIOS_PUERTA)

    assert "reviewer" in criterios["GATE-3"].lower()


def test_los_criterios_de_revision_no_se_repiten():
    ids = [rid for rid, _ in rubric.CRITERIOS_REVISION]

    assert ids[0] == "R-1"
    assert len(ids) == len(set(ids))
    assert all(pregunta.strip() for _, pregunta in rubric.CRITERIOS_REVISION)


def test_las_categorias_de_decision_son_unicas_y_no_vacias():
    assert rubric.CATEGORIAS_DECISION
    assert len(rubric.CATEGORIAS_DECISION) == len(set(rubric.CATEGORIAS_DECISION))
