# implementer — EXE-WINDOWS

## Qué cambié

- `tribal/ui/assets.py` — `_directorio_kit()`: si `sys._MEIPASS` existe usa
  `<MEIPASS>/art/kit-16px`; si no, `DOCS_DIR/art/kit-16px`. No cambia el modo repo.
- `packaging/tribal.spec` — PyInstaller **onedir** (`EXE` + `COLLECT`), entrada
  `packaging/launcher.py`, datas del kit y `copy_metadata("tribal")` (para que
  `--version` no diga 0.0.0), excluye `agents`, `tests`, `tools`.
- `packaging/launcher.py` — sin argumentos o con un flag suelto (`--ticks`) abre
  `run`; `--version`/`--help` se quedan en la raíz.
- `packaging/build_exe.ps1` y `build_exe.cmd` — limpian `build/` y `dist/`,
  instalan las deps de build en `.venv`, construyen, ejecutan `--version` y
  miden el tamaño.
- `packaging/requirements-build.txt` — pyinstaller 6.22.3 y sus hooks 2026.10 fijados.
- `packaging/README.md` — construir, usar, arte y límites. **README raíz intacto.**
- `.gitignore` — `!packaging/tribal.spec` (el `*.spec` global lo habría excluido).
- `tests/test_packaging.py` — spec/script versionables, resolución `_MEIPASS`/repo
  y ejecución real del `.exe` (`--version`, `--ticks 5`) saltada si no hay binario.
- `tests/test_render.py` — test parametrizado: QUIT (X) y ESC cierran el bucle.

## Criterios de aceptación

1. **Spec y script versionados, binario no.** ✓ `git check-ignore -q
   packaging/tribal.spec` → exit 1 (no ignorado); `build/` y `dist/` siguen
   ignorados y el `.exe` no entra en `git status`.
2. **Abre en Windows sin uv ni Python.** ✓ Con `PATH=%SystemRoot%\System32`,
   `PYTHONHOME` y `PYTHONPATH` vacíos: `tribal 0.1.95`, exit 0; `--ticks 5`
   abre/cierra, exit 0. El bundle lleva `python312.dll`, `SDL2*.dll`.
3. **Resuelve `docs/art` empaquetado y cae al procedural.** ✓
   `dist/Tribal/_internal/art/kit-16px` tiene los 16 PNG; tests
   `test_kit_empaquetado_se_resuelve_desde_meipass` y
   `test_kit_en_el_repo_cuelga_de_docs`; el fallback ya lo fija
   `test_sin_kit_cae_al_procedural_sin_reventar`.
4. **ESC y la X cierran.** ✓ X sobre el `.exe` real:
   `CloseMainWindow=True HasExited=True ExitCode=0`. ESC: test parametrizado
   `test_bucle_sale_con_la_x_o_con_escape`.
5. **Build reproducible y documentado.** ✓ `packaging/README.md` con el comando;
   `requirements-build.txt` fija PyInstaller y hooks; el script limpia y repite.
   Mismo resultado ejecutado dos veces.
6. **`--version` y `--ticks 5`.** ✓ Salidas abajo. En CI (Ubuntu) no se puede
   construir un `.exe` (PyInstaller no compila cruzado): esos dos tests se
   **saltan** sin binario y la prueba se hizo a mano aquí.

Tamaño: `Tribal.exe` 3.200.065 B (3,05 MiB); árbol `dist/Tribal` 40.709.925 B
(38,8 MiB).

## Evidencia

```
# --version con PATH recortado y sin PYTHONHOME/PYTHONPATH
tribal 0.1.95
exit=0

# --ticks 5 (cwd vacío)
pygame-ce 2.5.8 (SDL 2.32.10, Python 3.12.12)
seed 42  ticks 5  poblacion 12 -> 12
muertes 0  nacimientos 0  individuos movidos 8
depredadores 1  ataques 0  agrupamiento max 0  huidas 0
media energia 89.42  media sed 11.7
estacion sin estacion  parches 19  migraciones 0
diario entradas 1  narradas 0  dialogos 0
      2  primer_fuego       (sin narracion)
exit=0
# => crea data/world.db en el cwd

# make no existe en este Windows; comandos equivalentes del Makefile:
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
151 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 151 source files

# make test
$ uv run pytest -q
1553 passed, 17 skipped in 728.84s (0:12:08)

# ./init.sh (Git Bash)
  ✔ pytest                 885 passed in 644.72s (0:10:44)
━━ ENTORNO LISTO ━━  0 aviso(s)
```

Nota de entorno: este worktree no traía `docs/papers/{md,pdf,descartados}`
(están gitignored). Sin ellos fallaban 23 tests de papers — ajenos a esta
feature. Los copié desde el checkout principal para poder verificar; con ellos,
la suite completa queda en verde (arriba).

## Qué falta

- Nada de la feature. El líder debe commitear `packaging/` (el spec ya no está
  ignorado) y **no** `dist/`.
- Límite declarado: CI Ubuntu no construye ni ejecuta el `.exe`; la verificación
  binaria es manual/en Windows, como exige el criterio 6.
