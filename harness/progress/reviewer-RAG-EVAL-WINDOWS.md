# reviewer · RAG-EVAL-WINDOWS

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

## Criterios

1. **`cubiertas`/recall con test propio** — cumplido. `agents/tests/test_rag_eval.py` añade 4 tests: fracción 2 esperadas/1 cubierta → 0.5; fuente `agents\prompts\x.md` cubre `agents/prompts/x.md` → 0.5 de 2; prefijo `harness/progress/` y `harness/progress` → 1.0 ambas; caso POSIX → 1.0. Reproducido por mí: `uv run pytest agents/tests/test_rag_eval.py -q` → `21 passed in 1.29s`.
2. **Mutaciones** — cumplido, hechas por mí. A) `cubiertas = sum(1 for e in esperadas if any(f.startswith(e) for f in fuentes))` → `2 failed, 19 passed`: `test_el_recall_cuenta_una_fuente_con_barra_invertida` (`assert 0.0 == 0.5`) y `test_el_recall_casa_por_prefijo_de_directorio_con_y_sin_barra_final` (`assert 0.0 == 1.0`) — fallan por la comparación cruda, no por otra guardia (`_normaliza("a/") == _normaliza("a")` sigue pasando y el POSIX sigue verde). B) `cubiertas = len(esperadas)` → `2 failed, 19 passed`: `..._fraccion` y `..._barra_invertida`. Restaurado; `git diff agents/evals/rag_eval.py` idéntico al de la ronda 1.
3. **El número no se movió** — cumplido. `rag evaluate` ×2: híbrido `0.75 / 0.569 / 0.444` estable (12 casos, top_k 5); `golden` intacto (`git status agents/evals/` solo lista `rag_eval.py`); índice sin reindexar (`index_up_to_date: false`, 10 379 chunks, mismo recuento que la ronda 1).
4. **Suite, gate, lint y tipos** — cumplido. `harness gate` → `success=true`, `ENTORNO LISTO`, `ok pytest 859 passed in 624.44s`. `ruff check` → `All checks passed!`; `ruff format --check` → `147 files already formatted`; `mypy` → `Success: no issues found`. Los 4 fallos de `agents/tests/test_rag_agent.py` son preexistentes (encoding cp1252/UTF-8 en Windows) y no entran en el gate.
5. **Sin ficheros fuera de alcance** — cumplido. `git status --short`: solo `rag_eval.py`, `test_rag_eval.py`, `featureslist.json` y `current.md`; no aparecen `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni `tribu.db`.

## Certeza
Certeza: 0.9
El hueco que me hizo bajar de 0.9 en la ronda 1 está cerrado y lo he comprobado con las dos mutaciones que yo mismo apliqué, con el motivo de fallo correcto, no solo el recuento. Las tres cifras exigidas se reproducen dos veces seguidas con el golden y el índice quietos, y la puerta está en verde en mi corrida. Bajarla: el `vector_only` de hoy da `0.667/0.528/0.375` (el MRR oscila 0.375/0.368 entre corridas) frente al `0.583` que anoté en la ronda 1 — no afecta a lo híbrido, que es lo exigido, pero el embedder no es del todo reproducible; y el test nuevo ahora congela que `a/` y `a` sean la misma esperada, lo que deja el sobre-emparejamiento de `harness/progressX.md` como comportamiento intencionado.

## Bloqueantes
Ninguno.

## No bloqueante
1. `_normaliza` recorta la barra final y `test_el_recall_casa_por_prefijo_de_directorio_con_y_sin_barra_final` lo fija con un assert: `harness/progress/` casaría también `harness/progressX.md`. No infla este golden (no existe tal fichero), pero convierte un detalle en requisito.
2. `vector_only` no es reproducible al dígito (MRR 0.375 vs 0.368) y difiere del 0.583 anotado en la ronda 1; el híbrido, que es el número publicado, sí es estable.
