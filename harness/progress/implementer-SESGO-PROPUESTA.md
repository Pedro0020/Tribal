# implementer · SESGO-PROPUESTA

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# implementer · SESGO-PROPUESTA (ronda 2)

## Qué cambié
- `tests/test_inventor.py` — nuevo `test_el_backend_guionizado_no_lee_rama_ni_nivel`: el mismo contexto con y sin `rama`/`nivel` produce la misma propuesta en `script` y `diverse` (8 turnos).
- `README.md` §SESGO-PROPUESTA — corregidos los tres motivos del rechazo: fuera «no hay servicio»; el 0 del modelo local es 18/0/18 por ventana (ABLACION-001); efecto del cambio declarado **no-op por construcción**; tabla de propuestas aceptadas por clúster con `diverse`; añadido el porqué de diferir `etiquetar`/`UMBRAL`.
- `vault/01_PROYECTO/arquitectura.md` §9.7 — misma corrección que el README.
- `.claude/agents/reviewer.md` — regenerado con `python -m agents.prompts_sync --write`; `.opencode/agents/reviewer.md` **no** se tocó (lo editó el reviewer).

## Criterios de aceptación
1. **Prompt sin restricción** — `test_el_prompt_de_propuesta_no_restringe_rama_ni_adyacencia` (suite verde). `SISTEMA_PROPUESTA` no se tocó.
2. **Validación local única puerta** — `test_la_validacion_local_acepta_padres_de_ramas_distintas` (suite verde). `propuestas.validar` no se tocó.
3. **Reparto: no-op por construcción, demostrado** — `gate_f2._propuesta` filtra los activos por `id` (`tribal/gate_f2.py:530-535`) y compone el par solo con ids (`:543-588`); ni `script` ni `diverse` leen `rama`/`nivel`. El nuevo test fija que añadir esos campos al contexto no cambia ninguna propuesta. Reparto real de propuestas aceptadas por clúster con `backend_guionizado(diverso=True)` (600 ticks, crisis, 12 individuos), contexto viejo `{id, rama, nivel}` vs nuevo `{id}`:

| semilla | aceptadas | reparto por clúster | hash viejo = nuevo |
|---|---|---|---|
| 1 | 3 | lenguaje 1 · llm_2542a0be2be7 1 · llm_a1219276c786 1 | `015daa72c7e5` |
| 2 | 3 | lenguaje 1 · llm_2542a0be2be7 1 · llm_a1219276c786 1 | `015daa72c7e5` |
| 3 | 3 | llm_2542a0be2be7 1 · llm_2f36221adb6e 1 · llm_a1219276c786 1 | `4f7143fbd8d8` |

## Evidencia
```text
$ uv run pytest
================ 1494 passed, 15 skipped in 706.12s (0:11:46) =================

$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
145 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 145 source files

$ curl.exe -s http://localhost:11434/api/tags
{"models":[{"name":"qwen3-embedding:0.6b",...},{"name":"tribal-llm:latest",...},{"name":"qwen2.5:3b-instruct-q8_0",...}]}

$ uv run python "$env:TEMP\medir_sesgo.py"
{"seed": 1, "enriquecido": false, "aceptadas": 3, "por_origen": {"combinacion": 0, "llm": 3}, "reparto": {"lenguaje": 1, "llm_2542a0be2be7": 1, "llm_a1219276c786": 1}, "hash": "015daa72c7e5"}
{"seed": 1, "enriquecido": true,  "aceptadas": 3, ... "hash": "015daa72c7e5"}
{"seed": 2, "enriquecido": false, "aceptadas": 3, ... "hash": "015daa72c7e5"}
{"seed": 2, "enriquecido": true,  "aceptadas": 3, ... "hash": "015daa72c7e5"}
{"seed": 3, "enriquecido": false, "aceptadas": 3, "reparto": {"llm_2542a0be2be7": 1, "llm_2f36221adb6e": 1, "llm_a1219276c786": 1}, "hash": "4f7143fbd8d8"}
{"seed": 3, "enriquecido": true,  "aceptadas": 3, ... "hash": "4f7143fbd8d8"}
```

## Qué falta
- El `0 aceptadas` con modelo real no es culpa del servicio (`tribal-llm:latest` responde): ABLACION-001 mide 18 enviadas / 0 aplicadas / 18 descartadas por ventana (`history.md:2925`, decisión 4.70 s vs ventana ~3.4 s). No hay propuestas aceptadas reales que repartir; el reparto se mide con `diverse`.
- No hay `bash`/WSL: `./init.sh` no se ejecuta; la puerta es `harness gate` (del reviewer). Yo corrí suite completa, ruff y mypy.
- `.opencode/agents/reviewer.md` modificado por el reviewer: su commit es del líder. Regeneré el espejo `.claude/` para que la suite no quede roja.
