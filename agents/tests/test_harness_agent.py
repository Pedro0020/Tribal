"""
test_harness_agent.py — Tests del agente `harness`.

Lo que se prueba de verdad es la regla del arnés: `finish` no cierra una
feature si la puerta falla o si no hay evidencia. Es la razón de existir del
agente, así que es lo que más tests tiene.
"""

from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest

from agents.agents.harness_agent import HarnessAgent
from agents.prompts_sync import render_claude_agent

BACKLOG = {
    "version": 1,
    "project": "Test",
    "features": [
        {
            "id": "A-001",
            "title": "Primera",
            "description": "d",
            "acceptance_criteria": ["c1", "c2"],
            "status": "pending",
            "depends_on": [],
        },
        {
            "id": "B-001",
            "title": "Segunda",
            "description": "d",
            "acceptance_criteria": ["c1"],
            "status": "pending",
            "depends_on": ["A-001"],
        },
    ],
}

GATE_OK = """#!/usr/bin/env bash
echo '{"ready": true, "errors": 0, "warnings": 0, "checks": [{"status":"ok","check":"pytest","detail":"3 passed"}]}'
exit 0
"""

GATE_FAIL = """#!/usr/bin/env bash
echo '{"ready": false, "errors": 1, "warnings": 0, "checks": [{"status":"fail","check":"pytest","detail":"1 failed"}]}'
exit 1
"""


def _write_gate(root: Path, body: str) -> None:
    script = root / "init.sh"
    script.write_text(body, encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)


def _write_reviewer(
    root: Path,
    feat_id: str,
    certeza: str = "Certeza: 0.9",
    veredicto: str = "aprobado",
) -> Path:
    """El informe del reviewer tal como lo deja `record`, con su veredicto y certeza.

    `certeza` es la línea entera para poder probar también el informe mudo.
    """
    progreso = root / "harness" / "progress"
    progreso.mkdir(parents=True, exist_ok=True)
    path = progreso / f"reviewer-{feat_id}.md"
    path.write_text(
        f"# reviewer · {feat_id}\n\n"
        f"- **Fecha:** 2026-11-28\n"
        f"- **Veredicto:** {veredicto}\n\n"
        f"## Criterios\n\ncumplidos\n\n## Certeza\n\n{certeza}\n",
        encoding="utf-8",
    )
    return path


def _status(harness: HarnessAgent, feat_id: str = "A-001") -> str:
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    return next(f["status"] for f in doc["features"] if f["id"] == feat_id)


@pytest.fixture
def harness(context) -> HarnessAgent:
    (context.root / "harness").mkdir(exist_ok=True)
    (context.root / "harness" / "featureslist.json").write_text(
        json.dumps(BACKLOG, indent=2), encoding="utf-8"
    )
    (context.root / "harness" / "progress").mkdir(exist_ok=True)
    (context.root / "harness" / "progress" / "history.md").write_text("# Historial\n", encoding="utf-8")
    return HarnessAgent(context=context)


# -- lectura del backlog ------------------------------------------------------
def test_status_cuenta_por_estado(harness):
    result = harness.status()
    assert result.success
    assert result.data["counts"]["pending"] == 2
    assert result.data["eligible"] == ["A-001"]  # B-001 depende de A-001


def test_status_sin_backlog_falla(context):
    result = HarnessAgent(context=context).status()
    assert not result.success
    assert "featureslist.json" in result.message


def test_status_con_json_corrupto_falla(context):
    (context.root / "harness").mkdir(exist_ok=True)
    (context.root / "harness" / "featureslist.json").write_text("{roto", encoding="utf-8")
    result = HarnessAgent(context=context).status()
    assert not result.success
    assert "JSON válido" in result.message


def test_status_avisa_de_dos_in_progress(harness):
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    doc["features"][0]["status"] = "in_progress"
    doc["features"][1]["status"] = "in_progress"
    (harness.ctx.root / "harness" / "featureslist.json").write_text(
        json.dumps(doc), encoding="utf-8"
    )
    result = harness.status()
    assert result.success
    assert any("in_progress a la vez" in w for w in result.warnings)


def test_next_respeta_dependencias(harness):
    result = harness.next()
    assert result.success
    assert result.data["id"] == "A-001"


def test_next_retoma_lo_abierto(harness):
    harness.start(id="A-001")
    result = harness.next()
    assert result.success
    assert result.data["id"] == "A-001"
    assert "Retoma" in result.message


def test_next_sin_elegibles_por_dependencias(harness):
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    doc["features"][0]["status"] = "blocked"
    (harness.ctx.root / "harness" / "featureslist.json").write_text(
        json.dumps(doc), encoding="utf-8"
    )
    result = harness.next()
    assert not result.success
    assert "depends_on" in result.message or "dependencias" in result.message


# -- abrir --------------------------------------------------------------------
def test_start_marca_in_progress_y_escribe_current(harness):
    result = harness.start(id="A-001")
    assert result.success
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    assert doc["features"][0]["status"] == "in_progress"
    current = (harness.ctx.root / "harness" / "progress" / "current.md").read_text(encoding="utf-8")
    assert "A-001" in current
    assert "c1" in current and "c2" in current


def test_start_sin_id_pide_el_id(harness):
    result = harness.start()
    assert not result.success
    assert result.needs


def test_start_de_feature_inexistente_falla(harness):
    assert not harness.start(id="NO-EXISTE").success


def test_start_bloquea_si_ya_hay_otra_abierta(harness):
    harness.start(id="A-001")
    result = harness.start(id="B-001")
    assert not result.success
    assert "A-001" in result.message


def test_start_exige_dependencias_cerradas(harness):
    result = harness.start(id="B-001")
    assert not result.success
    assert "A-001" in result.message


# -- la puerta ----------------------------------------------------------------
def test_gate_en_verde(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    result = harness.gate()
    assert result.success
    assert result.data["ready"] is True


def test_gate_en_rojo(harness):
    _write_gate(harness.ctx.root, GATE_FAIL)
    result = harness.gate()
    assert not result.success
    assert any("pytest" in w for w in result.warnings)


def test_gate_sin_script_falla(harness):
    result = harness.gate()
    assert not result.success
    assert "init.sh" in result.message


# -- cerrar: la regla que no se salta -----------------------------------------
def test_finish_rechaza_si_la_puerta_falla(harness):
    _write_gate(harness.ctx.root, GATE_FAIL)
    harness.start(id="A-001")
    result = harness.finish(id="A-001", evidence="3 passed")
    assert not result.success
    assert "no se cierra" in result.message.lower()
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    assert doc["features"][0]["status"] == "in_progress"  # NO se tocó


def test_finish_rechaza_sin_evidencia(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    harness.start(id="A-001")
    result = harness.finish(id="A-001")
    assert not result.success
    assert result.needs
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    assert doc["features"][0]["status"] == "in_progress"


def test_finish_cierra_y_escribe_historial(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001", "Certeza: 0.9")
    harness.start(id="A-001")
    result = harness.finish(id="A-001", evidence="3 passed en 0.4s", changes="src/x.py")
    assert result.success
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    assert doc["features"][0]["status"] == "done"
    history = (harness.ctx.root / "harness" / "progress" / "history.md").read_text(encoding="utf-8")
    assert "A-001" in history
    assert "3 passed en 0.4s" in history
    assert "src/x.py" in history
    assert "0.9" in history  # la certeza queda en la traza de auditoría


def test_finish_deja_current_en_idle(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001")
    harness.start(id="A-001")
    harness.finish(id="A-001", evidence="ok")
    current = (harness.ctx.root / "harness" / "progress" / "current.md").read_text(encoding="utf-8")
    assert "idle" in current
    assert "A-001" not in current


def test_finish_desbloquea_la_dependiente(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001")
    harness.start(id="A-001")
    harness.finish(id="A-001", evidence="ok")
    result = harness.next()
    assert result.success
    assert result.data["id"] == "B-001"


def test_finish_de_algo_ya_cerrado_falla(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001")
    harness.start(id="A-001")
    harness.finish(id="A-001", evidence="ok")
    assert not harness.finish(id="A-001", evidence="ok").success


# -- GATE-3/GATE-4: el informe del reviewer ------------------------------------
# `agents/rubric.py`: sin la línea `Certeza: X` (0-1) en
# harness/progress/reviewer-<ID>.md no hay cierre, por debajo de 0.6 tampoco, y
# un informe de rechazo no se cierra aunque su certeza sea alta.
def test_finish_rechaza_sin_informe_del_reviewer(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    harness.start(id="A-001")

    result = harness.finish(id="A-001", evidence="3 passed")

    assert not result.success
    assert "reviewer" in result.message
    assert result.needs
    assert _status(harness) == "in_progress"


def test_finish_rechaza_un_informe_sin_certeza(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001", "sin línea de certeza")
    harness.start(id="A-001")

    result = harness.finish(id="A-001", evidence="3 passed")

    assert not result.success
    assert "Certeza" in result.message
    assert _status(harness) == "in_progress"


def test_finish_rechaza_un_veredicto_de_rechazo_aunque_la_certeza_sea_alta(harness):
    """GATE-3: un rechazo no se cierra. Antes bastaba `Certeza: 0.8` para colarlo."""
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001", "Certeza: 0.8", veredicto="rechazado")
    harness.start(id="A-001")

    result = harness.finish(id="A-001", evidence="3 passed")

    assert not result.success
    assert "GATE-3" in result.message
    assert "rechazado" in result.message
    assert _status(harness) == "in_progress"


def test_finish_acepta_aprobado_con_certeza_suficiente(harness):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001", "Certeza: 0.8", veredicto="aprobado")
    harness.start(id="A-001")

    assert harness.finish(id="A-001", evidence="3 passed").success
    assert _status(harness) == "done"


@pytest.mark.parametrize("certeza", ["Certeza: 0.6", "Certeza: 1", "Certeza: 0,75"])
def test_finish_acepta_certeza_en_el_umbral_o_mas(harness, certeza):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001", certeza)
    harness.start(id="A-001")

    assert harness.finish(id="A-001", evidence="3 passed").success
    assert _status(harness) == "done"


@pytest.mark.parametrize("certeza", ["Certeza: 0.59", "Certeza: 0"])
def test_finish_rechaza_certeza_por_debajo_del_umbral(harness, certeza):
    _write_gate(harness.ctx.root, GATE_OK)
    _write_reviewer(harness.ctx.root, "A-001", certeza)
    harness.start(id="A-001")

    result = harness.finish(id="A-001", evidence="3 passed")

    assert not result.success
    assert "GATE-4" in result.message
    assert result.data["umbral"] == 0.6
    assert _status(harness) == "in_progress"


# -- bloquear y registrar -----------------------------------------------------
def test_block_exige_motivo(harness):
    result = harness.block(id="A-001")
    assert not result.success
    assert result.needs


def test_block_guarda_el_motivo(harness):
    result = harness.block(id="A-001", reason="falta decidir el formato")
    assert result.success
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    assert doc["features"][0]["status"] == "blocked"
    assert doc["features"][0]["blocked_reason"] == "falta decidir el formato"


def test_record_escribe_el_informe_del_subagente(harness):
    result = harness.record(agent="explorer", id="A-001", content="## Respuesta\nEstá en x.py")
    assert result.success
    path = harness.ctx.root / "harness" / "progress" / "explorer-A-001.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "explorer · A-001" in text
    assert "x.py" in text


def test_record_sin_contenido_pide_datos(harness):
    result = harness.record(agent="explorer", id="A-001")
    assert not result.success
    assert result.needs


def test_record_desde_fichero_conserva_comillas_tildes_y_saltos(harness):
    informe = (
        '## Qué cambié\n'
        'Dijo "no toques esto" y añadió la acción `describe`.\n'
        "\n"
        "## Evidencia\n"
        "pytest: 25 passed, 0 errors → verde\n"
    )
    origen = harness.ctx.root / "informe.txt"
    origen.write_text(informe, encoding="utf-8")

    result = harness.record(agent="explorer", id="A-001", content_file=str(origen))

    assert result.success
    path = harness.ctx.root / "harness" / "progress" / "explorer-A-001.md"
    texto = path.read_text(encoding="utf-8")
    assert informe.strip() in texto, "el fichero no puede perder ni una línea"


def test_record_con_fichero_inexistente_falla(harness):
    result = harness.record(agent="explorer", id="A-001", content_file="no_existe.md")
    assert not result.success
    assert any("no_existe.md" in n for n in result.needs)


def test_los_prompts_de_subagente_registran_por_content_file():
    """`--content` trunca al pasar por PowerShell; el informe va en un fichero UTF-8."""
    raiz = Path(__file__).resolve().parents[2]
    for agente in ("explorer", "implementer", "reviewer", "lider"):
        for carpeta in (".opencode/agents", ".claude/agents"):
            prompt = (raiz / carpeta / f"{agente}.md").read_text(encoding="utf-8")
            assert "--content-file" in prompt, f"{carpeta}/{agente}.md no usa --content-file"
            assert "$env:TEMP" in prompt, f"{carpeta}/{agente}.md no dice dónde va el fichero"
            assert '--content "$(' not in prompt, f"{carpeta}/{agente}.md sigue con el heredoc"


def test_los_espejos_de_claude_estan_sincronizados():
    """`.claude/agents/` se genera desde `.opencode/agents/`; comprobado, no supuesto."""
    raiz = Path(__file__).resolve().parents[2]
    for agente in ("explorer", "implementer", "lider", "reviewer"):
        fuente = (raiz / ".opencode" / "agents" / f"{agente}.md").read_text(encoding="utf-8")
        esperado = render_claude_agent(agente, fuente)
        espejo = (raiz / ".claude" / "agents" / f"{agente}.md").read_text(encoding="utf-8")
        assert espejo == esperado, f".claude/agents/{agente}.md quedó desincronizado: prompts_sync --write"


# -- añadir -------------------------------------------------------------------
def test_add_crea_feature_pendiente(harness):
    result = harness.add(id="C-001", title="Tercera", criteria="uno;dos")
    assert result.success
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    nueva = doc["features"][-1]
    assert nueva["id"] == "C-001"
    assert nueva["status"] == "pending"
    assert nueva["acceptance_criteria"] == ["uno", "dos"]


def test_add_rechaza_id_duplicado(harness):
    assert not harness.add(id="A-001", title="Otra", criteria="uno").success


def test_add_rechaza_dependencia_inexistente(harness):
    result = harness.add(id="C-001", title="Tercera", criteria="uno", depends_on="NO-EXISTE")
    assert not result.success
    assert "no existen" in result.message


def test_add_sin_criterios_pide_criterios(harness):
    result = harness.add(id="C-001", title="Tercera")
    assert not result.success
    assert result.needs


# -- el bucle evaluador-optimizador está acotado -------------------------------
# implementer <-> reviewer es un patrón adversario, y esos bucles necesitan
# tope: sin él, un reviewer exigente y un implementer que no acierta queman
# contexto indefinidamente sin que nadie lleve la cuenta.

def _rechazar(harness, veces: int) -> list:
    return [
        harness.record(agent="reviewer", id="A-001", verdict="rechazado",
                       content=f"## Bloqueantes\nfalta el test {i}")
        for i in range(veces)
    ]


def test_cada_rechazo_incrementa_la_ronda(harness):
    harness.start(id="A-001")
    r1, r2 = _rechazar(harness, 2)
    assert r1.data["review_rounds"] == 1
    assert r2.data["review_rounds"] == 2
    assert r1.success and r2.success


def test_avisa_en_la_ronda_previa_al_limite(harness):
    harness.start(id="A-001")
    _, r2 = _rechazar(harness, 2)
    assert any("se bloquea" in w for w in r2.warnings)


def test_al_agotar_el_bucle_bloquea_y_escala(harness):
    harness.start(id="A-001")
    resultados = _rechazar(harness, 3)
    ultimo = resultados[-1]

    assert not ultimo.success
    assert ultimo.needs, "debe escalar al humano, no limitarse a fallar"
    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    assert doc["features"][0]["status"] == "blocked"
    assert "3" in doc["features"][0]["blocked_reason"]


def test_el_informe_se_guarda_aunque_se_agote_el_bucle(harness):
    harness.start(id="A-001")
    _rechazar(harness, 3)
    informe = (harness.ctx.root / "harness" / "progress" / "reviewer-A-001.md").read_text(encoding="utf-8")
    assert "falta el test 2" in informe, "el ultimo informe no debe perderse al bloquear"


def test_una_aprobacion_no_cuenta_como_ronda(harness):
    harness.start(id="A-001")
    r = harness.record(agent="reviewer", id="A-001", verdict="aprobado", content="ok")
    assert r.success
    assert r.data["review_rounds"] is None


def test_el_informe_de_otro_subagente_no_cuenta_como_ronda(harness):
    harness.start(id="A-001")
    r = harness.record(agent="implementer", id="A-001", verdict="fail", content="no pude")
    assert r.success
    assert r.data["review_rounds"] is None


def test_reabrir_la_feature_reinicia_el_contador(harness):
    harness.start(id="A-001")
    _rechazar(harness, 3)                      # queda blocked
    harness.start(id="A-001")                  # el humano la reabre

    doc = json.loads((harness.ctx.root / "harness" / "featureslist.json").read_text(encoding="utf-8"))
    assert doc["features"][0]["status"] == "in_progress"
    assert doc["features"][0]["review_rounds"] == 0
    assert "blocked_reason" not in doc["features"][0]

    r = harness.record(agent="reviewer", id="A-001", verdict="rechazado", content="otra vez")
    assert r.success and r.data["review_rounds"] == 1
