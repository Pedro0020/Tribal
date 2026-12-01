# explorer · RAG-EVAL-WINDOWS

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Respuesta

**El 0.167 era el 100% de la métrica, no de la recuperación.** En HEAD `_acierta` compara
`f.startswith(e)` con `f` = `agents\tools\rag_tool.py`: solo pueden acertar las esperadas
**sin separador** (`AGENTS.md`, `CONTRIBUTING.md`). Son 2 casos → 2/12 = **0.1667**, que es
exactamente el número reportado. Los otros 10 estaban condenados por construcción.

Con `_normaliza` (working tree) y **el mismo índice, sin reindexar**: híbrido
**hit_rate 0.750 / recall 0.569 / MRR 0.444**; solo-vector 0.583 / 0.444 / 0.347.
El fix de rutas es la solución al 0.167 y no cuesta ni una descarga ni un reindexado.

Reparto de las 12 (híbrido, pos. de la primera fuente esperada): **top-5: 9 · top-10: 10 ·
top-20: 11 · top-50: 12 · ausentes: 0**. Tres categorías: 0 casos «top-10 descartado por la
comparación» (el fix los convierte en aciertos), 2 casos «por debajo del top-5» (init.sh
pos 6, contracts.py pos 8), 1 caso «top-32» (rag_tool.py). **Ningún fallo es de recall.**

Decisión: **cerrar con el fix de rutas**. El ranking es el siguiente problema y se arregla
sin embedder: `lex×2 + quitar stopwords de la consulta` en la fusión RRF da **11/12**
(simulado con el mismo pool de 15); `lex×2` solo y stopwords solo dan 9/12. Subir `top_k`
a 10 da 10/12 y no es monótono (ver riesgos).

El embedder es un factor **secundario, no la causa**: en vector puro, «qué pasa si init.sh
falla» no aparece en el top-50 en español y sí en el 31 en inglés; «cómo se trocea un
fichero python» pos 14 ES vs **pos 1 EN**. Pero el híbrido lo tapa (esos casos quedan en
pos 7 y 5). Cambiarlo cuesta 470 MB (medido por HEAD a HF) + un adaptador ONNX propio
(`sentence_transformers` no está instalado y **el extra `rag_multilingual` no existe en
pyproject.toml**) + reindexar 10 379 chunks: 5.6 min medidos con MiniLM-L6 (30.8 chunks/s),
**17-28 min estimados** con el L12.

## Dónde está

- `agents/evals/rag_eval.py:85-100` — `_normaliza`/`_cubre` (HEAD: `f.startswith(e)` en 85-100). Fix correcto.
- `agents/evals/rag_eval.py:43` — `TOP_K = 5`; `:229-233` — índice desfasado = warning con `success=True`.
- `agents/tools/rag_tool.py:655` + `:682` — `EXCLUIDOS` se comprueba con `f"/{origen}"` sobre rutas con `\`: **nunca excluye**.
- `agents/tools/rag_tool.py:78-89` — `_file_type` busca `"/prompts/"` y `"/vault/"`: en Windows todo cae a `doc`.
- `agents/tools/rag_tool.py:1080` — `source=` es `startswith` crudo sobre el prefijo POSIX del docstring (`harness/progress/`).
- `agents/tools/rag_tool.py:930-939` — RRF `k=60`, pesos iguales; `:155-162` `_tokenizar` sin stemming ni stopwords; `:50-59` chunk 1000/120/100.
- `agents/tools/rag_tool.py:150` — ofrece `--extra rag_multilingual`; `pyproject.toml:40-42` solo declara `rag = ["chromadb>=0.5"]`.
- `agents/tools/memory_tool.py:2-14` — docstring **en inglés** («memory bank», «traces») para una consulta en español: el caso 11 solo acierta por `agents/prompts/memory_agent.md`.

## Riesgos y sorpresas

- **808 chunks (7.8 %) de 57 ficheros de `agents/tests/`** están indexados por el bug de `EXCLUIDOS`; `agents/tests/test_rag_agent.py` sale **rank 1** en «ruteo de una frase…» y rank 3-4 en otras dos. Cualquier `rag search` que use un agente arrastra ese ruido.
- `rag search --file_type prompt` y `--file_type vault` devuelven **0** resultados (medido) aunque el índice tiene 914 chunks de `vault/`; `source="agents/tools/"` → 0, `source="agents\tools\"` → 3.
- **El índice está desfasado en 11 ficheros, incluido `agents\tools\rag_tool.py`** (un commit atrás). El hit_rate no cambia, pero el chunk que contiene `def chunk_py` no está en el top-50 porque se indexó la versión previa. Reindexar antes de creer cualquier número de ranking.
- `pedidos = max(top_k*3, 10)` (`rag_tool.py:1061`): el pool BM25 depende de `top_k`, así que subir `top_k` **puede empeorar** la posición de la respuesta correcta (con pool 150, rag_tool.py baja de pos 5 a pos 32). No es monótono; no lo uses como palanca sin fijar el pool.
- Corpus: `docs\papers\` = **2537 chunks (24.4 %)** de 22 papers en inglés; `harness\progress\history.md` 358; `README.md` 283. Un cuarto del índice no responde preguntas del proyecto.
- Chunking razonable pero al techo: mediana 873 chars, 4893/10379 >900 sobre `_MAX_CHUNK_CHARS=1000`; `heading` 4270 + `paragraph` 2516 vs `function` 2936. No hay chunk que mezcle secciones (md corta por encabezado, py por `def`/`class`), pero un `function` con docstring largo se parte en dos por tamaño, no por estructura.
- Golden: los 12 esperados existen y contienen la respuesta (`AGENTS.md:16`, `harness_workflow.md:34`, `contracts.py:458`, `rag_tool.py:516`, `CONTRIBUTING.md:12`…). El golden es correcto; no hay que reescribirlo.
- 11/12 con stopwords+lex×2 está medido sobre **los mismos 12 casos** que se usan para decidir: riesgo real de sobreajuste. Antes de tocar pesos, añade 10-15 consultas nuevas al golden.

## Sin verificar

- Tiempo real de reindexado con `paraphrase-multilingual-MiniLM-L12-v2`: los 17-28 min son extrapolación de 5.6 min medidos y ~3-5× de coste por tamaño del modelo, no una medición.
- Que un ONNX multilingüe casero con `onnxruntime`+`tokenizers` (ambos instalados) dé vectores equivalentes a sentence-transformers: dependerá de pooling/normalización y no lo probé. Tampoco verifiqué que HF esté permitido en tu red más allá de la cabecera HEAD.
- El «11/12» y el «10/12 con top_k=10» salen de mi reimplementación de la fusión en un script, no de `rag_eval.py` ejecutado con esos parámetros.
- No he reindexado ni he tocado nada: todas las medidas son sobre el índice actual, que ya está desfasado. Un `make index-rag` puede mover estos números.
