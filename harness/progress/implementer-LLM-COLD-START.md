# implementer · LLM-COLD-START

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# implementer · LLM-COLD-START — 2026-12-01 — veredicto ok

## Qué cambié

- `tribal/llm/cliente.py` — `TIMEOUT_PRECALENTADO = 10.0`, dataclass `Calentamiento` y
  `ClienteLLM.precalentar()`: una inferencia trivial (`num_predict: 1`, sin `format`) con
  su propio plazo; nunca lanza.
- `tribal/cli.py` — `run --warmup/--no-warmup` (default **sí**, solo actúa con `--llm http`);
  `_run` calienta antes del primer tick y publica `llm: modelo caliente en N ms` por stderr
  (o un `warning:` y sigue si el servicio no responde).
- `tests/test_llm_cliente.py` — transporte falso `_ServicioFrio` (carga de 3,5 s) y 4 tests:
  sin warmup se pierde, con warmup no, una sola inferencia con su timeout, servicio caído no lanza.
- `tests/test_cli_run.py` — cableado: `--warmup` por defecto calienta, `--no-warmup` no.
- `README.md` — sección «Cold start del modelo (2026-12-01, GPU)» y nota en el bloque de `--llm http`.
- `vault/01_PROYECTO/veredicto-patil-2025.md` — §4.2 con la tabla frío/caliente, la decisión y el coste.

## Criterios de aceptación

1. **Con timeout 3 s la primera petición tras cargar el modelo devuelve timeout/abstención.**
   Demostrado con el servicio real y el modelo descargado (`POST /api/generate
   {"model":"tribal-llm","keep_alive":0}`, `/api/ps` vacío): `3017,3 ms → degradado:
   transporte: timed out`; la 2ª también (3003 ms). Matiz honesto: hoy el corte lo pone el
   timeout a los 3,0 s y la carga real mide **3,7 s** (no los ~6,9 s de PAPER-024: el GGUF
   ya está en la caché de página del SO). Lo que decide —que no cabe en 3 s— se sostiene.
   Comando: `uv run python <TEMP>/medir_cold.py` y `<TEMP>/medir_cola_real.py`.
2. **Decidir con coste medido: warmup, reintento o subir timeout.**
   Decidido **warmup al arrancar**, con las tres medidas (tabla abajo). Subir el timeout no
   basta: la respuesta llega a 3,7 s y la ventana de 180 ticks (3 s a 60 fps) la descarta en
   `drenar`. El reintento tampoco: acumula 3,64–3,79 s en el mismo tick.
3. **Publicar frío/caliente y que el motor no pierda decisiones.**
   Camino real `ColaLLM → ClienteLLM → Ollama`, ventana de 180 ticks: sin warmup 2/2
   decisiones perdidas; con warmup 2/2 decisiones `ok` a 949/966 ms. Publicado en README
   («Cold start del modelo») y en `vault/01_PROYECTO/veredicto-patil-2025.md` §4.2.
4. **Test con transporte falso que simula el primer timeout.**
   `tests/test_llm_cliente.py::test_sin_warmup_el_cold_start_cuesta_la_primera_decision` y
   `::test_el_warmup_absorbe_el_cold_start_y_la_decision_no_se_pierde` (`_ServicioFrio` solo
   carga con un timeout mayor que la carga).
   Comando: `uv run pytest tests/test_llm_cliente.py tests/test_cli_run.py -k "warmup or cold" -q`
   → `5 passed`.

## Tabla frío / caliente (2026-12-01, GPU: `size_vram` 3 674 336 132 = `size`)

| Estrategia | Coste | 1ª decisión | Mediana caliente | ¿Se pierde? |
|---|---|---|---|---|
| timeout 3 s, sin nada | — | 3003 / 3017 ms `timed out` | 755–790 ms | **sí**, 2 de 2 |
| **warmup (elegida)** | 2765 / 2917 ms una vez + 3,67 GB VRAM | 949 / 966 ms (real, con cola) | 755–790 ms (p95 807) | **no** |
| reintento mismo timeout | 3,64–3,79 s en el tick | 637–755 ms (2º intento) | — | sí (no cabe en 180 ticks) |
| timeout 10 s / 120 s | 3,7 s en la 1ª petición | 3729 / 3745 ms | 782–790 ms | sí (3,7 s > ventana) |

`TIMEOUT_PRECALENTADO = 10 s` = ~3× la carga medida (2,8–3,7 s), y se paga antes de que
exista bucle donde perder un tick. `TIMEOUT_POR_DEFECTO` **no** se tocó.

## Evidencia

`uv run pytest -q` (suite completa):

```
1515 passed, 15 skipped in 658.99s (0:10:58)
```

`bash init.sh` (no hay `make` en este shell de Windows; `make lint`/`typecheck` = los mismos
`ruff check`, `ruff format --check` y `mypy`, ejecutados a mano):

```
Verificación
  ✔ pytest                 859 passed in 573.30s (0:09:33)

━━ ENTORNO LISTO ━━  0 aviso(s)
```

```
uv run ruff check tribal/ tests/ agents/ tools/   → All checks passed!
uv run ruff format --check tribal/ tests/ tools/  → 147 files already formatted
uv run mypy tribal/ tests/ tools/                 → Success: no issues found in 147 source files
```

Medición real de la cola (`medir_cola_real.py`, modelo descargado antes de cada brazo):

```
== frío, sin warmup
  rep1 decision=3017.3 ms estado=fallo: transporte: timed out cabe_en_ventana=False
  rep2 decision=3003.4 ms estado=fallo: transporte: timed out cabe_en_ventana=False
== frío, con warmup
  rep1 warmup=2917.2 ms ok=True vram=3674336132
  rep1 decision=965.5 ms estado=ok cabe_en_ventana=True
  rep2 warmup=2765.0 ms ok=True vram=3674336132
  rep2 decision=948.6 ms estado=ok cabe_en_ventana=True
== caliente, 6 decisiones con cola
  mediana=763.3 ms max=995.1 ms
  cola.latencia_ms={"primera": 993.1, "mediana": 755.0, "p95": 807.5, ...}
modelo cargado al terminar: vram=3674336132
```

## Qué falta

- `run --llm http` **sigue sin `--timeout`**: el warmup hace innecesario subirlo para este
  fallo, pero el hueco existe (gate-f2 y ablación sí lo tienen).
- `report gate-f2` y `report ablacion` construyen su propio `ClienteLLM` y **no** llaman a
  `precalentar()`; su primera decisión sigue pagando la carga (con `--timeout 120` llega,
  pero fuera de la ventana).
- La medición «en frío» es con el fichero GGUF en la caché de página del SO; tras un reinicio
  la carga puede volver a los ~10,6 s de §4.1. El margen a 10 s no se probó contra esa cifra.
