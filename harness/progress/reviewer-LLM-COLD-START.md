# reviewer · LLM-COLD-START

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · LLM-COLD-START

## Criterios

1. **Cumplido, reproducido por mí** (no del informe): `POST /api/generate {"keep_alive":0}` → `/api/ps` vacío → 3015,9 / 3028,4 ms `TimeoutError` con timeout 3 s; warmup con 10 s → 200 en 3029,6 ms; decisión siguiente 1429,9 ms. El 3,7 s del informe se sostiene (yo mido 3,0 s de carga, dentro de 2,8–3,7).
2. **Cumplido**: tabla con las cuatro estrategias y su coste; `TIMEOUT_PRECALENTADO=10` ≈ 3× la carga y se paga antes del bucle; `TIMEOUT_POR_DEFECTO` intacto (mutarlo a 10.0 tumba `test_sin_warmup…`).
3. **Cumplido con matiz**: 2/2 decisiones perdidas sin warmup y 2/2 `ok` con warmup por `ColaLLM → ClienteLLM → Ollama`. El script `medir_cola_real.py` no quedó en TEMP ni en el repo: la cifra no es reproducible desde el árbol, aunque el mecanismo sí (punto 1).
4. **Cumplido y no tautológico**: `_ServicioFrio(3.5 s)`; puse `if False` en la ruta de warmup → cae `test_run_http_calienta…`; `TIMEOUT_PRECALENTADO=3.0` → caen 2 tests; `TIMEOUT_POR_DEFECTO=10.0` → cae el de sin warmup.
- **B**: el warmup solo vive en la rama `else` de `args.llm` (`choices` = off/stub/http). Empírico: `--llm stub` 0,4 s sin mensaje; `--llm http` imprime `llm: modelo caliente en …`.
- **D**: `tests/ -k "divergencia or test_final or llm_cola or llm_decision"` → 81 passed.
- **E**: README 972-998 declara que ~6,9 s no se reproduce; no se vende como medición de hoy.
- **F**: «Qué falta» declara `gate-f2`/`ablacion` sin `precalentar` y `run --llm http` sin `--timeout` (confirmado en `--help`).
- **G**: `harness gate` → `success=true`, 859 passed, 0 errores; ruff/format/mypy limpios; `git status` sin board.py, tribal-board.cmd, opencode.json ni tribu.db.

## Certeza
Certeza: 0.85
Frío y mutaciones verificados por mí contra el servicio real. Baja por: la medición de la cola (punto 3) no adjunta el script, y en headless los ticks corren a ~4 ms (3000 ticks: 5 peticiones, 0 aplicadas incluso caliente), así que la ventana de 180 ticks solo vale a 60 fps.

## Bloqueantes
(ninguno)

## No bloqueante
- `medir_cola_real.py` no está en el repo ni en TEMP: adjuntarlo o dejar el comando exacto en el informe, para que el punto 3 no dependa de un fichero borrado.
- Conviene decir junto a la tabla que la ventana de 180 ticks presupone 60 fps; en `--headless` el motor descarta por velocidad de tick, no por latencia, y eso no lo arregla el warmup.
- `secrets scan` devuelve 13 hallazgos en `agents/tests/test_redaction.py`: fixtures preexistentes, ajenos a este diff.
