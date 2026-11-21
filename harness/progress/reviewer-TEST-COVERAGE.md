# reviewer · TEST-COVERAGE

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

# reviewer · TEST-COVERAGE

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

## Criterios

1. **`coverage_report` por debajo de 600 s o timeout configurable y documentado — CUMPLIDO (segunda rama).**
   - `harness gate` en esta sesión: `success=true`, `568 passed in 347.61s` (suite sin `--cov`).
   - Precedencia comprobada ejecutando el código real, no leyendo: con un `project.yml` temporal `coverage_timeout: 1234`, `load_project_config` → 1234 y `TestAgent.coverage_report` pasa `timeout=1234` a pytest; con `HARNESS_COVERAGE_TIMEOUT=42` pasa `timeout=42` (env gana); sin nada, `ProjectConfig().coverage_timeout` → 1800.
   - Documentado en `AGENTS.md` § «Timeout de `coverage_report`» (líneas 133-145): default 1800, precedencia env > project.yml > default y qué devuelve al agotarse. Es la única aparición de la regla (búsqueda en `AGENTS.md`, `README.md`, `harness/progress/README.md` y `.opencode/agents/`).
   - El número publicado es coherente con la evidencia existente: `agents/workspace/audit/audit.jsonl` contiene `{"action":"coverage_report","success":true,"duration_ms":1271461.8,"message":"Cobertura total: 92.5%..."}` (1271,5 s ≈ 21,2 min) y la línea previa del mismo comando con timeout 600 (`success:false`, 1193,6 s). No repetí `coverage_report` (habría tardado ~21 min); el audit y la puerta bastan.

2. **Un test cubre el caso de suite lenta sin esperar 600 s — CUMPLIDO.**
   - `test_run_command_aborta_un_comando_lento` lanza `sys.executable -c "import time; time.sleep(5)"` con `timeout=0.05`; medido en `0.06s call`, `1 passed in 0.33s`.
   - Mutación sin tocar el repo (plugin inyectado por `PYTHONPATH` que hace que `subprocess.run` ignore `timeout`): el test cae con `Failed: DID NOT RAISE ToolExecutionError`. La guardia está cubierta.
   - Los tres tests con `run_command` falso capturan el timeout que recibe el comando: default → 1800, config → 1234, env → 42. Mutación que ignora env (`_coverage_timeout` devuelve el valor de config): cae `test_coverage_report_entorno_gana_a_project_yml` con `assert 1234 == 42`.
   - Mensaje de error comprobado a mano con `HARNESS_COVERAGE_TIMEOUT=42`: imprime `Timeout de cobertura usado: 42s` (el real, no un 1800 fijo), las dos formas de subirlo (`HARNESS_COVERAGE_TIMEOUT=<segundos>` y `coverage_timeout` en `project.yml`) y el comando manual `uv run pytest tests/ --cov=tribal --cov-report=json:<ruta> -q`.

3. **Medición validada sin esperar 1800 s — CUMPLIDO.** Audit `duration_ms=1271461.8` + gate `568 passed in 347.61s` sin `--cov`; la cifra de 1271 s / ~21 min / 92.5 % es coherente con la evidencia del árbol y con el informe del implementer (1271.8 s de shell incluye 0,3 s de arranque). No repetí `coverage_report`.

4. **Documentación veraz y sin duplicar — CUMPLIDO.** Default, precedencia y mensaje de error descritos coinciden con `agents/config.py` y `agents/agents/test_agent.py`; no contradice el resto del arnés (el default 600 de `PytestTool.run_with_coverage` sigue intacto para quien llame sin timeout, pero `TestAgent` le pasa siempre el resuelto).

5. **Suite verde y `agents/tests` sin volverse lenta — CUMPLIDO.**
   - `harness gate`: `568 passed in 347.61s`.
   - `uv run pytest agents/tests -q`: `590 passed, 15 skipped in 75.16s`.
   - `uv run pytest agents/tests/test_test_agent.py -q`: `24 passed in 6.40s` (5 tests nuevos, +0 s reseñables).
   - `uv run mypy tribal/ tests/`: `Success: no issues found in 103 source files`.
   - `uv run ruff check tribal/ tests/ agents/`: `All checks passed!`; `uv run ruff format --check tribal/ tests/`: `103 files already formatted`.
   - `secrets scan`: solo hallazgos preexistentes en fixtures (`agents/tests/test_secrets_agent.py`, `agents/tests/test_redaction.py`); ninguno en los ficheros tocados.

## Bloqueantes

_(ninguno — aprobado)_

## No bloqueante

- `test_coverage_report_lee_coverage_timeout_de_project_yml` no escribe un `project.yml`: inyecta `ProjectConfig(coverage_timeout=1234)` directamente, así que prueba que el agente usa el campo, no el parseo del YAML. El parseo genérico ya lo cubre `test_load_project_config_parses_flat_yaml`, y verifiqué a mano que `coverage_timeout: 1234` en `project.yml` llega al agente. Solo el nombre del test es más ambicioso que lo que prueba.
- `ruff format --check agents/` falla en 88 ficheros (incluidos `agents/config.py` y `agents/agents/test_agent.py`), pero es deuda preexistente de `agents/` y el chequeo de formato del proyecto está acotado a `tribal/ tests/`; los cambios nuevos siguen el estilo ya presente en esos ficheros. No lo introduce esta feature.
- En Windows, `subprocess.run(timeout=...)` no mata el árbol de procesos: la corrida con 600 s devolvió `TimeoutExpired` a los 1193,6 s (audit). Con el default 1800 > 1271 no afecta al criterio, pero si alguien configura un timeout menor que la duración real, el agente puede tardar bastante más que el timeout configurado. Comportamiento preexistente de `run_command`, no de este cambio.
- `HARNESS_COVERAGE_TIMEOUT` con valor no entero se ignora en silencio y cae al default; un `warnings` en el `AgentResult` haría el fallback visible. Menor.
