# implementer · ART-DIRECCION

- **Fecha:** 2026-12-21
- **Veredicto:** ok

# implementer · ART-DIRECCION

- **Fecha:** 2026-12-21
- **Veredicto:** ok

# implementer · ART-DIRECCION

- **Fecha:** 2026-12-21
- **Veredicto:** ok

# Implementer · ART-DIRECCION

Veredicto: **ok**

## Qué cambié

- `tribal/ui/render.py`: hierba procedural de 12 variantes (3 verdes × 4 patrones) con ruido de valor + hash determinista de (x, y); solo se aplica a tiles HIERBA con máscara Wang 15 (transiciones del kit intactas). Constantes procedurales mapeadas a los 20 colores de `docs/art/palette.json` (incluidos marcadores, puntos de parche, fallbacks y tinte de estación sin alfa, recoloreando dentro de la paleta con `PixelArray.replace`). Árboles, props/puntos de parche y marcadores salen de `_capa_estatica` y se dibujan por frame junto con individuos y depredadores, ordenados por `(base_y, x, orden)`. Cada sprite/prop lleva sombra de 1 px abajo-derecha en `_SOMBRA` (máscara del sprite cacheada con `@cache` en `_con_sombra`; un solo blit por objeto).
- `tests/test_render.py`: 5 tests nuevos (histograma ≤55 %, 3 verdes por hash, paleta cerrada incluyendo estaciones y fallback sin kit, sombra 1 px en personaje/acacia/prop, orden por y donde lo de abajo tapa a lo de arriba) y adaptado `test_la_capa_estatica_se_repinta_si_cambia_la_estacion`: ahora solo la estación repinta la capa; agotar un parche cambia el frame (prop → punto gris) sin repintar el terreno cacheado. Se añadieron las cachés nuevas a `_limpiar_render`.
- `README.md`: párrafo de la ventana actualizado con textura de hierba, paleta cerrada, sombras, orden por y y presupuesto (~1,2 ms).

Decisión de diseño: el ruido da manchas de ~4 tiles y un jitter de hash rompe el borde en dientes para que no sea un tablero; cada variante lleva 18 matas (principal + acento) para que los tres verdes se mezclen en todas las celdas. No se creó ningún `TipoTile` nuevo. El tinte de estación dejó de ser alfa (regla 2 del kit: sin mezcla) y pasa a mapear colores de la paleta a colores de la paleta, así la regla 1 se cumple también en otoño/invierno.

## Criterios de aceptación

1. **Color más frecuente ≤55 % (histograma muestreo 1/4, seed 7)** — `uv run pytest tests/test_render.py::test_histograma_del_frame_baja_el_color_dominante -q`: medido 43,7 % `(112,140,60)` con 73 individuos (44,1 % con 12); antes 85,8–89,7 %. PASS.
2. **Hierba con los 3 verdes de `palette.json` repartidos por hash de (x, y), sin `TipoTile` nuevo** — `uv run pytest tests/test_render.py::test_hierba_usa_los_tres_verdes_repartidos_por_hash -q`: set de colores == {`grass-dark`, `grass-light`, `leaf`}; cuotas sobre hierba pura 49,2 % / 40,3 % / 10,6 %; 12 variantes distintas y bytes deterministas. PASS.
3. **Todo píxel opaco de terreno, props y personajes en `palette.json`** — `uv run pytest tests/test_render.py::test_todo_pixel_opaco_de_terreno_props_y_personajes_es_de_la_paleta -q`: 0 colores fuera en seed 7 con `estacion` None/otoño/invierno (excluidos `COLOR_HUD`/`COLOR_TEXTO`) y también en todos los procedurales de respaldo sin kit. PASS.
4. **Sombra 1 px abajo-derecha y orden por y** — `uv run pytest tests/test_render.py::test_cada_personaje_y_prop_proyecta_sombra_1px_abajo_derecha tests/test_render.py::test_lo_de_abajo_tapa_a_lo_de_arriba -q`: verifica píxel `shadow` en (+1,+1) de personaje, acacia procedural y prop bayas, y que en un solape vertical el píxel del sprite de abajo es el que queda en el frame. PASS.
5. **El frame no cambia el JSON ni la determinismo** — `uv run pytest tests/test_render.py::test_hud_no_cambia_el_resumen tests/test_render.py::test_la_direccion_es_de_la_vista_y_no_cambia_la_partida tests/test_render.py::test_hierba_usa_los_tres_verdes_repartidos_por_hash -q` incluidos en la suite completa: `resumen()` byte-idéntico y render byte-determinista. PASS.
6. **Captura comparada con `docs/art/mockup-16px.png`** — captura ampliada ×2 en `C:\Users\pedro\AppData\Local\Temp\opencode\art-direccion.png` (seed 7, 1800 ticks, 19 vivos, 2× de 960×558). Revisada visualmente. PASS con juicio honesto abajo.

Presupuesto 60 fps: `test_dibujar_frame_cabe_en_el_presupuesto_de_60fps` y `test_un_step_mas_un_frame_caben_en_el_presupuesto_de_60fps` en verde; media medida de `dibujar_frame` con 73 individuos sobre 200 frames: **1,194 ms** (tope 3,0 ms, sin tocarlo).

Comparación con el mockup (honesta): la captura **se acerca en** paleta cerrada, textura de hierba (ya no hay verde plano), sombras y profundidad por y; **cojea en** que el mockup es mucho más tranquilo (su propio color dominante es 79,2 % de `grass-light`, incompatible con el tope ≤55 % de este criterio), tiene composición a mano (tiendas, fuego, canoas, racimos de rocas), sombras más anchas y terreno más orgánico; la nuestra queda en un mosaico de variantes a 16 px con más contraste tipo camuflaje y los árboles son la misma acacia del kit repetida en rejilla. El nivel de detalle de props/decoración del mockup no está en esta feature.

## Evidencia

`make` no existe en este shell de Windows (`make: El término 'make' no se reconoce...`); se ejecutaron los comandos equivalentes del Makefile:

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/ tools/
151 files already formatted

$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 151 source files
```

Suite completa (incluye `tests/` y `agents/tests/`):

```
$ $env:SDL_VIDEODRIVER='dummy'; uv run pytest -q
...
1593 passed, 1 skipped in 676.22s (0:11:16)
```

Puerta:

```
$ & 'C:\Program Files\Git\bin\bash.exe' init.sh
━━ init.sh · arnés de Tribal ━━
Entorno
  ✔ python                 ./.venv/Scripts/python.exe 3.12
  ✔ uv                     uv 0.10.7 (08ab1a344 2026-02-27)
  ✔ venv                   .venv presente
Arnés
  ✔ AGENTS.md              presente
  ✔ featureslist.json      presente
  ✔ current.md             presente
  ✔ history.md             presente
  ✔ subagentes             lider, implementer, reviewer, explorer
Backlog
  ✔ featureslist           119 features · 5 pending · 1 in_progress · 99 done · 6 blocked · 8 discarded
  ✔ siguiente tarea        ART-DIRECCION — Nivel grafico: textura de terreno, sombras y profundidad [in_progress]
Proyecto
  ✔ paquete                tribal/ presente (project.yml)
  ✔ pyproject              presente
  ✔ tests                  78 ficheros de test
Verificación
  ✔ pytest                 909 passed in 581.40s (0:09:41)
━━ ENTORNO LISTO ━━  0 aviso(s)
```

Tests específicos iterados (suite de render y los cuatro invariantes):

```
$ uv run pytest tests/test_render.py -q
36 passed in 5.45s

$ uv run pytest tests/test_divergencia.py tests/test_final.py tests/test_cli_run.py tests/test_kpi.py -q
55 passed in 189.68s (0:03:09)
```

Reparto de la hierba pura (medido con el código final):

```
(112, 140, 60) 49.2%
(72, 96, 40) 40.3%
(154, 174, 62) 10.6%
```

## Qué falta

- No falta nada para los 6 criterios de ART-DIRECCION.
- Nota para el líder: `harness/featureslist.json` y `harness/progress/current.md` ya venían modificados en el árbol antes de mi trabajo; no los toqué ni marqué la feature como done. `harness/progress/implementer-ART-DIRECCION.md` lo escribe el agente `harness` con este mismo contenido.


## Ronda 2 — dithering por píxel

Solo se tocó la textura de la hierba (`tribal/ui/render.py`, test y README); paleta, sombras, orden por y y el resto de tests quedan igual.

### Qué cambié

- `tribal/ui/render.py`:
  - `_variante_hierba(x, y)` mantiene el nombre y devuelve ahora un nivel 0..15. Usa `_valor_noise(x, y)` (ruido continuo, `_MANCHA_HIERBA = 10` tiles para que el gradiente sea lento y no aparezcan escalones por tile), lo normaliza a uniforme con la CDF normal (`math.erf`, `_SIGMA_HIERBA = 0.20`) y lo parte en `_CORTE_HIERBA = 0.75`: 0..7 mezclan `grass-dark` → `grass-light`; 8..15, `grass-light` → `leaf`. Sin la normalización/corte el ruido concentrado en 0.5 dejaba `grass-light` por encima del 55 % del frame.
  - `_hierba_tile(variante)` pregenera y cachea 16 tiles de 16×16 (`@cache`). Cada píxel elige el segundo tono con probabilidad `(nivel + 0.5) / 8` comparando un umbral determinista por hash de (px, py) (misma matriz de umbrales en todos los niveles para que los granos encajen entre tiles vecinos; nada de `random` con estado). Ningún nivel es plano: cada tile tiene entre 18 y 238 píxeles del tono minoritario.
  - Se quitaron las matas de acento de la ronda 1; el grano lo da el propio dithering. `_pintar_tiles` sigue aplicando la textura solo a HIERBA con máscara Wang 15 y no se creó ningún `TipoTile`.
- `tests/test_render.py`: añadido en `test_hierba_usa_los_tres_verdes_repartidos_por_hash` que los 16 niveles tienen exactamente 2 colores (ningún tile plano). El resto de tests de la ronda 1 no necesitó cambios de lógica.
- `README.md`: párrafo de la hierba actualizado a 16 niveles de dithering por píxel con ruido normalizado y hash determinista.

### Cifras y evidencia (Ronda 2)

- Histograma (seed 7, muestreo 1/4): top **39,9 %** `(112,140,60)` con 73 individuos (40,3 % con 12), antes 43,7 % en la ronda 1; tope 55 % intacto.
- Hierba pura (60×34): `grass-light` 45,0 %, `grass-dark` 42,4 %, `leaf` 12,6 %; 16 variantes distintas; 0 colores fuera de paleta en el frame completo.
- Presupuesto: **1,168 ms** de media en 200 frames con 73 individuos (tope 3,0 ms, no tocado).

```
$ uv run pytest tests/test_render.py -q
36 passed in 10.00s

$ uv run pytest tests/test_divergencia.py tests/test_final.py tests/test_cli_run.py tests/test_kpi.py -q
55 passed in 189.33s (0:03:09)

$ uv run ruff check .
All checks passed!

$ uv run ruff format --check tribal tests
148 files already formatted

$ uv run mypy tribal
Success: no issues found in 69 source files

$ $env:SDL_VIDEODRIVER='dummy'; uv run pytest -q
1593 passed, 1 skipped in 672.82s (0:11:12)
```

Capturas nuevas (seed 7, 1800 ticks, 19 vivos):
- frame completo ×2: `C:\Users\pedro\AppData\Local\Temp\opencode\art-direccion.png` (1920×1116)
- recorte ×5 del mismo rect (300,180,160,110): `C:\Users\pedro\AppData\Local\Temp\opencode\art-direccion-zoom.png` (800×550)

Comparación visual con la ronda 1 y con `docs/art/mockup-16px.png`: el zoom ×5 de la ronda 1 se veía como bloques de 16–64 px con aristas rectas; el de ahora es grano de dithering dentro de cada tile y en el mapa se leen gradientes anchos sin rectángulos a escuadra, así que **sí se ve claramente menos mosaico**. Frente al mockup, se acerca en que la hierba es continua y texturada sin bloques y mantiene la paleta cerrada; cojea en que nuestro grano es más denso y ruidoso (tipo estática) que el prado más limpio y calmado del mockup (que sigue teniendo 79,2 % de `grass-light`, incompatible con el tope ≤55 %), y en que la composición, props y sombras anchas del mockup quedan fuera de esta feature. En conjunto, para la hierba, la ronda 2 está más cerca del mockup que la ronda 1.


## Ronda 3 — blindar los tests (B1 del reviewer)

Solo se tocó `tests/test_render.py`; `tribal/ui/render.py` queda byte-idéntico a la ronda 2 (sha256 `DA22405614680FB0DA2EDD74F24024C7DB4D819D88EC0ECCAEA3A3624A80FA35`).

### Qué cambié

- `test_lo_de_abajo_tapa_a_lo_de_arriba`: ahora el individuo de **arriba** es `mundo.individuos[1]` y el de abajo `individuos[0]` (`arriba.y=1.0`, `abajo.y=1.5`, misma x). Sin `sorted`, la inserción dibuja abajo→arriba y el de arriba pisa al de abajo, así que el test falla.
- Nuevo `test_prop_y_personaje_se_ordenan_por_la_base_en_ambos_sentidos`: prop `bayas` y personaje cazador con solape de píxeles opacos y color distinto en los dos sentidos: `base_y` prop 70 > personaje 62 (el prop tapa) y prop 54 < personaje 62 (el personaje tapa). Verifica el color real del píxel solapado en el frame.
- Nuevo `test_hash_de_la_hierba_tiene_valores_dorados`: 5 pares (x, y) con `_valor_noise` (aprox. 1e-12) y `_variante_hierba` fijos: (0,0), (7,3), (19,11), (41,27), (59,33). Cae si el hash pasa a `hash(str(...))` o `random`.

### Mutaciones comprobadas

`render.py` restaurado con sha256 idéntico (`DA2240…A80FA35`) tras cada mutación.

1. Quitar `sorted(...)` en `dibujar_frame` (sustituir por `for _, _, _, sprite, pos in objetos:`):

```
FAILED tests/test_render.py::test_lo_de_abajo_tapa_a_lo_de_arriba - Assertion...
FAILED tests/test_render.py::test_prop_y_personaje_se_ordenan_por_la_base_en_ambos_sentidos - Assertion...
E               AssertionError: base prop=70 vs bicho=62: ganó el que no debía
E               assert (224, 195, 154) == (24, 16, 16)
E                 At index 0 diff: 224 != 24
2 failed, 36 passed in 5.68s
sha_igual=True sha=DA22405614680FB0DA2EDD74F24024C7DB4D819D88EC0ECCAEA3A3624A80FA35
```

2. Cambiar `_hash_entero` por `return hash(str((x, y, semilla))) & 0xFFFFFFFF`:

```
FAILED tests/test_render.py::test_hash_de_la_hierba_tiene_valores_dorados - Assertion...
>           assert render._valor_noise(x, y) == pytest.approx(ruido, abs=1e-12), (x, y)
E           AssertionError: (0, 0)
E           assert 0.9711604486152438 == 0.28662546730754557 ± 1.0e-12
1 failed in 0.46s
restaurado=True
```

### Evidencia (Ronda 3)

```
$ uv run pytest tests/test_render.py -q
38 passed in 5.48s

$ uv run ruff check .
All checks passed!

$ uv run ruff format --check tribal tests
148 files already formatted

$ uv run mypy tribal
Success: no issues found in 69 source files

$ uv run mypy tribal tests tools
Success: no issues found in 151 source files

$ $env:SDL_VIDEODRIVER='dummy'; uv run pytest -q
1595 passed, 1 skipped in 671.87s (0:11:11)
```

No bloqueantes: las constantes de paleta sin usar (`_INK`, `_HUESO_CLARO`, `_BRASA`, `_LLAMA`) se dejan como documentación deliberada de los 20 colores; el tinte de estación no tiñe árboles ni props por-frame y queda documentado como decisión.
