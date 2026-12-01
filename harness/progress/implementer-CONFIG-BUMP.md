# implementer · CONFIG-BUMP

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Qué cambié

- `agents/agents/documentation_agent.py` — `bump_version` pasa a reescribir también la
  línea `# tribal <versión>` del README (cuarta fuente) con
  `re.subn(r"^# tribal \S+$", f"# tribal {new_version}", …, count=1, flags=re.MULTILINE)`;
  el README solo se escribe si el texto cambió (`text != original`), así que el bump es
  idempotente. Docstring actualizado.
- `README.md` — el ejemplo del bloque de instalación vuelve a `# tribal 0.1.89`
  (una sola línea; `git diff --stat` → `1 file changed, 1 insertion(+), 1 deletion(-)`, EOL intacto).
- `tests/test_config_sync.py` — nuevo `test_bump_version_deja_las_cuatro_fuentes_iguales`:
  monta un proyecto mínimo en `tmp_path`, corre `bump_version("2.0.0")` y exige que
  pyproject, project.yml, badge, `**Versión:**` y `# tribal X` queden en 2.0.0;
  el segundo bump debe dejar el README byte a byte igual.

## Criterios de aceptación

1. **bump_version actualiza las cuatro fuentes** — `uv run pytest tests/test_config_sync.py -q`
   (el test nuevo comprueba pyproject + project.yml + badge + línea de versión + ejemplo).
2. **El README del repo vuelve a coincidir** — `uv run pytest tests/test_config_sync.py -q`
   → `test_las_cuatro_fuentes_de_version_coinciden` pasa (antes fallaba con 0.1.88 en README:96).
3. **Test que cae si el ejemplo se queda atrás** — mutación aplicada y revertida: quitada la
   línea `re.subn(r"^# tribal …")`, el test cae en `assert "# tribal 2.0.0" in texto`.
4. **Suite y gate verdes** — `./init.sh` (bash de Git) → `pytest 866 passed`, `ENTORNO LISTO`, 0 avisos.
5. **commit_feature en dry-run no deja el README desfasado** — propuesta de bump a `0.1.90`
   sin warnings; y sobre una copia temporal de los 3 ficheros reales, `bump_version("0.1.90")`
   deja las cinco ocurrencias de versión en 0.1.90.

## Evidencia

```
$ uv run pytest tests/test_config_sync.py -q
....                                                                     [100%]
4 passed in 0.46s
```

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/ tools/
149 files already formatted

$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 149 source files
```

```
$ uv run pytest
FAILED agents/tests/test_rag_agent.py::TestIndexIntegration::test_borrar_un_fichero_lo_saca_del_indice
FAILED agents/tests/test_rag_agent.py::TestBusquedaHibrida::test_hibrido_encuentra_por_termino_literal
FAILED agents/tests/test_rag_agent.py::TestBusquedaHibrida::test_hybrid_false_sigue_funcionando
FAILED agents/tests/test_rag_agent.py::TestHarnessMemoryIsIndexed::test_index_recoge_progress_y_backlog
============ 4 failed, 1542 passed, 1 skipped in 880.78s (0:14:40) ============
```

Los 4 fallos son preexistentes y ajenos a esta feature (`UnicodeDecodeError` cp1252 vs utf-8 al
leer un JSON escrito con `write_text` sin `encoding` en Windows). Prueba: con mis tres ficheros
en `git stash` y el árbol en HEAD, `uv run pytest agents/tests/test_rag_agent.py -q` da exactamente
los mismos `4 failed, 52 passed`. Ninguno de mis cambios toca `agents/rag*`.

```
$ C:\Program Files\Git\bin\bash.exe init.sh
  ✔ pytest                 866 passed in 753.41s (0:12:33)
━━ ENTORNO LISTO ━━  0 aviso(s)
```

Mutación (revertida con la herramienta de edición):

```
$ uv run pytest tests/test_config_sync.py -q
>       assert "# tribal 2.0.0" in texto
E       AssertionError: assert '# tribal 2.0.0' in '… **Versión:** 2.0.0 … # tribal 1.0.0 …'
FAILED tests/test_config_sync.py::test_bump_version_deja_las_cuatro_fuentes_iguales
1 failed, 3 passed in 0.45s
```

Dry-run del cierre:

```
$ uv run python -m agents --json run git commit_feature --id CONFIG-BUMP \
    --title "fix(config): bump_version mantiene el ejemplo de version del README" --dry-run true
"next_version": "0.1.90",  "warnings": []
```

Copia temporal de los ficheros reales tras `bump_version("0.1.90")`:

```
success: True warnings: []
4 fuentes tras bump 0.1.90: 0.1.90 0.1.90 0.1.90 0.1.90 0.1.90
coinciden: True
```

## Qué falta

- Los 4 fallos de `agents/tests/test_rag_agent.py` (encoding en Windows) siguen ahí: son de otra
  feature (`rag-windows-paths`), no los he tocado.
- No he hecho commit ni push, ni he editado `harness/` a mano.
- Nota de entorno: `make` no existe en este Windows; ejecuté los targets `lint`/`typecheck`/`test`
  con los mismos comandos del Makefile vía `uv run`, y `init.sh` con el bash de Git.
