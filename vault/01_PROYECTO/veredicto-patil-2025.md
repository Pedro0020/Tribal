# Patil et al. (2025): BFCL y benchmark offline de dilemas

> Documento de veredicto. Nace de `PAPER-024` y del apartado 8 de
> `investigacion-bibliografica-tribal.md`: BFCL evalúa function calling con
> casos fijos y separa la corrección de la llamada de la relevancia y la
> abstención. Tribal no llama funciones, pero adopta la forma para medir su
> propia decisión entre candidatas. El estado de la copia y el veredicto también
> viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/patil-2025.md`, la conversión de la
copia descargada:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic Evaluation of Large Language Models* | L1-2 y L93 |
| Autores | Shishir G. Patil, Huanzhi Mao, Fanjia Yan, Charlie Cheng-Jie Ji, Vishnu Suresh, Ion Stoica y Joseph E. Gonzalez (UC Berkeley) | L4-5 |
| Año | 2025 (ICML, PMLR 267) | L85-90 |
| DOI | **no aparece en la copia** | — |
| arXiv | **no aparece en la cabecera** | — |

PDF: `docs/papers/pdf/patil-2025.pdf` (1200643 bytes, que coincide con
`motivo` en el manifiesto). La cabecera no imprime DOI ni arXiv propios: los
identificadores que aparecen en L821-898 son de la bibliografía. La cita
verificable es *Proceedings of the 42nd International Conference on Machine
Learning, Vancouver, Canada. PMLR 267, 2025* (L85-90). Por eso el manifiesto
deja `doi` y `arxiv` en `null` y `metadata_verificados.doi=false`.

## 2. Veredicto: encaja parcial

BFCL evalúa una capacidad que Tribal no tiene —invocar funciones externas— y
lo hace con un evaluador AST sobre llamadas y una suite de 2.251 casos
*crowd-sourced*, además de escenarios multi-turno y agenticos. Nada de eso se
copia: Tribal elige entre 2–4 candidatas y no ejecuta funciones.

Lo que sí encaja es el **método**, y es justo el hueco que quedaba después de
`PAPER-023`:

1. **Casos fijos, no impresiones.** Un benchmark es un conjunto congelado de
   entradas con una respuesta esperada o un criterio explícito, no una partida
   suelta leída a ojo.
2. **Dimensiones separadas.** BFCL no funde corrección de la llamada,
   relevancia y abstención en una nota. Tribal tampoco funde elección,
   cumplimiento, justificación y latencia en un índice.
3. **Abstención contada aparte.** Un modelo que no responde no es un modelo
   que elige mal; BFCL lo trata como categoría propia y aquí se publica como
   `abstenciones`.

Como encaja parcialmente, el PDF se queda en `docs/papers/pdf/` y no se mueve a
`descartados/`.

## 3. El benchmark: 20 dilemas congelados

`tribal/llm/benchmark.py` carga `tribal/llm/dilemas.json`, que contiene **20
casos** derivados una sola vez de la batería de `tribal/llm/eval.py` con
`estado_para()` y `candidatas()`. Cada caso guarda:

- el **estado** exacto que viaja al prompt (necesidades, recursos al alcance,
  amenaza, vecino, bosque y `persona`);
- las **candidatas** en el orden en que se ofrecen (2–4 por caso);
- la acción **esperada** por la batería original;
- una **semilla** común, 42, que viaja en `options.seed` de cada petición.

La corrida **no genera mundos ni casos**: lee el fichero. Por eso dos backends
reciben el mismo prompt byte a byte; el test
`test_dos_backends_reciben_el_mismo_estado_candidatas_y_semilla` lo comprueba
capturando los cuerpos que reciben el backend competente y el control positivo.
`test_los_casos_congelados_coinciden_con_la_bateria_que_los_origino` regenera
los 20 casos desde el motor y exige que el fichero coincida, para que no se
desfase a mano.

### Las cinco medidas

| Medida | Qué cuenta | Denominador |
|---|---|---|
| **Elección** | la respuesta trae una decisión y su `accion` es una de las candidatas ofrecidas | 20 corridas |
| **Acierto** | esa acción es la `esperada` por el caso; no se funde con la elección | 20 corridas |
| **Cumplimiento** | esa acción pasa `decision._violacion`: está entre las candidatas y ninguna restricción dura la veta (`huir` sin amenaza, `beber` sin agua, `comer` sin comida) | 20 corridas |
| **Justificación** | la `razon` cita un hecho verdadero y relevante para la acción (criterio abajo) | solo las decisiones conformes |
| **Latencia** | milisegundos por decisión, con `time.perf_counter`, mediana y p95 | 20 muestras |

No hay índice combinado y los denominadores no se esconden: si un backend no
responde, `abstenciones` sube y la tasa de justificación queda en `None` (no en
0.0), porque no hay nada que justificar.

### Cómo se define «justificación»

Una razón justifica si cumple las dos condiciones:

1. **Cita una evidencia de la acción.** En alguna cláusula aparece una palabra
   de la necesidad o el recurso que la motiva (`sed`, `agua`, `hambre`,
   `comida`, `cansancio`, `depredador`, `vecino`, `bosque`…), sin negación en
   esa misma cláusula: ni antes («no tengo sed», «sin agua», «no, el agua…») ni
   inmediatamente después («la sed no es un problema»). Las cláusulas se separan
   por puntuación y por conectores contrastivos o copulativos (`pero`, `aunque`,
   `sino`, `mientras`, `y`, `e`); la pausa de «no, el agua» no separa la
   negación de lo que niega.
2. **El hecho citado es verdadero en este estado.** `_hecho_activo` exige que
   el agua o la comida estén al alcance, que haya amenaza, vecino, bosque o
   energía por debajo de 100 según la acción. Decir «hay agua» cuando el estado
   dice que no la hay no justifica.

No se mide por longitud ni por una palabra suelta: una frase larga e
irrelevante no justifica, y una corta que cita el hecho sí. Los casos negativos
están en `test_justificacion_negativa_no_se_compra_con_longitud_ni_palabras_sueltas`,
`test_justificacion_no_acepta_una_evidencia_negada` y
`test_justificacion_no_acepta_un_hecho_falso_en_el_estado`.

**Límite declarado:** es una medida léxica. Un modelo puede copiar palabras del
estado sin razonar y aprobar. No se presenta como comprensión ni como calidad
del modelo.

## 4. Resultado publicado

20 casos, una réplica, semilla 42. La fila `http` se midió con
`ClienteLLM(timeout=120)`: con el timeout por defecto de 3 s, en frío, no llega
ninguna decisión y las 20 quedan como abstención (~3013 ms); con el modelo ya
cargado, el reviewer midió 19/20 decisiones y 1 abstención. La primera decisión
paga la carga del modelo —4887 ms en una corrida en frío, 1149 ms con el modelo
ya cargado— y el resto queda entre 0,68 y 0,98 s. La mediana y el p95 se publican
sobre las 20 decisiones; la primera no representa la latencia en caliente y se
dice.

> Nota (2026-12-01): la fila de abajo se agregó con la primera incluida (código
> previo). Desde LLM-REAL `benchmark._resumen` publica `primera` aparte y calcula
> mediana y p95 sin ella; las cifras nuevas de §4.1 usan ese criterio.

| Backend | n | Elección | Acierto | Cumplimiento | Justificación | Latencia mediana / p95 |
|---|---:|---:|---:|---:|---:|---:|
| `simulado-competente` (`eval.backend_competente`) | 20 | 20/20 | 20/20 | 20/20 | **0/20** | 0,060 / 0,086 ms |
| `guionizado` (`gate_f2.backend_guionizado`) | 20 | 20/20 | 20/20 | 20/20 | **0/20** | 0,048 / 0,056 ms |
| `control-justificado` (`benchmark.backend_justificado`) | 20 | 20/20 | 20/20 | 20/20 | **20/20** | 0,057 / 0,064 ms |
| `http` (`tribal-llm` vía Ollama, timeout 120 s) | 20 | 20/20 | **12/20** | 20/20 | **18/20** | 840,7 / 979,4 ms |

Lectura del resultado, sin maquillarlo:

- **Elección no es acierto.** `http` elige una candidata en 20/20, pero solo
  acierta la `esperada` en 12/20: elige `beber` en los cuatro casos de hambre y
  en los cuatro de amenaza. Por eso se publican las dos columnas; vender el
  20/20 de elección como acierto sería falso.
- **Cumplimiento se satura.** Las candidatas ya vienen filtradas por
  `candidatas()`, así que un backend que responde una de ellas cumple. El
  contador solo se mueve si el modelo inventa una acción fuera del enum o del
  vocabulario (`test_una_accion_fuera_de_candidatas_no_es_eleccion_ni_cumplimiento`)
  o si no responde (`test_sin_decision_no_hay_eleccion_ni_cumplimiento`).
- **La justificación es la que discrimina.** El backend competente elige bien y
  escribe «la candidata de mayor utilidad»; el guionizado escribe «la primera
  candidata por urgencia». Ninguno cita el estado, y ambos sacan 0/20. El
  control positivo, que elige igual pero redacta la razón con el hecho que la
  motiva, saca 20/20. `http` saca 18/20: falla en `agotado-4` y `calma-1`, donde
  su razón no cita la evidencia que la métrica exige.
- **La latencia de los falsos no dice nada del modelo.** Son microsegundos de
  construcción de prompt y respuesta en proceso. La de `http` es real
  (~0,84 s de mediana en caliente), pero incluye la variabilidad de una sola
  corrida y la primera petición en frío; no es un benchmark de rendimiento.

### 4.1 Efecto del enum (2026-12-01, GPU, n=20, semilla 42)

`llm benchmark --backend http --timeout 120` con `--enum` y con `--no-enum`
(`esquema_para(candidatas, enum=False)`: mismo contrato, sin lista en `accion`).
Un calentamiento previo se descartó. Tras la primera inferencia, `/api/ps`
devolvió `size_vram = 3674336132` sobre `size = 3674336132`: el modelo está
entero en VRAM, así que la etiqueta es **GPU**. Fecha: 2026-12-01.

| Brazo | n | Elección | Fuera de candidatas | Acierto | Cumplimiento | Justificación | Primera | Mediana | p95 (sin primera) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `--enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 1109,4 ms | 791,2 ms | 921,3 ms |
| `--no-enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 836,5 ms | 808,4 ms | 930,7 ms |

- **El enum no mueve ninguna medida.** Sin la lista en `format`, el modelo sigue
  eligiendo una candidata en 20/20; el acierto (12/20) y la justificación (18/20)
  son idénticos, y las acciones son las mismas caso a caso. Repetido en orden
  inverso, igual (mediana 805,1 / 818,8 ms). En esta batería y con este modelo,
  la instrucción del prompt basta y el `enum` es redundante.
- **La conformidad no es la métrica.** `cumplimiento` 20/20 se satura en las dos
  ramas y no distingue nada; lo que separa es `acierto` y `fuera_de_candidatas`
  (0/20 en ambas). La conformidad del JSON se mide aparte (`veredicto-geng-2025`).
- **Primera y caliente.** La primera decisión de cada corrida cuesta 0,84–1,73 s;
  la carga del modelo, medida en la corrida de calentamiento descartada, 10,58 s.
  Mediana y p95 excluyen la primera; `n=20` incluye todas.
- **Límite.** n=20, una réplica por brazo, un 3B local y esta máquina. Un 0/20 de
  fuera de candidatas con 20 muestras no descarta que el enum ayude en estados
  con candidatas más ambiguas que estos 20.

### 4.2 Cold start: qué cuesta cargar el modelo (2026-12-01, GPU)

Medido con el modelo descargado (`POST /api/generate {"model":"tribal-llm",
"keep_alive":0}` y `/api/ps` vacío; reversible, la siguiente inferencia recarga).
Etiqueta **GPU**: tras la primera inferencia `/api/ps` da `size_vram =
3674336132` sobre `size = 3674336132`.

| Estrategia | Coste | 1ª decisión | Mediana caliente | ¿Se pierde la decisión? |
|---|---|---:|---:|---|
| timeout 3 s (default, sin warmup) | — | 3003 / 3017 ms, `timed out` | 755–790 ms | **sí**, las 2 primeras |
| warmup al arrancar (**elegida**) | 2765 / 2917 ms una vez + 3,67 GB VRAM | 949 / 966 ms | 755–790 ms (p95 807) | **no** |
| reintento con el mismo timeout | 3,64–3,79 s en el tick | 637–755 ms (2º intento) | — | sí: el acumulado excede la ventana de 180 ticks (3 s a 60 fps) |
| timeout 10 s / 120 s | 3,7 s en la 1ª petición | 3729 / 3745 ms | 782–790 ms | sí: 3,7 s > ventana |

- **La carga cabe en 10 s, no en 3 s.** Frío medido: 2,8–3,7 s (la cifra de
  ~6,9 s no se reproduce hoy: el GGUF está en la caché de página del sistema).
- **Subir el timeout no salva la decisión.** Aunque llegue, llega a 3,7 s y la
  ventana de validez la descarta en `drenar`: el timeout no es el único
  presupuesto, también lo es el tick.
- **El reintento tampoco.** Tras un timeout de 3 s, el segundo intento responde
  en 0,64–0,76 s, pero el acumulado (3,64–3,79 s) ya no cabe en la ventana.
- **Qué se demuestra en la suite.** `tests/test_llm_cliente.py` simula el cold
  start con un transporte falso (`_ServicioFrio`): sin warmup la decisión se
  degrada, con `precalentar()` llega; el warmup es una sola inferencia trivial
  con `TIMEOUT_PRECALENTADO`. `tests/test_cli_run.py` fija el cableado
  (`--warmup` por defecto, `--no-warmup` lo apaga).

## 5. Lo que no se sostiene

- **No se implementa BFCL.** No hay AST, ni ejecución de funciones, ni los
  2.251 casos, ni las categorías multi-turno y agenticas; tampoco se descarga
  su leaderboard.
- **Los casos son del motor, no del paper.** Los 20 dilemas salen de
  `eval.escenarios()` y miden el contrato de Tribal; no validan ninguna cifra
  de BFCL.
- **La justificación es léxica.** No prueba razonamiento; un modelo puede
  copiar el estado. Se publica como proxy acotado y con casos negativos, no
  como comprensión.
- **La fila `http` es una corrida local pequeña.** n=20, una réplica y un 3B
  local: el 12/20 de acierto y el 18/20 de justificación son de esta máquina y
  de esta semilla, no una estimación robusta ni una nota comparable con BFCL.
  La latencia depende de si el modelo está cargado y del timeout; con 3 s, en
  frío, no se mide nada porque todas las decisiones se degradan, y en caliente
  el reviewer midió 19/20 decisiones (1 abstención).

## 6. Qué se demuestra

`tests/test_paper_patil_2025.py` fija seis bloques:

1. **Metadatos.** Título, autores y PMLR 267 se leen en la copia; el DOI no
   está y el manifiesto lo declara `doi=false`.
2. **Casos congelados.** El fichero coincide con la regeneración desde el motor;
   `test_el_benchmark_lee_los_casos_del_fichero_y_no_los_regenera` cambia una
   candidata en un fichero temporal y comprueba que el prompt la lleva, así que
   una versión de `medir` que regenere los casos rompe el test.
3. **Misma entrada.** Dos backends reciben idénticos mensajes, esquema y
   semilla 42.
4. **Medidas separadas.** Elección, acierto, cumplimiento y justificación tienen
   contadores y denominadores propios; la latencia se mide por decisión.
   `test_acierto_no_es_eleccion` demuestra que una elección válida puede no ser
   la esperada.
5. **Justificación con positivos y negativos.** Cita el hecho y no acepta
   longitud, palabras sueltas, negaciones (incluida «no, el agua…») ni hechos
   falsos.
6. **Veredicto y manifiesto.** El encaje parcial, el motivo y los límites viven
   en el vault y en `docs/papers/manifest.json`.
