# Implementer — CONFIG-SYNC

## Qué cambié
- `agents/agents/documentation_agent.py` — `bump_version` reescribe también `project_version:` de `project.yml` (y lo suma a `changed_files`); `commit_feature` y `tag_release` heredan el arreglo.
- `agents/agents/git_agent.py` — `project.yml` entra en el snapshot de rollback; docstring de `commit_feature` al día.
- `project.yml` 0.1.34 → 0.1.86 · `README.md:96` `# tribal 0.1.34` → `0.1.86`.
- `.env.example` — fuera `PROJECT_NAME="MeshHarmes"`, `LOG_LEVEL`, `DB_*`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`; quedan solo las que el código lee (`HARNESS_ASSUME_YES`, `HARNESS_CONFIRM`, `HARNESS_RAG_EMBEDDER`, `HARNESS_COVERAGE_TIMEOUT`, `GEMINI_API_KEY`/`GOOGLE_API_KEY`).
- `docs/source/conf.py` — `project = 'Tribal'`.
- `tests/test_config_sync.py` (nuevo) — divergencia pyproject/project.yml/README (badge, `**Versión:**`, `# tribal X`) + conf.py + `.env.example`.
- `agents/tests/test_git_commit_feature.py` — el fixture escribe `project.yml`; el cierre exige `project_version: 0.1.1` y que entre en el commit.

## Criterios
1. Divergencia cazada: mutando `project.yml` a 0.1.34, `pytest tests/test_config_sync.py` → `FAILED test_las_cuatro_fuentes_de_version_coinciden` (`- 0.1.86 + 0.1.34`). Restaurado.
2. `commit_feature` actualiza project.yml: mutando `f"project_version: {new_version}"` → `"project_version: 0.0.0"`, `pytest agents/tests/test_git_commit_feature.py` → `2 failed`. Restaurado; el diff solo muestra el código correcto.
3. `.env.example` sin restos: `test_env_example_no_hereda_el_proyecto_de_la_plantilla` en verde.

## Evidencia
- `uv run ruff check tribal/ tests/ agents/ tools/` → `All checks passed!` · `ruff format --check` → `148 files already formatted`
- `uv run mypy tribal/ tests/ tools/` → `Success: no issues found in 148 source files`
- `uv run pytest -q` → `1521 passed, 16 skipped in 685.33s`
- `uv run python -m agents --json run harness gate` → `"success": true`, `"message": "ENTORNO LISTO — se puede trabajar."`, pytest `862 passed in 640.76s`
- `docs/papers/{md,pdf}` está en `.gitignore` y faltaba en el worktree (23 tests de papers con `FileNotFoundError`); copiado desde el repo principal sin versionar y la suite quedó verde.

## Qué falta
Nada. No commiteado (lo hace el líder).
