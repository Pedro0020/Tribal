# implementer · PAPER-025

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié (ronda 2)

- `tribal/llm/replay.py`: **canal lateral de errores**. `Tape` gana `error` y
  `_anotar()`; el transporte del tape guarda el primer `TapeDesalineada` /
  `TapeAgotada` (también el que lanza el fallback) y sigue devolviendo lo que
  `ClienteLLM` espera. `reproducir()` relanza `tape.error` **antes** de comparar
  el resumen, así el llamador recibe el tipo real y no un `degradado` convertido
  en `ReproduccionDivergente`.
- `tribal/llm/replay.py`: `reproducir()` compara `meta["motor"]` con
  `__version__` y publica `motor_original` + `advertencias` si cambió; no falla
  (una subida de versión no invalida el tape por sí sola, pero no se silencia).
- `tribal/llm/replay.py`: corregido el docstring de `hash_prompt`: el orden de
  los mensajes **sí** importa; el hash solo ignora el orden de las claves de
  cada objeto.
- `tribal/cli.py`: `replay reproducir` imprime las `advertencias` por stderr.
- `tests/test_paper_baltes_2026.py`: **4 tests de integración nuevos** (hash
  alterado, tape cortado, entradas de sobra, versión distinta) y el test de
  transporte renombrado a unidad; total 14.
- `README.md`, `vault/01_PROYECTO/veredicto-baltes-2026.md` y
  `docs/papers/manifest.json`: documentan la propagación tipada y el aviso de
  versión.
- No cambian el formato del tape, las 12 piezas por decisión, las tasas de
  tamaño, el techo de 1000 decisiones ni `hash_resumen`.

## Criterios de aceptación

1. **Metadatos verificados en la copia.** Título (L6-7), 22 autores (L9-15),
   DOI `10.1007/s10664-026-10922-3` (L4) y año 2026 (L17-18). El volumen impreso
   es 2027 y `anio_copia` lo declara.
   `uv run pytest tests/test_paper_baltes_2026.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita -q` → 1 passed.

2. **Paquete con modelo, hash, prompt, candidatas, esquema, trazas, respuestas
   y versión del motor.** 12 campos por decisión; el ejemplo real de
   `baltes-2026-600/tape.jsonl` sigue igual:
   `n`, `canal`, `modelo`, `motor`, `hash_prompt`, `traza`, `prompt`,
   `candidatas`, `esquema`, `respuesta_cruda`, `respuesta_validada` y `estado`.
   Tamaños publicados: 94.297 B / 20 decisiones (471.485 por 100, stub 300),
   2.801.489 B / 668 decisiones (419.385 por 100, stub 600) y 106.915 B / 20
   decisiones (534.575 por 100, `tribal-llm` real). Techo 1000; truncado se
   declara y no se reproduce.
   `uv run pytest tests/test_paper_baltes_2026.py -k "tape_guarda or paquete_tiene" -q` → 2 passed.

3. **La decision tape reproduce sin volver a consultar al LLM, con errores
   tipados.** El transporte LLM cableado como fallback recibe 0 llamadas; el
   tape se consume entero y el `hash_resumen` coincide. Los errores ya no se
   pierden en el `degradado` de `ClienteLLM`.

4. **Si no encaja: PDF a `descartados/`.** Encaja como contrato de reporte; el
   PDF sigue en `docs/papers/pdf/baltes-2026.pdf` y no existe
   `docs/papers/descartados/baltes-2026.pdf` (test).

5. **Veredicto en `vault/` y manifiesto.** `manifest.json` publica
   `veredicto_paquete_reproduccion` con `veredicto=encaja`, `motivo`,
   `como_encaja` y `no_sostiene`; el vault desarrolla el contrato, la
   reproducción, el tamaño y los límites.
   `uv run pytest tests/test_paper_baltes_2026.py::test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault -q` → 1 passed.

6. **`pytest -q` verde y `harness gate success=true`.**
   `1439 passed, 15 skipped in 638.21s` y gate `success: true` (783 passed).

## Errores tipados: qué test de integración cubre cada uno

| Error | Test de integración | Mutación del paquete |
|---|---|---|
| `TapeDesalineada` | `test_un_hash_alterado_se_relanza_como_tape_desalineada` | cambia `hash_prompt` de la primera línea de `tape.jsonl` |
| `TapeAgotada` | `test_un_tape_cortado_se_relanza_como_tape_agotada` | borra la última línea de `tape.jsonl` |
| `TapeIncompleta` | `test_un_tape_truncado_no_se_presenta_como_reproduccion` | graba con `maximo_decisiones=2` y `truncado=true` |
| `ReproduccionDivergente` (resumen) | `test_un_resumen_manipulado_no_se_publica_como_reproduccion` | cambia `hash_resumen` de `meta.json` |
| `ReproduccionDivergente` (sobran entradas) | `test_sobran_entradas_se_reporta_como_divergencia` | duplica la última línea de `tape.jsonl`; cubre el `if tape.restantes` que no tenía test |
| Aviso de versión | `test_la_version_del_motor_se_compara_y_avisa` | cambia `motor` de `meta.json`; exige `motor_original` y `advertencias` |

Comprobación manual sobre el paquete demo de 600 ticks (no solo sobre el
transporte):

```
hash    -> TapeDesalineada  ... petición 0 con otro prompt ...
cortado -> TapeAgotada      el tape no cubre esta petición: reproducir no vuelve a consultar al LLM
```

## Evidencia

Lint y tipos (equivalente a `make lint` / `make typecheck`; `make` no está
instalado en este Windows):

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
136 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 136 source files
```

Tests de la feature (14) y selección de integración:

```
$ uv run pytest tests/test_paper_baltes_2026.py -q
..............                                                           [100%]
14 passed in 4.79s

$ uv run pytest tests/test_paper_baltes_2026.py -v -k "desalineada or agotada or sobran or version or truncado or resumen_manipulado"
tests/test_paper_baltes_2026.py::test_un_hash_alterado_se_relanza_como_tape_desalineada PASSED
tests/test_paper_baltes_2026.py::test_un_tape_cortado_se_relanza_como_tape_agotada PASSED
tests/test_paper_baltes_2026.py::test_sobran_entradas_se_reporta_como_divergencia PASSED
tests/test_paper_baltes_2026.py::test_la_version_del_motor_se_compara_y_avisa PASSED
tests/test_paper_baltes_2026.py::test_un_tape_truncado_no_se_presenta_como_reproduccion PASSED
tests/test_paper_baltes_2026.py::test_un_resumen_manipulado_no_se_publica_como_reproduccion PASSED
6 passed, 8 deselected in 3.51s
```

Reproducción de los paquetes demo (sin LLM):

```
$ uv run python -m tribal replay reproducir --dir agents/workspace/replay/baltes-2026-600
reproducido baltes-2026-600  motor 0.1.70  decisiones 668/677 entradas  hash 315bf2998ad1  coincide True

$ uv run python -m tribal replay reproducir --dir agents/workspace/replay/baltes-2026-http-300
reproducido baltes-2026-http-300  motor 0.1.70  decisiones 20/28 entradas  hash da3643b4db2d  coincide True
```

Suite completa y gate:

```
$ uv run pytest -q
........................................................................ [ 99%]
.............                                                            [100%]
1439 passed, 15 skipped in 638.21s (0:10:38)
```

```
$ uv run python -m agents --json run harness gate
  "success": true,
  "warnings": [],
  "needs": [],
  "check": "pytest", "detail": "783 passed in 548.44s (0:09:08)"
```

## Qué falta

- Nada funcional. Se mantiene lo aprobado: 12 piezas por decisión, tasas de
  tamaño, techo, `hash_resumen` y reproducción con 0 llamadas al LLM.
- `make` no existe en este Windows; se ejecutaron sus comandos exactos y el gate
  del arnés (que corre `init.sh`).
- La corrida HTTP es una sola muestra de `tribal-llm` en esta máquina: procedencia
  y reproducción, no medida de calidad.
- No se ha reindexado el RAG (`make index-rag`); no es parte de esta feature.
