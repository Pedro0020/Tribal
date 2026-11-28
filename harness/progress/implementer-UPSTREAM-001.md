# implementer · UPSTREAM-001

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié (ronda 5 — `success` exige denominador)

### `agents/agents/mutation_agent.py`
- `run_mutation_testing` calcula `evaluados = killed + survived` y publica
  `success = survivors == 0 and evaluados > 0`. Sin un solo mutante evaluado no
  hay verde: no se puede afirmar que los tests muerdan si no se les ha puesto
  nada delante. Cubre los dos caminos: todos en `error`/`timeout` y módulo sin
  sitios mutables.
- El mensaje lleva el motivo explícito, no solo el warning:
  `… (0 killed, 0 survived, 0 timeout). Sin mutantes evaluados no hay veredicto.`

No cambia nada más: el score (`None` → `n/a`), el warning de «0 mutantes
evaluados», las marcas `! error` / `~ timeout` y el resumen del mutador siguen
como estaban.

### Tests
- `test_mutation_agent.py::test_sin_mutantes_evaluados_no_hay_verde` — 1 sitio,
  0 killed, 0 survived, `! error 1` → `success is False` y el mensaje lo dice.
- `test_mutation_agent.py::test_un_modulo_sin_sitios_tampoco_da_verde` — 0
  sitio(s): mismo veredicto y `data["score"] is None`.
- `test_mutation_agent.py::test_sin_supervivientes_es_exito` (ya existía) fija el
  caso normal: `success True`, `data["score"] == 100.0` y `100.0%` en el mensaje.

Revertida la guardia (`success` vuelve a `survivors == 0`) caen exactamente los
dos tests nuevos:

```
success vuelve a ser solo survivors == 0: exit 1
   FAILED agents/tests/test_mutation_agent.py::test_sin_mutantes_evaluados_no_hay_verde
   FAILED agents/tests/test_mutation_agent.py::test_un_modulo_sin_sitios_tampoco_da_verde
   restaurado
```

## El mensaje exacto del caso sin evaluados

```
Score de mutación n/a (0 evaluados) sobre tribal/_demo_readonly.py (0 killed, 0 survived, 0 timeout). Sin mutantes evaluados no hay veredicto.
```

Salida real del agente (fichero del proyecto con `attrib +R`, así que el mutante
no se puede aplicar):

```
$ uv run python -m agents --json run mutation run_mutation_testing \
    --target tribal/_demo_readonly.py --tests tests/test_era.py --max_mutants 1
{
  "success": false,
  "agent": "mutation",
  "action": "run_mutation_testing",
  "message": "Score de mutación n/a (0 evaluados) sobre tribal/_demo_readonly.py (0 killed, 0 survived, 0 timeout). Sin mutantes evaluados no hay veredicto.",
  "data": { "total": 1, "killed": 0, "survived": 0, "timeout": 0, "score": null,
            "detail": [ { "site": "Gt", "status": "error" } ] },
  ...
}
```

Y el caso normal, intacto:

```
$ uv run python -m agents --json run mutation run_mutation_testing \
    --target tribal/culture/era.py --tests tests/test_era.py --max_mutants 1
{
  "success": true,
  "message": "Score de mutación 100.0% sobre tribal/culture/era.py (1 killed, 0 survived, 0 timeout).",
  "data": { "total": 1, "killed": 1, "survived": 0, "timeout": 0, "score": 100.0, ... }
}
```

## Evidencia

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/ tools/
119 files already formatted

$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 119 source files

$ uv run python tools/guardrail.py
OK guardrails - sin patrones prohibidos
```

```
$ uv run pytest agents/tests -q --no-header
656 passed, 15 skipped in 81.87s

$ uv run pytest -q --no-header
1301 passed, 15 skipped in 593.94s (0:09:53)
```

```
$ uv run python -m agents --json run harness gate
success: True | ready: True | errors: 0 | warnings: 0
  ok   python             ./.venv/Scripts/python.exe 3.12
  ok   uv                 uv 0.10.7 (08ab1a344 2026-02-27)
  ok   venv               .venv presente
  ok   AGENTS.md          presente
  ok   featureslist.json  presente
  ok   current.md         presente
  ok   history.md         presente
  ok   subagentes         lider, implementer, reviewer, explorer
  ok   featureslist       92 features · 20 pending · 1 in_progress · 58 done · 5 blocked · 8 discarded
  ok   siguiente tarea    UPSTREAM-001 — Portar el guardrail de mutacion y el GATE-4 de certeza de MeshHarmes [in_progress]
  ok   paquete            tribal/ presente (project.yml)
  ok   pyproject          presente
  ok   tests              58 ficheros de test
  ok   pytest             645 passed in 491.67s (0:08:11)
message: ENTORNO LISTO — se puede trabajar.
```

La demo se montó con un fichero del proyecto marcado de solo lectura, mutado,
restaurado con `attrib -R` y borrado: `git status --short tribal/` vacío.

## Qué falta

- Nada pendiente de lo pedido. `success` ya no da verde sin denominador, con el
  motivo en el mensaje y el warning al lado.
- Sigue pendiente la revisión nueva y el `harness finish` del líder (el informe
  de la ronda 1, `rechazado` con certeza 0.55, es el que hay en
  `harness/progress/reviewer-UPSTREAM-001.md`).
