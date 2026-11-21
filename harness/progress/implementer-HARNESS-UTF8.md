# implementer · HARNESS-UTF8

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié

- `.opencode/agents/implementer.md` — el entregable ahora se escribe en un fichero UTF-8 de `$env:TEMP` y se registra con `--content-file`; añadida la comprobación de que el informe no se truncó.
- `.opencode/agents/reviewer.md` — mismo cambio en el bloque «Veredicto».
- `.opencode/agents/explorer.md` — mismo cambio en «Entregable obligatorio».
- `.opencode/agents/lider.md` — la regla de contexto ordena a los subagentes `--content-file <ruta UTF-8>` en vez de `--content`.
- `.claude/agents/{explorer,implementer,lider,reviewer}.md` — regenerados con `uv run python -m agents.prompts_sync --write`.
- `README.md` — añadida la línea `**Versión:** 0.1.47` bajo los badges, coherente con `Version-0.1.47-green` y con `pyproject.toml`.
- `agents/tests/test_harness_agent.py` — test que exige `--content-file`, `$env:TEMP` y prohíbe el heredoc de `--content` en los cuatro prompts (originales y espejos), más un test que compara cada espejo con `render_claude_agent` del original.
- `agents/tests/test_git_commit_feature.py` — test que comprueba que el README real lleva badge y línea de versión iguales a `pyproject.toml`, y que `DocumentationAgent.bump_version` sobre ese README no emite ningún warning.

`bump_version` ya actualizaba la línea (`agents/agents/documentation_agent.py:251`); el fallo era que el README no la tenía. No hizo falta tocar el agente `doc`.

## Criterios de aceptación

1. Prompts ordenan `--content-file`, no `--content`:
   `uv run pytest -q agents/tests/test_harness_agent.py agents/tests/test_prompts_sync.py` → `56 passed` (incluye `test_los_prompts_de_subagente_registran_por_content_file`, que recorre explorer, implementer, reviewer y lider en `.opencode/agents` y `.claude/agents`, y `test_los_espejos_de_claude_estan_sincronizados`).
   Además `uv run python -m agents.prompts_sync` → `✔ Prompts y subagentes sincronizados con el código y con los contratos.`
2. README con línea de versión coherente y `commit_feature` sin aviso:
   `uv run pytest -q agents/tests/test_git_commit_feature.py` → `44 passed` (incluye `test_el_readme_del_repo_lleva_la_linea_de_version_coherente`: badge y línea = `pyproject`, y `bump_version` sobre el README real devuelve `warnings == []`).
   Comprobación directa sobre el README real:
   ```
   badge: Version-0.1.47-green
   linea: **Versión:** 0.1.47
   ```

## Evidencia

```
$ uv run pytest -q
1153 passed, 15 skipped in 445.09s (0:07:25)

$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
103 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 103 source files
```

El `harness gate` ejecutado antes de este segundo paso daba `"status": "ok"` con `warnings: []`; los cambios posteriores son prosa de prompts y tests, cubiertos por la suite completa de arriba.

## Qué falta

Nada. La feature queda lista para el reviewer; el cierre (`harness finish`) y el commit son del líder.
