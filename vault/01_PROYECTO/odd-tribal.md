# Tribal descrito con ODD (Grimm et al., 2020)

> Descripción reproducible del modelo que existe hoy en `tribal/`, no del que
> debería existir. Sigue los siete elementos de ODD 2020 y añade un octavo,
> **Observación**, porque sin él la descripción no dice cómo se comprueba lo
> que afirma. **Este documento describe; no valida.** La validación son los
> tests (`uv run pytest -q`), la consulta SQL de `objetivo.md` §3.2 y el gate
> del arnés, no la prosa de este fichero. El veredicto sobre el paper y sus
> metadatos están en [`veredicto-grimm-2020.md`](veredicto-grimm-2020.md) y en
> `docs/papers/manifest.json`.

Estado descrito: árbol de trabajo del 2026-11-28. Cuando una cifra es un
parámetro, se cita la constante y su fichero; cuando es una consecuencia, se
dice cómo se obtiene. Las discrepancias entre documentación anterior y código
se anotan en §10 y, desde DOC-DISCREPANCIAS (2026-12-01), se corrigen en su
sitio: documentación si el código es la referencia, código con test si era un
fallo real.

Los elementos 1–3 forman el **Overview**; el 4, los **Design concepts**; los
elementos 5–7, los **Details** (entidades y proceso ya están en 2 y 3,
inicialización en 5, entradas en 6 y submodelos en 7); el 8 es la
**Observación** que este proyecto añade para cerrar la descripción.

## 1. Purpose and patterns

### 1.1 Propósito

Tribal es un modelo de simulación de una banda de homínidos cuyo propósito es
**describir y medir cómo aparece cultura sin un guion que la escriba**. No
predice una población real ni reproduce un experimento etnográfico concreto:
es una exposición teórica ejecutable. El modelo incluye solo lo necesario para
ese propósito: necesidades, percepción local, aprendizaje social, un grafo de
cultura y un LLM acotado que decide cuando hay un dilema real.

El criterio de «hecho» no es una sensación: es una consulta sobre la base de
una partida guardada (`objetivo.md` §3). Exige cuatro hitos activos —fuego,
herramienta compuesta, proto-lenguaje y mito— y dos porcentajes de procedencia
≥ 50 %: nodos activos fuera del seed inicial y nodos con `origen` distinto de
`arbol`. Esa consulta es observación (§8), no validación del ODD.

### 1.2 Patrones que sirven de criterio

ODD 2020 pide patrones observables que permitan juzgar si el modelo sirve para
su propósito. En Tribal los patrones son cualitativos y se comprueban con la
traza, no con una estadística inferencial:

| Patrón | Qué se espera observar | Dónde se mide |
|---|---|---|
| La cultura no nace escrita | El grafo arranca con 6 nodos semilla y crece por práctica, combinación o interacción | `ramas.nodos_semilla()`, `Grafo`, `pct_fuera_seed`/`pct_emergentes` de `resumen()` |
| Aprender cuesta y se pierde | Enseñar e imitar tienen fidelidad menor que 1; un nodo sin portadores se apaga | `transmision.Registro`, `transmision.sostener` |
| El LLM no manda en el ritmo | El tick avanza aunque el modelo no responda; las respuestas tardías caducan | `ColaLLM`, `Simulacion.step`, `drenar` |
| La procedencia no es emergencia | Se publican las dos cifras, pero no se llaman «emergencia» sin las tres dimensiones de `kpi-emergencia.md` | `kpi.evaluar`, §8 |
| La partida es reproducible | Misma semilla, misma config y backend determinista dejan la misma traza | `mundo.crear`, `SimConfig`, `--llm stub --llm-sincrono` |

Estos patrones no se usan para subir un umbral: describen qué debe poder verse
si el mecanismo está funcionando. Un patrón que no se cumple se publica como
resultado, no se corrige moviendo el modelo.

## 2. Entities, state variables and scales

### 2.1 Escalas

- **Tiempo:** discreto y entero. La unidad es el **tick** (`Mundo.tick`), que
  avanza exactamente +1 por cada `Simulacion.step()`. No hay paso variable ni
  integración de tiempo continuo; el «tiempo continuo» del proyecto significa
  «un paso por frame», no una ecuación diferencial.
- **Espacio:** rejilla de 60×34 tiles (`ANCHO_TILES`, `ALTO_TILES` en
  `tribal/core/modelos.py`), con tiles de 8 px (`TILE_PX`). El mundo no tiene
  bordes periódicos: fuera de la rejilla no se pisa (`Mundo.pisable`).
- **Población:** 12 individuos por defecto (`SimConfig.individuos`), con rango
  jugable 8–15 (`MIN_INDIVIDUOS`, `MAX_INDIVIDUOS`). La edad adulta llega a los
  300 ticks (`MADUREZ_TICKS`) y la longevidad es `LONGEVIDAD_TICKS = 3000`
  multiplicada por `genoma.longevidad` (`tribal/sim.py::_longevidad`).
- **Duración:** no hay duración fija. `run(ticks, ...)` ejecuta `ticks` pasos
  (`0` = sin límite en ventana); una partida de referencia de la documentación
  usa 3000 ticks, que es una elección de escenario, no una constante del motor.

### 2.2 Entidades y variables de estado

| Entidad | Variables principales | Dónde |
|---|---|---|
| `Mundo` | `ancho`, `alto`, `tiles`, `recursos`, `individuos`, `azar`, `seed`, `tick`, `depredadores`, `parches`, `estacion` | `tribal/core/modelos.py::Mundo` |
| `Individuo` | `id`, `sexo`, `genoma`, `necesidades` (energía, sed, salud), `x`, `y`, `vivo`, `edad`, `madurez`, `cooldown_reproduccion`, `habilidades`, `ultimo_recurso`, `experiencia_local`, `copias_sociales`, `copias_utiles`, `intencion_llm`, `saliencia` | `tribal/core/modelos.py::Individuo` |
| `Parche` | centro, radio, `fuentes`, `migraciones`, `tick_migracion` | `tribal/core/modelos.py::Parche` |
| `Recurso` | `tipo`, `x`, `y`, `cantidad`, `capacidad`, `regeneracion`, `alcance` | `tribal/core/modelos.py::Recurso` |
| `Depredador` | `x`, `y`, `cooldown`, `ataques`, `muertes` | `tribal/core/depredador.py`, `modelos.py::Depredador` |
| `Nodo` de cultura | `id`, `rama`, `nivel`, `estado` (`activo`/`apagado`), `origen` (`arbol`/`combinacion`/`interaccion`/`llm`), `contenido`, `tick` | `tribal/culture/arbol.py`, `tribal/culture/grafo.py` |
| `Diario` | entradas por tick, tipo, individuo, narrador, texto | `tribal/culture/diario.py` |
| `ColaLLM` | peticiones, resultados, textos, propuestas, diálogos, relatos, eras, contadores y `ventana` | `tribal/llm/cola.py::ColaLLM` |

El **grafo de cultura** es el estado cultural compartido: `Grafo` guarda
nodos, aristas, imitaciones y el seed con el que se mide la procedencia. No es
un agente: no decide. El **diario** es la memoria narrativa de lo ocurrido; se
escribe en el hilo del bucle y solo su narración se pide al LLM.

### 2.3 Frontera del LLM

`ColaLLM` no es una entidad del mundo simulado: es un canal. Recibe datos
planos (`Mapping[str, Any]`) y devuelve decisiones, textos o propuestas; nunca
recibe objetos vivos del `Mundo` (`Peticion` en `tribal/llm/cola.py`). Esa
frontera es la que permite que el hilo del modelo no toque el estado del motor.

## 3. Process overview and scheduling

### 3.1 Paso continuo

El bucle de ventana está en `tribal/ui/app.py::bucle`:

1. procesa los eventos de Pygame (`pygame.event.get()`);
2. llama **una vez** a `Simulacion.step()`;
3. dibuja el frame;
4. `Clock.tick(FPS)` con `FPS = 60`.

`Clock.tick(60)` es un **limitador de ritmo**, no el reloj del modelo: si un
frame tarda más, lo deja pasar. El motor no consulta el reloj de pared para
decidir nada; el único tiempo del modelo es `Mundo.tick`. En modo headless,
`sim.run()` ejecuta `for _ in range(ticks): simulacion.step()` sin espera
(`tribal/sim.py::run`), así que la misma partida corre mucho más rápida que a
60 fps. Por eso la ventana de caducidad se expresa en ticks, no en segundos
(§3.5).

### 3.2 Qué hace un tick

`Simulacion.step()` (`tribal/sim.py`) ejecuta un orden fijo. El orden importa:
cambiar dos pasos cambia el resultado aunque la semilla sea la misma.

| # | Paso | Referencia |
|---:|---|---|
| 1 | `Mundo.tick += 1`; calcula estación | `Simulacion.step`, `_estacion` |
| 2 | Decae la saliencia de todos los vivos | `saliencia.decaer` |
| 3 | Calcula crisis temporal/espacial; regenera recursos; migra parches agotados | `_en_crisis*`, `recursos.regenerar`, `recursos.migrar` |
| 4 | Calcula beneficios por técnica y actualiza necesidades, edad y cooldown | `beneficios.situacion`, `beneficios.utilidades`, `necesidades.evolucionar` |
| 5 | Mueve al depredador, entierra muertos, cuenta ticks vivos, sostiene la transmisión y los hitos de crisis | `depredador.mover`, `_enterrar`, `transmision.sostener`, `_hito_crisis` |
| 6 | Encola dilemas para el LLM, sin bloquear | `_encolar_dilema` |
| 7 | Recorre a los vivos: combinación divergente, intención LLM o instinto, aplica acción, cuenta y practica | `_intentar_combinacion`, `_intencion_llm`, `_elegir`, `_aplicar_accion`, `_practicar` |
| 8 | Absorbe copias sociales, pide propuesta de nodo si toca, evalúa/sostiene tradiciones, reproduce, mide red, pide era y acumula saliencia | `_absorber_social`, `_proponer_si_toca`, `tradiciones.evaluar`, `_reproducir`, `_medir_red`, `_pedir_era_si_toca` |
| 9 | Drena la cola: textos, propuestas, relatos, eras, decisiones y diálogos | `_drenar` |
| 10 | Mide novedad estructural; acumula ms; guarda telemetría/partida si toca | `_medir_novedad`, `_guardar` |

El paso 7 es el único donde un individuo **actúa**. El paso 9 no actúa sobre
el mundo por sí mismo: las decisiones que llegan se guardan como
`Individuo.intencion_llm` para el tick siguiente; las propuestas se validan y
se inscriben como nodos; los textos se anotan. La narración, el diálogo completo,
el relato y la era son descripciones de algo ya ocurrido.

### 3.3 Gestión de eventos

Hay dos clases de eventos y no comparten mecanismo:

- **Eventos externos (ventana):** `pygame.event.get()` atiende `QUIT` y la
  tecla `ESC` (`tribal/ui/app.py::bucle`); `ticks_max` cierra por conteo. No
  hay ratón, teclado de juego ni entrada de red que cambie el mundo.
- **Eventos internos (diario):** un hito se registra con
  `Diario.registrar` y puede pedir una frase al cronista (`Simulacion._hito`).
  La entrada existe **siempre**, con o sin LLM; la frase es opcional y llega
  después. No hay bus de eventos ni cola de eventos del motor: el orden es el
  de `step()` y el diario es un registro, no un planificador.

La única cola real es la del LLM. Todo lo demás es una llamada síncrona dentro
del tick.

### 3.4 Hilo asíncrono del LLM

`ColaLLM` (`tribal/llm/cola.py`) materializa la regla «el motor nunca espera
al modelo»:

- **Un hilo daemon** llamado `tribal-llm` (`NOMBRE_HILO`) consume una
  `queue.Queue` acotada y deposita en colas de resultados. El hilo del bucle
  solo usa `put_nowait`/`get_nowait`; nunca llama a `ClienteLLM` desde
  `Simulacion.step` ni desde `ui.render`.
- **Presupuesto:** `max_en_vuelo = 4` peticiones aceptadas sin respuesta
  (`MAX_EN_VUELO_POR_DEFECTO`). Si la cola está llena, `encolar` devuelve
  `False` y ese individuo sigue por instinto. Además, `max_pensando = 4`
  individuos por tick (`SimConfig.max_pensando`), ordenados por
  `(-saliencia, id)` en `Simulacion._encolar_dilema`.
- **Una inferencia a la vez:** el hilo es único; varias peticiones pueden estar
  «en vuelo», pero el cliente las resuelve en serie. La concurrencia es entre
  simulación y modelo, no entre llamadas al modelo.
- **Nunca lanza al bucle:** `ClienteLLM.decidir` y sus hermanos convierten un
  timeout, una conexión rechazada o un JSON inválido en `degradado`/`error`
  (`tribal/llm/cliente.py`). El motor sigue por instinto.
- **Cierre acotado:** `ColaLLM.cerrar` deja de aceptar, vacía lo no empezado
  (cuenta como descartado), pone el centinela y espera como mucho
  `en_vuelo * (timeout + 1)`; el timeout del cliente es 3,0 s
  (`TIMEOUT_POR_DEFECTO`).
- **Modo síncrono:** `--llm-sincrono` resuelve en el mismo tick y solo se
  admite con `--llm stub`; existe para tests y para la corrida reproducible
  (`tribal/cli.py`). No es el modo normal.

### 3.5 Caducidad de respuestas

La ventana se mide en ticks: `VENTANA_POR_DEFECTO = 180` (`tribal/llm/cola.py`).
Una petición hecha en el tick `R` vale hasta `R + 180`. El número 180 se eligió
como «3 s reales a 60 fps»; esa equivalencia solo se cumple en el bucle de
ventana, porque el headless no espera al reloj.

| Canal | Caduca | Cómo se aplica |
|---|---|---|
| Decisión | Sí, 180 ticks | `drenar(tick_actual)` descarta y cuenta `descartadas` si `tick_actual > respuesta.tick + ventana`; `_intencion_llm` vuelve a comprobar `hasta` antes de usar la intención |
| Propuesta de nodo | Sí, 180 ticks | `drenar_propuestas(tick_actual)` filtra por la misma ventana y cuenta las caducadas en `descartadas`, como `drenar` |
| Narración | No | Describe un hito ya registrado; llega cuando llega |
| Diálogo (réplica) | No | Completa un turno 1 ya anotado; una inferencia lenta no borra lo dicho |
| Relato de nodo | No | El nodo ya nació; el texto no pierde validez por esperar |
| Era | No | Resume lo que ya pasó; una inferencia lenta no la invalida |

El orden de aplicación no depende de la carrera: `drenar` devuelve las
respuestas ordenadas por `(tick, id)`. El borde exacto tiene una sutileza que
se documenta en §10: una decisión aceptada justo en el tick límite se guarda
como intención, pero ya no se aplica al tick siguiente; no se cuenta como
`descartada`. Por eso la ventana efectiva es **179 ticks en decisiones** y
**180 en propuestas**, que se aplican en el mismo `_drenar`. El borde no se
toca: `VENTANA_POR_DEFECTO` sigue en 180.

### 3.6 Lo que es síncrono y lo que no

| Síncrono (dentro de `step`) | Asíncrono (hilo `tribal-llm`) |
|---|---|
| Reloj, clima, recursos, necesidades, depredador, muertes | Inferencia de decisión |
| Acciones de instinto y aplicación de la intención LLM ya recibida | Narración de hitos |
| Registro de hitos y entradas del diario | Réplica de diálogo |
| Validación e inscripción de una propuesta cuando se drena | Propuesta de nodo |
| Tradiciones, reproducción, red, novedad | Relato de nodo simbólico |
| Persistencia y telemetría | Resumen de era |

## 4. Design concepts

ODD 2020 enumera once conceptos. Se describen todos; los que no aplican se
declaran ausentes en vez de inventarles un mecanismo.

### 4.1 Basic principles

El principio es que la cultura es un **estado del grupo**, no un guion: el
motor ofrece prácticas, un árbol de prerrequisitos y reglas de copia; el grafo
solo avanza si alguien practica, combina o copia. El LLM es un cerebro
acotado: elige entre 2–4 candidatas que el motor ya considera viables
(`tribal/llm/candidatas.py`) y el motor valida antes de aplicar. La
emergencia se mide después, no se programa.

### 4.2 Emergence

La emergencia de interés es cultural: nodos nuevos, combinaciones y
tradiciones que no estaban en el seed. Se publican `pct_fuera_seed` y
`pct_emergentes` (`Grafo.cuenta_kpi`), pero el ODD no las llama emergencia
demostrada: `kpi-emergencia.md` exige además novedad estructural, retención y
efecto conductual. El modelo no impone «crisis = más divergencia» ni ningún
signo al resultado.

### 4.3 Adaptation

Los individuos se adaptan por aprendizaje, no por optimización: aprenden
habilidades enseñando o imitando (`core.acciones.ensenar`, `_imitar`) y
ajustan su conducta por necesidades y temperamento (`genoma.temperamento`,
`instinto`). La inteligencia modula la probabilidad de copia; el genoma no
transfiere habilidades por sí solo (`Individuo.habilidades` empieza vacío).

### 4.4 Objectives

No hay función objetivo global ni fitness que maximizar. Cada individuo sigue
su política de instinto o la elección del LLM; la reproducción depende de
energía y proximidad, no de una puntuación cultural. El diferencial de
selección `S` se **mide** (`resumen()["S"]`) pero no se usa para dirigir la
evolución.

### 4.5 Learning

Hay dos canales: **enseñanza** (exige proximidad, madurez y lenguaje
`proto_palabras` activo) e **imitación pasiva** (ver usar una habilidad dentro
del radio). Ambos se registran por evento en `transmision.Registro` con
resultado `integro` o `perdido`. El detalle y las probabilidades están en §7.4.

### 4.6 Prediction

El modelo no predice el futuro ni hace forecasting. El LLM elige una acción
del presente entre candidatas; no recibe una serie temporal ni devuelve una
predicción. La única «predicción» es la intención que se aplica en el tick
siguiente mientras siga dentro de la ventana.

### 4.7 Sensing

La percepción es local: cada individuo ve recursos y vecinos dentro de los
radios de `core.acciones` (`DISTANCIA_SOCIAL`, `RADIO_IMITACION`,
`DISTANCIA_ENSENANZA`, `RADIO_APRENDIZAJE_SITIO`). La memoria de conducta es
`ultimo_recurso`/`ultimo_parche`; no hay mapa global ni telepatía. El contexto
del LLM es un resumen plano de lo que el individuo percibe y recuerda
(`Simulacion._encolar_dilema`, `candidatas.estado_para`).

### 4.8 Interaction

La interacción es local y por proximidad: enseñar, imitar, hablar, cuidar y,
si se enciende, repartir (`Simulacion._aplicar_accion`). La copia social de
memoria es otra vía: `instinto._copiar_memoria` copia el parche recordado por
otro y anota si la información seguía siendo válida (`social.RegistroSocial`).
No hay interacción a distancia ni instituciones.

### 4.9 Stochasticity

Toda la aleatoriedad del mundo sale de un único `random.Random(seed)`
(`Mundo.azar` en `tribal/core/mundo.py::crear`). No se usa `random` global. La
misma semilla y la misma configuración reproducen la traza del motor. El LLM
HTTP es estocástico (temperatura 0,3); `--llm stub --llm-sincrono` es el modo
determinista. El embedder por defecto es hashing con blake2b, determinista
entre procesos (`tribal/llm/embeddings.py`).

### 4.10 Collectives

La tribu es un colectivo sin superorganismo: no hay una decisión grupal. Las
**tradiciones** son el único nodo que representa una costumbre del grupo:
nacen cuando varios conformistas imitan la misma práctica y persisten mientras
el grupo siga imitando (`tradiciones.evaluar`, `tradiciones.sostener`,
`TICKS_SIN_IMITACION = 1200`). El resto de la cultura vive en portadores
individuales.

### 4.11 Observation

La observación se describe en §8. El modelo publica `resumen()` sin tiempos de
reloj de pared (`Simulacion.resumen`), escribe telemetría cada
`ticks_telemetria = 60` ticks y vuelca la partida cada `ticks_guardado = 300`.
El ODD no sustituye esa observación: la ordena.

## 5. Initialization

`sim.crear(seed, individuos=12, config, cola, db)` (`tribal/sim.py`) construye
una partida nueva. Si se pasa `config`, `seed` e `individuos` mandan sobre ella
(`dataclasses.replace`). `mundo.crear(seed, individuos, config)` hace el resto:

1. crea `random.Random(seed)`;
2. genera la rejilla 60×34 con lagos y bosques (`_mancha`, `N_LAGOS`,
   `N_BOSQUES`);
3. siembra recursos y parches (`recursos.sembrar`);
4. puebla 12 individuos con genoma aleatorio y edad entre 300 y 900 ticks
   (`MADUREZ_TICKS` + 600), habilidades vacías y memoria del parche de origen;
5. siembra 1 depredador por defecto (`depredadores = 1`, `depredador_activo`);
6. crea el grafo con `ramas.nodos_semilla()`: 6 nodos sin prerrequisitos
   (`arte_rupestre`, `cazador`, `gestos`, `guijarro`, `observar_rayo`,
   `recolectora`). Ese seed se persiste con la partida (`nodos_semilla`) y es
   el denominador de `pct_fuera_seed`.

Los contadores de la simulación (muertes, nacimientos, migraciones,
pensamientos, etc.) empiezan a cero. Sin `--db` no hay SQLite; con `--db` el
repositorio se crea y la partida se vuelca al cerrar y cada
`ticks_guardado` ticks. `Simulacion.reanudar` abre una partida guardada y
recupera también el grafo, el seed y los contadores; `run(..., resume=True)`
usa esa ruta.

## 6. Input data

El motor no consume series empíricas ni ficheros de entrada por tick. Las
entradas son:

- **Configuración:** `SimConfig` (`tribal/config.py`) con defaults
  (semilla 42, 12 individuos, 60×34, tasas 0,16/0,15/0,6, cooldown 600,
  `max_pensando` 4, `ticks_guardado` 300, `ticks_telemetria` 60). Se puede
  cargar un JSON (`SimConfig.desde_json`) y la CLI pasa sus flags.
- **Semilla:** entera; gobierna `Mundo.azar` y, por tanto, el mapa, los
  genomas, la población y todas las tiradas del motor.
- **Decisiones del LLM:** entrada externa opcional. `--llm off` es el default:
  todo va por instinto. `--llm stub` usa un backend falso determinista por hash
  del prompt; `--llm http` habla con Ollama en `127.0.0.1:11434/api/chat`,
  modelo `tribal-llm`, temperatura 0,3, `num_predict` 64 y timeout 3,0 s. Sin
  servicio, el cliente devuelve `degradado` y el motor sigue.
- **Opciones de corrida:** `--llm-max-en-vuelo`, `--llm-sincrono`, `--db`,
  `--resume`, `--headless`, `--ticks`; no son datos del mundo, son forma de
  ejecutarlo.

No hay fichero de clima, de población histórica ni de reglas externas. Si un
experimento necesita otra cosa, se implementa como feature, no se simula
leyendo un CSV por sorpresa.

## 7. Submodels

### 7.1 Necesidades y homeostasis

`necesidades.evolucionar` sube sed y baja energía/salud con las tasas de
`SimConfig` (`tasa_sed = 0.16`, `tasa_energia = 0.15`, `tasa_salud = 0.6`),
moduladas por los beneficios de las técnicas que el individuo conoce
(`beneficios.conocidos`). La sequía multiplica la sed (`FACTOR_SED_SEQUIA =
1.1`) y la regeneración (`FACTOR_REGENERACION_SEQUIA = 0.75`); el invierno
reduce la regeneración a la mitad (`REGENERACION_INVIERNO = 0.5`). La salud a
0 mata; el depredador muerde antes de la comprobación de muerte
(`Simulacion.step`).

### 7.2 Acciones e instinto

`core.acciones` define el vocabulario (`beber`, `comer`, `descansar`,
`moverse`, `hablar`, `tallar`, `frotar_madera`, `ensenar`, `cuidar`, `pintar`,
`huir`) y aplica cada verbo. La política por defecto es `tribal/agents/instinto.py`:
elige la acción que resuelve la necesidad más urgente, deambula si no hay
urgencia y reacciona al depredador. `Simulacion._elegir` usa esta política
cuando no hay intención LLM válida o cuando la intención no se puede aplicar
(`_aplicar_accion` devuelve `False`).

Las prácticas hacen avanzar ramas del árbol: comer/tallar → lítica, frotar
madera → fuego, hablar → lenguaje, enseñar/cuidar → roles, pintar → simbólico
(`PRACTICAS` en `tribal/sim.py`). Un nodo nuevo como mucho por tick
(`descubierto` en `step`): el árbol avanza al ritmo de la tribu, no de golpe.

### 7.3 Recursos, parches y depredador

`recursos.regenerar` rellena cada fuente hasta su capacidad con la
regeneración de su tipo, penalizada por sequía/invierno. `recursos.migrar`
reubica un parche agotado solo en crisis espacial (`config.migracion` y
`_en_crisis_espacial`), con cooldown entre `ticks_migracion // 5` y
`ticks_migracion` (3000 por defecto): la escasez acorta la espera. En calma el
parche se regenera en el sitio y la memoria del conformista sigue siendo
válida. `depredador.mover` persigue a la presa viva más cercana, muerde con
`DANO = 30` y `COOLDOWN = 80`; `Simulacion._enterrar` retira a los muertos y
registra la muerte.

### 7.4 Transmisión cultural

Es el conjunto de reglas que decide si una técnica o una costumbre pasa de un
individuo a otro. Se implementa en `tribal/culture/transmision.py` y
`tribal/core/acciones.py`:

| Regla | Qué hace el código |
|---|---|
| **Canales** | `Canal = "ensenanza" | "imitacion"`; se cuentan por separado porque su fidelidad no es la misma |
| **Enseñanza** | Exige `maestro.edad >= madurez`, distancia ≤ `DISTANCIA_ENSENANZA = 2.0`, una habilidad pendiente y lenguaje (`proto_palabras` activo). Probabilidad `min(1, 0.5 * inteligencia * cercania)` (`PROB_ENSENANZA = 0.5`). Sin lenguaje el intento se anota `perdido` |
| **Imitación** | Cualquier observador a ≤ `RADIO_IMITACION = 2.0` que no sepa la habilidad. Probabilidad `min(1, 0.4 * inteligencia * cercania)` (`PROB_IMITACION = 0.4`) |
| **Resultados** | `integro` si la habilidad se aprende; `perdido` si falla la tirada o falta el lenguaje; `degradado` cuando se imita el uso del nodo sin la habilidad que lo sustenta (`Simulacion`, `tribal/sim.py`). El test `test_transmision_fidelidad` exige `imitacion.degradado > 0` |
| **Registro** | `transmision.Registro.anotar` suma por canal y por rasgo; `fidelidad(canal)` = íntegros / eventos; `perdida(canal)` = perdidos / eventos; conserva los últimos `MAX_ULTIMOS = 40` eventos con detalle |
| **Persistencia de un nodo** | Un nodo activo sin portadores durante `TICKS_SIN_PORTADOR = 120` ticks se apaga con `Grafo.apagar`; no se borra. `portadores` cuenta quienes saben la habilidad del nodo o todos si es práctica situacional |
| **Tradiciones** | Nacen de la imitación repetida (nivel 2, `origen = interaccion`); como mucho `MAX_POR_RAMA = 1` por rama; se apagan tras `TICKS_SIN_IMITACION = 1200` ticks sin imitación (`tradiciones.sostener`) |
| **Copia social de memoria** | `instinto._copiar_memoria` copia el parche recordado por otro; `social.RegistroSocial` mide fiabilidad (parche vigente con comida) y experiencia local del demostrador. Sin copias, `fiabilidad` y `experiencia_media_demostrador` salen `null`, no 0.0 |

La ventana de «copia tras migración» es `social.VENTANA_TRAS_MIGRACION = 300`
ticks; se publica como tasa (`resumen()["social"]`) para no confundir volumen
con probabilidad.

### 7.5 Grafo, nodos y KPI

`tribal/culture/grafo.py::Grafo` guarda nodos, aristas, imitaciones y el seed.
`ramas.py` define el catálogo y `ramas.nodos_semilla()` el arranque mínimo.
Cada nodo tiene `origen`: `arbol` (nivel 0, lo fuerza el motor), `combinacion`
o `llm` (nivel 1, unión plausible no prevista) e `interaccion` (nivel 2, nace
de la dinámica social y persiste). `Grafo.cuenta_kpi`, `pct_fuera_seed` y
`pct_emergentes` son la fuente de las dos cifras de §8.

### 7.6 Cultura narrativa y canales asíncronos

- **Narración:** `Simulacion._hito` registra la entrada en el diario y pide una
  frase a `ColaLLM.narrar`; si no cabe en la cola, la entrada queda sin
  narrador, y si la inferencia falla después, el hito sigue registrado y llega
  sin texto.
- **Diálogo:** una decisión de `hablar` con vecino y nivel ≥ 1 abre un
  intercambio; el turno 1 se anota ya y `_solicitar_dialogo` pide la réplica
  con cadencia `DIALOGO_CADA_TICKS = 30`. En nivel 0 (gestos) el motor pone los
  dos turnos sin gastar cola (`_anotar_dialogo`).
- **Relato:** cuando nace un nodo simbólico (`ritual`, `mito`), se pide el
  texto a `ColaLLM.solicitar_relato`; `relato.validar` exige nodo simbólico,
  activo, con la descripción del árbol y recorta a `MAX_TEXTO = 240`. El motor
  no inventa el mito si el modelo no contesta.
- **Era:** cada `ERA_CADA_TICKS = 500` ticks se pide un resumen de lo ya
  ocurrido (`_pedir_era_si_toca`); `era.validar` normaliza y recorta a 240.
  No es una etapa que imponga rumbo: solo se publica.
- **Propuesta de nodo:** cada `PROPUESTA_CADA_TICKS = 100` ticks y solo en
  crisis (`_proponer_si_toca`), o cuando un divergente experimenta, se pide al
  inventor un cruce. El catálogo no viaja en el prompt: el motor valida con
  `propuestas.validar` antes de inscribir.

### 7.7 LLM: candidatas, decisión y validación

`candidatas.candidatas` devuelve 2–4 acciones viables para el estado (beber
solo con agua al alcance, comer solo con comida, huir solo con depredador
encima; si queda una sola, añade `moverse` a un tile pisable). `_hay_dilema`
solo encola cuando hay conflicto real. `decision.decidir_con_candidatas`
construye el cuerpo de `/api/chat` con el `enum` restringido, temperatura 0,3 y
`num_predict = 64`; después valida: una acción fuera de candidatas o que viola
una restricción dura se sustituye por la mejor candidata por reglas
(`corregida = True`). Un fallo de transporte no es una elección: devuelve sin
decisión y el instinto manda.

### 7.8 Persistencia y telemetría

`tribal/store/repositorio.py::Repositorio` escribe la partida en SQLite
(`--db`): mundo, individuos, grafo, aristas, diario, telemetría y contadores.
`Simulacion._guardar` vuelca cada `ticks_guardado = 300` ticks; `_telemetria`
añade una muestra cada `ticks_telemetria = 60`. `reanudar` reconstruye el
estado y las migraciones de bases antiguas (`_migrar_nodos_semilla`) escriben
el seed mínimo que la partida tuvo de verdad, nunca `[]`.

## 8. Observation

### 8.1 Qué publica el motor

| Salida | Contenido | Dónde |
|---|---|---|
| `Simulacion.resumen()` | Seed, ticks, población inicial/final, nacimientos, muertes, medias, genes, habilidades, depredador, saliencia, cultura (incluye `pct_fuera_seed`/`pct_emergentes`), social, transmisión, LLM, era, novedad | `tribal/sim.py::resumen` |
| `Simulacion.muestra()` | Foto por intervalo para telemetría; la última coincide con `resumen()` | `tribal/sim.py::muestra` |
| Tabla `telemetria` | Una fila por `ticks_telemetria = 60` ticks | `store/repositorio.py` |
| `report telemetry` | Serie de muestras y contadores LLM | `tribal/cli.py` |
| `report culture` | Grafo, novedad, trayectoria, transmisión y era | `tribal/cli.py` |
| `report kpi` | Hitos, porcentajes, era y veredicto sobre una base | `tribal/culture/kpi.py` |
| `export obsidian` | Un vault markdown por nodo y arista | `tribal/store/export.py` |
| Diario | Entradas de hitos, diálogos y narraciones | `tribal/culture/diario.py` |

`resumen()` es determinista y no incluye tiempos de reloj de pared
(`Simulacion.resumen`). Los contadores del LLM (enviadas, aplicadas,
descartadas, fallos, corregidas, en vuelo) sí dependen del ritmo real y se
publican aparte.

### 8.2 El criterio SQL

El criterio de hecho de `objetivo.md` §3.2 se comprueba con esta consulta,
ejecutada **tal cual** sobre la base de una partida:

```sql
SELECT
    ROUND(100.0 * SUM(CASE WHEN n.id NOT IN (
               SELECT value FROM json_each(
                   (SELECT nodos_semilla FROM mundo ORDER BY tick DESC LIMIT 1)
               )
           ) THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_fuera_seed,
    ROUND(100.0 * SUM(CASE WHEN n.origen IN ('combinacion', 'interaccion', 'llm')
           THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_emergentes
FROM nodos n
WHERE n.estado = 'activo';
```

- **Denominador:** todos los nodos activos, incluidos los del seed. Excluirlos
  daría 100 % por construcción.
- **Umbral doble:** veredicto = 4/4 hitos **y** `pct_fuera_seed >= 50.0`
  **y** `pct_emergentes >= 50.0` (`UMBRAL_PCT = 50.0` en
  `tribal/culture/kpi.py`).
- **Implementación:** `kpi.evaluar` abre la base con `Repositorio`, reconstruye
  el grafo y publica el veredicto con `Grafo.cuenta_kpi`, `pct_fuera_seed` y
  `pct_emergentes`. `tests/test_kpi.py` ejecuta la consulta literal sobre la
  misma base y compara con `evaluar`; esa es la garantía de que la prosa y la
  implementación no se separan.
- **Qué mide y qué no:** las dos cifras miden **procedencia**, no emergencia.
  Un nodo puede ser nuevo, estar aislado, no transmitirse y no cambiar la
  conducta de nadie. La emergencia cultural exige además novedad estructural,
  retención y efecto conductual (`vault/01_PROYECTO/kpi-emergencia.md`).

### 8.3 El ODD describe, no valida

Este documento no es una prueba de que Tribal funcione. Es una descripción
reproducible: dice qué entidades hay, cómo se planifican, qué submodelos
existen y cómo se observa el resultado. La validación es otra cosa:

- los tests (`uv run pytest -q`, `./init.sh`);
- la consulta SQL de §8.2 sobre una partida guardada;
- el gate del arnés (`uv run python -m agents --json run harness gate`).

Si el ODD y el código discrepan, manda el código; la discrepancia se anota en
§10 y se arregla en otra feature. Si el ODD y un resultado discrepan, manda el
resultado: el ODD no puede convertir en verde una partida que la consulta
suspende.

## 9. Receta de reproducción

Para repetir una traza del motor:

```bash
# Partida determinista, sin LLM (todo instinto)
uv run python -m tribal run --headless --ticks 3000 --seed 42 --db tribu.db

# Partida con LLM determinista (stub + síncrono)
uv run python -m tribal run --headless --ticks 3000 --seed 42 --db tribu.db \
  --llm stub --llm-sincrono

# Observación del criterio
uv run python -m tribal report kpi --db tribu.db
```

Con la misma semilla, la misma `SimConfig` y el backend determinista, la traza
del motor es la misma. Con `--llm http` no lo es: la latencia y la temperatura
0,3 hacen que el tick de llegada y el texto cambien; el ODD no promete lo
contrario.

## 10. Discrepancias y límites encontrados

Se escriben aquí porque el ODD debe describir el código, no la documentación
anterior. **DOC-DISCREPANCIAS (2026-12-01)** corrigió seis en su sitio
(documentación o código, con test) y comprobó que uno era falso. **El ODD se
usa como validación de lo implementado**: cuando discrepa, gana el código y se
corrige el documento; no se reescribe el código para que diga lo que decía la
prosa.

1. **`degradado` sí se emite (afirmación falsa del ODD original).**
   `tribal/culture/transmision.py` declara
   `Resultado = Literal["integro", "degradado", "perdido"]` y «degradado» es
   copiar la práctica sin la habilidad que la sustenta. `Simulacion`
   (`tribal/sim.py`) lo emite al imitar el uso de un nodo sin la habilidad, y
   `tests/test_transmision_fidelidad.py` exige `imitacion.degradado > 0`. No se
   añadió otro camino: se corrigió esta afirmación.
2. **`cliente.py` no es el hilo.** Resuelto: `arquitectura.md` §2.3 describe
   `cliente.py` como cliente HTTP sin hilo propio y atribuye el hilo
   `tribal-llm` a `cola.py::ColaLLM._arrancar`/`_bucle`.
3. **`seleccion.py` y `aplicar.py` no existen.** Resuelto: retirados de
   `arquitectura.md` §2.3 y de su árbol §4.1; la selección vive en
   `Simulacion._encolar_dilema` y la aplicación en
   `Simulacion._intencion_llm`/`_drenar` con `decision.py`. Un test comprueba
   que la lista de `tribal/llm/` del árbol cita solo módulos existentes.
4. **«En paralelo» es concurrencia con la simulación, no entre inferencias.**
   Resuelto: `concepto.md` §4 y §12 dicen ahora segundo plano/una inferencia a
   la vez; `ColaLLM._bucle` es un único hilo.
5. **180 ticks ≈ 3 s solo a 60 fps.** Es un límite, no una discrepancia: la
   equivalencia solo se cumple en el bucle con reloj; en headless no hay
   limitador. La caducidad es del modelo, no del reloj.
6. **Borde de la ventana de decisión.** Documentado sin cambiar el borde: una
   respuesta aceptada en `R + 180` se guarda y `_intencion_llm` la rechaza en
   el tick siguiente, así que deja **179 ticks efectivos en decisiones** y
   **180 en propuestas**, que se aplican en el mismo `_drenar`.
   `VENTANA_POR_DEFECTO` sigue en 180.
7. **Propuestas tardías sin contador.** Corregido: `drenar_propuestas`
   incrementa `descartadas` cuando una propuesta caduca, igual que `drenar`;
   `tests/test_llm_cola.py` lo ancla.

## 11. Referencias

- Grimm, V., Railsback, S. F., Vincenot, C. E., Berger, U., Gallagher, C.,
  DeAngelis, D. L., Edmonds, B., Ge, J., Giske, J., Groeneveld, J., Johnston,
  A. S. A., Milles, A., Nabe-Nielsen, J., Polhill, J. G., Radchuk, V.,
  Rohwäder, M.-S., Stillman, R. A., Thiele, J. C. y Ayllón, D. (2020). *The
  ODD Protocol for Describing Agent-Based and Other Simulation Models: A
  Second Update to Improve Clarity, Replication, and Structural Realism*.
  JASSS 23(2) 7. DOI `10.18564/jasss.4259`. Copia:
  `docs/papers/md/grimm-2020.md`, PDF `docs/papers/pdf/grimm-2020.pdf`.
- `vault/01_PROYECTO/objetivo.md` §3: criterio de hecho, hitos y SQL.
- `vault/01_PROYECTO/kpi-emergencia.md`: qué falta para llamar emergencia a la
  procedencia.
- `vault/01_PROYECTO/arquitectura.md`: plan técnico; sus discrepancias con el
  código actual se anotan en §10.
