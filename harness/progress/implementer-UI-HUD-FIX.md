# implementer · UI-HUD-FIX

- **Fecha:** 2026-12-21
- **Veredicto:** ok

## Qué cambié

- `tribal/ui/render.py`: añadida constante `ALTO_AYUDA = 14`; `tamano_ventana` suma `ALTO_AYUDA` (960×572); nueva `banda_ayuda(mundo) -> pygame.Rect` en la franja inferior fuera del mapa; `_dibujar_hud` pinta la ayuda en `banda_ayuda(mundo)` con fondo `COLOR_HUD`; `texto_hud` solo añade `era` cuando es verdadero (sin `—` cuando falta); `nodos` y la estación condicional se mantienen.
- `tests/test_render.py`: actualizado `test_usa_el_kit_y_dibuja_al_tamano_nuevo` a `(960, 572)`; actualizado `test_hud_sin_era_ni_individuos_no_muestra_none` (`"era" not in texto`); nuevos tests `test_hud_omite_era_vacia_y_muestra_la_llena`, `test_hud_muestra_estacion_solo_cuando_esta_activa` y `test_banda_de_ayuda_queda_fuera_del_mapa`. `escala_que_cabe` intacto.
- `README.md`: ventana 960×572 (mapa + HUD 14 + ayuda 14); documentado que la estación solo aparece activa, que sin LLM no se muestra `era` y que la ayuda vive en su banda de 14 px sin tapar la última fila.

## Criterios de aceptación

1. **sin LLM el campo era no se muestra (ni el guion)** — `uv run pytest tests/test_render.py -q -k "era"` → `test_hud_omite_era_vacia_y_muestra_la_llena` y `test_hud_sin_era_ni_individuos_no_muestra_none` en verde (41 passed en el fichero).
2. **la barra de ayuda no tapa ningun pixel de la ultima fila del mapa** — `uv run pytest tests/test_render.py -q -k "banda_de_ayuda"` → `test_banda_de_ayuda_queda_fuera_del_mapa`: `banda_ayuda.top >= ALTO_HUD + alto*TILE_PX`, sin intersección con el mapa, dentro del lienzo, y cero píxeles `COLOR_HUD` en la última fila de mapa del frame.
3. **la estacion solo aparece cuando esta activa** — `uv run pytest tests/test_render.py -q -k "estacion"` → `test_hud_muestra_estacion_solo_cuando_esta_activa` y `test_hud_cuenta_nodos_era_y_pinta_la_ayuda`.
4. **test: con era vacia el texto del HUD no contiene 'era' y la barra inferior queda fuera del area del mapa** — `uv run pytest tests/test_render.py -q` → `41 passed in 5.83s`.

## Evidencia

```
$ uv run pytest tests/test_render.py -q
.........................................                                [100%]
41 passed in 5.83s

$ uv run pytest -q -k "test_divergencia or test_final or test_cli_run or test_kpi"
.......................................................................  [100%]
71 passed, 1 skipped, 1527 deselected in 199.70s (0:03:19)

$ uv run pytest -q
........................................................................ [  4%]
... (suite completa) ...
........................................................................ [100%]
1598 passed, 1 skipped in 670.54s (0:11:10)

$ uv run ruff check
All checks passed!

$ uv run ruff format --check tribal tests
148 files already formatted

$ uv run mypy tribal
Success: no issues found in 69 source files

$ ./init.sh --quick
(exit 0, sin salida)

$ captura seed 7 -> C:\Users\pedro\AppData\Local\Temp\opencode\ui-hud-fix.png (97979 bytes)
HUD superior: "tick 0  pob 12  energia 81  sed 6  nodos 3" (sin era ni estacion).
La última fila del mapa se ve completa y la barra "ESPACIO pausa ..." está en la banda oscura debajo del mapa.
```

## Qué falta

Nada pendiente de UI-HUD-FIX. No se tocó el motor ni `escala_que_cabe`.
