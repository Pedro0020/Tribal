# implementer · PAPER-007

- **Fecha:** 2026-11-23
- **Veredicto:** ok

## Qué cambié

- `tribal/agents/instinto.py`: `_referente_mayoritario` sustituye a `_vecino_con_mas_energia`. El conformista copia el parche que recuerda la mayoría de sus vecinos, no al que más energía tiene; si hay memorias fiables, la mayoría se calcula solo entre ellas y solo cuando ninguna es útil puede emerger el bloqueo conformista. Docstrings de `_buscar_comida` y `_referente_mayoritario` actualizados.
- `tribal/sim.py`: contador `exploraciones` (acciones con `explora=True`), persistido con `.get`, y `resumen()["conformidad"]` con las tres medidas separadas (`copia_social`, `experimentacion_individual`, `cambio_ambiental`) más `obsoletas_no_superan_experimentacion` (`null` si no hubo ninguna de las dos).
- `tests/test_conformidad_morgan.py`: 6 tests (metadatos, frecuencia vs prestigio, empate 2-2 determinista, tres medidas del resumen, rama `None` sin denominador, bloqueo conformista bajo cambio temporal).
- `tests/test_cli_run.py`: añadida la clave `conformidad` al conjunto esperado.
- `tests/test_transmision_fidelidad.py`: cifras ancladas de `ensenanza`/`fabricar` actualizadas porque el cambio de conducta altera a quién enseña; el canal no cambia.
- `docs/papers/manifest.json`: `metadata_verificados` y `veredicto_conformidad` de `morgan-2022`.
- `vault/01_PROYECTO/veredicto-morgan-2022.md`: veredicto completo, cómo encaja, números y límites.
- `README.md`: la copia por mayoría, el filtro de memorias fiables y la sección de `resumen()["conformidad"]`.

## Criterios de aceptación

1. **Metadatos verificados antes de citar.** `uv run pytest -q tests/test_conformidad_morgan.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita` lee `docs/papers/md/morgan-2022.md` L1-5 (título), L7-8 (autores), L16/L22-23 (2022, Proc. R. Soc. B 289: 20221614) y L25 (DOI 10.1098/rspb.2022.1614), y comprueba `metadata_verificados` del manifiesto.
2. **Tres medidas separadas.** `uv run pytest -q tests/test_conformidad_morgan.py::test_el_resumen_publica_copia_social_experimentacion_y_cambio_ambiental`; `resumen()["conformidad"]` publica `copia_social` (eventos/utiles/obsoletas), `experimentacion_individual` (intentos/exploraciones/descubrimientos/total) y `cambio_ambiental` (temporal/espacial/ticks/migraciones).
3. **Bloqueo conformista bajo cambio temporal.** `uv run pytest -q tests/test_conformidad_morgan.py::test_bajo_cambio_temporal_la_copia_obsoleta_puede_superar_a_la_experimentacion`: escenario con 4 conformistas copiando un parche vacío y 1 divergente explorando; resultado observado 4 copias obsoletas frente a 1 exploración (`obsoletas_no_superan_experimentacion=false`). Es la demostración del paper y se publica sin invertirla. En la corrida temporal de 1200 ticks con semilla 42 el resultado es 0 obsoletas frente a 16 experimentos (`true`).
4. **Si no encaja.** No aplica: el veredicto es `encaja`; el PDF sigue en `docs/papers/pdf/morgan-2022.pdf` y no se movió a `descartados/`.
5. **Veredicto en vault y manifiesto.** `vault/01_PROYECTO/veredicto-morgan-2022.md` y `docs/papers/manifest.json` (`veredicto_conformidad`), comprobado por el test de metadatos.
6. **Suite y puerta.** `uv run pytest -q` y `uv run python -m agents --json run harness gate` (salidas abajo).

### Ronda 1: bloqueante del reviewer

`tests/test_conformidad_morgan.py::test_sin_copias_ni_experimentos_la_comparacion_no_se_inventa` ejecuta `run(40, 42, headless=True)` y exige `eventos == 0`, `total == 0` y `obsoletas_no_superan_experimentacion is None`.

Mutación comprobada: se sustituyó la rama `None` por `copias_obsoletas <= experimentos`; el test cayó con `assert True is None`. Restaurada la rama, vuelve a verde. También se añadió el test determinista del empate 2-2: con un vecino de 95 de energía devuelve el id 4 las 5 repeticiones.

## Evidencia

```
$ uv run pytest -q
1199 passed, 15 skipped in 490.14s (0:08:10)
```

```
$ uv run ruff format --check tribal tests
109 files already formatted
$ uv run ruff check tribal tests
All checks passed!
$ uv run mypy tribal
Success: no issues found in 54 source files
```

```
$ uv run python -m agents --json run harness gate
"success": true,
```

```
$ uv run pytest -q tests/test_conformidad_morgan.py
6 passed in 1.72s
```

Mutación de la rama `None`:

```
$ uv run pytest -q tests/test_conformidad_morgan.py::test_sin_copias_ni_experimentos_la_comparacion_no_se_inventa
>       assert conformidad["obsoletas_no_superan_experimentacion"] is None
E       assert True is None
1 failed
```

## Qué falta

- `CONFORMIDAD` puede apoyarse en esto y ampliarlo: aquí la conformidad copia memoria de parches; falta extenderla a los rasgos culturales y medir la difusión de una innovación bloqueada.
- No se commitea nada: el cierre y `git commit_feature` son del líder.
