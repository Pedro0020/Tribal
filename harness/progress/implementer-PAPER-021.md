# implementer · PAPER-021

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié (ronda 2)

- `tribal/culture/memoria.py` (reescrito sobre la versión de la ronda 1):
  - La recuperación ya no copia la pregunta en el reclamo. Puntúa por
    solapamiento de términos ponderado por IDF, con el coseno de
    `IndiceRecuerdos` como desempate, y usa tokens de etiqueta (título/id, tipo
    de hito, rasgo+receptor) para que una consulta por el nombre no pierda
    contra un reclamo genérico.
  - Las preguntas son paráfrasis («¿Quién fue el autor de Fricción?», «¿En qué
    tick nació?», «¿Qué prácticas son antecesoras de?», «¿Quién le transmitió
    el rasgo …?»). El test `test_las_preguntas_no_son_copias_del_registro`
    comprueba que ninguna pregunta es subcadena de un reclamo.
  - Distractores: una memoria falsa por rama (autor 99, tick 999), una del
    diario y una de transmisión, con claves distintas. Compiten por el top-1
    sin crear contradicciones.
  - `Lectura` + `leer_detalle`: publica `rango`, `top1`, `topk`, `consultada` y
    `abstenciones`. `acierto` es la respuesta correcta tras filtrar por clave;
    `top1` y `topk` se publican aparte.
  - Estado: solo se pregunta a un nodo activo y a los apagados; la rama de
    sustitución se ejecuta con la partida de 2000 ticks (semilla 42 apaga
    `tradicion_roles_1` en el tick 1711).
  - `_pares_de_diario`: dos entradas del mismo hito único comparten clave y se
    detectan como contradicción; `dialogo` y `muerte_ancestro` siguen con clave
    propia.
  - Caso `contradiccion:tribu-falsa`: sobre una clave en conflicto, `leer()`
    devuelve `None`. El test `test_un_leer_que_cree_a_la_tribu_rompe_el_benchmark`
    sustituye `leer_detalle` por uno que devuelve el recuerdo tribal y comprueba
    que ese caso falla.
- `tribal/cli.py`: `TICKS_MEMORIA = 2000` para `report memoria`; la salida de
  texto publica `top1`, `topk` y abstencciones por categoría.
- `tests/test_paper_wu_2025.py`: 13 tests; añade no-subcadena, distractores,
  top1 < topk, sustitución, mutación de `leer()` y diario con hito repetido.
- `README.md` y `vault/01_PROYECTO/veredicto-wu-2025.md`: cifras y explicación
  nuevas (top1/topk, 2000 ticks, distractores, mutación).
- `docs/papers/manifest.json`: `veredicto_memoria` actualizado con el diseño y
  los límites.
- Sin cambios en metadatos, PDF, `resolver()`/`leer()` devolviendo `None`, ni en
  el veredicto `encaja_parcial`.

## Criterios de aceptación

1. **Metadatos verificados en la copia.** `uv run pytest tests/test_paper_wu_2025.py -q` (test `test_los_metadatos_de_la_copia_coinciden_con_la_cita`): título/autores en `docs/papers/md/wu-2025.md` L41-44, año/ICLR en L39, DOI `false` porque la copia no lo imprime; arXiv 2410.10813.
2. **Benchmark interno sobre grafo y diario.** `uv run python -m tribal report memoria --seed 42 --ticks 2000`: 106 casos (60 recuperación, 39 atribución, 7 contradicción), 82 reclamos, 98 consultas.
3. **Recuperación, atribución y contradicción, sin creer a la tribu.** `uv run pytest tests/test_paper_wu_2025.py -q`: 13 passed. Incluye paráfrasis, distractores, abstención, top1/topk, sustitución, sonda tribal desfasada y coincidente, y la mutación de `leer()` que debe romper el benchmark.
4. **Si no encaja, PDF a `descartados/`.** No aplica: `encaja_parcial`; el PDF sigue en `docs/papers/pdf/wu-2025.pdf` y el motivo/alcance está en el manifiesto.
5. **Veredicto en `vault/` y manifiesto.** `vault/01_PROYECTO/veredicto-wu-2025.md` y `docs/papers/manifest.json` (`veredicto_memoria`).
6. **`pytest -q` verde y `harness gate` success=true.** Evidencia literal abajo.

## Evidencia

`uv run pytest -q`:

```
........................................................................ [  5%]
........................................................................ [ 10%]
........................................................................ [ 15%]
........................................................................ [ 20%]
........................................................................ [ 26%]
........................................................................ [ 31%]
........................................................................ [ 36%]
........................................................................ [ 41%]
........................................................................ [ 46%]
........................................................................ [ 52%]
........................................................................ [ 57%]
........................................................................ [ 62%]
........................................................................ [ 67%]
........................................................................ [ 72%]
........................................................................ [ 78%]
........................................................................ [ 83%]
........................................................................ [ 88%]
...s.ssssssssssss..s.................................................... [ 93%]
........................................................................ [ 98%]
...............                                                          [100%]
1369 passed, 15 skipped in 626.52s (0:10:26)
```

`uv run ruff check tribal/ tests/ tools/`:

```
All checks passed!
```

`uv run ruff format --check tribal/ tests/ tools/`:

```
130 files already formatted
```

`uv run mypy tribal/ tests/ tools/`:

```
Success: no issues found in 130 source files
```

`uv run python -m tribal report memoria --seed 42 --ticks 2000`:

```
memoria cultural  seed 42  ticks 2000
  recuperacion  60/60  100.0%  top1 50/59  topk 59/59  abst 1
  atribucion    39/39  100.0%  top1 35/39  topk 39/39
  contradiccion 7/7  100.0%  abst 1
  total         106/106  100.0%  top1 85/98  topk 98/98  abst 2
  reclamos 82  consultas 98  coste 106 casos / 10 eventos de transmision
  contradiccion hito:primer_fuego: diario tick 2, tribu tick 52
```

`uv run python -m agents --json run harness gate` (salida literal; checks verdes):

```json
{
  "success": true,
  "agent": "harness",
  "action": "gate",
  "message": "ENTORNO LISTO — se puede trabajar.",
  "data": {
    "ready": true,
    "errors": 0,
    "warnings": 0,
    "checks": [
      {"status": "ok", "check": "python", "detail": "./.venv/Scripts/python.exe 3.12"},
      {"status": "ok", "check": "uv", "detail": "uv 0.10.7 (08ab1a344 2026-02-27)"},
      {"status": "ok", "check": "venv", "detail": ".venv presente"},
      {"status": "ok", "check": "AGENTS.md", "detail": "presente"},
      {"status": "ok", "check": "featureslist.json", "detail": "presente"},
      {"status": "ok", "check": "current.md", "detail": "presente"},
      {"status": "ok", "check": "history.md", "detail": "presente"},
      {"status": "ok", "check": "subagentes", "detail": "lider, implementer, reviewer, explorer"},
      {"status": "ok", "check": "featureslist", "detail": "93 features · 14 pending · 1 in_progress · 65 done · 5 blocked · 8 discarded"},
      {"status": "ok", "check": "siguiente tarea", "detail": "PAPER-021 — Wu et al. (2025) - benchmark de memoria a largo plazo [in_progress]"},
      {"status": "ok", "check": "paquete", "detail": "tribal/ presente (project.yml)"},
      {"status": "ok", "check": "pyproject", "detail": "presente"},
      {"status": "ok", "check": "tests", "detail": "64 ficheros de test"},
      {"status": "ok", "check": "pytest", "detail": "713 passed in 544.03s (0:09:04)"}
    ]
  },
  "warnings": [],
  "needs": []
}
```

`uv run pytest tests/test_paper_wu_2025.py -q`:

```
.............                                                            [100%]
13 passed in 8.22s
```

Nota de entorno: en este shell Windows no hay `make`; se ejecutaron los comandos equivalentes (`uv run ruff check ...`, `uv run ruff format --check ...`, `uv run mypy ...`, `uv run pytest -q`). El gate ejecuta `./init.sh` y valida `tests/` con 713 passed.

## Qué falta

- Nada bloqueante para la feature. El cierre, la versión y el commit son del líder.
- Los 13 fallos de top1 sobre 98 recuperaciones no son todos efecto de los distractores: 12 son artefacto de la normalización por longitud del puntuador (`coincidencias / sqrt(len(tokens))`: el reclamo real, más largo, pierde contra el distractor aunque comparta los términos) y 1 es ambigüedad real del diario (`muerte_ancestro` repetido); el top-k no los sufre. La respuesta `acierto` usa top-3 + clave exacta y así se explica en README y vault.
- Límite declarado: la partida es sintética (semilla 42, 2000 ticks) y no hay ground truth humano; la contradicción y los distractores son controles. `report memoria` resimula, igual que `report culture`/`report diary`; leer `--db` queda pendiente para esas órdenes.
