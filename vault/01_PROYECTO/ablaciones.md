# Ablaciones de los canales de cultura (ABLACION-001)

**Fecha:** 2026-11-29 · **Método:** misma semilla y misma configuración salvo el
canal apagado. Semillas **1-3**, **1200 ticks**, `crisis=True`, `individuos=12`.
El KPI que se compara es el de `objetivo.md` §3.2: `pct_emergentes` (nodos activos
con origen `combinacion`/`interaccion`/`llm`) y `pct_fuera_seed`. La tabla no
promedia el veredicto: cada semilla va en su fila. El delta es
`después - antes` sobre `pct_emergentes`.

Reproducir:

```bash
uv run python -m tribal report ablacion --canal todos --seeds 1-3 --ticks 1200
uv run python -m tribal report ablacion --canal llm --llm script --seeds 1-3 --ticks 1200
uv run python -m tribal report ablacion --canal relato --llm script --seeds 1-3 --ticks 1200
```

`llm` compara su backend encendido contra `--llm off`; `persona` y `relato` usan
`stub` porque sin prompt no hay canal que apagar. El modelo real
(`--llm http` → `tribal-llm:latest`) se midió el 2026-11-29 con
`--fps 60 --timeout 120`: sin `--fps` la ventana de dilema dura ~0,4 s y la fila
sale con 0 nodos sin que el modelo llegue a contestar.

## Canales y punto de corte

| Canal | Flag / corte | Qué apaga |
|---|---|---|
| `llm` | `Simulacion.cola = None` (`--llm off`) | decisión, propuesta, narración, diálogo, relato y era del modelo |
| `ensenanza` | `SimConfig.ensenanza=False` | la acción `ensenar` y la transmisión de `hablar` |
| `imitacion` | `SimConfig.imitacion=False` | `_imitar` en `comer` y el contador de imitadores de `registrar_uso` |
| `combinacion` | `SimConfig.combinacion=False` | el experimento del divergente (solo ocurre en crisis) |
| `interaccion` | `SimConfig.interaccion=False` | la evaluación de tradiciones (`origen=interaccion`) |
| `persona` | `SimConfig.persona=False` | la clave `persona` del prompt de decisión |
| `relato` | `SimConfig.relato=False` | narrador, relato del nodo y era; el resto del canal LLM sigue |

Todos nacen encendidos: `SimConfig()` es el comportamiento de siempre.

## `llm` con `stub`

| Seed | `pct_emergentes` antes → después (Δ) | `pct_fuera_seed` | nodos `llm` | líneas narradas |
|---|---|---|---|---|
| 1 | 17.9 → 30.3 (**+12.4**) | 78.6 → 81.8 | 0 → 0 | 6 → 0 |
| 2 | 28.1 → 30.3 (**+2.2**) | 81.2 → 81.8 | 0 → 0 | 6 → 0 |
| 3 | 20.7 → 28.1 (**+7.4**) | 79.3 → 81.2 | 0 → 0 | 6 → 0 |

El stub **no produce ningún nodo `llm`** y consume ticks de divergentes que sin
él acaban en `combinacion`: apagarlo *sube* el KPI. Eso no sostiene ninguna
afirmación sobre el modelo real; sostiene que el stub es un guion caro.

## `llm` con `script`

| Seed | `pct_emergentes` antes → después (Δ) | `pct_fuera_seed` | nodos `llm` | líneas narradas |
|---|---|---|---|---|
| 1 | 45.5 → 30.3 (**-15.2**) | 87.9 → 81.8 | 7 → 0 | 5 → 0 |
| 2 | 41.7 → 30.3 (**-11.4**) | 83.3 → 81.8 | 7 → 0 | 5 → 0 |
| 3 | 37.8 → 28.1 (**-9.7**) | 83.8 → 81.2 | 7 → 0 | 5 → 0 |

A 1200 ticks el guion produce **7 nodos `llm`**, no los 19 de la tabla de A11
(3000 ticks), y `pct_emergentes` 37.8-45.5 %, no 50.0-55.8 %. La caída al apagar
el canal es real (9.7-15.2 puntos); las cifras publicadas de A11 no se reproducen
a esta longitud.

## `llm` con `http` (modelo real, `tribal-llm:latest`)

`uv run python -m tribal report ablacion --canal llm --llm http --seeds 1-3 --ticks 1200 --fps 60 --timeout 120`
(las dos columnas son **dos corridas del mismo comando**, no dos semillas)

| Corrida | Seed | `pct_emergentes` antes → después (Δ) | `pct_fuera_seed` | nodos `llm` | env/apl/desc | pared |
|---|---|---|---|---|---|---|
| A | 1 | 28.1 → 30.3 (+2.2) | 81.2 → 81.8 | 0 → 0 | 18/0/18 | 45.7 s |
| A | 2 | 30.3 → 30.3 (0.0) | 81.8 → 81.8 | 0 → 0 | 13/1/13 | 45.5 s |
| A | 3 | 25.8 → 28.1 (+2.3) | 80.6 → 81.2 | 0 → 0 | 10/1/10 | 45.5 s |
| B | 1 | 28.1 → 30.3 (+2.2) | 81.2 → 81.8 | 0 → 0 | 13/2/10 | 45.7 s |
| B | 2 | 32.4 → 30.3 (**-2.1**) | 82.4 → 81.8 | 0 → 0 | 14/2/13 | 45.3 s |
| B | 3 | 28.1 → 28.1 (0.0) | 81.2 → 81.2 | 0 → 0 | 11/0/11 | 45.6 s |

Media del delta: **+1.5** en A y **0.0** en B. La misma semilla no repite el
número (semilla 2: 0.0 y -2.1); con la suite cargada, una tercera corrida de la
semilla 1 dio **1 nodo `llm`** (16 peticiones, 0 aplicadas). La fila `http` mide
una carrera, no una propiedad del modelo.

El modelo **está levantado y contesta**: `/api/chat` responde en ~2.7 s y las
decisiones resueltas salen con `fallos: 0` (JSON válido). Lo que no llega es la
decisión. `ColaLLM` tiene un solo hilo y sirve también narración, propuesta,
diálogo y era: la decisión pedida en el tick 236 se empezó a resolver 3.56 s
después (con 1.05 s de inferencia terminó en 4.70 s), fuera de la ventana de
validez de 180 ticks (≈ 3.4 s a `--fps 60`). `drenar` la descarta: en A, 18
enviadas, 0 aplicadas, 18 descartadas. Con `sincrona=True` el mismo cliente sí
aplica decisiones (2 nodos `llm` en 400 ticks, 651 s; medido en la revisión de
ABLACION-001), pero no cabe en 3 × 1200 ticks.

Por eso el motivo es «la respuesta llega después de la ventana y el delta no se
reproduce», no «no hay modelo». Ninguna afirmación sobre `tribal-llm` se sostiene
con estas corridas, y el delta positivo de A no se publica como hallazgo.

## `ensenanza` (`--llm off`)

| Seed | `pct_emergentes` antes → después (Δ) | eventos enseñanza | imitación | árbol |
|---|---|---|---|---|
| 1 | 30.3 → 30.8 (+0.5) | 8 → 0 | 13768 → 14106 | 23 → 18 |
| 2 | 30.3 → 30.3 (0.0) | 19 → 0 | 13273 → 13599 | 23 → 23 |
| 3 | 28.1 → 28.1 (0.0) | 36 → 0 | 11449 → 9926 | 23 → 23 |

El canal existe (8-36 eventos) pero el KPI **no cae**: enseñar cambia qué saben
los individuos, no cuántos nodos activos hay a 1200 ticks.

## `imitacion` (`--llm off`)

| Seed | `pct_emergentes` antes → después (Δ) | eventos imitación | nodos `interaccion` |
|---|---|---|---|
| 1 | 30.3 → 17.9 (**-12.4**) | 13768 → 0 | 5 → 0 |
| 2 | 30.3 → 17.9 (**-12.4**) | 13273 → 0 | 5 → 0 |
| 3 | 28.1 → 17.9 (**-10.2**) | 11449 → 0 | 4 → 0 |

Es el canal que sostiene las tradiciones: sin imitación no hay `interaccion` y
el KPI cae 10-12 puntos.

## `combinacion` (`--llm off`)

| Seed | `pct_emergentes` antes → después (Δ) | nodos `combinacion` | `herramienta_compuesta` |
|---|---|---|---|
| 1 | 30.3 → 17.9 (**-12.4**) | 5 → 0 | sí → **no** |
| 2 | 30.3 → 14.8 (**-15.5**) | 5 → 0 | sí → **no** |
| 3 | 28.1 → 18.2 (**-9.9**) | 5 → 0 | sí → **no** |

Sin el experimento del divergente desaparecen los cruces y uno de los cuatro
hitos de `objetivo.md` §3.1.

## `interaccion` (`--llm off`)

| Seed | `pct_emergentes` antes → después (Δ) | nodos `interaccion` | eventos imitación |
|---|---|---|---|
| 1 | 30.3 → 17.9 (**-12.4**) | 5 → 0 | 13768 → 11770 |
| 2 | 30.3 → 17.9 (**-12.4**) | 5 → 0 | 13273 → 11555 |
| 3 | 28.1 → 17.9 (**-10.2**) | 4 → 0 | 11449 → 9904 |

La imitación sigue contando eventos, pero sin `tradiciones.evaluar` no nace
ningún nodo `origen=interaccion`: la caída es del nivel 2, no del canal de copia.

## `persona` (`llm=stub`)

| Seed | `pct_emergentes` antes → después (Δ) | `pct_fuera_seed` | líneas narradas |
|---|---|---|---|
| 1 | 17.9 → 28.1 (**+10.2**) | 78.6 → 81.2 | 6 → 7 |
| 2 | 28.1 → 28.1 (0.0) | 81.2 → 81.2 | 6 → 5 |
| 3 | 20.7 → 20.7 (0.0) | 79.3 → 79.3 | 6 → 6 |

El corte está probado en el prompt: con `persona=False` la clave desaparece
(`tests/test_ablacion.py`). El KPI solo se mueve en una semilla y no hay métrica
conductual; no sostiene A4.

## `relato` (`llm=stub` y `script`)

| Backend | Seed | `pct_emergentes` antes → después (Δ) | líneas narradas | concentración top-3 |
|---|---|---|---|---|
| stub | 1 | 17.9 → 17.9 (0.0) | 6 → 0 | 0.667 → 0.0 |
| stub | 2 | 28.1 → 28.1 (0.0) | 6 → 0 | 0.500 → 0.0 |
| stub | 3 | 20.7 → 17.9 (-2.8) | 6 → 0 | 1.000 → 0.0 |
| script | 1 | 45.5 → 45.5 (0.0) | 5 → 0 | 1.000 → 0.0 |
| script | 2 | 41.7 → 41.7 (0.0) | 5 → 0 | **0.400** → 0.0 |
| script | 3 | 37.8 → 37.8 (0.0) | 5 → 0 | 1.000 → 0.0 |

El relato explica el texto: al apagarlo no queda ni una línea narrada. No
fabrica nodos —con `script` el KPI no se mueve ni una décima—. A7 pide ≥ 50 % de
concentración y con `script` la semilla 2 da **0.4**: la afirmación no pasa con
sus propias semillas.

## Lectura contra las afirmaciones

| ID | Canal medido | Qué muestra la ablación | ¿Sostenida? |
|---|---|---|---|
| A1 | `llm` (stub y http) | 0 nodos `llm` en stub/off; con `http`, 0 nodos en dos corridas y el delta no se repite | **no** |
| A2 | `llm` (stub y http) | mueve el KPI, no aísla la causa | **no** |
| A3 | `relato` (stub) | texto/narración desaparecen; KPI sin cambio | **no** como mecanismo; sí como realismo |
| A4 | — | el canal `persona` se apaga en el prompt, no se mide la decisión | **no** (sin ablación de A4) |
| A5 | — | no se comparan backends a igual semilla | **no** (sin ablación de A5) |
| A6 | `llm` (script y http) | 7 nodos y KPI 41.7 → 30.3 con `script`; con `http`, 0 nodos en dos corridas | **no** para el modelo real |
| A7 | `relato` (script) | la semilla 2 da 0.4 < 0.5 | **no** |
| A8 | `llm` (stub) | definición del KPI, no medición | **no** |
| A9 | — | falta apagar candidatas/esquema | **no** (sin ablación de A9) |
| A10 | `llm` (stub y http) | stub/off no prueba fabricación ni legibilidad; con `http`, 0 nodos en dos corridas | **no** |
| A11 | `llm` (script y http) | a 1200 ticks: 7 nodos y 37.8-45.5 % con `script`; 0 nodos con `http` en dos corridas | **no** |

**Resultado: 8 de las 8 afirmaciones de cultura tienen ablación medida; A4, A5 y
A9 siguen sin ella; 0 se sostienen como mecanismo social.** La regla de
`afirmaciones-llm-cultura.json` exige además una métrica conductual, y ninguna la
tiene. La ablación no se cambió de semilla ni de umbral para que cayera: cuando
no cae (`ensenanza`, `persona` en dos semillas, `relato` sobre el KPI) se publica
el delta exacto.
