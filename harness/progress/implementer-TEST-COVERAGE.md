# implementer · TEST-COVERAGE

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié

- `agents/config.py` — nuevo campo `coverage_timeout: int = 1800` en `ProjectConfig`.
- `agents/agents/test_agent.py` — `_coverage_timeout()` resuelve el timeout con precedencia `HARNESS_COVERAGE_TIMEOUT` > `coverage_timeout` de `project.yml` > default (1800 s) y devuelve un warning si el valor de entorno no es un entero o es `<= 0`; `coverage_report` lo pasa a `run_with_coverage`. Al agotarse, el `AgentResult` incluye el timeout usado, las dos formas de subirlo y el comando `uv run pytest ...` para lanzarlo a mano.
- `agents/tests/test_test_agent.py` — tests nuevos: timeout por defecto (1800), lectura de `project.yml`, precedencia de la variable de entorno, **aviso con valor inválido (`treinta`, `0`, `-5`)** sin caer al default en silencio, mensaje de error al agotarse, y un test real de comando lento (duerme 5 s con timeout 0,05 s).
- `AGENTS.md` — subsección «Timeout de `coverage_report`» con el default, la precedencia, la medición real y el aviso ante valores inválidos.

Decisión: un valor inválido degrada a warning + default seguro, no a error. Justificación: un typo en la configuración no debe impedir que la cobertura se ejecute, pero debe quedar visible en el `AgentResult` para que nadie crea que se aplicó su valor.

## Criterios de aceptación

1. **`coverage_report` termina por debajo del timeout de 600 s con la suite actual o el timeout es configurable y está documentado.**
   - Se cumple la segunda rama: timeout configurable (env y `project.yml`, precedencia documentada en `AGENTS.md`) y default subido a 1800 s.
   - Demostrado con una ejecución real: `uv run python -m agents --json run test coverage_report` → `success=true`, 1 271 461,8 ms (1271,5 s), cobertura total 92,5 %. Entra en 1800 s con ~9 min de margen; con 600 s fallaba.
   - Evidencia en `agents/workspace/audit/audit.jsonl` (última línea) y en la salida de abajo.
2. **Un test cubre el caso de suite lenta sin esperar 600 s.**
   - `test_run_command_aborta_un_comando_lento` lanza `sys.executable -c "import time; time.sleep(5)"` con `timeout=0.05` y exige `ToolExecutionError`; cae si se ignora el timeout.
   - `test_coverage_report_usa_timeout_por_defecto`, `..._lee_coverage_timeout_de_project_yml` y `..._entorno_gana_a_project_yml` inyectan `run_command` falso y comprueban el timeout que recibe.
   - Comando: `uv run pytest -q agents/tests` → `593 passed, 15 skipped in 76.54s`.
3. **Un `HARNESS_COVERAGE_TIMEOUT` no numérico o `<= 0` no cae al default en silencio.**
   - `test_coverage_report_avisa_de_timeout_invalido` (parametrizado con `treinta`, `0`, `-5`) exige `warnings` con el valor recibido y el default usado, además de comprobar que se ejecuta con 1800 s.
   - Comando: `uv run pytest -q agents/tests` → `593 passed, 15 skipped in 76.54s`.

## Evidencia

`uv run pytest -q agents/tests` (tras el arreglo del aviso):

```
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 35%]
........................................................................ [ 47%]
........................................................................ [ 59%]
........................................................................ [ 71%]
.........................s.ssssssssssss..s.............................. [ 83%]
........................................................................ [ 94%]
...............................                                          [100%]
593 passed, 15 skipped in 76.54s (0:01:16)
```

`uv run pytest -q` (suite completa, ejecutada antes de este último arreglo; sin cambios en el código de producto desde entonces):

```
1158 passed, 15 skipped in 431.44s (0:07:11)
```

Ejecución real de `coverage_report` (una vez, con el timeout de 1800 s):

```
{
  ...
  "warnings": [],
  "needs": []
}
DURACION_COVERAGE_REPORT=1271.8s
EXIT=0
```

Línea de auditoría que lo confirma:

```
{"timestamp": "2026-11-21T12:25:41+00:00", "agent": "test", "action": "coverage_report", "success": true, "duration_ms": 1271461.8, "message": "Cobertura total: 92.5%. 0 archivo(s) por debajo del 60%.", "warnings": 0, "kwarg_names": []}
```

`uv run ruff check tribal/ tests/ agents/`:

```
All checks passed!
```

`uv run ruff format --check tribal/ tests/`:

```
103 files already formatted
```

`uv run mypy tribal/ tests/`:

```
Success: no issues found in 103 source files
```

## Qué falta

Nada para los criterios. Notas:

- `coverage_report` cubre `tests/` (la suite del juego), no `agents/tests/`; se dejó igual porque el criterio habla de la suite actual y cambiarlo alteraría el número de cobertura reportado.
- El default deja ~9 min de margen sobre los 1271 s medidos. Si la suite crece, `HARNESS_COVERAGE_TIMEOUT` o `coverage_timeout` lo suben sin tocar código.
- Un `coverage_timeout` inválido escrito en `project.yml` sigue sin validarse; el arreglo pedido y cubierto por test es el de la variable de entorno.
