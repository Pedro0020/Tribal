# implementer · RAG-EVAL-WINDOWS

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# RAG-EVAL-WINDOWS — ronda 2 (hueco del recall)

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Qué cambié

- `agents/tests/test_rag_eval.py` — 4 tests nuevos que fijan `cubiertas`/`recall` de `_evaluar_caso` con `RagTool.search` monkeypatcheado (sin índice ni chromadb):
  - `test_el_recall_es_la_fraccion_de_esperadas_cubiertas` — 2 esperadas, el top-k trae 1 → `recall == 0.5`.
  - `test_el_recall_cuenta_una_fuente_con_barra_invertida` — fuente `agents\prompts\x.md` cubre `agents/prompts/x.md` → 0.5 de 2; sin normalizar daría 0.0.
  - `test_el_recall_casa_por_prefijo_de_directorio_con_y_sin_barra_final` — `harness\progress\history.md` cubre `harness/progress/` y `harness/progress` → 1.0 en ambos. Fija además `_normaliza("a/") == _normaliza("a")` porque `PurePosixPath(...).as_posix()` recorta la barra final.
  - `test_el_recall_casa_en_posix` — el caso POSIX del recall, que no existía (el test POSIX previo cubría `_acierta`, no `cubiertas`).
  - Helper `_caso_con_fuentes` + `from pathlib import Path`.
- `agents/evals/rag_eval.py` — **sin cambios netos**: solo se mutó y se restauró para la prueba de mutación (diff idéntico al de la ronda 1).
- Golden, índice, `top_k`, umbrales y los números (0.75 / 0.569 / 0.444) intactos.

## Prueba de mutación (el hueco que señaló el reviewer)

Mutación A — `cubiertas = sum(1 for e in esperadas if any(f.startswith(e) for f in fuentes))` (comparar sin normalizar):

```
FAILED agents/tests/test_rag_eval.py::test_el_recall_cuenta_una_fuente_con_barra_invertida
FAILED agents/tests/test_rag_eval.py::test_el_recall_casa_por_prefijo_de_directorio_con_y_sin_barra_final
2 failed, 19 passed in 1.40s
```

Mutación B — `cubiertas = len(esperadas)` (devolver siempre 1.0):

```
FAILED agents/tests/test_rag_eval.py::test_el_recall_es_la_fraccion_de_esperadas_cubiertas
FAILED agents/tests/test_rag_eval.py::test_el_recall_cuenta_una_fuente_con_barra_invertida
2 failed, 19 passed in 5.66s
```

Restaurada la línea original (`sum(1 for e in esperadas if _cubre(e, fuentes))`); `git diff agents/evals/rag_eval.py` vuelve a ser exactamente el de la ronda 1.

## Criterios de aceptación

1. **`cubiertas`/`recall` con test propio** — los 4 tests de arriba; con el código original `25 passed` (`test_rag_eval` + `test_rag_fuentes`).
2. **El test cae si se rompe `cubiertas`** — ambas mutaciones matan 2 tests cada una (salidas pegadas arriba).
3. **Caso POSIX del recall** — `test_el_recall_casa_en_posix`.

## Evidencia

Estado normal (sin mutar):

```
uv run pytest agents/tests/test_rag_eval.py agents/tests/test_rag_fuentes.py -q
25 passed in 1.26s
```

Lint y tipos (`make lint` / `make typecheck`, ejecutados como sus comandos, no hay `make` en PowerShell):

```
uv run ruff check tribal/ tests/ agents/ tools/      → All checks passed!
uv run ruff format --check tribal/ tests/ tools/     → 147 files already formatted
uv run mypy tribal/ tests/ tools/                    → Success: no issues found in 147 source files
```

Suite completa:

```
uv run pytest -q
4 failed, 1535 passed, 1 skipped in 647.57s (0:10:47)
FAILED agents/tests/test_rag_agent.py::TestIndexIntegration::test_borrar_un_fichero_lo_saca_del_indice
FAILED agents/tests/test_rag_agent.py::TestBusquedaHibrida::test_hibrido_encuentra_por_termino_literal
FAILED agents/tests/test_rag_agent.py::TestBusquedaHibrida::test_hybrid_false_sigue_funcionando
FAILED agents/tests/test_rag_agent.py::TestHarnessMemoryIsIndexed::test_index_recoge_progress_y_backlog
```

Los 4 fallos son los mismos preexistentes de HEAD ya documentados en la ronda 1 (`UnicodeDecodeError` UTF-8 sobre ficheros que esos tests escriben en cp1252); `1531 → 1535 passed` = los 4 tests nuevos.

Gate (`./init.sh`, Git Bash):

```
  ok pytest                 859 passed in 560.22s (0:09:20)
━━ ENTORNO LISTO ━━  0 aviso(s)
```

`ENTORNO LISTO` solo se imprime en la rama `ERRORS == 0`, que termina en `exit 0` (init.sh:311-319).

## Qué falta

- Nada de esta feature: el hueco del recall queda cerrado y las dos mutaciones lo demuestran.
- Siguen abiertas, ajenas a este cambio, las 3 consultas de calidad real del índice y `index_up_to_date: false` (sin reindexar, por restricción).
- Los 4 fallos de `agents/tests/test_rag_agent.py` son preexistentes (encoding cp1252/UTF-8 en Windows), fuera de `tests/` y del gate.
