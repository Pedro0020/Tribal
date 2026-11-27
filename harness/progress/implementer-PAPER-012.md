# implementer · PAPER-012

- **Fecha:** 2026-11-27
- **Veredicto:** ok

# implementer · PAPER-012 (ronda 2)

- **Fecha:** 2026-11-27
- **Veredicto:** ok

## Qué cambió respecto a la ronda 1

Un bloqueante real: `test_lo_util_no_sube_la_saliencia` no llamaba a `step()` y
sólo comprobaba `saliencia.SUBIDA`, así que un premio implantado en el bucle de
beneficios (`if efecto.bayas > 1.0: individuo.saliencia += 1.0`) no lo tumbaba.

- `tests/test_paper_pugh_2016.py` — `test_lo_util_no_sube_la_saliencia` ahora
  avanza 200 ticks (semilla 42, 3 individuos, `depredadores=0`; la escasez de
  bayas aparece en t≈99) y afirma `portador.saliencia == ajeno.saliencia ==
  0.0`. Se elimina `top == []`, que era falso por un hito legítimo del individuo
  3. Sin más cambios de producto.

## Criterios de aceptación

1. **Metadatos verificados**: título L5-6, autores L8, fecha L2 y DOI L3 de
   `docs/papers/md/pugh-2016.md`; los cuatro en `true` en `manifest.json`.
   - `uv run pytest tests/test_paper_pugh_2016.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita -q` → 1 passed.
2. **Novedad estructural y efecto conductual separados, sin puntuación única**:
   `resumen()["novedad"]` y `resumen()["efecto"]` como claves hermanas; sin
   `puntuacion`, `indice`, `score` ni `calidad_total`.
   - `uv run pytest tests/test_paper_pugh_2016.py::test_el_reporte_publica_los_dos_ejes_sin_indice tests/test_paper_pugh_2016.py::test_report_culture_separa_novedad_y_efecto -q` → 2 passed.
3. **Sin bonus por novedad ni por utilidad** (incentivos):
   - Útil ≠ nueva: `test_una_cultura_util_no_gana_novedad` (raedera y lasca dejan la misma huella; novedad 0.0).
   - Nueva ≠ mejor: `test_una_cultura_novedosa_no_gana_efecto` (clúster nuevo sube la novedad; el `efecto` por nodo es idéntico).
   - Novedad no premia: `test_el_motor_no_premia_la_novedad` (sembrar el archivo cambia `novedad` y deja iguales `saliencia`, `efecto`, población, nacimientos y energía).
   - Utilidad no premia: `test_lo_util_no_sube_la_saliencia` (200 ticks, utilidad > 1 y saliencia 0.0 en portador y ajeno).
   - `uv run pytest tests/test_paper_pugh_2016.py -k "util_no_gana or novedosa_no_gana or no_premia or no_sube" -q` → 4 passed.
   - **Mutación comprobada** (código de la ronda 1, ya revertido): el premio del
     reviewer tumba el test con `123.7168801030719 == 0.0`; con el motor real,
     7 passed.
4. **Si no encaja, PDF a `descartados/`**: no aplica; veredicto `encaja`, PDF en
   `docs/papers/pdf/` con `status == "descargado"`.
5. **Veredicto en `vault/` y manifiesto**: `vault/01_PROYECTO/veredicto-pugh-2016.md`
   y `veredicto_qd` en `docs/papers/manifest.json`.
6. **`pytest -q` verde y `harness gate` success=true**: evidencia abajo.

## Evidencia

```text
$ uv run pytest tests/test_paper_pugh_2016.py -q
.......                                                                  [100%]
7 passed in 0.73s
```

```text
# Mutación del reviewer: en el bucle de beneficios de step()
#     if efecto.bayas > 1.0:
#         individuo.saliencia += 1.0
$ uv run pytest tests/test_paper_pugh_2016.py -q
...
>       assert portador.saliencia == ajeno.saliencia == 0.0
E       AssertionError: assert 123.7168801030719 == 0.0
...
FAILED tests/test_paper_pugh_2016.py::test_lo_util_no_sube_la_saliencia
1 failed, 6 passed in 0.81s
```

```text
# Mutación revertida (sin rastro de efecto.bayas > 1.0 en tribal/sim.py)
$ uv run pytest tests/test_paper_pugh_2016.py -q
.......                                                                  [100%]
7 passed in 0.73s
```

```text
$ uv run pytest -q
........................................................................ [  5%]
........................................................................ [ 11%]
........................................................................ [ 17%]
........................................................................ [ 23%]
........................................................................ [ 28%]
........................................................................ [ 34%]
........................................................................ [ 40%]
........................................................................ [ 46%]
........................................................................ [ 51%]
........................................................................ [ 57%]
........................................................................ [ 63%]
........................................................................ [ 69%]
........................................................................ [ 74%]
........................................................................ [ 80%]
........................................................................ [ 86%]
......................s.ssssssssssss..s................................. [ 92%]
........................................................................ [ 97%]
............................                                             [100%]
1238 passed, 15 skipped in 619.71s (0:10:19)
```

```text
$ uv run ruff check tribal/ tests/
All checks passed!

$ uv run ruff format --check tribal/ tests/
116 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 116 source files
```

```text
$ uv run python -m agents --json run harness gate
exit=0
  "success": true,
    "ready": true,
        "detail": "645 passed in 751.25s (0:12:31)"
```

## Qué falta

- El efecto es asociación medida (utilidad aplicada, portadores y su energía), no
  atribución causal por nodo: falta contrafactual y réplicas para medir
  supervivencia/descendencia atribuible (`kpi-emergencia.md` §5).
- No se copian MAP-Elites ni NSLC ni los experimentos del paper; la adaptación
  al grafo cultural es nuestra y no se presenta como métrica validada.
- No he tocado `harness/featureslist.json` ni `harness/progress/` (los modifica
  el agente `harness`), ni `agents/board.py`, `tribal-board.cmd` ni
  `opencode.json`. No he commiteado.
