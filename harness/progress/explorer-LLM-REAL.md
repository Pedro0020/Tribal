# explorer · LLM-REAL

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# explorer — LLM-REAL (+ LLM-COLD-START) — 2026-11-30 — veredicto ok

## Respuesta
- **enum**: el `format` se construye en `tribal/llm/esquema.py` (`ESQUEMA_RESPUESTA` 30-40 con `accion.enum` derivado de `NombreAccion` en 23; `esquema_para` 43-53 lo restringe a las 2-4 candidatas del tick). Viaja en `decidir` (`cliente.py:187-193`) y en `benchmark._peticion` (`benchmark.py:235-246`) **siempre**; no hay interruptor para omitirlo ni medición con/sin enum.
- **selector**: `benchmark.medir` (151-174) corre 20 casos congelados de `dilemas.json` (semilla 42) y publica elección, acierto, cumplimiento, justificación y latencia, más `detalle` por caso (229). **No tiene CLI**: solo se invoca desde Python; `llm eval` es otra cosa (`eval.py`).
- **latencia**: `benchmark._resumen` publica `{mediana,p95,muestras}` e **incluye la primera** (no hay campo `primera`); `cola.latencia_ms` sí separa `primera` y `*_sin_primera`, pero solo mide decisiones.
- **cold start**: no hay warmup ni `keep_alive` en código. `llm selfcheck` solo hace `GET /api/tags` (no infiere). El único cold start medido es `cola.latencia_ms["primera"]`, que publica `report gate-f2`.
- **datos**: 20/20, 12/20, 18/20 y 840,7/979,4 ms son del 2026-11-28 con `ClienteLLM(timeout=120)`; los ~990/1100 ms son F2-HTTP del 2026-11-29 con `--llm http --timeout 120`. **El repo no etiqueta esas corridas como CPU ni GPU.**

## Dónde está
- Esquemas: `tribal/llm/esquema.py:30-40` (respuesta con enum), `:43-53` (`esquema_para`), `:77-82/:95-100/:110-115/:127-132` (texto), `:143-158` (propuesta, sin enum).
- Petición: `tribal/llm/cliente.py:187-193` (`decidir`, body con `format`), `:356-377` (`intercambiar`, POST `/api/chat`).
- Benchmark: `tribal/llm/benchmark.py:48-49` (ruta casos), `:151-174` (`medir`), `:177-202` (`_correr`, `perf_counter`), `:205-230` (`_resumen`; latencia 224-228), `:233-246` (`_peticion`), `:254-258` (percentil nearest-rank), `:229` (`detalle`).
- Dilemas: `tribal/llm/dilemas.json` (20 casos, `semilla: 42`).
- Cola: `tribal/llm/cola.py:35` (`VENTANA_POR_DEFECTO=180`), `:42` (techo 1000 muestras), `:190-201` (p95 por interpolación lineal), `:546-591` (`latencia_ms`), `:793-810` (solo `_resolver` de decisión cronometra), `:812-851` (narración/propuesta/diálogo/relato no se cronometran).
- Publicación de latencia: `tribal/gate_f2.py:105-106,156,275-288,465`; `tribal/sim.py:2221` (`latencia_ms_media`); `README.md:2373-2378`.
- Timeout: `cliente.py:44-45` (`TIMEOUT_POR_DEFECTO=3.0`), `cliente.py:52` (`MAX_TOKENS=64`); CLI `--timeout` en `tribal/cli.py:885-890` (selfcheck), `:932-937` (eval), `:985-993` (replay), `:663-669` (gate-f2, default `None`→3.0), `:537-543` (ablación). `run --llm http` **no** tiene `--timeout`: `cli.py:1144` usa `ClienteLLM()` (3 s).
- Selfcheck/ollama: `cli.py:1866-1899`; `cliente.py:158-168` (`disponible`, GET `/api/tags`), `:380-398` (`_modelo_en_tags`); `tribal.Modelfile` (`FROM qwen2.5:3b-instruct-q8_0`, `num_ctx 8192`, sin `keep_alive`); `README.md:900-904` (keep_alive 5 min por defecto de Ollama).
- Tests: `tests/test_paper_patil_2025.py:104,185-219,222-229,232-248,259-279,282-306,367-376`; `tests/test_f2_http.py:66-94,97-104`; `tests/test_llm_decision.py:34-42`; `tests/test_llm_cliente.py:121`; `tests/test_paper_willard_louf_2023.py:117-122`; `tests/test_paper_geng_2025.py:261-279,290-343`.

## Riesgos y sorpresas
- `test_paper_patil_2025.py:267-276` compara bloques de métricas con `==` exacto: añadir claves dentro de `eleccion/acierto/cumplimiento/justificacion` rompe la suite; añadir claves de primer nivel no.
- `test_la_latencia_mide_cada_decision` (`:367-376`) parchea `benchmark.perf_counter` con un iterador que suma 0,01 por llamada y espera mediana 10,0 ms. Añadir una lectura más por caso (p. ej. medir `primera`) cambia el resultado y falla.
- Dos definiciones de p95 distintas: nearest-rank en benchmark (`benchmark.py:254-258`) e interpolación lineal en cola (`cola.py:190-201`). Publicarlas juntas sin nota parece contradicción.
- `benchmark` no publica `primera`: su mediana/p95 incluyen el cold start; no sirve para separar frío/caliente sin cambiar el código.
- No hay latencia por tipo de petición: solo decisiones. Narración, propuesta, diálogo, relato y era no pasan por el cronómetro de `_resolver`.
- `run --llm http` no acepta `--timeout`; el cold start no se puede evitar en `run` sin tocar código (gate-f2 y ablación sí).
- `--llm http` + `--llm-sincrono` bloquea el tick hasta el timeout (rechazado en `run`; gate-f2 lo permite y el README usa `--no-llm-sincrono`).
- `tests/conftest.py` bloquea `urllib`: un test que llame a Ollama real no puede vivir en la suite; `--backend http` es manual.
- `llm eval --backend http` y `benchmark.medir` son caminos distintos: `llm eval` mide escenarios de `eval.py`, no los 20 dilemas.

## Sin verificar
- Que Ollama esté activo ahora y corra con GPU: no ejecuté `llm selfcheck`. El repo **no** registra CPU/GPU en ninguna corrida de latencia; la etiqueta «CPU» no consta.
- Que `/api/tags` no cargue el modelo en VRAM (semántica de la API; no probado contra el servicio).
- Las cifras de frío 4,9–6,9 s: leídas de `veredicto-patil-2025.md:116-123` y `history.md:2791`, no remedidas hoy.
- Si los 12/20 y 18/20 siguen igual con GPU; el modelo y la máquina pueden haber cambiado.
- El camino de la UI (`tribal/ui/`) para construir la cola: no lo abrí.
