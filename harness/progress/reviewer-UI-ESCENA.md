# reviewer · UI-ESCENA

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

# reviewer · UI-ESCENA

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

## Corrida autoritativa

```
$ uv run pytest -q
1610 passed, 1 skipped in 671.71s (0:11:11)
PYTEST_EXIT=0
```

```
$ uv run python -m agents --json run harness gate
{ "success": true, "agent": "harness", "action": "gate",
  "message": "ENTORNO LISTO — se puede trabajar.",
  "data": { "ready": true, "errors": 0, "warnings": 0,
            "checks": [14 checks en ok, incl. pytest 926 passed in 573.20s] } }
GATE_EXIT=0
```

Salidas guardadas en `%TEMP%\opencode\reviewer-UI-ESCENA-pytest.txt` y
`reviewer-UI-ESCENA-gate.txt`. Primera tentativa de suite cancelada por timeout
del tool a 600 s (62% recorrido, sin fallos); relanzada con timeout 1800 s sobre
los bytes originales y terminada en verde.

## Criterios

1. **tipi, campfire, cueva y silex se dibujan al menos una vez en 600 ticks** — **cumplido.**
   `uv run pytest tests/test_render.py -q -k los_cuatro_props` → `1 passed, 52 deselected`.
   Captura propia independiente (seed 7, 600 ticks, `SDL_VIDEODRIVER=dummy`,
   `%TEMP%\opencode\reviewer-ui-escena.png`, 960×632 = `tamano_ventana`):
   `props` = campfire(36,12), tipi(42,12), tipi(28,5), tipi(35,18), cueva(6,31),
   silex(35,13). Cotejo **estricto píxel a píxel** de todos los píxeles opacos
   del sprite del kit contra el frame: campfire 92/92, tipi 255/255, tipi
   236/255, tipi 255/255, cueva 514/514, silex 120/120. Bandas HUD/crónica/ayuda
   sin colores del mapa (`n 0` en las tres). Mutación M1 (quitar el silex) →
   `FAILED test_los_cuatro_props_aparecen_en_600_ticks`, `AssertionError: Extra
   items in the right set: 'silex'`.

2. **los caminos son solo visuales: no crean TipoTile nuevo, no tocan pisable ni el motor** — **cumplido.**
   `uv run pytest tests/test_render.py -q -k caminos_son_tierra` → `1 passed, 52 deselected`.
   En mi captura: `n_caminos 21`, `caminos con color tierra 21 / 21 color (144, 112, 64)`.
   `test_dibujar_frame_no_cambia_el_resumen_ni_el_mapa` comprueba `mundo.tiles`,
   `mundo.pisable(...)` para toda la rejilla y `set(TipoTile)` antes/después de
   tres frames; pasa. El diff no toca `tribal/core/modelos.py`, `pisable` ni el
   motor: `assets._TILE['tierra']` es una celda del tileset, no un `TipoTile`
   (`_TILE_KIT` sigue con solo hierba/agua/bosque). Mutación M3 (escribir
   `TipoTile.AGUA` en `mundo.tiles` desde `_caminos`) → 2 fallos:
   `test_dibujar_frame_no_cambia_el_resumen_ni_el_mapa` (diff de tiles) y
   `test_los_caminos_son_tierra_en_el_frame_sin_tocar_los_tiles`
   (`assert False: pisable(28,5)`).

3. **el campamento es determinista por seed y no cambia el JSON de la partida** — **cumplido.**
   `uv run pytest tests/test_render.py -q -k "determinista_por_seed or no_cambia_el_resumen"` →
   `4 passed, 49 deselected` (incluye dos subprocess con distinto `PYTHONHASHSEED`).
   Comprobación directa: `PYTHONHASHSEED=1` y `PYTHONHASHSEED=12345` imprimen el
   mismo JSON de props
   `[["campfire",36,12],["tipi",42,12],["tipi",28,5],["tipi",35,18],["cueva",6,31],["silex",35,13]]`;
   seed 8 da otro campamento (`campfire(29,13)`, tipis `(14,8)`, `(22,15)`,
   `(48,16)`, cueva `(45,8)`, sílex `(25,13)`). `resumen()` byte-idéntico antes y
   después de `dibujar_frame`: `True`, sha256 `17692d8e69684092`. Mutación M2
   (`random.Random()` sin semilla y sin `lru_cache`) → `FAILED
   test_campamento_es_determinista_por_seed`, `assert primero == gemelo`,
   campfire `(31,25)` vs `(29,28)`.

4. **test: los 4 props aparecen en el frame y el resumen no cambia byte a byte** — **cumplido.**
   Existen los dos tests (CR1 y CR3) y pasan. Caché y presupuesto:
   `uv run pytest tests/test_render.py -q -k "capa_estatica or presupuesto"` →
   `5 passed, 48 deselected` (blits de tiles una sola vez por contenido, misses
   al cambiar mapa/estación, sin miss al agotar un parche). Medición propia:
   `1.355 ms/frame` sobre 200 frames con 73 individuos (tope 3.0 ms), en línea
   con los 1,313–1,488 ms del informe y con el README (~1,4 ms). Mutación M4
   (ordenar por `-base_y` en vez de `base_y`) → `FAILED
   test_prop_y_personaje_se_ordenan_por_la_base_en_ambos_sentidos`,
   `base prop=70 vs bicho=62: ganó el que no debía`.

Las 4 mutaciones se aplicaron una a una sobre `tribal/ui/render.py` y se
restauraron desde copia en `%TEMP%`; el SHA256 final
`6B0530C40DDDB7AFB3F44B635E9B131C66426EC2BD7B47EF9FBFFA370DEB9951` coincide
con el original, y la suite/grafe se corrieron después de restaurar.

## Arquitectura y alcance

- Diff de producto: solo `tribal/ui/render.py`, `tribal/ui/assets.py`,
  `tests/test_render.py`, `README.md` (379 inserciones, 16 borrados). Sin
  reformateos ni refactors no pedidos en esos ficheros.
- Un dueño por recurso: la vista calcula y expone `campamento(mundo)` y pinta;
  no mutan el mundo, el azar del motor ni el JSON. Sin interfaz nueva con una
  sola implementación: `PropEscena` es un `NamedTuple` de datos.
- `ruff check tribal tests` → `All checks passed!`; `ruff format --check` →
  `148 files already formatted`; `mypy tribal` → `Success: no issues found in
  69 source files`. `doctor checkup` → `7/7 verificaciones superadas`.
- No hay ningún 0 medido atribuido a «no hay servicio», ni igualdad byte a byte
  vendida como medición de efecto: aquí es una propiedad de no mutación.

## Certeza
Certeza: 0.9

Confío por la suite completa en verde, el gate en verde, el cotejo literal de
todos los píxeles opacos de los seis props y de los 21 senderos, el
determinismo entre dos `PYTHONHASHSEED` y porque las cuatro mutaciones caen
exactamente en los tests que las cubren. Lo que bajaría la certeza: que la
inspección por píxeles hubiera mostrado menos del 100% de los sprites, que algún
test nuevo pasara con una guardia mutada, o que el gate estuviera en rojo. No
pude mirar el PNG con los ojos (este modelo no acepta imágenes), pero la regla
del arnés acepta la inspección por píxeles con salida literal y esa es
exhaustiva aquí.

## Bloqueantes

Ninguno.

## No bloqueante

- `uv run python -m agents --json run secrets scan` → `success=false`, 13
  hallazgos, todos en `agents/tests/test_redaction.py` y
  `agents/tests/test_secrets_agent.py` (fixtures de prueba preexistentes).
  Ninguno en los cuatro ficheros tocados por UI-ESCENA.
- `review review_package` → 73 hallazgos en 69 archivos (deuda preexistente en
  `cli.py`, `sim.py`, etc.); 0 hallazgos en `tribal/ui/render.py` ni
  `tribal/ui/assets.py`.
- `test_los_cuatro_props_aparecen_en_600_ticks` comprueba la intersección de
  colores del sprite con el frame; es más débil que el cotejo estricto que hice
  yo y que la mutación M1 ya caza. Sugerencia para otra ronda: usar el cotejo de
  todos los píxeles opacos dentro del propio test.
- La mutación M4 cae en un test preexistente que usa un prop de bayas, no en un
  test específico de los tipis/cueva/sílex; el orden es global en
  `_objetos_del_frame`, así que el mecanismo nuevo queda cubierto por el mismo
  sort.
- `harness/featureslist.json` y `harness/progress/current.md` ya estaban
  modificados en el árbol antes de esta feature; no entran en el diff revisado.
