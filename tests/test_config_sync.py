"""Una sola versión: pyproject.toml, project.yml y README no pueden divergir."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _version_pyproject() -> str:
    return str(
        tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    )


def _version_project_yml() -> str:
    texto = (RAIZ / "project.yml").read_text(encoding="utf-8")
    match = re.search(r"^project_version:\s*(\S+)", texto, re.MULTILINE)
    assert match, "project.yml no declara project_version"
    return match.group(1)


def _version_readme() -> tuple[str, str, str]:
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    badge = re.search(r"Version-([^-]+)-green", texto)
    linea = re.search(r"\*\*Versión:\*\*\s*([^\s{·]+)", texto)
    ejemplo = re.search(r"^# tribal (\S+)$", texto, re.MULTILINE)
    assert badge and linea and ejemplo, (
        "README.md no tiene badge, línea de versión o ejemplo `# tribal X`"
    )
    return badge.group(1), linea.group(1), ejemplo.group(1)


def test_las_cuatro_fuentes_de_version_coinciden() -> None:
    pyproject = _version_pyproject()
    project_yml = _version_project_yml()
    badge, linea, ejemplo = _version_readme()

    assert project_yml == pyproject, f"project.yml ({project_yml}) != pyproject.toml ({pyproject})"
    assert badge == pyproject, f"badge del README ({badge}) != pyproject.toml ({pyproject})"
    assert linea == pyproject, (
        f"línea '**Versión:**' del README ({linea}) != pyproject.toml ({pyproject})"
    )
    assert ejemplo == pyproject, (
        f"ejemplo '# tribal X' del README ({ejemplo}) != pyproject.toml ({pyproject})"
    )


def test_docs_apuntan_al_proyecto_real() -> None:
    conf = (RAIZ / "docs" / "source" / "conf.py").read_text(encoding="utf-8")
    assert re.search(r"^project = 'Tribal'$", conf, re.MULTILINE)


def test_env_example_no_hereda_el_proyecto_de_la_plantilla() -> None:
    env = (RAIZ / ".env.example").read_text(encoding="utf-8")
    assert "MeshHarmes" not in env
    assert "PROJECT_NAME" not in env
