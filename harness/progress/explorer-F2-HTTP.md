# explorer · F2-HTTP

- **Fecha:** 2026-11-29
- **Veredicto:** ok

# explorer — F2-HTTP (solo lectura)

## Respuesta

1. Comando literal (PowerShell, desde la raíz del repo):

```powershell
uv run python -m tribal llm selfcheck --json
uv run python -m tribal report gate-f2 --llm http --no-llm-sincrono --ticks 3000 --seeds 1-5 --crisis
uv run python -m tribal report gate-f2 --llm http --no-llm-sincrono --ticks 3000 --seed 1 --crisis --json
```

`--no-llm-sincrono` es obligatorio: `_report_gate_f2` sale con 2 si `--llm http`
va con sincrono (cli.py:1599-1605; `_crear_cola` fuerza `sincrona=False` para http,
gate_f2.py:328-329). `--timeout` NO existe en `run` ni en `report gate-f2`
(choices/args en cli.py:519-594 y 117-181). El timeout es el default
`TIMEOUT_POR_DEFECTO = 3.0` de `ClienteLLM` (cliente.py:45) y solo se puede
cambiar en `llm selfcheck --timeout` / `llm eval --timeout` (cli.py:800-805, 847-852).

Imprime: tabla de texto (`seed | activos | arbol comb inter llm | nuevos | fuera |
%seed | lineas | top3 | conc | propuestas | ok`), bloque `NODOS FUERA DEL ÁRBOL`,
bloque `ERA`, y `VEREDICTO F2->F3: n/n semillas | K=5 ... | SUCCESS True/False`
(gate_f2.py:188-232). Con `--json`, un objeto `BarridoF2.a_json()` (gate_f2.py:175-186).
Ojo: el texto NO imprime `pct_emergentes`; solo `%seed`. El JSON sí lo lleva por fila.

2. Dos "puertas F2" distintas conviven y no dicen lo mismo:
   - `report gate-f2` → `tribal/gate_f2.py`, veredicto en `FilaF2.veredicto()`
     (gate_f2.py:94-114) y `BarridoF2.veredicto()` (158-173). Criterios:
     `nodos_fuera >= K_NODOS_FUERA` (K=5, línea 52), `propuestas.por_origen.llm >= 1`,
     `concentracion >= CONCENTRACION_MINIMA` (0.5, línea 55) y `rechazadas >= 1`.
     No usa los umbrales del 50 %.
   - La "fórmula vigente de DOS umbrales" es `tribal/culture/kpi.py`, `KPI.veredicto`
     (kpi.py:104-111), con `UMBRAL_PCT = 50.0` (kpi.py:67). Condición literal:
     `self.hitos.todos() and self.pct_fuera_seed >= UMBRAL_PCT and self.pct_emergentes >= UMBRAL_PCT`.
     Se invoca sobre una BD guardada: `report kpi --db <db>` (cli.py:1518-1539).
     Para medir la corrida http hay que primero `run --llm http --db ... --fresh`
     (README:252) y luego `report kpi --db ...`; `report gate-f2` no escribe BD.

3. Origen de las cifras: `_fila()` (gate_f2.py:333-378) toma
   `pct_fuera_seed = resumen["pct_fuera_seed"]` (sim.py:2344 + grafo.py:283),
   `pct_emergentes = simulacion.grafo.pct_emergentes()` (grafo.py:238-241) y
   `por_origen = resumen["nodos_por_origen"]` (grafo.py:243-246; ORIGENES en
   arbol.py:33). Numerador de emergentes = `combinacion|interaccion|llm`
   (arbol.py:37). Salida por fila: dataclass `FilaF2` y `a_json()` con claves
   `seed, ticks, crisis, nodos_totales, por_origen, fuera_arbol, pct_fuera_seed,
   pct_emergentes, era, lineas_narradas, narraciones_por_individuo, top3,
   concentracion, propuestas, veredicto` (gate_f2.py:116-136).

4. "14.8 % (4/27)" publicado en: README.md:212, 227, 233, 1454, 1488, 1528, 1531;
   vault/01_PROYECTO/arquitectura.md:652, 928, 935;
   tribal/culture/kpi.py:42 (docstring);
   vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md:90, 118;
   vault/01_PROYECTO/afirmaciones-llm-cultura.json:26;
   harness/progress/history.md:1564, 1600, 1621, 1637-1638, 1644-1645, 2025, 2041, 2165, 2318;
   harness/progress/current.md:10,16 y featureslist.json:1768,1772.
   No aparece en docs/ (grep sin coincidencias).

5. N semillas ya existe sin script nuevo: `report gate-f2 --seeds 1-5`
   (default `SEMILLAS_PUERTA_F2 = 1..5`, gate_f2.py:57; parser cli.py:537-544).
   `tools/` solo tiene guardrail.py y mutate.py; Makefile no tiene target de
   gate-f2. Test con N semillas: tests/test_final.py:20,36-83 (10 semillas,
   pero stub y solo reproducibilidad run+kpi). tests/test_paper_page_french.py:158
   y 248-250 usan `medir_puerta`; tests/test_paper_ten_broeke.py:27 importa
   `medir_puerta/medir_semilla`.

6. Tests de la puerta F2 hoy: tests/test_puerta_f2.py (11 tests; los de veredicto/
   umbral son `test_gate_f2_e2e_crea_nodos_y_rechaza_los_imposibles` (213),
   `test_los_tres_con_mas_saliencia_concentran_la_narracion` (236-246),
   `test_gate_f2_sincrono_es_determinista` (249)). Umbrales/porcentajes del KPI:
   tests/test_kpi.py (p. ej. 108-118, 181-183, 194-221) y tests/test_final.py:69-83.
   No hay test del CLI `report gate-f2` (ni de su rama de error http+sincrono).

7. Latencia LLM ya medida y publicada: `tribal/llm/benchmark.py`, `medir()`
   (151-174) y `_resumen()` con `latencia_ms: {mediana, p95, muestras}`
   (benchmark.py:224-228). Publicada en README.md:434 (840,7 / 979,4 ms) y
   vault/01_PROYECTO/veredicto-patil-2025.md:130. NO hay comando CLI: solo se
   invoca programáticamente (`benchmark.medir(ClienteLLM(...))`, usado en
   tests/test_paper_patil_2025.py:104,214). La partida publica solo la media,
   `resumen()["llm"]["latencia_ms_media"]` (sim.py:2088, cola.py:511-520).

8. `--llm http` está cableado de punta a punta (cli.py:164-169, gate_f2.py:328-329,
   cliente.py:42-45) pero faltan piezas para lo que pide la feature: el texto de
   gate-f2 no imprime `pct_emergentes` ni latencias, y el veredicto de gate-f2 no
   es el de los dos umbrales. Además `run(headless=True)` no duerme ni limita fps
   (sim.py:2517-2520): a ~2 ms/tick la ventana de 180 ticks (cola.py:33-34) son
   ~0,36 s, por debajo de la latencia medida del modelo (~0,84-4,9 s,
   veredicto-patil-2025.md:116-123), así que muchas respuestas http llegarían
   fuera de ventana.

## Dónde está

- `tribal/gate_f2.py:52` K_NODOS_FUERA=5; `:55` CONCENTRACION_MINIMA=0.5; `:57-58` semillas/ticks; `:94-114` veredicto por fila; `:188-232` texto; `:321-330` `_crear_cola`; `:333-378` `_fila`.
- `tribal/culture/kpi.py:67` UMBRAL_PCT; `:104-111` veredicto doble; `:126-141` texto.
- `tribal/cli.py:519-594` parser gate-f2; `:1592-1626` `_report_gate_f2`; `:1518-1539` `_report_kpi`; `:459-473` parser kpi.
- `tribal/culture/grafo.py:212-246` cuenta_kpi/pct_fuera_seed/pct_emergentes/nodos_por_origen.
- `tribal/sim.py:2490-2520` `run` headless sin throttle; `:2088` latencia media.
- `tribal/llm/cola.py:33-34` ventana 180 ticks; `:511-520` media.
- `tribal/llm/cliente.py:42-45` endpoint/modelo/timeout.
- `tribal/llm/benchmark.py:151-174, 205-230` mediana/p95.

## Riesgos y sorpresas

- `report gate-f2 --llm http` sin `--no-llm-sincrono` sale con 2 (cli.py:1599-1605).
- Headless no da ventana al modelo (sim.py:2517-2520 + cola.py:33-34): la corrida http de gate-f2 puede descartar casi todas las decisiones y `propuestas_llm`/nodos `llm` quedar a 0; el veredicto F2 (K=5, llm>=1) caería por timeout, no por el modelo.
- El texto de gate-f2 no muestra `pct_emergentes`; quien lea la tabla no ve el segundo umbral.
- `tribu.db` es artefacto local gitignored y el 14.8 % es de una sola corrida (seed 1, 3000 ticks), sin réplicas (README:1531-1536).
- No hay CLI para el benchmark de dilemas (mediana/p95); solo módulo/test.

## Sin verificar

- No ejecuté `llm selfcheck` ni `report gate-f2`: no comprobé que Ollama/tribal-llm estén activos ahora, ni la salida real byte a byte.
- No medí cuántas respuestas http caen fuera de ventana; lo deduzco de 180 ticks × ~2 ms/tick y las latencias publicadas.
- No comprobé si el turno de invención de nodos se dispara con `--llm http` en una corrida headless (solo que el canal existe).
- No revisé todo `tests/` línea a línea; los nombres de test salen de grep.
