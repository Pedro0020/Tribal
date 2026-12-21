# reviewer · UI-LEGIBILIDAD

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

# reviewer · UI-LEGIBILIDAD (ronda 2)

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

## Criterios

1. **cada individuo se dibuja a 24x24 px con los pies anclados al tile (no centrado) — CUMPLIDO.**
   (Verificado en ronda 1 y sin cambios de comportamiento en ronda 2; solo el reformateo de
   una línea en `assets.py`.) Medido con los 4 personajes × 8 rotaciones: todos
   `get_size() == (24, 24)`, bbox opaco con `bottom == 24`, píxeles opacos idénticos antes y
   después de `anclar()` (61–112 → 61–112, sin recorte), márgenes L/R ≤1 px. Adulto
   procedimental 24×24 con bbox de 24 de alto y `bottom == 24`; cría 24×24 con bbox
   (6,9,12,15), `bottom == 24`. Mutaciones `centrar_y`, `sprite_x_centrado`,
   `posicion_vieja` siguen tumbando sus tests.

2. **el sprite usa una de las 8 rotaciones del kit según el último movimiento — CUMPLIDO.**
   El mapeo (`direccion(1,0)==2`, orden §6.4 del README del kit) y `assets.personaje(nombre,
   rot)` ya estaban verificados. Los dos bloqueantes de cableado están cerrados y reproducidos
   por mí con mutaciones **sobre el código fuente real** (exec de la función mutada, sin tocar
   el árbol):
   - `tribal/ui/render.py`: `giros = direcciones or {}` → `giros = {}`:
     `FAILED tests/test_render.py::test_dibujar_frame_pinta_el_giro_que_le_pasan` (línea 764);
     `1 failed, 30 passed`.
   - `tribal/ui/app.py`: quitar `direcciones=direcciones(simulacion.mundo, vistas),` de
     `bucle`: `FAILED tests/test_render.py::test_el_bucle_pasa_las_direcciones_a_dibujar_frame`
     (línea 799); `1 failed, 30 passed`.
   - Además, sustituir `direcciones={}` en la llamada de `bucle`: mismo test falla (línea 801).
   Captura propia de ronda 1 (seed 7, 1800 ticks): giros {0,1,3,5,7}, 19 vivos, sprites 24 px.

3. **parado conserva la última dirección — CUMPLIDO.**
   `test_parado_conserva_la_ultima_direccion` cubre sur → este → sigue este con la misma
   posición → noreste en diagonal. Mutación que resetea el giro a 0 sin desplazamiento: cae.

4. **no se mezclan escalas: crías y adultos con la misma lógica de anclaje — CUMPLIDO.**
   Cría y adulto miden 24×24 con `bottom == 24`; mutar la cría a `_escalar` (16 px) tumba
   `test_cria_y_adulto_comparten_el_anclaje_de_24_px`.

5. **si hay que guardar la dirección en el individuo, no entra en el resumen determinista ni
   cambia el JSON de la partida — CUMPLIDO.**
   Sin campos nuevos en `Individuo`. Medido: `dibujar_frame` con/sin `direcciones` deja
   `resumen()` y `(id,x,y,edad,movido)` idénticos; dos `Simulacion` seed 7 a 200 ticks (una
   dibujando cada tick con `app.direcciones` y otra sin vista) producen `resumen()` JSON
   idéntico (12412 bytes). El test de 40 ticks sigue en verde.

6. **test: un individuo que se mueve al este usa la celda de rotación este y su sprite mide
   24 px — CUMPLIDO.**
   `test_direccion_este_usa_la_celda_este_del_kit_y_mide_24` cubre el mapeo y `_sprite(…, 2)`;
   a partir de ronda 2 el comportamiento extremo a extremo está sujeto:
   `test_dibujar_frame_pinta_el_giro_que_le_pasan` exige que `dibujar_frame` pida
   `(_rol, 2)` al espía de `_sprite` (no es tautológico: falla con `giros = {}` y con
   `direcciones=None`) y `test_el_bucle_pasa_las_direcciones_a_dibujar_frame` exige que el
   bucle entregue un dict con las claves de todos los vivos y algún giro ≠ 0 en 5 ticks
   (falla si se quita el kwarg o se pasa `{}`).

## Certeza

Certeza: 0.9

Los dos bloqueantes de la ronda 1 están cerrados y los reproduje con mutaciones exactas sobre
el fuente: cada una tumba el test que dice cubrirla. Suite completa y gate en verde en mi
corrida, anclaje medido a píxel para 4×8 sprites, pureza y determinismo medidos. Bajaría si el
gate estuviera rojo (está `success=true`) o si algún test nuevo resultara dependiente de
estado de otro (los 31 de `test_render.py` pasan en aislamiento y en la suite).

## Bloqueantes

(ninguno)

## No bloqueante

- **Centrado horizontal de `anclar()` sin test.** Medido correcto (L/R difieren ≤1 px en los
  4×8 sprites), pero una mutación que alinee a la izquierda sigue dejando los 31 tests en
  verde. No bloquea el criterio (pide pies anclados, no centrado horizontal).
- **`test_el_bucle_pasa_las_direcciones_a_dibujar_frame` acopla a la conducta de movimiento
  de seed 7 en 5 ticks** (`any(giro != 0)`). Es determinista, pero si mañana cambia el RNG de
  movimiento de esos 5 ticks habrá que actualizarlo; no es frágil en el estado actual.
- **`test_dibujar_frame_pinta_el_giro_que_le_pasan` asume que `individuos[0]` de seed 7 es
  adulto** (cierto hoy: los fundadores nacen adultos). Un `assert not cria` explícito lo haría
  más legible; no falla por ello.
- **`anclar()` y el docstring de recorte**: no recorta contenido en ningún caso real medido;
  el docstring habla de recortar «lo que no cabe por arriba» y solo se descarta la fila
  transparente del procedural. Observación de diseño.
- **Posiciones fraccionarias**: el pie queda en `ALTO_HUD + int(y*16) + 16`, borde inferior de
  la huella de 16 px cuantizada al píxel que ya ocupaba el sprite viejo; no cae en la huella
  vecina, pero con y fraccionaria no coincide con la fila de rejilla `floor(y)`. Es la
  convención heredada del render anterior, no una regresión.
- **`app.direcciones` y ids reutilizados**: `sim._nacer` asigna `max(vivos)+1`, así que un id
  reutilizado puede heredar un giro viejo durante el primer frame; el recién nacido es cría
  (no se pinta con giro) y al madurar lleva muchos frames moviéndose. `vistas` no se poda
  (solo crece con el máximo id histórico). Cosmético.
- **Desbordes de borde**: sprite de 24 px en bordes izquierdo/derecho se recorta 4 px por el
  canvas y en y<0.5 pisa 8 px de la franja del HUD. No aparece en la captura seed 7.
- **`_limpiar_render` tolera espías sin `cache_clear`**: correcto y no oculta nada; el fixture
  sigue limpiando las cachés reales cuando el monkeypatch ya restauró la función.
- **`ruff check` verde; `ruff format --check tribal tests` → 148 ficheros formateados** (el
  cambio en `assets.py` solo reformatea la línea de `subsurface`). `mypy tribal` limpio.
  `secrets scan` sin hallazgos nuevos en ficheros tocados (los 13 son fixtures previos de
  `agents/tests/`).
- **Verificación de esta ronda**: `uv run pytest -q tests/test_render.py` → 31 passed in 5.00s;
  `uv run pytest -q` → 1588 passed, 1 skipped in 672.34s (mi corrida);
  `harness gate` → success=true, ready=true, errors=0, warnings=0 (pytest del gate: 904 passed
  in 582.22s).
