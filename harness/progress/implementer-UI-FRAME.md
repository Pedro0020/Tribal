# implementer · UI-FRAME

- **Fecha:** 2026-12-20
- **Veredicto:** ok

# implementer · UI-FRAME

## Qué cambié

- `tribal/ui/render.py` — cacheada la capa de terreno (`_capa_estatica`, `lru_cache(maxsize=4)`): tiles, bosque, tinte de estación y parches se pintan una vez por contenido y se reutilizan entre frames. `dibujar_frame` ahora crea el lienzo, blitea la capa cacheada y solo pinta por frame lo que cambia cada tick (marcadores de recursos, individuos, depredadores, HUD).
- `tribal/ui/render.py` — helpers ajustados a la capa sin offset de HUD: `_pintar_tiles`, `_dibujar_bosque(lienzo, tiles)`, `_tinte_estacion(lienzo, ancho, alto, estacion)`, `_dibujar_parches(lienzo, parches)`, `_vecino(tiles, ...)`, `_wang_en(tiles, ...)` (se conserva `_wang(mundo, ...)` para no romper su test).
- `tribal/ui/render.py` — clave de cache por contenido (`_clave_capa`): `(ancho, alto, tuple(tuple(tiles)), estacion, _parches_visibles(mundo))`. **Decisión:** es estático todo lo que depende solo del mapa (tiles y bosque) y del estado del mundo que se pinta en esa capa (estación y el estado lleno/agotado/posición de cada parche). No es estático lo que cambia cada tick: individuos, depredadores, marcadores de bayas/caza (dependen de `cantidad > 0`) y HUD. Cuando cambia la estación o se agota/migra un parche, la clave cambia y la capa se repinta sola.
- `tribal/ui/render.py` — `id(mundo)` **no** se usa como clave: la dirección de un `Mundo` liberado se reutiliza y dos partidas distintas compartirían terreno. La clave es el contenido.
- `tests/test_render.py` — `_limpiar_render` limpia también `_capa_estatica` (el fixture de arte deja la cache vacía entre tests). Tests nuevos: presupuesto de 200 frames (criterio 1), espía de `_pintar_tiles` para los blits de tiles (criterio 3), clave por contenido con dos mundos y un gemelo, repintado al cambiar estación/parche, y presupuesto a 1x con 73 vivos (criterio 4).
- `tests/test_render.py` (ronda 2) — **eliminado** el `test_cinco_ticks_mas_un_frame_caben_en_1667_ms` con `xfail(strict=True)`: el presupuesto del motor a 5x pasó a `MOTOR-RENDIMIENTO` y un tiempo xfail strict es una bomba de flakiness. **Añadido** `test_un_step_mas_un_frame_caben_en_el_presupuesto_de_60fps`: `seed=7`, 73 vivos, 200 iteraciones de `step() + dibujar_frame()` y <= 16,67 ms de media.
- `tests/test_render.py` (ronda 3) — el test del criterio 4 mide ahora **3 lotes de 100 iteraciones y se queda con el mínimo** (el mínimo descarta interferencias puntuales; la media de 3 lotes seguiría expuesta a una máquina saturada). Mismo tope de 16,67 ms y mismo `assert`; docstring actualizado con la cifra de vacío (~10,6 ms en esta máquina; ~6,8 ms en la del líder).
- `README.md` — párrafo de la ventana con la cache de terreno y los números antes/después.

## Criterios de aceptación

- [x] **dibujar_frame <= 3 ms con 73 individuos, medido con time.perf_counter sobre 200 frames.**
  `tests/test_render.py::test_dibujar_frame_cabe_en_el_presupuesto_de_60fps` (mide 200 frames y exige <= 3,0 ms de media). Medido a mano: 15,07 ms antes → ~1,6–2,2 ms después (`medir_render.py`, semilla 7, 73 individuos).
- [x] **la capa estática (tiles, bosque, tinte, parches) se dibuja una vez por mundo y se reutiliza entre frames.**
  `tests/test_render.py::test_la_capa_estatica_es_por_contenido_no_por_identidad` (dos mundos de semillas distintas tienen capas distintas; un gemelo con el mismo mapa es cache hit) y `test_la_capa_estatica_se_repinta_si_cambia_la_estacion_o_un_parche` (estación y agotamiento cambian la clave).
- [x] **un test espía los blits de tiles y comprueba que no crecen con el número de frames.**
  `tests/test_render.py::test_la_capa_estatica_no_redibuja_los_tiles_por_frame`: 5 frames → `_pintar_tiles` se llama una sola vez (2.040 blits, no 10.200).
- [x] **a 1x con 73 vivos: step + frame <= 16,67 ms por frame (el presupuesto del motor a 5x vive en MOTOR-RENDIMIENTO).**
  `tests/test_render.py::test_un_step_mas_un_frame_caben_en_el_presupuesto_de_60fps`: `seed=7`, 73 vivos, 3 lotes de 100 iteraciones de `step() + dibujar_frame()`, se queda con el mínimo, exige <= 16,67 ms. Medido en vacío en esta máquina: **~10,6 ms** (lotes 11,06 / 11,17 / 10,57). El líder midió ~6,8 ms (step 5,36 + frame 1,42) en la suya.

## Evidencia

```text
# antes de la cache (mismo script, semilla 7, 73 individuos)
individuos 73 recursos 84 parches 17
frame ms 15.0665235001361
step ms 9.71672200015746

# después de la cache
frame ms 2.163176500471309

# criterio 4, ronda 3: 1x, seed 7, 73 vivos, mejor de 3 lotes de 100
lotes [11.06, 11.17, 10.57]
mejor ms 10.57
```

```text
uv run pytest tests/test_render.py -q
........................                                                 [100%]
24 passed in 4.96s
```

La suite completa no se relanza en esta ronda por indicación del líder: la corrida autoritativa es la del reviewer. La última corrida completa (ronda 2, antes de cambiar el método de medición del test del criterio 4) dio `1581 passed, 1 skipped in 729.83s (0:12:09)`.

`make` y `./init.sh` no son ejecutables en este Windows (no hay `make`; `bash` es WSL sin `/bin/bash`). Se corrieron los comandos equivalentes del Makefile: `ruff check`, `ruff format --check`, `mypy` y `pytest -q`.

## Qué falta

- Nada de código de UI-FRAME: los cuatro criterios están cubiertos con test y `tests/test_render.py` está verde.
- `./init.sh` / `make` no ejecutables en este Windows; evidencia equivalente arriba. El presupuesto del motor a 5x queda para `MOTOR-RENDIMIENTO`, fuera del alcance de esta feature.
