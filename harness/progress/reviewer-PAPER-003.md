# reviewer · PAPER-003

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

# reviewer · PAPER-003 (ronda 2)

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

## Puerta (ejecutada en esta sesión)

- `uv run python -m agents --json run harness gate` → `success: true`,
  `ENTORNO LISTO`, 14 checks `ok`, `pytest | 588 passed in 374.02s`.
- `uv run pytest -q` → `1181 passed, 15 skipped in 455.66s` (suite completa:
  `tests/` + `agents/tests`).
- `uv run ruff check tribal tests` → `All checks passed!`.
- `uv run ruff format --check tribal tests` → `106 files already formatted`.
- `uv run mypy tribal/ tests/` → `Success: no issues found in 106 source files`.
- `secrets scan` → 13 hallazgos, todos fixtures preexistentes de
  `agents/tests/`; ninguno en el diff.
- `doctor checkup` → 7/7.

## Criterios (ronda 2)

1. **Sin copias, `None` en vez de `0.0` — CUMPLIDO.** Tabla reproducida por mí
   con `run(...)`, no leída del informe:

   ```
   régimen  | migr | copias | utiles | fiabilidad | exp_media | divergentes | S
   calma    |   0  |    0   |   0    |   None     |   None    |   3/19      | +0.0158
   temporal |   0  |    0   |   0    |   None     |   None    |   3/17      | +0.0003
   espacial |   3  |    4   |   3    |   0.75     | 208.0     |   5/20      | +0.0142
   ambas    |   6  |  135   |  14    |   0.104    |  37.23    |   5/18      | +0.0213
   ```

   `tasa_tras_migracion` es `None` en calma/temporal (0 ticks tras migración) y
   `0.0164`/`0.1406` en espacial/ambas. `tasa_fuera_migracion` es `0.0` en
   calma/temporal porque hay 1200 ticks fuera de la ventana y 0 copias: hay
   denominador, así que el 0.0 es un cero medido, no un dato ausente.

2. **El test nuevo cae si vuelve el `0.0` — CUMPLIDO.** Muté cada guardia por
   separado en `tribal/culture/social.py` / `tribal/sim.py`:
   - `fiabilidad` a `0.0` sin copias → falla
     `test_sin_copias_la_fiabilidad_no_se_publica_como_cero`
     (`assert 0.0 is None`).
   - `experiencia_media_demostrador` a `0.0` sin copias → falla el mismo test
     (`assert 0.0 is None`).
   - `tasa_tras_migracion` a `0.0` sin ticks → falla el mismo test
     (`assert 0.0 is None`).
   Restaurados `social.py` (SHA-256 `C4CF75...95CAB`) y `sim.py`
   (`C29DAC...F2822`); vuelven a coincidir con los hashes previos.

3. **Líneas de metadatos exactas — CUMPLIDO.** Leí la copia:
   `docs/papers/md/deffner-2020.md` → L32 “Dynamic social learning in”, L33
   “temporally and spatially”, L34 “variable environments”; L36 los tres
   autores; L9 `https://doi.org/10.1098/rsos.200734`. El test ya no solo busca
   substrings: indexa `lineas[31]`, `lineas[32]`, `lineas[33]`, `lineas[35]` y
   `lineas[8]`, y exige que la `fuente` del manifiesto mencione L32-34/L36/L9.
   Lo comprobé mutando la copia (una línea en blanco al principio): el test cae
   (`assert 'Dynamic social learning in' in ''`); restaurada la copia, vuelve a
   pasar. El veredicto y el manifiesto ya citan L32-34, L36, L9 y L5-8
   (año/revista); los valores siguen coincidiendo con el PDF (verificado en la
   ronda 1 con pdfminer, página 1).

4. **Números y resto del trabajo intactos — CUMPLIDO.** La tabla conserva
   migraciones, copias, fiabilidad, experiencia, divergentes y S. El fichero
   `tests/test_crisis_espacial_temporal.py` pasa entero (10 tests), incluidas la
   separación temporal/espacial y la no imposición del signo de la divergencia.
   Comparé el `tribal/sim.py` actual con el de la ronda 1: el único cambio son
   las dos expresiones de `tasa_*` (de `0.0` a `None`); el mecanismo de las dos
   crisis no se tocó. `tests/test_divergencia.py` y `tests/test_divergencia_calma.py`
   siguen sin modificarse y pasan. La config por defecto no cambia: los dos ejes
   nuevos siguen a `true` y `crisis` sigue siendo el interruptor general.

5. **Gate y suite — CUMPLIDO.** Evidencia arriba: gate `success: true` (588) y
   suite completa `1181 passed, 15 skipped`.

## Bloqueantes

Ninguno.

## No bloqueante

1. **README, doble punto.** El párrafo nuevo termina en
   ``(`vault/01_PROYECTO/veredicto-deffner-2020.md`)..``; sobra un punto.
   Cosmético.
2. **`RegistroSocial.fiabilidad()` sigue devolviendo `0.0` sin copias.** La
   publicación (`a_json` → `resumen()["social"]`) es `None`, que es lo que pide
   el criterio, pero un llamador directo del helper vería `0.0`. Si se quiere
   cerrar del todo, que el helper devuelva `None` o se marque como interno.
3. **La rama `tasa_fuera_migracion is None` no tiene test directo.** El código
   la implementa (`if ticks_fuera else None`), pero el test nuevo solo cubre
   `tasa_tras_migracion`; en calma/temporal hay ticks fuera y el 0.0 es válido.
   Un test corto con toda la partida dentro de la ventana la fijaría.
4. **`test_tras_migrar_sube_el_uso_de_informacion_social` compara con
   `tasa_fuera_migracion` sin guardar `None`.** En el escenario actual es 0.0 y
   pasa; en otro régimen sin ticks fuera daría `TypeError` en vez de un fallo
   legible. No afecta a esta feature.
5. **Olores preexistentes.** `review_package` sigue marcando funciones largas
   (`step`, `resumen`, `_aplicar_contadores`, `build_parser`) y `secrets scan`
   los 13 fixtures de `agents/tests`; nada nuevo del diff.
