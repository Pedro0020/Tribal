# Implementer — RAG-WINDOWS-PATHS

Worktree: `C:\Users\pedro\.local\share\opencode\worktree\2c554b\rag-windows-paths`
Sin commit, sin push, sin `harness record` (el backlog del worktree no tiene la feature).

## Qué cambié

- `agents/tools/rag_tool.py`
  - `_ruta_posix()` y `_file_type()`: clasifican con separador `/` venga del SO que venga.
  - `EXCLUIDOS` pasa a componentes de ruta (`tests`, `__pycache__`, `.venv`, `node_modules`, `build`) y `_documentos` compara por `PurePosixPath(...).parts`.
  - `_documentos` guarda el origen con `relative_to(root).as_posix()` (índice POSIX).
  - `_leer_texto()`: UTF-8 y, si falla, relee cp1252 con reemplazo; `_documentos`/`_backlog_a_markdown` recogen el motivo en `avisos`.
  - `index_project` devuelve `warnings` y `warning_count`; `status` devuelve `warnings`.
  - `search(source=...)` normaliza ambos lados.
- `agents/agents/rag_agent.py`: `index` y `status` propagan los avisos de encoding.
- `agents/tests/test_rag_agent.py`: clase `TestRutasPosix` (4 tests: separadores Windows en `_file_type`, `agents/tests` fuera, cp1252 indexado con aviso, `index` devuelve avisos).
- `README.md`: nota sobre rutas POSIX, exclusión de tests y aviso de encoding.

## Criterios de aceptación

1. Separadores normalizados — `uv run pytest agents/tests/test_rag_agent.py -q` (95 rag tests verdes) + `_ruta_posix`.
2. `--file_type vault|prompt` > 0 — medido: vault 5 resultados sobre 837 chunks; prompt 5 sobre 218.
3. `agents/tests` fuera — medido: 0 chunks y 0 ficheros (antes 826 chunks / 57 ficheros).
4. `UnicodeDecodeError` no se traga — `_leer_texto` + `test_fichero_cp1252_se_indexa_y_avisa` + `test_index_devuelve_los_avisos_de_encoding`.
5. Test que cae con el código viejo — la medición del índice antiguo (826 chunks de tests, vault/prompt 0) y los tests con rutas `\` lo demuestran; mutar `_ruta_posix` a comparación cruda pone verdes en rojo.
6. Reindexado y `hit_rate` — índice incremental: 7346 huérfanos, 6807 nuevos, 227,4 s; hit_rate 0.75 → 0.833.

### Tabla antes / después

| Métrica | Antes | Después |
|---|---|---|
| Chunks de `agents/tests` | 826 (57 ficheros) | 0 (0 ficheros) |
| `--file_type vault` | 0 resultados (0 chunks) | 5 resultados (837 chunks) |
| `--file_type prompt` | 0 resultados (0 chunks) | 5 resultados (218 chunks) |
| `hit_rate` híbrido | 0.75 | 0.833 |
| `recall@5` / `MRR` | 0.569 / 0.486 | 0.653 / 0.586 |
| Total chunks / fuentes | 7803 / 507 | 6981 / 450 |
| Orígenes con `\` | 7803 | 0 |
| `status.up_to_date` | false | true |

Ficheros que el encoding dejaba fuera en el repo real: **0** (todo el corpus es UTF-8).
El trago silencioso afectaba a los 4 tests que escriben fixtures en cp1252 con la
codificación local de Windows: `test_borrar_un_fichero_lo_saca_del_indice`,
`test_hibrido_encuentra_por_termino_literal`, `test_hybrid_false_sigue_funcionando`
y `test_index_recoge_progress_y_backlog`; los cuatro pasan ahora.

## Evidencia

```
$ uv run pytest -q
24 failed, 1525 passed, 1 skipped in 836.68s (0:13:56)

$ uv run pytest agents/tests/test_rag_agent.py agents/tests/test_rag_eval.py agents/tests/test_rag_fuentes.py agents/tests/test_rag_trust.py -q
95 passed in 9.81s

$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
149 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 149 source files
```

`./init.sh` (Git Bash; no hay `make` en este Windows):

```
✘ pytest  FAILED tests/test_config_sync.py::test_las_cuatro_fuentes_de_version_coinciden ...
           (23 tests de papers y conformidad con FileNotFoundError en docs/papers/md/*.md)
           24 failed, 841 passed in 750.38s (0:12:30)
━━ ENTORNO BLOQUEADO ━━  1 error(es), 0 aviso(s)
```

Los 24 fallos son preexistentes y ajenos a esta feature:

- 23 por `docs/papers/` ausente en el worktree: está en `.git/info/exclude`
  (`git ls-files docs/papers` → solo `README.md` y `manifest.json`; el repo
  principal tiene los 44 ficheros, 48,5 MB, como no rastreados).
- 1 por `tests/test_config_sync.py`: en HEAD el README dice `# tribal 0.1.88`
  y `pyproject.toml` 0.1.89. El workspace principal ya tiene la corrección
  pendiente (sin commitear) en `documentation_agent.py` y `README.md`; no la
  toqué porque pertenece a CONFIG-SYNC.

## Qué falta

- Nada del alcance de RAG-WINDOWS-PATHS.
- Decidir si los 24 fallos preexistentes se arreglan en CONFIG-SYNC (ficheros
  `docs/papers` en el worktree y ejemplo de versión del README) antes del gate.
- `.rag-index/` se construyó en el worktree (no venía del repo); tras escribir
  este informe el índice queda «nuevo» solo por este fichero.
