# Ejecutable de Windows

`dist/Tribal/Tribal.exe` abre el juego sin `uv` ni Python instalados. El binario
no se commitea; sí el spec, el lanzador y este script.

## Construir

Requisitos: Windows, [uv](https://docs.astral.sh/uv/) y un `.venv` ya
sincronizado (`uv sync` o `make install`). PyInstaller se instala en ese
`.venv` desde `packaging/requirements-build.txt`, con versión fijada.

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
# o: packaging\build_exe.cmd
```

Deja `dist\Tribal\Tribal.exe` y su carpeta `_internal\`. El script limpia
`build\` y `dist\`, sincroniza el extra `build`, construye en modo **onedir** y
comprueba `--version`.

## Usar

```powershell
dist\Tribal\Tribal.exe              # doble clic: abre la ventana
dist\Tribal\Tribal.exe --ticks 5    # 5 frames y sale
dist\Tribal\Tribal.exe --version
```

ESC o la X cierran la ventana. Sin argumentos equivale a `tribal run`.

## Arte

`docs/art/kit-16px` se empaqueta como `_internal/art/kit-16px`; `tribal/ui/assets.py`
lo busca bajo `sys._MEIPASS`. Si falta, `render` cae al sprite procedural.

## Límites

- No es multiplataforma: PyInstaller no compila para Windows desde Linux, así
  que CI (Ubuntu) no construye el `.exe`. Los tests de `tests/test_packaging.py`
  que lo ejecutan se saltan si no existe `dist/Tribal/Tribal.exe`.
- `console=True` a propósito: `--version` y los errores de arranque se ven en
  una consola. Al abrir el juego aparece junto a la ventana.
