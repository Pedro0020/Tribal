# implementer · ART-CAMPO — Orillas Wang y árboles del bosque

## Qué cambié

- `tribal/ui/assets.py`: `_TILE_WANG` (máscara Wang → celda de la rejilla 4×4, derivada de los `bounding_box` de `raw/tilesets/*.json`, idénticos en las 7 hojas) y `tile_wang(hoja, mascara)`; `limpiar_cache()` la incluye.
- `tribal/ui/render.py`: `_mascara` (bit0 SE, bit1 SO, bit2 NE, bit3 NO; esquina `upper` si lo son sus dos lados), `_vecino` (fuera del mapa = el propio tile), `_wang` (hoja y máscara por N/S/E/O), `_tile_vecino` (kit → `_tile` procedural), `_dibujar_bosque` (acacia cada `(x*31+y*17)%3==0`, sin azar) y `_arbol` (árbol procedural si falta el prop).
- `tests/test_render.py`: test de 4 máscaras → 4 celdas y casos sobre un mundo real; test de bosque determinista (dos frames byte a byte) y fallback sin `acacia.png`; el test sin kit comprueba además `_tile_vecino`.

## Criterios de aceptación

1. **Tileset 4×4 por N/S/E/O, determinista** — `python -m pytest tests/test_render.py::test_mascara_wang_elige_el_tile_por_los_vecinos`: `_mascara` da `0, 4, 5, 15` y las celdas `(2,1),(2,0),(3,2),(0,3)` coinciden con el `wang_N`/`bounding_box` real del JSON; `_wang` sobre una columna de agua da `("agua-hierba", 0)`, `10` y `5` en tres celdas.
2. **Bosque con acacia determinista** — `test_bosque_dibuja_acacia_determinista_y_cae_al_arbol` compara dos frames del mismo mundo y son idénticos (`pygame.image.tobytes`).
3. **Fallback sin tileset/prop** — `test_sin_kit_cae_al_procedural_sin_reventar` (KIT inexistente) y el test de bosque con `assets.prop` → `None`: ambos dibujan sin excepción; `_arbol` lleva `_TRONCO`.
4. **Tests de vecinos y fallback** — los tres tests anteriores en `tests/test_render.py`.
5. **Suite y gate** — ver Evidencia: todo verde salvo un fallo **preexistente** de versión en README (ver «Qué falta»).

## Evidencia

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/ tools/
149 files already formatted

$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 149 source files

$ uv run pytest tests/test_render.py tests/test_motor.py tests/test_embeddings.py -q
31 passed in 5.55s

$ uv run pytest -q
FAILED tests/test_config_sync.py::test_las_cuatro_fuentes_de_version_coinciden
1 failed, 1531 passed, 16 skipped in 755.53s (0:12:35)

$ bash ./init.sh        (Git bash; make no existe en este Windows)
  ✔ python / uv / venv / arnés / backlog / proyecto
  ✘ pytest  FAILED tests/test_config_sync.py::test_las_cuatro_fuentes_de_version_coinciden
       AssertionError: ejemplo '# tribal X' del README (0.1.88) != pyproject.toml (0.1.89)
  1 failed, 866 passed in 660.26s (0:11:00)
  ━━ ENTORNO BLOQUEADO ━━
```

Nota de entorno: el worktree no traía `docs/papers/` (está en `.git/info/exclude`, no versionado), y 24 tests de papers fallaban por `FileNotFoundError`. Copié `docs/papers/` desde el checkout principal (sin efecto en `git status`); con eso esos 24 pasan (80 passed en los 6 ficheros que fallaban).

## Qué falta

- `./init.sh` sigue en rojo por **un fallo preexistente ajeno a esta feature**: `tests/test_config_sync.py` compara el README (`# tribal 0.1.88`, línea 96) con `pyproject.toml` (`0.1.89`); el desajuste está en el commit `4467df0` y el arreglo de una línea existe **sin commitear** en el checkout principal. No toqué `README.md` (regla de la feature: se consolida al mergear); el líder debe traerlo al mergear o commitearlo antes del gate.
- `README.md` sin actualizar a propósito. Detalle de uso: el render elige el tile Wang por los vecinos N/S/E/O (esquina `upper` si lo son sus dos lados) en las hojas `agua-hierba` y `hierba-bosque`, y pinta `props/acacia.png` en un tercio de las celdas de bosque con `(x*31+y*17)%3==0`; sin kit cae al dibujo procedural de siempre (tiles y `_arbol`).
