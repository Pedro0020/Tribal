"""Arranque: scripts de un solo comando, humo de ventana y error legible."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pygame
import pytest

from tribal.cli import main
from tribal.ui import app as modulo_app

RAIZ = Path(__file__).resolve().parents[1]


def test_scripts_existen_y_llaman_al_comando_correcto() -> None:
    ps1 = RAIZ / "arrancar.ps1"
    cmd = RAIZ / "arrancar.cmd"
    assert ps1.is_file(), "falta arrancar.ps1"
    assert cmd.is_file(), "falta arrancar.cmd"

    texto = ps1.read_text(encoding="utf-8-sig")
    assert "python -m tribal run" in texto
    assert "--fresh" in texto
    assert "--resume" in texto
    assert "world.db" in texto
    assert "Get-Command uv" in texto
    assert ".venv" in texto
    assert 'New-Item -ItemType Directory -Force -Path "data"' in texto
    assert "exit $LASTEXITCODE" in texto

    envoltorio = cmd.read_text(encoding="utf-8-sig")
    assert "arrancar.ps1" in envoltorio
    assert "exit /b %ERRORLEVEL%" in envoltorio


STUB_UV = """@echo off
:loop
if "%~1"=="" goto fin
>>"%UV_LOG%" echo %~1
shift
goto loop
:fin
exit /b 0
"""


def _args_que_recibe_arrancar(tmp_path: Path, *argumentos: str) -> list[str]:
    """Ejecuta arrancar.ps1 en tmp_path con un `uv` de mentira que anota los
    argumentos de `tribal run`. Devuelve esos argumentos, no los del script."""
    script = tmp_path / "arrancar.ps1"
    script.write_bytes((RAIZ / "arrancar.ps1").read_bytes())
    (tmp_path / ".venv").mkdir(exist_ok=True)
    bin_ = tmp_path / "bin"
    bin_.mkdir(exist_ok=True)
    (bin_ / "uv.cmd").write_text(STUB_UV, encoding="ascii")
    registro = tmp_path / "uv.log"
    registro.write_text("", encoding="ascii")
    entorno = {**os.environ, "UV_LOG": str(registro)}
    entorno["PATH"] = str(bin_) + os.pathsep + entorno["PATH"]
    proceso = subprocess.run(  # noqa: S603 - powershell local, argumentos fijos
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            *argumentos,
        ],
        cwd=tmp_path,
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    recibidos = registro.read_text(encoding="ascii").split("\n")
    return [linea.strip() for linea in recibidos if linea.strip()]


@pytest.mark.skipif(shutil.which("powershell") is None, reason="arrancar.ps1 solo corre en Windows")
def test_arrancar_no_mezcla_fresh_y_resume(tmp_path: Path) -> None:
    nuevos = _args_que_recibe_arrancar(tmp_path)
    assert "--fresh" in nuevos
    assert "--resume" not in nuevos

    (tmp_path / "data").mkdir(exist_ok=True)
    (tmp_path / "data" / "world.db").write_bytes(b"")
    guardados = _args_que_recibe_arrancar(tmp_path)
    assert "--resume" in guardados
    assert "--fresh" not in guardados

    explicitos = _args_que_recibe_arrancar(tmp_path, "--fresh", "--ticks", "5")
    assert explicitos.count("--fresh") == 1
    assert "--resume" not in explicitos
    assert explicitos[-2:] == ["--ticks", "5"]


def test_humo_abre_y_cierra_con_ticks_cinco(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.chdir(tmp_path)

    assert main(["run", "--fresh", "--ticks", "5"]) == 0
    assert (tmp_path / "data" / "world.db").is_file()


def test_sin_ventana_da_mensaje_legible(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.chdir(tmp_path)

    def sin_video(*_args: object, **_kwargs: object) -> None:
        raise pygame.error("No available video device")

    monkeypatch.setattr(modulo_app.pygame.display, "set_mode", sin_video)

    assert main(["run", "--fresh", "--ticks", "5"]) == 2
    err = capsys.readouterr().err
    assert "No available video device" in err
    assert "--headless" in err
    assert "Traceback" not in err
