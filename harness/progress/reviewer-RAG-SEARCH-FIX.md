# reviewer · RAG-SEARCH-FIX

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · RAG-SEARCH-FIX

## Criterios
1. ✅ `rag search` real: EXIT=0, «10 resultado(s).», sin TypeError (antes `len(None)` en base_agent:168).
2. ✅ `rag status` EXIT=0; `rag evaluate` EXIT=0 con sus avisos «sin acierto» listados.
3. ✅ Único `warnings=None` en `agents/` es el test que lo provoca; default `list` + `len(... or [])` en `run()`.
4. ✅ Mutaciones: `_formatear` (`avisos or None`) → cae solo el test de search; `len(...)` sin `or []` → `TypeError`, cae solo el de terceros; filtro de `_documentos` fuera → caen los 2 de status. Cada guardia con su test.
5. ✅ `new_files` solo trae el informe del implementer (sin vacíos); `up_to_date:false` por 6 modificados reales.
6. ✅ `harness gate`: success=true, «ENTORNO LISTO», 859 passed/578 s, 0 avisos. `test_rag_agent.py`: 52 passed + los 4 declarados.

## Preexistentes
`git stash push -- agents/` → los 4 fallan idéntico (`UnicodeDecodeError 0xf3`); `pop` restaura el diff. No son regresión.

## Calidad / alcance
ruff y mypy limpios (147 files). Diff quirúrgico (+89/−7, 4 ficheros), sin refactors ni abstracciones. `git status` sin board.py/tribal-board.cmd/opencode.json/tribu.db. Índice NO reindexado: 10 379 fragmentos siguen y el desfase es real.

## Certeza
Certeza: 0.88
Alta: gate, dos comandos reales y 3 mutaciones independientes. Baja por el hit_rate de `evaluate`.

## Bloqueantes
Ninguno.

## No bloqueante
- hit_rate 0.167 se publica tal cual y con motivo: `_acierta` compara `startswith` con rutas `/` del golden contra fuentes `\` en Windows → mide un fallo de normalización, no recuperación. Arreglo aparte.
- `secrets scan`: 13 hallazgos en `agents/tests/test_redaction.py` (credenciales falsas), ajenos al diff.
