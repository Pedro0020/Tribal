"""
test_guardrail.py — El guardrail: qué prohíbe, dónde mira y cómo se exime.

Portado de la plantilla MeshHarmes (commit 7a0d8fa). La exención es una línea
con `# guardrail: allow` y su motivo: el guardrail no puede distinguir un
`exec` legítimo y acotado de uno peligroso, y quien lo revisa sí.
"""

from __future__ import annotations

from pathlib import Path

from tools import guardrail


def _fichero(root: Path, rel: str, texto: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(texto, encoding="utf-8")
    return path


def test_detecta_eval_y_exec(tmp_path):
    _fichero(tmp_path, "tribal/malo.py", "eval('1')\nexec('x = 1')\n")

    violaciones = guardrail.scan(tmp_path)

    assert len(violaciones) == 2
    assert violaciones[0].startswith("tribal")


def test_detecta_shell_true(tmp_path):
    _fichero(tmp_path, "agents/roto.py", "subprocess.run(lista, shell=True)\n")

    assert len(guardrail.scan(tmp_path)) == 1


def test_ignora_los_tests(tmp_path):
    """Una suite que comprueba `eval` tiene que poder escribirlo."""
    _fichero(tmp_path, "agents/tests/test_x.py", "eval('1')\n")

    assert guardrail.scan(tmp_path) == []


def test_ignora_lo_que_no_es_python(tmp_path):
    _fichero(tmp_path, "tribal/notas.md", "eval('1')\n")

    assert guardrail.scan(tmp_path) == []


def test_la_exencion_es_por_linea(tmp_path):
    _fichero(
        tmp_path,
        "agents/a.py",
        "exec(codigo)  # guardrail: allow — código propio de una spec validada\n"
        "eval('1')\n",
    )

    violaciones = guardrail.scan(tmp_path)

    assert len(violaciones) == 1
    assert "eval" in violaciones[0]


def test_el_proyecto_real_pasa_el_guardrail():
    """No es un adorno: si el repo viola una guarda, la suite lo dice."""
    raiz = Path(__file__).resolve().parents[2]

    assert guardrail.scan(raiz) == []
