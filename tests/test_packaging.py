"""Empaquetado del .exe: el spec/script se versionan y el kit se resuelve bien."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tribal import paths
from tribal.ui import assets

RAIZ = Path(__file__).resolve().parents[1]
EXE = RAIZ / "dist" / "Tribal" / "Tribal.exe"


def test_spec_y_script_de_build_existen() -> None:
    spec = RAIZ / "packaging" / "tribal.spec"
    texto = spec.read_text(encoding="utf-8")
    assert "art/kit-16px" in texto
    assert "COLLECT" in texto  # onedir: EXE con exclude_binaries + COLLECT
    assert (RAIZ / "packaging" / "build_exe.ps1").is_file()
    assert (RAIZ / "packaging" / "launcher.py").is_file()


def test_kit_empaquetado_se_resuelve_desde_meipass(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert assets._directorio_kit() == tmp_path / "art" / "kit-16px"


def test_kit_en_el_repo_cuelga_de_docs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    assert assets._directorio_kit() == paths.DOCS_DIR / "art" / "kit-16px"


@pytest.mark.skipif(not EXE.is_file(), reason="construye con packaging/build_exe.ps1")
def test_exe_responde_a_version() -> None:
    resultado = subprocess.run([str(EXE), "--version"], capture_output=True, text=True, timeout=180)
    assert resultado.returncode == 0, resultado.stderr
    assert "tribal" in resultado.stdout.lower()


@pytest.mark.skipif(not EXE.is_file(), reason="construye con packaging/build_exe.ps1")
def test_exe_abre_y_cierra_con_ticks(tmp_path: Path) -> None:
    entorno = {**os.environ, "SDL_VIDEODRIVER": "dummy"}
    resultado = subprocess.run(
        [str(EXE), "--ticks", "5"],
        cwd=tmp_path,
        env=entorno,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert resultado.returncode == 0, resultado.stderr
    assert (tmp_path / "data" / "world.db").is_file()
