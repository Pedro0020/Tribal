# implementer · UI-ESCENA

- **Fecha:** 2026-12-21
- **Veredicto:** ok

## Qué cambié

- `tribal/ui/render.py`: `campamento(mundo) -> tuple[PropEscena, ...]` deriva del seed y los tiles los centros (`_centros_familia`), el fuego en el centroide ponderado por hierba habitable, cueva y sílex por hash; `PropEscena` expone nombre y celda. Añade `_linea`/`_caminos` (Bresenham fuego→tipis) y `_pintar_caminos` en `_capa_estatica`. La clave de caché incluye el campamento para que no se compartan senderos entre semillas con el mismo mapa. Props y sombras se pintan por frame ordenados por `base_y`, con respaldo procedural (paleta) si falta el PNG. Cambios quirúrgicos: las firmas de `_clave_capa`, `_capa_estatica` y `_objetos_del_frame` crecen con un parámetro; el bucle de props usa `escena` para no sombrear `prop` (parche de comida).
- `tribal/ui/assets.py`: `_TILE` incluye `tierra` → celda pura (2,1) de `tierra-hierba.png`, para el overlay visual. No hay `TipoTile` nuevo.
- `tests/test_render.py`: cuatro tests nuevos (props en seed 7 tras 600 ticks con cotejo de píxeles, determinismo entre llamadas y `PYTHONHASHSEED`, `resumen()` byte-idéntico y mapa/`pisable` intactos, caminos de tierra sin tocar tiles) y ampliación de `_limpiar_render` con los caches nuevos.
- `README.md`: documenta el campamento, los senderos y que no alteran la partida; actualiza el coste a ~1,4 ms con 73 individuos.

## Criterios de aceptación

1. **Tipi, hoguera, cueva y silex en seed 7 / 600 ticks** — `uv run pytest tests/test_render.py -q -k los_cuatro_props` → `1 passed`; verificación de píxeles de la captura: 92/92, 255/255, 236/255, 255/255, 514/514, 120/120 píxeles del sprite visibles.
2. **Sendero visual de tierra, sin tocar el mapa** — `uv run pytest tests/test_render.py -q -k caminos_son_tierra` → `1 passed`; verificación en la captura: 21/21 celdas de camino con color de tierra; `tiles` y `pisable` intactos.
3. **Cambiar la seed cambia el campamento; misma seed, mismo resultado y JSON idéntico** — `uv run pytest tests/test_render.py -q -k "determinista_por_seed or no_cambia_el_resumen"` → `2 passed` (incluye dos subprocess con `PYTHONHASHSEED` distinto). Props seed 7: fuego (36,12), tipis (42,12), (28,5), (35,18), cueva (6,31), sílex (35,13).
4. **`_clave_capa` respeta la caché y el render sigue en el presupuesto** — `uv run pytest tests/test_render.py -q -k "capa_estatica or presupuesto"` → `4 passed`; medición: 1,313–1,488 ms/frame sobre 200 frames con 73 individuos (tope 3 ms).
5. **Ventana sin cambios** — `uv run pytest tests/test_render.py -q -k "tamano_ventana"` → `1 passed`; captura 960×632; bandas HUD/crónica/ayuda sin colores del mapa.

## Evidencia

```
$ env:SDL_VIDEODRIVER='dummy'; uv run pytest tests/test_render.py -q
.....................................................                    [100%]
53 passed in 7.86s

$ env:SDL_VIDEODRIVER='dummy'; uv run pytest tests/test_divergencia.py tests/test_final.py tests/test_cli_run.py tests/test_kpi.py -q
.......................................................                  [100%]
55 passed in 193.02s (0:03:13)

$ uv run ruff check tribal tests
All checks passed!
$ uv run ruff format --check tribal tests
148 files already formatted
$ uv run mypy tribal
Success: no issues found in 69 source files

$ env:SDL_VIDEODRIVER='dummy'; uv run python ... (captura seed 7, 600 ticks)
pygame-ce 2.5.8 (SDL 2.32.10, Python 3.12.12)
props (PropEscena(nombre='campfire', x=36, y=12), PropEscena(nombre='tipi', x=42, y=12), PropEscena(nombre='tipi', x=28, y=5), PropEscena(nombre='tipi', x=35, y=18), PropEscena(nombre='cueva', x=6, y=31), PropEscena(nombre='silex', x=35, y=13))
caminos 21

$ env:SDL_VIDEODRIVER='dummy'; uv run python verificar_ui_escena.py
pygame-ce 2.5.8 (SDL 2.32.10, Python 3.12.12)
size (960, 632) expected (960, 632)
prop campfire  en (36,12) pixeles visibles 92/92
prop tipi      en (42,12) pixeles visibles 255/255
prop tipi      en (28,5) pixeles visibles 236/255
prop tipi      en (35,18) pixeles visibles 255/255
prop cueva     en (6,31) pixeles visibles 514/514
prop silex     en (35,13) pixeles visibles 120/120
caminos con tierra 21 / 21
banda hud colores fuera [] n 0
banda cronica colores fuera [] n 0
banda ayuda colores fuera [] n 0
```

Suite completa (`uv run pytest -q` con `SDL_VIDEODRIVER=dummy`, salida también en `C:\Users\pedro\AppData\Local\Temp\opencode\ui-escena-suite.txt`):

```
........................................................................ [  4%]
........................................................................ [  8%]
........................................................................ [ 13%]
........................................................................ [ 17%]
........................................................................ [ 22%]
........................................................................ [ 26%]
........................................................................ [ 31%]
........................................................................ [ 35%]
........................................................................ [ 40%]
........................................................................ [ 44%]
........................................................................ [ 49%]
........................................................................ [ 53%]
........................................................................ [ 58%]
........................................................................ [ 62%]
........................................................................ [ 67%]
........................................................................ [ 71%]
........................................................................ [ 76%]
........................................................................ [ 80%]
........................................................................ [ 84%]
........................................................................ [ 89%]
........................................................................ [ 93%]
........................................................................ [ 98%]
..........................                                               [100%]
1610 passed, 1 skipped in 679.62s (0:11:19)
```

Captura: `C:\Users\pedro\AppData\Local\Temp\opencode\ui-escena.png` (960×632, seed 7, 600 ticks). Inspeccionada programáticamente con el script anterior: los seis props están visibles, los 21 celdas de sendero llevan tierra y las tres bandas de texto no contienen colores del mapa. Este modelo no acepta imágenes, así que no pude verla con los ojos; quien revise debe abrirla.

Puerta (`& 'C:\Program Files\Git\bin\bash.exe' init.sh`, secuencias de color ANSI retiradas para el informe; salida también en `C:\Users\pedro\AppData\Local\Temp\opencode\ui-escena-init.txt`):

```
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
  ✔ featureslist           119 features · 2 pending · 1 in_progress · 102 done · 6 blocked · 8 discarded
  ✔ siguiente tarea        UI-ESCENA — Campamento y caminos: los props que el kit ya tiene [in_progress]

Proyecto
  ✔ paquete                tribal/ presente (project.yml)
  ✔ pyproject              presente
  ✔ tests                  78 ficheros de test

Verificación
  ✔ pytest                 926 passed in 574.40s (0:09:34)
━━ ENTORNO LISTO ━━  0 aviso(s)
Puedes trabajar. Siguiente paso: lee harness/progress/current.md y elige la primera feature pendiente.
```

## Qué falta

- Nada por mi parte. No marqué la feature como `done` ni commitee: eso es del líder, tras el reviewer.
- Aviso al líder: `harness/featureslist.json` y `harness/progress/current.md` ya venían modificados en el árbol antes de mi trabajo; no los toqué.
