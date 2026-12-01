## Qué cambié

- `tribal/ui/render.py` — `texto_hud()` puro (tick, pob, energia, sed, est, `nodos`, `era`; `n/a`/`—` sin datos), `dibujar_frame(mundo, nodos=None, era=None)`, `_dibujar_hud` pinta la línea de medidas arriba y `AYUDA_TECLAS = "ESC salir"` abajo sobre el mapa.
- `tribal/ui/app.py` — pasa `simulacion.grafo.contar()["activos"]` y `simulacion.era_texto` al frame.
- `tribal/sim.py` — propiedad de solo lectura `era_texto` (lee `_era`, la misma fuente que `resumen()["era"]["texto"]`).
- `tests/test_render.py` — 3 tests nuevos (claves del HUD + ayuda pintada, vacíos sin `None`, `resumen()` byte-idéntico) y el espía de `test_bucle` acepta los kwargs nuevos.

No hay F5: `app.bucle` solo atiende ESC, así que la ayuda es solo `ESC salir`. No se toca `README.md` (lo consolida el líder), ni `TILE_PX`, tiles, sprites ni `ALTO_HUD`.

## Criterios de aceptación

1. tick, pob, energia, sed, est, nodos y era → `test_hud_cuenta_nodos_era_y_pinta_la_ayuda`.
2. Línea de ayuda `ESC salir` → mismo test: `AYUDA_TECLAS == "ESC salir"` y la franja oscura en `(0, alto-2)`.
3. Sin era ni individuos no revienta y no hay `None` → `test_hud_sin_era_ni_individuos_no_muestra_none` (`energia n/a`, `sed n/a`, `nodos —`, `era —`).
4. `resumen()` sin cambios → `test_hud_no_cambia_el_resumen`: `json.dumps(..., sort_keys=True)` idéntico antes/después de `dibujar_frame`.
5. Tests de texto, vacíos y resumen → los tres anteriores.
6. Suite y gate → evidencia abajo.

## Evidencia

`uv run pytest tests/test_render.py -q`
```
..........                                                               [100%]
10 passed in 1.74s
```

`uv run pytest tests/test_motor.py -q`
```
...........                                                              [100%]
11 passed in 3.12s
```

`uv run ruff check tribal/ tests/ agents/ tools/` → `All checks passed!`
`uv run ruff format --check tribal/ tests/ tools/` → `149 files already formatted`
`uv run mypy tribal/ tests/ tools/` → `Success: no issues found in 149 source files`

Suite completa (con `agents/tests`, que el gate no recorre): `uv run pytest -q`
```
1542 passed, 17 skipped in 714.85s (0:11:54)
```

Gate: `uv run python -m agents --json run harness gate` → exit 0, `warnings: []`, `needs: []` y
```
"check": "pytest",
"detail": "874 passed in 649.28s (0:10:49)"
```
(874 = `tests/`, el alcance que corre `init.sh`.)

## Qué falta

- El worktree no traía `docs/papers/{md,pdf,descartados}` (gitignored): 23 tests de papers en rojo por ficheros ausentes, ajenos a UI-HUD. Los copié desde el checkout principal **sin tocar git** para poder medir; siguen sin versionarse.
- La era puede llegar a 240 caracteres (`era.MAX_TEXTO`) y pygame recorta lo que sale de la ventana: no se trunca a propósito, `nodos` va antes y nunca se pierde.
- No commiteo ni cierro: eso es del líder tras el reviewer.
