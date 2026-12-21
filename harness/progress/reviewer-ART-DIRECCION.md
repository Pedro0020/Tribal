# reviewer · ART-DIRECCION

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

## Criterios

Revisión de cierre tras la ronda 3 del implementer. `tribal/ui/render.py` queda byte-idéntico
a la ronda 2 (sha256 `DA22405614680FB0DA2EDD74F24024C7DB4D819D88EC0ECCAEA3A3624A80FA35`,
comprobado por mí antes y después de mutar), así que las mediciones de la ronda 1 siguen
siendo válidas y las repito sobre el árbol final. Lo único nuevo es `tests/test_render.py`
(285 → 385 líneas, 36 → 38 tests) más la sección Ronda 3 del informe del implementer.

1. **Color más frecuente ≤55 % (histograma muestreo 1/4, seed 7) — CUMPLIDO.**
   Medido sobre el código final: `mundo.crear(seed=7, individuos=73)`, muestreo 1 cada 4 px →
   top 1 `(112, 140, 60)` = **39,87 %** (12 individuos: 40,32 %); siguientes 35,2 % y 11,4 %.
   `test_histograma_del_frame_baja_el_color_dominante` en verde y sigue cayendo con M3.

2. **Hierba con los 3 verdes de `palette.json` por hash determinista de (x, y), sin `TipoTile` nuevo — CUMPLIDO.**
   Mapa todo HIERBA: set exacto `{grass-dark, grass-light, leaf}`, cuotas 42,38 / 44,97 /
   12,65 %; 16 niveles 0..15 usados, cada uno con 2 colores; seed 7 hierba pura: 40,93 /
   45,71 / 13,36 %. Sin `TipoTile` nuevo (`modelos.py` sin tocar). El hash propio
   `_hash_entero` está ahora además anclado con valores dorados (`_valor_noise` y
   `_variante_hierba` en 5 pares): M5a/M5b/M5c lo tumban.

3. **Todo píxel opaco de terreno, props y personajes en `palette.json` — CUMPLIDO.**
   0 colores fuera en seed 7 con estaciones None / primavera / verano / otoño / invierno
   (permitiendo solo `COLOR_HUD`/`COLOR_TEXTO`; sin franjas de HUD, 0 fuera). El tinte es un
   mapa paleta→paleta sin encadenar aplicado solo al terreno. Test de paleta y respaldo sin
   kit en verde; M4 (color fuera de paleta en `_PELAJE`) tumba el test.

4. **Sombra de 1 px abajo-derecha y orden por y donde lo de abajo tapa a lo de arriba — CUMPLIDO.**
   Sombra: sprite en (0,0), máscara en (1,1), surface (w+1, h+1); medido 0 píxeles opacos
   desplazados y 24/24 píxeles de borde `shadow` correctos. M1 (quitar el blit de la sombra)
   → `FAILED test_cada_personaje_y_prop_proyecta_sombra_1px_abajo_derecha` (1 failed, 37 passed).
   Orden: `sorted` por `(base_y, x, orden)`; 215 objetos y 50 inversiones en seed 7.
   **B1 (ronda 1) CERRADO**: el test `test_lo_de_abajo_tapa_a_lo_de_arriba` ya pone al de
   arriba como `individuos[1]` y al de abajo como `individuos[0]`, y el nuevo
   `test_prop_y_personaje_se_ordenan_por_la_base_en_ambos_sentidos` cubre prop↔personaje en
   los dos sentidos (base prop 70 > personaje 62 → tapa el prop; prop 54 < personaje 62 → tapa
   el personaje). Reproducido por mí: **M2 (quitar `sorted`, dejar orden de inserción) →
   `FAILED test_lo_de_abajo_tapa_a_lo_de_arriba` y `FAILED test_prop_y_personaje_se_ordenan_por_la_base_en_ambos_sentidos`
   (2 failed, 36 passed)**, restaurado con sha256 idéntico.

5. **El frame no cambia el JSON de la partida y sigue siendo determinista — CUMPLIDO.**
   `resumen()` JSON byte-idéntico antes/después de `dibujar_frame` (seed 7, 73 individuos,
   8.366 bytes). Determinismo entre procesos: `PYTHONHASHSEED=0` vs `98765` dan el mismo
   frame RGBA (`sha256 fe6417f7…4c50`) y el mismo PNG (`56CE5837…1F83`), porque `render.py`
   no cambió. Ahora además el test dorado tumba `hash(str(...))` (M5b: 1 failed, 37 passed),
   cerrando también esa laguna.

6. **Captura comparada con `docs/art/mockup-16px.png` en el informe — CUMPLIDO.**
   Captura propia (seed 7, ×2) y zoom revisados en ronda 1; el render no cambió. Mockup
   verificado: dominante `grass-light` 79,16 % con muestreo 1/4 (79,63 % completo), compatible
   con el 79,2 % citado. El juicio del informe (se acerca en paleta/textura/sombras, cojea en
   composición y grano más ruidoso) es honesto y coincide con lo que veo.

**Corridas autoritativas de esta ronda (mías):**
- `uv run pytest -q` → **1595 passed, 1 skipped in 708.78s**, EXIT=0.
- `uv run python -m agents --json run harness gate` → **success=true, ready=true,
  errors=0, warnings=0**, pytest del gate **911 passed in 618.03s**.
- `uv run pytest tests/test_render.py -q` → **38 passed in 5.44s**.
- `ruff check` y `ruff format --check` de render.py/test_render.py: verdes.
- `render.py` sha256 `DA224056…80FA35` antes/después de cada mutación (script que restaura
  los bytes originales y verifica el hash).

**Mutaciones (ronda 3, todas restauradas con sha256 idéntico):**
- M1 quitar sombra → 1 failed (`test_cada_personaje_y_prop_proyecta_sombra_1px_abajo_derecha`).
- **M2 quitar `sorted` → 2 failed** (`test_lo_de_abajo_tapa_a_lo_de_arriba`, `test_prop_y_personaje_se_ordenan_por_la_base_en_ambos_sentidos`).
- M3 volver al tile plano → 2 failed (`test_histograma…`, `test_hierba_usa_los_tres_verdes…`).
- M4 color fuera de paleta → 1 failed (`test_todo_pixel_opaco…`).
- M5a hash a `hash((x,y,semilla))` → 2 failed (`test_hierba_usa…`, `test_hash_de_la_hierba_tiene_valores_dorados`).
- M5b hash a `hash(str((x,y,semilla)))` → 1 failed (`test_hash_de_la_hierba_tiene_valores_dorados`).
- M5c hash a `random.getrandbits(32)` → 2 failed (`test_hierba_usa…`, `test_hash…dorados`).

## Certeza

Certeza: 0.9

Los 6 criterios están medidos con salida real sobre el árbol final; la suite completa y el
gate están en verde en mi propia corrida; las 7 mutaciones relevantes (incluidas las dos que
sobrevivían en la ronda 1) tumban ahora tests concretos y el fuente se restauró con sha256
idéntico. El código de producto no cambió respecto a la ronda 1 (sha256 comprobado), de modo
que las mediciones de histograma, paleta, presupuesto (1,29 ms) y determinismo entre procesos
se mantienen. Bajaría la certeza si la suite o el gate estuvieran rojos (no lo están) o si
alguna mutación relevante quedara viva (ninguna).

## Bloqueantes

(ninguno)

## No bloqueante

- **Constantes de paleta sin usar:** `_INK`, `_HUESO_CLARO`, `_BRASA`, `_LLAMA`,
  `_TONOS_HIERBA` no se referencian en el código; el implementer las mantiene como
  documentación deliberada de los 20 colores. Cosmético.
- **Sombra no cubierta en `_punto_parche`, marcadores ni depredador:** el test de sombra
  cubre personaje, acacia procedural y prop bayas; el resto usa `_con_sombra` salvo
  `_punto_parche` (3×3 horneado a mano). Comportamiento actual correcto.
- **El tinte de estación ya no tiñe árboles:** se dibujan por frame después del tinte y
  quedan verdes en otoño/invierno; sigue siendo paleta cerrada y no contraría criterios.
- **Bordes del +1 de sombra:** el píxel de sombra que cae fuera del canvas en el borde
  derecho/inferior se recorta; el sprite no se desplaza (el recorte del sprite por bordes ya
  era previo).
- **Test dorado de hash acopla valores exactos:** si en el futuro se refactoriza
  `_hash_entero` habrá que regenerar los 5 pares; es el precio de blindar el determinismo y
  está documentado en el test.
- **README:** dice ~1,2 ms y mi medición es 1,286 ms de media; dentro del ruido.
