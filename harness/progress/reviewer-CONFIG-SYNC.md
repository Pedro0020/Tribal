# Reviewer — CONFIG-SYNC

## Criterios
1. Cuatro fuentes = `0.1.86` (pyproject, `project_version:`, badge, `**Versión:**`, `# tribal X`): comparado con script, `ALL_EQ True`; `python -m tribal --version` → `tribal 0.1.86`. Cumplido.
2. `doctor checkup` → `"tribal v0.1.86 (python 3.12)"`, `success: true`. Cumplido.
3. `.env.example`: declaradas 6 vars, todas leídas por el código (`not-read: []`); sin `MeshHarmes` ni `DB_*`/`OPENAI_*`/`ANTHROPIC_*`/`LOG_LEVEL`. Cumplido.
4. Mutación `project_version: 0.1.34` → `FAILED test_las_cuatro_fuentes...` (`- 0.1.86 + 0.1.34`); restaurado. Cumplido.
5. Suite `1521 passed, 16 skipped in 718s`; `harness gate` → `"success": true, ENTORNO LISTO`; `ruff check` All checks passed; `mypy` Success. Cumplido.
- B: mutando `f"project_version: {new_version}"` → `"0.0.0"` caen 2 tests (`commit_feature_cierra...`, `el_readme_del_repo...`); snapshot de rollback incluye `project.yml`. Restaurado.
- E: `agents/rubric.py` y los demás `agents/tests/*` fuera del diff; «Portado de la plantilla MeshHarmes» intacto.
- G: `git status --short` solo los 7 ficheros del alcance + `tests/test_config_sync.py` + informe. Sin `board.py`/`opencode.json`/`tribu.db`.

## Certeza
Certeza: 0.88
Gate, suite, ruff, mypy y mutaciones ejecutados aquí sobre el árbol restaurado. Baja solo por dos detalles no bloqueantes.

## Bloqueantes
Ninguno.

## No bloqueante
- El informe dice `ruff format --check → 148 already formatted`: cierto para `tests/ tribal/ tools/`, pero `ruff format` global falla en 97 ficheros preexistentes (incl. `documentation_agent.py`/`git_agent.py`); deuda previa, no regresión. Conviene decir el ámbito.
- El hunk nuevo de `documentation_agent.py` hereda el estilo sin formatear del fichero; `ruff check` sí pasa.
