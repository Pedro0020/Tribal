# reviewer · UI-CRONICA

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

## Corrida autoritativa

- `uv run pytest -q`: `1606 passed, 1 skipped in 676.20s (0:11:16)`.
- `uv run python -m agents --json run harness gate`: `success=true`, `ready=true`, `errors=0`, `warnings=0`; check `pytest`: `922 passed in 581.53s (0:09:41)`.
- `ruff check`, `ruff format --check`, `mypy tribal`: limpios (`All checks passed!`, `148 files already formatted`, `Success: no issues found in 69 source files`).
- `secrets scan`: sin hallazgos en `tribal/`, `tests/test_render.py` ni `README.md` (los hallazgos son fixtures preexistentes de `agents/tests/`).
- `review_package`: sin alertas nuevas sobre `cronica_visible`, `banda_cronica` ni `_dibujar_cronica`; solo warnings preexistentes de duplicación/complejidad en otros módulos.
- Diff limitado a `tribal/ui/render.py`, `tribal/ui/app.py`, `tests/test_render.py`, `README.md` y los cambios de estado del arnés; sin reformateos ni refactors ajenos.

## Criterios

1. **cada entrada nueva del diario aparece en pantalla con tick y tipo — CUMPLIDO.**
   `cronica_visible` devuelve `['tick 10  primer_fuego  primer fuego', 'tick 11  primera_caza_grupo', 'tick 12  primera_tradicion  la tribu recuerda']`; con `texto=""` la línea sale como `tick 11  primera_caza_grupo` (tick y tipo siempre presentes). `dibujar_frame(..., diario=...)` cambia la franja de crónica y solo usa `COLOR_HUD` (26,26,30) y `COLOR_TEXTO` (232,226,210). Captura propia `C:\Users\pedro\AppData\Local\Temp\opencode\reviewer-ui-cronica.png` (seed 7, tick 60, 5 entradas activas ticks 30/34/40/46/49): 5 líneas legibles en la banda inferior sin solapar ni recortar, con tick y tipo visibles. `app.bucle` entrega `simulacion.diario.entradas`: espía propio con 20 ticks registró `ultimo len: 3 == diario len: 3`.

2. **una entrada permanece visible al menos 3 s (180 ticks a 60 fps) — CUMPLIDO.**
   Medido: entradas en ticks 10/11/12 → a tick 189 (edad 179) siguen las 3; a tick 190 (edad 180) desaparece la de 10 y quedan las de 11 y 12; a tick 191 solo la de 12; a tick 192 vacío. `DURACION_CRONICA = 180` con condición `0 <= tick - entrada.tick < 180`.

3. **las 5 entradas de los primeros 18 ticks se muestran en cola, sin perder ninguna — CUMPLIDO.**
   Cola FIFO medida con 7 activas: tick 10 → `['0','1','2','3','4']`; tick 180 (caduca la 0) → `['1','2','3','4','5']`; tick 181 → `['2','3','4','5','6']`. Con seed 7 y 18 ticks reales el motor genera 3 entradas (`tick 3 primer_fuego`, `tick 4 primer_rito`, `tick 12 primera_caza_grupo`) y las 3 aparecen en alguna pasada de `cronica_visible`; la cola con más de 5 se prueba con 7 sintéticas. El texto de la 4.ª y 5.ª línea cabe en los 60 px (font height 9/linesize 10, últimas líneas en y≤617 < 618) y no invade la ayuda.

4. **el ticker no tapa la última fila del mapa ni el HUD superior — CUMPLIDO.**
   `banda_cronica = Rect(0, 558, 960, 60)`, mapa y 14..558, HUD y 0..14: `colliderect(mapa)=False`, `colliderect(hud)=False`, `ayuda.top == banda.bottom == 618`, `banda.bottom=618 <= 632`. Área del mapa del frame con `diario` byte-idéntica a la del frame sin `diario`; área de ayuda también byte-idéntica. La captura confirma visualmente que la última fila del mapa y la línea de HUD superior quedan intactas.

5. **test: 3 entradas nuevas producen 3 líneas visibles y desaparecen tras 180 ticks cada una — CUMPLIDO.**
   `tests/test_render.py::test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks` cubre las 3 líneas a tick 12 y la caducidad individual en 190/191/192. Suite completa y gate en verde; el test de paleta de ART-DIRECCION sigue verde (usados `COLOR_HUD`/`COLOR_TEXTO` permitidos en `test_todo_pixel_opaco_de_terreno_props_y_personajes_es_de_la_paleta`). `resumen()` byte-idéntico antes/después de dibujar con diario (`resumen intacto: True`). Los espías de F5 y direcciones aceptan el nuevo kwarg `diario` y siguen siendo ciegos a nada: pasan sus tests.

## Mutaciones (cada una tumba test)

- Caducidad a 181 → falla `test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks`.
- Caducidad a 179 → falla el mismo test.
- Cola LIFO (`key=-entrada.tick`) → falla `test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks`.
- Sin cola (mostrar las 5 últimas) → falla `test_cronica_visible_pone_en_cola_las_sobrantes`.
- Quitar el tipo de la línea → falla `test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks`.
- Quitar el tick de la línea → falla el mismo test.
- Mover `banda_cronica` 60 px dentro del mapa → falla `test_banda_de_ayuda_queda_fuera_del_mapa` (y por construcción el de la banda de crónica).
- `dibujar_frame` ignora `diario` → falla `test_banda_de_cronica_no_tapa_el_mapa_ni_el_hud`.
- `app.bucle` deja de pasar `diario` → falla `test_el_bucle_pasa_el_diario_a_dibujar_frame`.

Todas las mutaciones relevantes pedidas fueron detectadas por tests; ninguna test queda verde tras la mutación correspondiente.

## Certeza

Certeza: 0.93

Confío porque ejecuté la suite completa, el gate y las mutaciones por separado, y verifiqué los 5 criterios con salidas reales y captura propia. Me haría bajar: que el criterio 3 hable de «las 5 entradas de los primeros 18 ticks» cuando el seed 7 en esta máquina solo produce 3 (la cola sí queda probada con 7 sintéticas), y que `docs/art/README.md` siga citando 960×558 como ventana actual (stale preexistente, fuera del diff).

## Bloqueantes

Ninguno.

## No bloqueante

- El criterio 3 literal menciona 5 entradas en los primeros 18 ticks, pero con seed 7 y 18 ticks el motor registra 3 entradas reales; el comportamiento de cola con más de 5 está cubierto por `test_cronica_visible_pone_en_cola_las_sobrantes` (7 sintéticas) y las 3 reales aparecen todas. Discrepancia de enunciado/medición, no funcional.
- `docs/art/README.md:29` sigue diciendo «Ventana actual ... 960×558» y `docs/img/fase0-puerta.png` es de 960×558; deuda documental preexistente, fuera del alcance de UI-CRONICA (conviene un ticket aparte).
- `test_la_ventana_no_excede_la_pantalla` mantiene literales `(960, 558)` como entradas de `escala_que_cabe`; no son expectativas del render y no rompen.
- `cronica_visible(..., lineas=...)` admite más de 5 líneas por API pero `_dibujar_cronica` siempre usa el default 5; no es un problema práctico.
