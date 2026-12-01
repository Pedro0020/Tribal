# -*- mode: python ; coding: utf-8 -*-
"""Spec de PyInstaller de Tribal: onedir con el kit de arte empaquetado.

`docs/art/kit-16px` se copia como `art/kit-16px` dentro de `_internal/`;
`tribal/ui/assets.py` lo resuelve con `sys._MEIPASS` y cae al procedural si
falta. Los metadatos de la distribución viajan para que `--version` no diga
0.0.0. Ver `packaging/README.md`.
"""

from pathlib import Path

from PyInstaller.utils.hooks import copy_metadata

ROOT = Path(SPECPATH).parent

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "docs" / "art" / "kit-16px"), "art/kit-16px"),
        *copy_metadata("tribal"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["agents", "tests", "tools"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Tribal",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Tribal",
)
