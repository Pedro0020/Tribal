# implementer · PERF-TESTS

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# implementer · PERF-TESTS

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Qué cambié

- `tribal/gate_f1.py` — extraído `brazo_de(resumen, divergencias)`; `medir_brazo`
  sigue leyendo `genoma.divergencia` (sitio de la lista blanca) y delega el
  ensamblado del `Brazo`. Refactor puro, sin cambio de comportamiento.
- `tests/conftest.py` — `BarridosCompartidos` (cachea corridas auditadas por
  configuración exacta: semilla, régimen, ticks, individuos y `reparto`) y
  `ProcesosCompartidos` (dos corridas independientes por comando). Fixtures
  de sesión `barridos` y `procesos`.
- `tests/test_divergencia.py` — el barrido usa `barridos.barrido(...)`.
- `tests/test_reproduccion.py` — usa `barridos.corrida(...)`; `_SimulacionAuditada`
  se movió a `conftest.py` para compartir las 6 corridas con `test_divergencia`.
- `tests/test_export.py` — plantilla module-scoped de la partida de 600 ticks y
  una copia de la SQLite por test (antes: 4 corridas idénticas).
- `tests/test_llm_cola.py`, `tests/test_saliencia.py` — comparten el par de
  subprocess `run --llm stub --llm-sincrono --ticks 300` vía `procesos.dos_veces`.
- `README.md` — sección «8.1. Rendimiento de la suite (2026-12-01)».

Ninguna aserción, semilla, tick ni umbral se tocó. `git diff` limitado a esos
ficheros.

## Criterios de aceptación

1. **Medir con `pytest --durations` antes y después.** Baseline:
   `uv run pytest -q --durations=20` → `1 failed, 1501 passed, 15 skipped in
   713.09s`. Después: `1502 passed, 15 skipped in 657.65s` (**−55.44 s, −7.8 %**).
   Top antes (s): 94.36 / 84.56 / 49.50 (los tres barridos). Top después (s):
   93.18 / 85.31 y el de reproducción ya no aparece (reusa).
   La suite actual son **1502 tests ejecutados + 15 skipped** (no 645).
2. **Los tres barridos suman ~215 s (41 %).** Medidos:
   `94.36 + 84.56 + 49.50 = 228.42 s` = 32 % del total actual (713 s). Son
   **26 corridas de 8000 ticks**. No se reducen sin cambiar la aserción: `(1,1)`
   sin reparto, `(0,3)` con reparto y el margen 1.10 sobre 3 semillas *son* el
   objeto del test. No se tocaron.
3. **Reducir sin cambiar aserciones ni semillas, demostrando identidad.**
   - `test_reproduccion` reusa las 6 corridas de `test_divergencia` (semillas
     1-3, calma/crisis, 12 individuos, sin reparto). La auditoría de energía se
     hace dentro del mismo motor. Comprobación directa a 8000 ticks:
     ```
     crisis=False brazo idéntico; nacimientos=40 persona_ticks=131835 nacimientos_auditados=40
     crisis=True brazo idéntico; nacimientos=27 persona_ticks=103827 nacimientos_auditados=27
     IDENTIDAD OK
     ```
     (`brazo` es el dataclass completo; balance 0 en cada nacimiento).
   - Baseline `(1,1)` y `(0,3)` siguen verdes en la suite completa.
   - `test_export`: mismo hash de árbol y mismas aserciones; solo cambia que la
     partida se corre una vez.
   - `procesos.dos_veces` devuelve **dos procesos independientes distintos**,
     nunca la misma corrida dos veces: el objeto «dos procesos coinciden» se
     conserva.
4. **Lo que no se puede acelerar, se deja y se dice.** Ver «Qué falta».
5. **Suite completa y `harness gate` en verde.** Suite `1502 passed`; gate
   `"success": true`, `"pytest": "846 passed in 584.15s"` (el gate corre solo
   `tests/`, no `agents/tests/`).

## Evidencia

```
# antes
1 failed, 1501 passed, 15 skipped in 713.09s (0:11:53)

# después
1502 passed, 15 skipped in 657.65s (0:10:57)

# gate
"success": true
"detail": "846 passed in 584.15s (0:09:44)"

# lint / typecheck (make no existe en este Windows; comandos del Makefile)
All checks passed!
147 files already formatted
Success: no issues found in 147 source files
```

## Qué falta

- **El baseline tuvo 1 fallo, artefacto de la propia medición**: `test_divergencia_calma`
  lee el código fuente en tiempo de ejecución y coincidió con la extracción de
  `brazo_de` a medio escribir. No era una regresión del código original; tras
  el refactor final la suite completa pasa (1502). Por eso el «antes» figura
  como 1501 passed + 1 failed.
- **`test_final`**: no se tocó. Bajar los `report kpi` repetidos ahorraría ~7 s
  pero perdería la comparación byte a byte por semilla; se decide conservar.
- **Duplicado de subprocess**: la ganancia es pequeña (~3 s); se implementó solo
  donde el par de comandos era idéntico y se conservan dos procesos reales.
- **No acelerable**: los 3 barridos de 8000 ticks (la aserción es el conteo),
  las comparaciones entre procesos (`test_final` 40 procesos, `test_semillas`,
  `PYTHONHASHSEED`) y los tests que miden reloj (`test_f2_http`, `test_llm_cola`);
  paralelizar la suite los haría inestables y no hay `pytest-xdist`.
