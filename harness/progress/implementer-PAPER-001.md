# implementer · PAPER-001

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié

Cierre de los dos huecos de test señalados por el reviewer. No se toca diseño, contadores ni código de producto: solo `tests/test_transmision_fidelidad.py`.

- `tests/test_transmision_fidelidad.py` — añadidos los helpers `_individuo`/`_mundo` (mismo molde que `test_transmision.py`) y dos tests:
  - `test_ensenar_sin_lenguaje_deja_la_perdida_anotada`: `ensenar(..., lenguaje=False)` devuelve `False`, el aprendiz **no** aprende `cazar`, y el registro queda con exactamente 1 evento `ensenanza/perdido` (canal `{integro:0, degradado:0, perdido:1}`) con `rasgo`, emisor, receptor y tick comprobados.
  - `test_la_imitacion_que_no_prende_deja_la_perdida_anotada`: `_imitar` con un observador a 2 tiles (probabilidad 0.2) y `random.Random(0)` (primera tirada 0.844) deja 1 evento `imitacion/perdido`, sin que el observador aprenda.

## Criterios de aceptación (recordatorio de PAPER-001)

1. **Metadatos verificados** — copia `docs/papers/md/lewis-laland-2012.md` L1-10: título, Lewis y Laland, 2012, doi:10.1098/rstb.2012.0119; en `manifest.json`.
2. **Fidelidad y pérdida por evento separando canales** — `canales.ensenanza` / `canales.imitacion` con `integro/degradado/perdido`, `eventos`, `fidelidad` y `perdida`; cubierto por los tests de registro y por los dos tests nuevos de las ramas `perdido`.
3. **Invención / modificación / combinación con genealogía** — `clase_creativa` + `Grafo.genealogia()` con `padres` de cada combinación.
4. **Pérdida y supervivencia ancladas a semilla** — `seed=1, crisis=True`, 900 ticks: enseñanza `3 íntegros / 2 perdidos` (fidelidad 0.6); imitación con `degradado > 0`; misma semilla → mismo bloque `transmision`; linaje sobrevive a guardar/reanudar.
5. **PDF a descartados si no encaja** — no aplica: el paper encaja.
6. **Veredicto en vault y manifiesto** — `vault/01_PROYECTO/veredicto-lewis-laland-2012.md` y `manifest.json`.
7. **Suite en verde y gate** — `uv run pytest -q` → `1169 passed, 15 skipped`; gate medido antes de estos tests con `success=True`; los dos tests nuevos no cambian el estado de la puerta (los cubre la misma suite).

## Evidencia

```
$ uv run pytest tests/test_transmision_fidelidad.py -q
........                                                                 [100%]
8 passed in 3.11s
```

```
$ uv run pytest -q
........................................................................ [  6%]
... (17 líneas de progreso) ...
...............................                                          [100%]
1169 passed, 15 skipped in 438.61s (0:07:18)
```

```
$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
104 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 104 source files
```

**Validación de mutación** (el reviewer pedía que los tests muerdan):

```
# Mutado: `if not lenguaje: return False` sin `_anotar`
FAILED tests/test_transmision_fidelidad.py::test_ensenar_sin_lenguaje_deja_la_perdida_anotada
1 failed in 0.40s

# Mutado: el fallo de `_imitar` se anota como "integro"
FAILED tests/test_transmision_fidelidad.py::test_la_imitacion_que_no_prende_deja_la_perdida_anotada
1 failed in 0.39s
```

Las dos mutaciones se revirtieron restaurando la copia de `tribal/core/acciones.py`; el fichero quedó con el mismo diff de antes (`112` líneas cambiadas en `git diff --stat`) y los 8 tests vuelven a pasar.

## Qué falta

- El canal de imitación de **habilidad** (`_imitar`) sigue produciendo pocos eventos en partidas normales (solo cuando alguien con la habilidad come del recurso que mejora); el nuevo test cubre la rama `perdido` de forma determinista, no su frecuencia en una corrida.
- La enseñanza solo se activa con `--crisis` (sin combinaciones no hay habilidades que enseñar).
- No se miden longevidad de linaje ni utilidad del rasgo (tabla 1 del paper): fuera de PAPER-001.
- No se copia el umbral de pérdida 0.5 del paper como parámetro del motor.
- Sin commit y sin tocar `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni el backlog/progreso a mano.
