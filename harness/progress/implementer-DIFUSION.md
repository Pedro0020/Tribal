# implementer · DIFUSION

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# implementer · DIFUSION (ronda 2)

- **Fecha:** 2026-11-30
- **Veredicto:** ok

## Qué cambié

- `tests/test_difusion.py`: +3 tests (sin tocar producto, medición, README ni vault).
  - `test_ida_y_vuelta_conserva_la_serie_y_las_medidas`: serie + métricas → `a_contadores` → `desde_contadores` → misma serie, `alcance_max`, `tick_50`, nodo; `a_contadores` byte-igual y `None` reconstruye vacío.
  - `test_el_intervalo_de_muestreo_esta_fijado`: ticks que pasan `toca()` en 0..300 son exactamente los múltiplos de 25 (13 muestras = ceil(300/25)+1) y `a_json()["intervalo"] == 25`.
  - `test_la_serie_esta_acotada_y_descarta_por_fifo`: 450 observaciones → 400 filas, primera tick 51.

## Criterios de aceptación

1. **M4 (persistencia) cae.** Test de ida y vuelta; con `desde_contadores` devolviendo vacío:
   `FAILED tests/test_difusion.py::test_ida_y_vuelta_conserva_la_serie_y_las_medidas` → `1 failed, 6 passed`.
2. **M5 (intervalo) cae.** Con `TICKS_MUESTREO = 1` falla `test_el_intervalo_de_muestreo_esta_fijado` (`1 failed, 6 passed`); con `1000` fallan ese y `test_el_muestreo_no_cambia_la_trayectoria` (`2 failed, 5 passed`). El tope FIFO (400) queda fijado por el tercer test: mutarlo o quitar el `del` lo tumba.
3. **Las que ya caían siguen cayendo.** M1, M2, M3 y M6 → exit=1 cada una (abajo).

## Evidencia

Mutaciones (script temporal `%TEMP%\opencode\mutar_difusion.py`, restaura bytes y verifica sha256 tras cada una):

```
[M1 quitar la llamada a _medir_difusion] exit=1 CAE (bien) restaurado=True
    FAILED tests/test_difusion.py::test_el_muestreo_no_cambia_la_trayectoria - as...
    1 failed, 6 passed in 1.11s
[M2 alcance_max null -> 0.0] exit=1 CAE (bien) restaurado=True
    FAILED tests/test_difusion.py::test_sin_nodo_con_habilidad_publica_null_no_cero
    1 failed, 6 passed in 1.11s
[M3 selector min -> max] exit=1 CAE (bien) restaurado=True
    FAILED tests/test_difusion.py::test_la_serie_se_llena_y_sigue_al_primer_nodo_descubierto
    1 failed, 6 passed in 1.13s
[M4 desde_contadores devuelve vacio] exit=1 CAE (bien) restaurado=True
    FAILED tests/test_difusion.py::test_ida_y_vuelta_conserva_la_serie_y_las_medidas
    1 failed, 6 passed in 1.11s
[M5a TICKS_MUESTREO = 1] exit=1 CAE (bien) restaurado=True
    FAILED tests/test_difusion.py::test_el_intervalo_de_muestreo_esta_fijado - as...
    1 failed, 6 passed in 1.12s
[M5b TICKS_MUESTREO = 1000] exit=1 CAE (bien) restaurado=True
    FAILED tests/test_difusion.py::test_el_muestreo_no_cambia_la_trayectoria - as...
    2 failed, 5 passed in 1.09s
[M6 velocidad 0.0 sin tick_50] exit=1 CAE (bien) restaurado=True
    FAILED tests/test_difusion.py::test_sin_nodo_con_habilidad_publica_null_no_cero
    1 failed, 6 passed in 1.10s
```

Focalizados y estáticos:

```
uv run pytest -q tests/test_difusion.py tests/test_red_garg.py tests/test_divergencia.py tests/test_final.py
47 passed in 187.17s (0:03:07)
uv run ruff check tribal/ tests/ agents/ tools/   -> All checks passed!
uv run ruff format --check tribal/ tests/ tools/  -> 145 files already formatted
uv run mypy tribal/ tests/ tools/                 -> Success: no issues found in 145 source files
```

Suite completa (bytes finales):

```
1489 passed, 15 skipped in 708.79s (0:11:48)
```

`git status` tras las mutaciones: `tests/test_difusion.py` y el producto de ronda 1, sin residuo de parches (restaurado=True en las 7 mutaciones).

## Qué falta

- Nada de esta ronda. El producto no se tocó; solo se añadieron los tres tests que fijan M4/M5 y el tope FIFO.
