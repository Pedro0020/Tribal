# implementer · RAG-SEARCH-FIX

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Qué cambié

- `agents/agents/rag_agent.py`: `warnings` siempre lista (nunca `None`) en `index_urls`, `_formatear`, `status` y `evaluate`.
- `agents/core/base_agent.py`: `run()` audita con `len(result.warnings or [])`, defensa ante agentes de terceros.
- `agents/tools/rag_tool.py`: `_documentos` descarta ficheros vacíos/blancos (mismo criterio que `index_project`, que no puede guardarlos); `status` deja de contarlos como «nuevos».
- `agents/tests/test_rag_agent.py`: 4 tests nuevos (2 de warnings, 2 del criterio de fuentes).

## Criterios de aceptación

1. `rag search` con resultados y cero avisos no revienta y `warnings == []`
   → `uv run pytest agents/tests/test_rag_agent.py::TestWarningsNuncaSonNone -v` (2 passed).
   Al revertir `warnings=avisos or None` en `_formatear`, el test falla.
2. `AgentResult(warnings=None)` por `BaseAgent.run` no revienta
   → mismo comando anterior, test `test_run_normaliza_warnings_none_de_un_agente`.
   Al revertir `len(result.warnings or [])`, `TypeError: object of type 'NoneType' has no len()` y falla.
3. `status` no cuenta un `__init__.py` vacío como nuevo
   → `uv run pytest agents/tests/test_rag_agent.py::TestStatusCuentaLasMismasFuentesQueIndex -v` (2 passed).
   Al revertir el filtro de `_documentos`, los dos tests fallan (`up_to_date` False, `api/__init__.py` en `new_files`).
4. Verificación real:
   - `uv run python -m agents run rag search --query "por que el enum en format no cambio ninguna decision"` → EXIT=0, `✔ [rag.search] 10 resultado(s).`
   - `uv run python -m agents run rag status` → EXIT=0, `10379 fragmentos de 521 fuente(s)`, `"new_files": []`, `"up_to_date": false` solo por los 6 ficheros que he tocado (desfase real, no falso).
   - `uv run python -m agents run rag evaluate` → EXIT=0, `12 consulta(s) — híbrido: hit_rate 0.167...` con avisos `sin acierto` listados (antes reventaba en `len(None)`).

## Evidencia

Antes (reproducido):
```
File "agents/core/base_agent.py", line 168, in run
    message=result.message, warnings=len(result.warnings),
TypeError: object of type 'NoneType' has no len()
```

Después:
```
$ uv run python -m agents run rag search --query "por que el enum en format no cambio ninguna decision"
EXIT=0
✔ [rag.search] 10 resultado(s).

$ uv run python -m agents run rag status
EXIT=0
✔ [rag.status] Índice RAG: 10379 fragmentos de 521 fuente(s) en 'harness-rag' — embedder all-MiniLM-L6-v2
  "new_files": [],
  "deleted_files": []

$ uv run python -m agents run rag evaluate
EXIT=0
✔ [rag.evaluate] 12 consulta(s) — híbrido: hit_rate 0.167, recall@5 0.167, MRR 0.069.
```

Calidad:
```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
147 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 147 source files
```

Suite completa (`uv run pytest -q`):
```
4 failed, 1529 passed, 1 skipped in 1008.42s (0:16:48)
```
Los 4 fallos son preexistentes en Windows y ajenos a la feature:
`TestIndexIntegration::test_borrar_un_fichero_lo_saca_del_indice`,
`TestBusquedaHibrida::test_hibrido_encuentra_por_termino_literal`,
`TestBusquedaHibrida::test_hybrid_false_sigue_funcionando`,
`TestHarnessMemoryIsIndexed::test_index_recoge_progress_y_backlog`.
Verificado con `git stash` de mis cuatro ficheros: fallan igual sin mis cambios
(escritura sin `encoding="utf-8"` en los tests → `0xf3` en cp1252).

Gate (`init.sh`, suite de producto `tests/`):
```
✔ pytest                 859 passed in 577.30s (0:09:37)
━━ ENTORNO LISTO ━━  0 aviso(s)
```

## Qué falta

- Nada para cerrar esta feature. No reindexé el índice (el fix es de criterio, no de datos).
- Fuera de alcance: los 4 tests preexistentes de `agents/tests` que fallan en Windows por
  escribir ficheros sin `encoding="utf-8"`; y `rag evaluate` compara rutas con `/` contra
  fuentes en `\` en Windows (de ahí su hit_rate bajo en esta máquina).
