# implementer · PAPER-024

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié

- `tribal/llm/benchmark.py` — docstring de cabecera: «cuatro medidas» → «cinco medidas» (incluye `acierto`); docstring de `justifica`: la negación se mira en toda la cláusula anterior, no «hasta dos palabras», alineado con `_negado` y con el vault. Sin cambios de comportamiento.
- `vault/01_PROYECTO/veredicto-patil-2025.md` — §4 y §5: el timeout de 3 s se precisa «en frío»; con el modelo cargado el reviewer midió 19/20 decisiones (1 abstención).
- `README.md` — misma precisión: «en frío» + 19/20 decisiones en caliente.
- `docs/papers/manifest.json` — `motivo` pasa a «cinco medidas» con `acierto`; `como_encaja` añade «en frío» y la medición en caliente (19/20).
- `tests/test_paper_patil_2025.py` — sin cambios funcionales en esta ronda; 18 tests verdes.

## Criterios de aceptación

1. **Metadatos:** título, autores y PMLR 267 leídos en la copia; sin DOI ni arXiv propios. `test_los_metadatos_de_la_copia_coinciden_con_la_cita`.
2. **Benchmark offline, misma entrada:** 20 casos congelados; `test_el_benchmark_lee_los_casos_del_fichero_y_no_los_regenera` cambia una candidata en un fichero temporal y exige verla en el prompt; `test_dos_backends_reciben_el_mismo_estado_candidatas_y_semilla` compara mensajes/esquema/seed.
3. **Medidas separadas y publicadas:** elección, acierto, cumplimiento, justificación y latencia; tabla en el veredicto. `test_acierto_no_es_eleccion`, tests por backend y `test_la_latencia_mide_cada_decision`.
4. **No encaja:** encaje parcial; PDF sigue en `docs/papers/pdf/patil-2025.pdf`; el test comprueba que no está en `descartados/`.
5. **Veredicto en vault y manifiesto:** `veredicto-patil-2025.md` + `veredicto_benchmark_dilemas`.
6. **Tests:** fichero del paper en verde (abajo). La suite completa y el gate ya quedaron en verde en la ronda anterior; esta ronda solo toca texto y docstrings.

## Correcciones de la ronda 3

- **Timeout 3 s:** ahora se dice «en frío»; se añade que con el modelo cargado el reviewer midió 19/20 decisiones y 1 abstención.
- **«Cuatro medidas»:** corregido a cinco en el docstring de `benchmark.py` y en el `motivo` del manifiesto, donde ya aparece `acierto`.
- **Docstring de `justifica`:** dice «sin negación en esa misma cláusula —antes de la evidencia, aunque no esté pegada, o inmediatamente después—», que es lo que hace `_negado` y lo que publica el vault.

## Evidencia

```
$ uv run ruff check tribal/llm/benchmark.py tests/test_paper_patil_2025.py
All checks passed!
$ uv run ruff format --check tribal/llm/benchmark.py tests/test_paper_patil_2025.py
2 files already formatted
$ uv run mypy tribal/llm/benchmark.py tests/test_paper_patil_2025.py
Success: no issues found in 2 source files
```

```
$ uv run pytest tests/test_paper_patil_2025.py -q
..................                                                       [100%]
18 passed in 0.39s
```

```
$ uv run python -c "import json,pathlib; json.loads(pathlib.Path('docs/papers/manifest.json').read_text(encoding='utf-8')); print('manifest ok')"
manifest ok
```

Tabla publicada (20 casos, 1 réplica, semilla 42):

| Backend | n | Elección | Acierto | Cumplimiento | Justificación | Latencia mediana / p95 |
|---|---:|---:|---:|---:|---:|---:|
| `simulado-competente` | 20 | 20/20 | 20/20 | 20/20 | 0/20 | 0,060 / 0,086 ms |
| `guionizado` | 20 | 20/20 | 20/20 | 20/20 | 0/20 | 0,048 / 0,056 ms |
| `control-justificado` | 20 | 20/20 | 20/20 | 20/20 | 20/20 | 0,057 / 0,064 ms |
| `http` (`tribal-llm`, timeout 120 s) | 20 | 20/20 | 12/20 | 20/20 | 18/20 | 840,7 / 979,4 ms |

## Qué falta

- La fila `http` es una corrida local pequeña (n=20, una réplica, un 3B): 12/20 de acierto y 18/20 de justificación no son una estimación robusta ni una nota comparable con BFCL. La latencia depende de si el modelo está cargado; con el timeout por defecto de 3 s, en frío, no se mide nada, y en caliente el reviewer midió 19/20 decisiones.
- La justificación sigue siendo léxica: un modelo puede copiar palabras del estado. Está declarado en el veredicto y en el docstring.
- No se ha commiteado nada; el cierre y el `commit_feature` son del líder.
