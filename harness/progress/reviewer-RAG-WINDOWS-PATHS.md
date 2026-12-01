# reviewer · RAG-WINDOWS-PATHS

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# Reviewer — RAG-WINDOWS-PATHS

Ejecutado en el arbol principal (2026-12-01), sin commit. Corrida autoritativa.

## Criterios

1. **Separadores normalizados — cumplido.** `test_file_type_normaliza_separadores_windows` verde. Mutacion M2 (`_file_type` con `ruta = source`, sin `_ruta_posix`) -> `1 failed, 59 deselected`. Indice real: 484 fuentes, 0 con `\`, 0 con componente `tests`, todo `.py` con `file_type=code`.
2. **`--file_type vault|prompt` > 0 — cumplido.** `rag search --file_type vault` -> 10 resultados (914 chunks); `--file_type prompt` -> 10 (218 chunks). Extra: `--source agents/tools` -> 10 y `--source agents\tools` -> 10 (normaliza ambos lados).
3. **`agents/tests` fuera del indice — cumplido.** 0 fuentes y 0 chunks con componente `tests`; los 57 ficheros de `agents/tests` quedan fuera. Verificado que no se excluye nada fuera de `agents/tests`/`tests`.
4. **`UnicodeDecodeError` no se traga — cumplido.** `test_fichero_cp1252_se_indexa_y_avisa` y `test_index_devuelve_los_avisos_de_encoding` verdes; `_leer_texto` relee cp1252 con reemplazo y `index`/`status` propagan `warnings`.
5. **Test que cae con cada uno — cumplido.** Tres mutaciones aisladas, restaurado identico byte a byte tras cada una: EXCLUIDOS a `("/tests/",)` -> `1 failed`; `_file_type` sin normalizar -> `1 failed`; `_leer_texto` tragandose el error -> `2 failed`.
6. **Reindexar + hit_rate + suite/gate — cumplido con matiz.** Medido aqui: `hit_rate` 0.75 -> **0.833**; recall@5 0.569 -> 0.694; MRR 0.444 -> 0.558; chunks 10379 -> 9786. `harness gate` -> `success=true`: 871 passed, 0 failed, 0 warnings. `pytest agents/tests` -> 684 passed, 1 skipped (el gate solo corre `tests/`, no `agents/tests`). No se toco `agents/evals/rag_golden.json` ni el embedder; los 14 origenes esperados del golden siguen todos en el indice -> la subida **no** viene de borrar resultados legitimos, viene de sacar el ruido de tests y arreglar los filtros.

## Certeza
Certeza: 0.82
Alta en el mecanismo (mutaciones + indice limpio + golden intacto). Baja por: (a) el "antes" se midio sobre un indice ya desfasado (479 nuevos / 516 borrados pendientes), no sobre una foto limpia; el worktree si midio sobre indice fresco con el mismo delta; (b) `status.up_to_date` no queda en `true` aqui por un cambio ajeno.

## Bloqueantes
_(ninguno)_

## No bloqueante
- `rag status` da `up_to_date=false` con un unico stale: `tribal/ui/render.py` (hash indice c11581af vs actual 6210f4c1). Es cambio sin commit de otra feature (ART-CAMPO/UI-ARRANQUE) en el arbol principal, ajeno a este diff: reindexar cuando esa feature se cierre.
- El informe del implementer dice "README.md: nota sobre rutas POSIX", pero `git diff README.md` esta vacio aqui: la nota no llego al arbol principal.
- El gate no cubre `agents/tests` (`init.sh` solo corre `tests/`); los 684 tests de `agents/tests` los corri aparte. No es un fallo de esta feature.
- `ruff format` y `mypy` del proyecto no incluyen `agents/` (preexistente: 93 ficheros sin formatear y 63 errores de tipos en `agents/`); `ruff check agents/` verde y el estilo nuevo sigue el del fichero. Sin regresion.
- `secrets scan`: 13 avisos, todos fixtures de `agents/tests/test_redaction.py` y `test_secrets_agent.py`, preexistentes y ajenos al diff.
