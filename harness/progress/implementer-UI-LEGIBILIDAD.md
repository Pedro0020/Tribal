# implementer · UI-LEGIBILIDAD

- **Fecha:** 2026-12-21
- **Veredicto:** ok

# implementer · UI-LEGIBILIDAD

- **Fecha:** 2026-12-21
- **Veredicto:** ok

## Qué cambié

El implementer subagente cayó dos veces por el límite de uso («Free usage limit
reached»). La primera mitad del trabajo es suya (assets/render/app) y el líder
remató el cableado del bucle, los tests, la captura y la suite. Se deja
constancia para que el reviewer lo sepa.

- `tribal/ui/assets.py` — `LADO_CELDA = 48`, `LADO_SPRITE = 24`, `ROTACIONES = 8`.
  `personaje(nombre, rotacion=0)` recorta la celda `rotacion` de la fila de 8 y
  la reduce 2:1 (48→24) con `pygame.transform.scale` (factor entero 2, no 3:1
  como antes, que era lo que destruía el dibujo). `anclar(imagen)` centra la
  caja de píxeles opacos en un lienzo de 24×24 y la pega al borde inferior: los
  pies caen en el borde inferior, el personaje crece 8 px hacia arriba y 4 px a
  cada lado. `limpiar_cache` sigue limpiando `personaje` (ahora con dos
  argumentos en la clave).
- `tribal/ui/render.py` — `LADO_SPRITE = assets.LADO_SPRITE`; `_ROTACION` con el
  orden del kit (`south, south-east, east, north-east, north, north-west, west,
  south-west` documents/art/README.md §6.4); `direccion(dx, dy)` devuelve la
  rotación o `None` sin desplazamiento; `_posicion_sprite(individuo)` centra el
  sprite en la celda de 16 px y lo ancla abajo (`ALTO_HUD + int(y*16) + 16 - 24`);
  `_escalar_personaje()` para el procedural de 8 px (factor 3 a 24 y `anclar`);
  `_sprite(rol, rotacion=0)` pide la celda girada al kit; `dibujar_frame(...,
  direcciones=None)` usa `giros.get(id, 0)`. `_sprite_cria` pasa por el mismo
  anclaje de 24 px (la cría no tiene PNG en el kit: sigue procedimental).
- `tribal/ui/app.py` — `direcciones(mundo, vistas)`: memoria de vista `id →
  (x, y, rotacion)`; el giro se recalcula con el desplazamiento desde el frame
  anterior y **se conserva** si no hubo desplazamiento (parado mira a donde iba).
  El bucle guarda `vistas` y pasa `direcciones=` a `dibujar_frame`.
- `tests/test_render.py` — 5 tests nuevos:
  `test_personaje_mide_24_px_y_se_ancla_por_los_pies`,
  `test_cria_y_adulto_comparten_el_anclaje_de_24_px`,
  `test_direccion_este_usa_la_celda_este_del_kit_y_mide_24`,
  `test_parado_conserva_la_ultima_direccion`,
  `test_la_direccion_es_de_la_vista_y_no_cambia_la_partida` (dos `Simulacion`
  con seed 7, una con vista+direcciones y otra sin: `resumen()` idéntico byte a
  byte; `Individuo` no gana campos). Ajustados: `test_usa_el_kit_y_dibuja_al_tamano_nuevo`
  (sprite 24 px, `assets.personaje("cazador", 0)`) y el espía de
  `test_f5_guarda_con_db_y_avisa_sin_db` (acepta `direcciones=`).

**Decisión de anclaje:** el sprite mantiene la huella de la celda de 16 px que
ocupaba antes (`int(x*16)`, `int(y*16)`) y crece hacia arriba y a los lados.
Como las posiciones son continuas en tiles, el pie cae en el borde inferior de
esa celda; no se reescala la posición ni se toca el motor.

## Criterios de aceptación

- [x] **cada individuo se dibuja a 24×24 px con los pies anclados al tile (no centrado).**
  `test_personaje_mide_24_px_y_se_ancla_por_los_pies`: `_sprite("cazador").get_size() == (24, 24)`,
  `get_bounding_rect().bottom == 24`, y `_posicion_sprite` deja
  `y + LADO_SPRITE == ALTO_HUD + int(y*TILE_PX) + TILE_PX`.
- [x] **el sprite usa una de las 8 rotaciones del kit según el último movimiento.**
  `direccion()` mapea los 8 signos (dx, dy) a 0..7; `_sprite(rol, 2)` es
  `assets.personaje("cazador", 2)` y sus bytes difieren de la rotación 0. En la
  captura a 1800 ticks salen giros 0, 1, 3, 5 y 7.
- [x] **parado conserva la última dirección.**
  `test_parado_conserva_la_ultima_direccion`: sur por defecto → este tras mover
  al este → sigue este con la misma posición → noreste al moverse en diagonal.
- [x] **no se mezclan escalas: crías y adultos con la misma lógica de anclaje.**
  `test_cria_y_adulto_comparten_el_anclaje_de_24_px`: `_sprite_cria(m/f)` y
  `_sprite("anciano")` miden 24×24 y su caja opaca llega a `bottom == 24`.
- [x] **si hay que guardar la dirección en el individuo, no entra en el resumen determinista ni cambia el JSON de la partida.**
  No se guarda en el individuo: vive en `app.vistas`. Test de determinismo:
  `resumen()` de dos simulaciones iguales, una con vista y otra sin, es el mismo
  JSON (`sort_keys=True`); `dataclasses.fields(Individuo)` no tiene `direccion`,
  `rotacion`, `giro` ni `mirando`.
- [x] **test: un individuo que se mueve al este usa la celda de rotación este y su sprite mide 24 px.**
  `test_direccion_este_usa_la_celda_este_del_kit_y_mide_24`.

## Ronda 2 (tras rechazo del reviewer)

Bloqueantes del `reviewer-UI-LEGIBILIDAD.md`:

- **`dibujar_frame` ignorando `direcciones` dejaba los tests en verde.**
  Añadido `test_dibujar_frame_pinta_el_giro_que_le_pasan`: espía sobre
  `render._sprite` que registra `(rol, rotacion)` y exige `(rol_de_bicho, 2)`
  cuando se llama con `direcciones={id: 2}`. Mutación ejecutada
  (`giros = direcciones or {}` → `giros = {}`):
  `FAILED ... assert ('cazador', 2) in [('cazador', 0), ('anciano', 0), ('chaman', 0)]`.
- **`app.bucle` sin `direcciones=` dejaba la suite en verde.**
  Añadido `test_el_bucle_pasa_las_direcciones_a_dibujar_frame`: espía sobre
  `dibujar_frame` que captura el kwarg en 5 ticks con seed 7 (8 individuos),
  exige un dict por frame, con todas las claves de los vivos y al menos un giro
  distinto de 0. Mutación ejecutada (quitar `direcciones=` de `bucle`):
  `FAILED ... all(<genexpr>) == False`.

Además, `_limpiar_render` tolera ahora que un test haya sustituido una función
cacheada por un espía (`getattr(..., "cache_clear", None)`), y `ruff format`
aplicado a `tribal/ui/assets.py` (la línea de `subsurface`).

## Evidencia

```text
uv run pytest tests/test_render.py -q   # ronda 1
29 passed in 4.89s

uv run pytest -q                        # ronda 1
1586 passed, 1 skipped in 676.61s (0:11:16)

uv run pytest tests/test_render.py -q   # ronda 2: 31 passed
31 passed in 4.69s

uv run pytest -q                        # ronda 2
1588 passed, 1 skipped in 664.84s (0:11:04)

uv run ruff check .      → All checks passed!
uv run ruff format --check tribal tests → 148 files already formatted
uv run mypy tribal       → Success: no issues found in 69 source files
```

Captura revisada a ojo (5x, seed 7 tras 1800 ticks, 12 individuos dentro del
recorte; la población viva era de 74 con `individuos=40`):
`C:\Users\pedro\AppData\Local\Temp\opencode\ui-legibilidad.png`.
Se leen siluetas y giros (hay gente de lado, de espaldas y de frente); la cría
sigue siendo un bloque rojo procedimental más tosco que el kit, pero anclada
igual. No se comprobó a ojo que hubiera individuos sobre agua: verificado por
código — 0 individuos sobre `TipoTile.AGUA` en seed 7 a 1800 ticks; lo que
parece "dentro del lago" es el sprite de 24 px solapando la orilla (el
individuo está en hierba en la celda 23,6 y el agua empieza en la 24,6).

## Qué falta

- Nada de código de UI-LEGIBILIDAD: los 6 criterios tienen test y la suite está
  verde.
- No bloqueante aceptado sin tocar, para no abrir otra ronda: `anclar()` no
  tiene test del centrado horizontal (verificado a mano por el reviewer, L/R
  ≤1 px); `vistas` en `app.direcciones` no se poda (solo crece con el máximo id
  histórico y un id reutilizado es cría al nacer); el pie cae en la huella de
  16 px cuantizada al píxel, que es la convención que ya usaba el render.
- El HUD y los marcadores (procedurales) siguen con colores fuera de
  `docs/art/palette.json`: es alcance de `ART-DIRECCION`.
