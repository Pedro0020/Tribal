# implementer · UI-CRONICA

- **Fecha:** 2026-12-21
- **Veredicto:** ok

## Qué cambié

- `tribal/ui/render.py` — nueva banda de crónica entre mapa y ayuda: `LINEAS_CRONICA = 5`, `ALTO_LINEA = 12`, `ALTO_CRONICA = 60`, `DURACION_CRONICA = 180`, `ANCHO_TEXTO_CRONICA = 90`; `tamano_ventana` pasa a `(ancho*16, alto*16 + ALTO_HUD + ALTO_CRONICA + ALTO_AYUDA)` (960×572 → 960×632); nueva `banda_cronica(mundo)` y `banda_ayuda(mundo)` pega a su `bottom`; función pura `cronica_visible(entradas, tick, lineas=LINEAS_CRONICA)` (activas con `0 <= tick - entrada.tick < 180`, orden cronológico estable / FIFO, tope `lineas`, línea `tick <t>  <tipo>` + `  <texto>` recortado a 90 si hay texto); `dibujar_frame(..., diario=None)` pinta la banda con fondo `COLOR_HUD` y las líneas en `COLOR_TEXTO`; `_dibujar_hud` sigue pintando HUD y ayuda.
- `tribal/ui/app.py` — `bucle` pasa `diario=simulacion.diario.entradas` a `dibujar_frame`.
- `tests/test_render.py` — añadidos 8 tests de UI-CRONICA (visibilidad/caducidad a 180 ticks, cola de 7→5 con las sobrantes entrando al caducar, 5 entradas de seed 7 activas, recorte de texto, texto vacío con tick+tipo, banda fuera de mapa y HUD + frame del mapa byte-idéntico con/sin diario, `resumen()` intacto, `bucle` pasa las entradas del diario); actualizados el literal de tamaño a (960, 632) y los espías de F5 y direcciones para aceptar `diario`.
- `README.md` — ventana 960×632 y descripción de la banda de crónica (5 líneas, 180 ticks, cola FIFO, sin LLM tick+tipo).
- Motor intacto (`tribal/sim.py`, `tribal/core/`, `tribal/culture/diario.py` sin tocar).

## Criterios de aceptación

1. **cada entrada nueva del diario aparece en pantalla con tick y tipo** — `tests/test_render.py::test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks` (líneas `tick 10  primer_fuego`, `tick 11  primera_caza_grupo`, `tick 12  primera_tradicion`) y `test_cronica_envuelve_el_texto_vacio_con_tick_y_tipo`; `test_banda_de_cronica_no_tapa_el_mapa_ni_el_hud` verifica que la franja cambia de píxeles con `diario` y no sin él; `test_el_bucle_pasa_el_diario_a_dibujar_frame` verifica que `bucle` entrega `simulacion.diario.entradas`.
2. **una entrada permanece visible al menos 3 s (180 ticks a 60 fps)** — `test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks`: con tick 10 la entrada sigue a tick 189 (edad 179) y desaparece a tick 190 (edad 180); cada una con su tick (191 deja solo la de 12; 192 vacío).
3. **las 5 entradas de los primeros 18 ticks se muestran en cola, sin perder ninguna** — `test_cronica_visible_pone_en_cola_las_sobrantes` (7 activas → 5 líneas más antiguas; a tick 180 entra la 5.ª; a tick 181 entra la 6.ª) y `test_cronica_visible_no_pierde_las_entradas_de_seed_7` (seed 7, 18 ticks: todas las entradas del diario aparecen en alguna pasada de `cronica_visible`). Nota medida: con seed 7 y 18 ticks el motor registra 3 entradas en esta máquina (`tick 3 primer_fuego`, `tick 4 primer_rito`, `tick 12/14 primera_caza_grupo`), no 5; la cola se prueba con 7 sintéticas y el caso real cubre las generadas.
4. **el ticker no tapa la última fila del mapa ni el HUD superior** — `test_banda_de_cronica_no_tapa_el_mapa_ni_el_hud`: `ALTO_CRONICA == 60`, `banda.top >= ALTO_HUD + mundo.alto*TILE_PX`, `not banda.colliderect(mapa)` y `not banda.colliderect(hud)`, `ayuda.top == banda.bottom`, y el área del mapa del frame con `diario` es byte-idéntica a la del frame sin `diario`; `test_banda_de_ayuda_queda_fuera_del_mapa` sigue en verde.
5. **test: 3 entradas nuevas producen 3 líneas visibles y desaparecen tras 180 ticks cada una** — `tests/test_render.py::test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks` (3 entradas en ticks 10/11/12 → 3 líneas a tick 12; caducidad individual a 190/191/192). Determinismo: `test_cronica_no_cambia_el_resumen` (`resumen()` JSON byte-idéntico antes/después de dibujar con diario).

## Evidencia

`uv run pytest tests/test_render.py -q`:

```
.................................................                        [100%]
49 passed in 6.14s
```

Invariantes (`uv run pytest -q -k "test_divergencia or test_final or test_cli_run or test_kpi"`):

```
.......................................................................  [100%]
71 passed, 1 skipped, 1535 deselected in 200.76s (0:03:20)
```

Suite completa (`uv run pytest -q`):

```
1606 passed, 1 skipped in 673.08s (0:11:13)
```

Calidad (`uv run ruff check tribal tests`, `uv run ruff format --check tribal tests`, `uv run mypy tribal`):

```
All checks passed!
148 files already formatted
Success: no issues found in 69 source files
```

Captura (`$env:TEMP\opencode\ui-cronica.png`, seed 7, 600 ticks, 960×632, 97 660 bytes): banda de crónica oscura justo debajo del mapa (y 558..618) con la línea `tick 433  primera_tradicion` en `COLOR_TEXTO`; debajo, la ayuda de teclas en su banda; el mapa queda completo e intacto. Verificada también `ui-cronica-t60.png` (seed 7, tick 60): 4 líneas legibles sin solapar ni recortar (`tick 3 primer_fuego`, `tick 4 primer_rito`, `tick 14 primera_caza_grupo`, `tick 60 primera_palabra`), y `ui-cronica-5lineas.png` (seed 10, tick 40): 5 líneas que caben en los 60 px de la banda.

## Qué falta

- Nada de la feature. Nota: `docs/art/README.md` sigue citando 960×558 como «ventana actual», discrepancia anterior y fuera del alcance de UI-CRONICA.
