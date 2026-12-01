from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

from agents.agents.documentation_agent import DocumentationAgent
from agents.agents.git_agent import GitAgent

RAIZ = Path(__file__).resolve().parents[2]


def _write_versioned_files(root):
    (root / "pyproject.toml").write_text(
        '[project]\nname = "x"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    (root / "README.md").write_text(
        "![Version](https://img.shields.io/badge/Version-0.1.0-green)\n\n**Versión:** 0.1.0\n",
        encoding="utf-8",
    )
    (root / "project.yml").write_text(
        "project_slug: mi_paquete\nproject_version: 0.1.0\n", encoding="utf-8"
    )


def test_commit_feature_dry_run_no_escribe_nada_y_propone(context):
    _write_versioned_files(context.root)
    subprocess.run(["git", "add", "-A"], cwd=context.root, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "chore: setup"], cwd=context.root, check=True)
    (context.root / "mi_paquete" / "modulo.py").write_text("print('feature')\n", encoding="utf-8")

    agent = GitAgent(context=context)
    result = agent.commit_feature(id="FEAT-001", title="Primera pieza funcional", dry_run=True)

    assert result.success
    assert result.data["next_version"] == "0.1.1"
    assert result.data["suggested_message"] == "feat(FEAT-001): Primera pieza funcional"
    assert any("mi_paquete" in f for f in result.data["changed_files"]), result.data["changed_files"]
    assert 'version = "0.1.0"' in (context.root / "pyproject.toml").read_text(encoding="utf-8"), "dry_run no debe escribir"
    assert not (context.root / "CHANGELOG.md").exists(), "dry_run no debe crear el changelog"

    log = subprocess.run(["git", "log", "--oneline"], cwd=context.root, capture_output=True, text=True, check=True).stdout
    assert "feat(FEAT-001)" not in log, "dry_run no debe commitear"


def test_commit_feature_cierra_con_bump_y_commit_sin_tag(context):
    _write_versioned_files(context.root)
    subprocess.run(["git", "add", "-A"], cwd=context.root, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "chore: setup"], cwd=context.root, check=True)
    (context.root / "mi_paquete" / "modulo.py").write_text("print('feature')\n", encoding="utf-8")

    agent = GitAgent(context=context)
    result = agent.commit_feature(id="FEAT-001", title="Primera pieza funcional")

    assert result.success
    assert 'version = "0.1.1"' in (context.root / "pyproject.toml").read_text(encoding="utf-8")
    readme = (context.root / "README.md").read_text(encoding="utf-8")
    assert "Version-0.1.1-green" in readme and "**Versión:** 0.1.1" in readme
    assert "project_version: 0.1.1" in (context.root / "project.yml").read_text(encoding="utf-8")

    changelog = (context.root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Primera pieza funcional (FEAT-001)" in changelog and "## [Unreleased]" in changelog

    log = subprocess.run(["git", "log", "--oneline"], cwd=context.root, capture_output=True, text=True, check=True).stdout
    assert "feat(FEAT-001): Primera pieza funcional" in log

    tags = subprocess.run(["git", "tag"], cwd=context.root, capture_output=True, text=True, check=True).stdout
    assert not tags.strip(), "commit_feature no debe crear tags"

    show = subprocess.run(
        ["git", "show", "--stat", "HEAD"], cwd=context.root, capture_output=True, text=True, check=True
    ).stdout
    assert "pyproject.toml" in show and "README.md" in show and "CHANGELOG.md" in show
    assert "project.yml" in show


def test_commit_feature_sin_version_en_pyproject_avisa_y_commitea(context):
    (context.root / "pyproject.toml").write_text(
        '[project]\nname = "x"\n', encoding="utf-8"
    )  # sin "version = ..."
    subprocess.run(["git", "add", "-A"], cwd=context.root, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "chore: setup"], cwd=context.root, check=True)
    (context.root / "mi_paquete" / "modulo.py").write_text("print('feature')\n", encoding="utf-8")

    agent = GitAgent(context=context)
    result = agent.commit_feature(id="FEAT-001", title="Primera pieza funcional")

    assert result.success
    assert any("versión" in w.lower() for w in result.warnings)
    log = subprocess.run(["git", "log", "--oneline"], cwd=context.root, capture_output=True, text=True, check=True).stdout
    assert "feat(FEAT-001): Primera pieza funcional" in log


def test_commit_feature_exige_id_y_titulo(context):
    agent = GitAgent(context=context)
    result = agent.commit_feature(id="", title="")
    assert not result.success
    assert any("id" in n.lower() for n in result.needs)
    assert any("título" in n.lower() for n in result.needs)


def test_el_readme_del_repo_lleva_la_linea_de_version_coherente(context):
    """bump_version exige badge y `**Versión:** X`; sin la línea, cada cierre avisa."""
    version = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert f"Version-{version}-green" in readme
    assert f"**Versión:** {version}" in readme

    # El formato real debe ser el que espera bump_version: cero avisos.
    (context.root / "README.md").write_text(readme, encoding="utf-8")
    (context.root / "pyproject.toml").write_text(
        f'[project]\nname = "x"\nversion = "{version}"\n', encoding="utf-8"
    )
    (context.root / "project.yml").write_text(
        f"project_slug: x\nproject_version: {version}\n", encoding="utf-8"
    )
    resultado = DocumentationAgent(context=context).bump_version(new_version="9.9.9")

    assert resultado.success, resultado.message
    assert not resultado.warnings, resultado.warnings
    nuevo = (context.root / "README.md").read_text(encoding="utf-8")
    assert "Version-9.9.9-green" in nuevo and "**Versión:** 9.9.9" in nuevo
    assert "project_version: 9.9.9" in (context.root / "project.yml").read_text(encoding="utf-8")
