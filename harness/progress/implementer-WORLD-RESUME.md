# Implementer — WORLD-RESUME

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Qué cambié

- `tribal/cli.py`: si `--db` existe y no se pidió `--fresh` ni `--resume`, se
  pone `resume=True` en vez de salir con 2. No se borra nada. El default de
  ventana (`data/world.db`) pasa por la misma rama. Helper `error()`: en modo
  ventana, además de `stderr`, imprime el mismo texto en `stdout` (sin consola
  no hay stderr visible). Help de `--db` actualizado.
- `tests/test_cli_run.py`: 3 tests nuevos (reanudar sin flags en la ruta por
  defecto, `--fresh` deja tick 0, error de ventana también en stdout).
- `tests/test_save.py`: el test que fijaba el exit 2 ahora comprueba la reanudación.
- `tests/test_telemetria.py`: ajustado al nuevo camino y añadida reanudación real.
- `README.md`: tres menciones al comportamiento anterior (`--db` no pisa).

## Los tres caminos

| Camino | Comando | Antes | Ahora |
|---|---|---|---|
| Reanudar sin flags | `tribal run` con `data/world.db` | exit 2 «ya existe» | reanuda y abre ventana (exit 0) |
| Empezar de cero | `tribal run --fresh` | borra y tick 0 | igual (tick 0) |
| Reanudar explícito | `--resume --db` | funciona | igual; headless sin `--db` → 2 «--resume necesita --db» |

## Antes/después de los tests actualizados

- `test_save` (antes `..._se_niega_a_pisar`): 1.ª corrida 60 ticks; 2.ª **exit 2
  + «ya existe»**; `--resume` daba 120. Ahora: 2.ª corrida reanuda → `ticks=120`;
  `--resume` → `ticks=180`. Se actualiza a propósito porque el exit 2 fijado era
  justo el comportamiento que WORLD-RESUME elimina.
- `test_telemetria`: la base sintética tiene 100 filas de telemetría pero **sin
  volcado de partida**, así que `run` ahora intenta reanudar y falla con «no se
  puede reanudar» (antes «usa --fresh»), dejando las 100 filas intactas. Se
  añade después una reanudación de una partida válida: ticks `[60,120,180,240]`
  sin perder histórico.

## Criterios de aceptación

1. `uv run pytest tests/test_cli_run.py::test_run_sin_flags_reanuda_la_base_por_defecto -q` → passed; `resumen["ticks"] == 60`.
2. `...::test_run_fresh_en_la_ruta_por_defecto_empieza_de_cero` → passed; `ticks == 0`.
3. `...::test_error_sin_consola_tambien_sale_por_stdout` y `test_save.py::test_cli_reanuda_si_la_base_existe_y_suma_ticks` → passed (`--resume` sin `--db` en headless → 2 con mensaje).
4. `test_error_sin_consola_tambien_sale_por_stdout` → el texto sale por `out` y por `err`.
5. Ver tabla de arriba; los dos tests modificados pasan.
6. Suite completa + `./init.sh` en verde (abajo).

## Evidencia

```text
$ uv run pytest tests/test_cli_run.py tests/test_save.py tests/test_telemetria.py tests/test_store.py -q
40 passed in 18.58s

$ uv run pytest -q
1527 passed, 16 skipped in 747.95s (0:12:27)

$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
147 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 147 source files

$ 'C:\Program Files\Git\bin\bash.exe' ./init.sh
  ✔ pytest                 862 passed in 621.69s (0:10:21)
━━ ENTORNO LISTO ━━  0 aviso(s)
```

`make` no existe en este Windows; se ejecutaron los comandos que invoca
(`ruff`, `mypy`, `pytest`). `docs/papers/{md,pdf,descartados}` está en
`.git/info/exclude`, así que un worktree limpio no los tiene y 23 tests de
papers ajenos fallan por `FileNotFoundError`; se copiaron desde el árbol
principal (ignorados por git) para poder correr la suite.

## Qué falta

Nada. No se commiteó ni se tocó `harness/featureslist.json`.
