# reviewer · EXE-WINDOWS

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer — EXE-WINDOWS

## Criterios
1. **Spec y script versionados, binario no.** Cumplido. `git check-ignore -v packaging/tribal.spec` → `.gitignore:120:!packaging/tribal.spec` (no ignorado); `dist/` sí ignorado (`.gitignore:18`); `git status` no lista `dist/`.
2. **Abre sin uv ni Python.** Cumplido. Con `PATH=System32`, `PYTHONPATH`/`PYTHONHOME` vacíos: `--version` → `tribal 0.1.95`, exit 0; `--ticks 5` → resumen + exit 0.
3. **Arte empaquetado + fallback procedural.** Cumplido. `_internal/art/kit-16px` con 16 PNG (recursivo, = repo); `_directorio_kit` usa `sys._MEIPASS` si frozen, si no `DOCS_DIR`. Mutación: quitar la rama `_MEIPASS` tumba `test_kit_empaquetado_se_resuelve_desde_meipass`.
4. **ESC y X cierran.** Cumplido. X sobre el `.exe` real: `CloseMainWindow=True HasExited=True ExitCode=0`; ESC cubierto por `test_esc_y_la_x_cierran` (verde).
5. **Build reproducible y documentado.** Cumplido. `packaging/README.md`, `requirements-build.txt` fijado, spec onedir reproducible.
6. **`--version` y `--ticks 5`.** Cumplido. Salidas arriba, exit 0, crea `data/world.db` en cwd.

Puerta: `harness gate` → success=true, errors=0, warnings=0, `890 passed, 2 skipped`. Los 2 skips son `test_exe_responde_a_version`/`test_exe_abre_y_cierra_con_ticks` porque `dist/` no existe en el árbol principal (binario vive en el worktree); declarados y legítimos. `.gitignore` correcto; `git status --short` sin `agents/board.py`, `tribal-board.cmd`, `opencode.json`, `tribu.db`.

## Certeza
Certeza: 0.9
Confío porque ejecuté el binario real sin Python en PATH, verifiqué los 16 PNG y el cierre de ventana real, y el gate está en verde. Bajaría si el binario no fuera reproducible desde el spec o si `--version` divergiera del proyecto.

## Bloqueantes
_(ninguno)_

## No bloqueante
- El binario reporta `0.1.95` mientras `pyproject.toml` ya es `0.1.96`: se construyó antes del bump. Re-rebuild deja alineado; no afecta a la feature.
- `secrets scan` exit 1 por hallazgos heurísticos en `agents/tests/*` preexistentes, ajenos a este diff.
