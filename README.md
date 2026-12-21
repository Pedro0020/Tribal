# 🏹 Tribal

![Python](https://img.shields.io/badge/Python-3.12+-blue?logo=python&logoColor=white)
![Version](https://img.shields.io/badge/Version-0.1.104-green)
![Author](https://img.shields.io/badge/Author-Pedro0020-blueviolet)

**Versión:** 0.1.104

> Una banda de homínidos despierta en un mundo hostil sin nada y, generación tras generación, **la civilización aparece sola**.

Este repositorio construye una simulación en **2D pixel-art** donde 8–15 agentes con necesidades, memoria y personalidad viven en tiempo real, y donde la **cultura** (herramientas, fuego, lenguaje, rituales, mitos) emerge de su dinámica y no de un guion. Cuando hay un dilema real, un LLM local acotado **elige entre 2–4 candidatas** que filtran las reglas; no simula a la persona ni decide por ella.

El objetivo no es dibujar una tribu: es un experimento observable sobre cómo nace la cultura sin que nadie la escriba.

## Documentación

| Documento | Contenido |
|---|---|
| [`vault/01_PROYECTO/concepto.md`](vault/01_PROYECTO/concepto.md) | Concepto principal: agentes, memoria, evolución, espontaneidad, riesgos y fases |
| [`vault/01_PROYECTO/stack-tecnologico.md`](vault/01_PROYECTO/stack-tecnologico.md) | Stack y el porqué de cada decisión técnica |
| [`vault/01_PROYECTO/objetivo.md`](vault/01_PROYECTO/objetivo.md) | Objetivo: problema, usuario, criterio de hecho medible y fuera de alcance |
| [`vault/01_PROYECTO/arquitectura.md`](vault/01_PROYECTO/arquitectura.md) | Plan técnico — lo escribe la feature `DESIGN-001` |
| [`vault/01_PROYECTO/odd-tribal.md`](vault/01_PROYECTO/odd-tribal.md) | Descripción ODD del modelo: paso continuo, hilo asíncrono, caducidad, transmisión y criterio SQL |
| [`docs/art/README.md`](docs/art/README.md) | Kit de arte 16 px: paleta cerrada, personajes, tilesets y el mapa |

## Criterio de éxito

La tribu pasa de **cero** a **fuego + una herramienta compuesta + proto-lenguaje + un mito**, **al menos la mitad de los nodos activos no estaban en el seed inicial** y **al menos la mitad nacieron fuera del catálogo** (`combinacion`/`interaccion`/`llm`). Todo lo demás (escala, gráficos, duración) está al servicio de ese momento. El KPI exacto y la consulta que lo comprueba están en [`objetivo.md`](vault/01_PROYECTO/objetivo.md#3-criterio-de-hecho).

### Documentación alineada con el código (2026-12-01)

`DOC-DISCREPANCIAS` corrigió seis de los siete desajustes de ODD §10 en su
sitio: `arquitectura.md` ya no cita `seleccion.py`/`aplicar.py` ni atribuye el
hilo a `cliente.py`; `concepto.md` habla de concurrencia con una inferencia a
la vez; la ventana efectiva queda documentada (179 ticks en decisiones, 180 en
propuestas) y `drenar_propuestas` cuenta las caducadas. El séptimo era falso:
`degradado` ya se emite y un test lo exige. El ODD se usa como validación de lo
implementado; cuando discrepa, gana el código.

## Flujo de trabajo: spec → plan → tareas

| Paso | Feature | Produce |
|---|---|---|
| **Spec** (qué se resuelve) | `SCOPE-001` | `vault/01_PROYECTO/objetivo.md` |
| **Plan** (cómo se resuelve) | `DESIGN-001` | `vault/01_PROYECTO/arquitectura.md` |
| **Tareas** | `CORE-001`, `QA-001`, … | `harness/featureslist.json` |

Ninguna feature se cierra sin que `./init.sh` pase en verde. El protocolo completo está en [`AGENTS.md`](AGENTS.md).

## Rúbrica de cierre y mutation testing

`harness finish` no solo exige la puerta: aplica la rúbrica de `agents/rubric.py`.
Sin evidencia real no cierra; sin informe del reviewer (`harness/progress/reviewer-<ID>.md`)
tampoco; y el informe tiene que declarar su confianza en una línea `Certeza: X`
(0-1). Por debajo de `0.6` el cierre se rechaza: una revisión que duda no es un
`done`, y el umbral no se baja desde dentro.

Dos herramientas quitan el «a ojo» al reviewer:

```bash
# ¿Los tests muerden? Muta un operador y corre la suite: un superviviente es un hueco.
uv run python -m agents --json run mutation run_mutation_testing \
  --target tribal/culture/era.py --tests tests/test_era.py
# Complejidad x cobertura por función (CRAP > 30 = riesgo de cambio).
uv run python -m agents --json run mutation crap_report --target tribal/culture/era.py
python tools/guardrail.py    # eval/exec/os.system/shell=True; exención: `# guardrail: allow`
```

`tools/mutate.py` muta comparaciones, operadores booleanos y literales
(`<` → `>=`, `and` → `or`, `True` → `False`) y restaura el fichero en un
`finally`. Es determinista y está acotado (`--max-mutants`, 20 por defecto):
mismos mutantes y mismo orden en cada pasada, con techo de tiempo.

## Inicio rápido

```bash
make setup     # uv sync + hooks
make init      # la puerta: ¿se puede trabajar?
make run       # ejecuta el paquete
make check     # lint + typecheck + test + arnés
```

## Cómo ver el proyecto

Ruta mínima para clonar, jugar, guardar y comprobar el criterio de éxito. Las
salidas están verificadas sobre esta versión; los detalles de cada pieza están
en los apartados siguientes.

### 1. Instalar y abrir la puerta

```bash
git clone https://github.com/Pedro0020/Tribal.git && cd Tribal
uv sync --extra dev        # juego + tests; solo el juego: uv sync
./init.sh                  # entorno, arnés y suite de tests
uv run python -m tribal --version
# tribal 0.1.104
```

### 2. Arrancar Ollama y crear `tribal-llm` (opcional)

La tribu funciona sin LLM; para ver al modelo decidir hay que tener el servicio
y el alias:

```bash
ollama serve
ollama pull qwen2.5:3b-instruct-q8_0
ollama create tribal-llm -f tribal.Modelfile
uv run python -m tribal llm selfcheck --json
# {"disponible": true, "endpoint": "http://127.0.0.1:11434", "modelo": "tribal-llm",
#  "modelo_presente": true, "latencia_ms": 55.9, "error": null,
#  "embeddings": {"backend": "hashing", "usa_gpu": false, "dim": 256}}
```

La latencia cambia entre ejecuciones; lo que importa es `disponible` y
`modelo_presente`. Los detalles están en
[Arranque de Ollama y el modelo `tribal-llm`](#arranque-de-ollama-y-el-modelo-tribal-llm).

### 3. Jugar y guardar una partida

```bash
uv run python -m tribal run                                      # ventana 60 fps
uv run python -m tribal run --headless --json --ticks 600        # resumen JSON
uv run python -m tribal run --headless --llm stub --llm-sincrono \
    --ticks 1200 --seed 1 --db tribu.db --fresh                  # partida guardada
```

`--db` escribe la partida en SQLite; si la base ya existe, `run` la reanuda en
vez de negarse a abrirla. `--fresh` la borra y empieza de cero, y `--resume`
también la continúa desde el tick guardado. `--llm stub
--llm-sincrono` es el modo reproducible: backend falso, sin red, decisión
resuelta en el tick. El resumen incluye población, genoma, habilidades, nodos
por origen, diario, memoria, la red de interacción (`red`: densidad de
contactos por pareja posible y heterogeneidad de los parches) y los contadores
del LLM. Las secciones §4-§6 leen
esa misma base; §7 la sustituye por la corrida real con `--fresh`.

La difusión se publica dentro de `red` (`red.difusion`, 2026-11-30): cada 25
ticks cuenta los vivos que saben la habilidad del primer nodo con habilidad
descubierto y de ahí saca alcance (`alcance_max`), primer portador
(`tick_primer_portador`), tick al 50 % de la población (`tick_50`) y velocidad
(portadores por 100 ticks hasta ese 50 %). Solo se mide en las cinco
combinaciones: en el resto del árbol `portadores` es la población entera y no
distingue difusión. Sin nodo con habilidad la serie está vacía y el alcance es
`null`, no `0.0`.

12 individuos, 1200 ticks, sin LLM. Con migración (`crisis` espacial, sin
temporal) y sin ella (`migracion=false`):

| Semilla | Alcance máx. con migración | Alcance máx. sin migración | `tick_50` |
|---|---|---|---|
| 42 | 0.4000 (`turnos_de_vigilia`) | 0.3333 | — |
| 1 | 0.0833 (`cuchillo_al_fuego`) | 0.0833 | — |
| 2 | 0.3125 (`cuchillo_al_fuego`) | 0.3125 | — |

Ninguna combinación llega a la mitad de la tribu en 1200 ticks, así que
`tick_50` y `velocidad` salen `null`: el umbral no se cruza, no es un cálculo
roto. El contraste con/sin migración es plano salvo la semilla 42 y **no es
pareado** (misma semilla diverge en la primera migración). Tabla completa,
serie y límites en
[`vault/01_PROYECTO/veredicto-garg-2021.md`](vault/01_PROYECTO/veredicto-garg-2021.md).

Para volver a mirar esa partida sin simular:

```bash
uv run python -m tribal report db --db tribu.db
# seed 1  tick 1200  poblacion 18  estacion sin estacion
# nodos 28  aristas 25  arbol 23  combinacion 0  interaccion 5  llm 0
# diario 5  telemetria 20  recursos 89  recuerdos 0
```

### 4. Leer la telemetría y el KPI

`report telemetry --db` lee la tabla `telemetria` de la partida guardada (no
simula) y la resume por intervalo:

```bash
uv run python -m tribal report telemetry --db tribu.db
# db tribu.db  muestras 20  ticks 60..1200
#   tick  pob  div  conf  neut  nodos  aristas  energia  sed
#     60   12    3     5     4     22       19    76.77  17.22
#    120   12    3     5     4     22       19    69.76  27.39
#    ...
#   1200   18    5     7     6     27       24    59.95  38.38
uv run python -m tribal report telemetry --db tribu.db --json   # lista de muestras
uv run python -m tribal report telemetry --db tribu.db --csv    # CSV con cabecera
```

`report kpi --db` aplica `objetivo.md` §3 sobre los nodos activos y publica el
veredicto:

```bash
uv run python -m tribal report kpi --db tribu.db
# db tribu.db
#   fuego                  si
#   herramienta_compuesta  no
#   proto_lenguaje         si
#   mito                   si
#   pct_fuera_seed          78.6 % (22/28, umbral 50.0 %)
#   pct_emergentes          17.9 % (5/28, umbral 50.0 %)
#   era                    el viejo se fue y su memoria se quedó en los suyos
#   veredicto              False
```

Cómo se lee: los cuatro hitos de §3.1 tienen que estar activos (`herramienta_compuesta`
exige un nódulo lítico con ≥ 2 aristas entrantes, por eso aquí sale `no`), y el
KPI de §3.2 es doble: el porcentaje de nodos activos que **no estaban en el seed
inicial** —el arranque mínimo, persistido en la partida como
`mundo.nodos_semilla`— y el de **procedencia** por origen. `veredicto` es
`4/4 hitos && pct_fuera_seed >= 50 && pct_emergentes >= 50`. La `era` es el
resumen que el modelo pone a lo que ya pasó (vacía sin LLM): no es una etapa que
el motor imponga. El comando sale con **0** aunque el veredicto sea `False`: es
un informe, no una puerta.

### 5. Exportar a Obsidian

Sobre la partida de 1200 ticks del §3 (`tribu.db`, la misma que lee §4):

```bash
uv run python -m tribal export obsidian --db tribu.db --out vault-tribu/
# export obsidian: 28 nodos, 25 aristas, 29 ficheros -> vault-tribu
```

En Obsidian, **Abrir carpeta como bóveda** sobre `vault-tribu/`: `index.md`
resume el grafo y cada nota enlaza a sus vecinas con `[[wikilinks]]`. El export
es determinista e idempotente.

### 6. Consultar el grafo

Sobre la misma partida de 1200 ticks del §3:

```bash
uv run python -m tribal culture ask --db tribu.db --query "que ruta llevo al fuego"
# pregunta: que ruta llevo al fuego
# intencion: ruta
# destino: ahuyentar_depredadores - Ahuyentar depredadores
# camino (5 pasos):
#   1. observar_rayo - Observar el rayo  [rama fuego | origen arbol | autor 2 | tick 3]
#   2. conservar_brasas - Conservar brasas  <- observar_rayo  [rama fuego | origen arbol | autor 2 | tick 6]
#   ...
#   5. ahuyentar_depredadores - Ahuyentar depredadores  <- cocinar  [rama fuego | origen arbol | autor 4 | tick 10]
uv run python -m tribal culture ask --db tribu.db --query "que nodos se apagaron"
# no hay nodos apagados
```

La respuesta sale de `nodos` + `aristas`, sin inventar citas; una pregunta sin
respuesta no es un error (exit 0).

### 7. La brecha del modelo real (77.8 % fuera del seed, 14.8 % de procedencia por origen, `False`)

*Histórico, fórmula anterior; la medición vigente está en §7.1.*

La partida de cierre es la que deja el comando de esta sección, y **pisa**
`tribu.db` con `--fresh`: a partir de aquí la base es la corrida real y no la de
1200 ticks de §3-§6. El `tribu.db` de la raíz es ese artefacto (gitignored) y
con el KPI vigente (§11) se lee así:

```bash
uv run python -m tribal report kpi --db tribu.db
# db tribu.db
#   fuego                  si
#   herramienta_compuesta  si
#   proto_lenguaje         si
#   mito                   si
#   pct_fuera_seed          77.8 % (21/27, umbral 50.0 %)
#   pct_emergentes          14.8 % (4/27, umbral 50.0 %)
#   era                    (sin era: sin LLM)
#   veredicto              False
```

Los cuatro hitos están y **el seed se supera** (21 de 27 nodos activos no
estaban en el arranque mínimo), pero el criterio es doble (§11): con 4/27 de
procedencia por origen el veredicto es **`False`**. *Histórico, fórmula anterior;
la medición vigente está en §7.1.* Los 27 activos se
reparten en `{arbol: 23, combinacion: 4, interaccion: 0, llm: 0}` y esas cuatro
combinaciones son las del catálogo: el modelo real no aportó ningún nodo nuevo,
así que la tribu recorrió el catálogo y se quedó ahí. **En esta partida** la
brecha está en el canal del modelo, no en el KPI; no es una ablación de esta
partida: el control `--llm off` existe en la puerta (misma semilla y ticks:
**30.3 %** frente al **50.0 %** del `script`), pero no se ha corrido sobre
`tribu.db` a igual configuración ni con el modelo real, así que no prueba que el
modelo no pueda generar cultura. El inventario de qué sostiene cada afirmación
y qué falta está en
[`veredicto-larooij-tornberg-2025.md`](vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md).

*Cifra histórica, fórmula anterior; la medición vigente está en §7.1.*

Así se produjo esa base. Requiere Ollama con `tribal-llm`; **no se ha vuelto a
correr**: lo que se publica arriba es el KPI medido sobre el artefacto guardado,
no una corrida nueva.

```bash
uv run python -m tribal llm selfcheck --json     # servicio y modelo presentes
uv run python -m tribal run --llm http --ticks 3000 --seed 1 --crisis \
    --db tribu.db --fresh                        # ventana 60 fps, ~60 s
```

El bucle headless sin throttle corre a ~2 ms/tick y no da ventana al modelo, así
que la corrida de cierre se hace a 60 fps. El diagnóstico completo está en
[`arquitectura.md`](vault/01_PROYECTO/arquitectura.md#95-el-criterio-de-hecho-medido-report-kpi-f3-006).

El `tribu.db` de la raíz **no se commitea** (`.gitignore` ignora `*.db`): tras
clonar hay que generar el tuyo. Una partida con `--llm stub` da su propio
porcentaje y no se compara con el del modelo. Lo reproducible es el mecanismo,
no el número del modelo.

### 7.1 Medición vigente con el modelo real (2026-11-29)

Corrida real contra Ollama (`tribal-llm`), **3 semillas fijas (1-3), 1200 ticks**,
reloj real y timeout de 120 s por inferencia. `--fps 60` duerme 1/60 s por tick,
así que la ventana de validez de 180 ticks dura 3 s como en el juego; sin él la
ventana dura ~0.4 s y **toda** respuesta del modelo llega tarde y se descarta:

```bash
uv run python -m tribal report gate-f2 --llm http --no-llm-sincrono \
  --fps 60 --timeout 120 --seeds 1-3 --ticks 1200 --json
```

| seed | activos | arbol | comb | inter | llm | %seed | %emerg | hitos | KPI | estructural |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 32 | 23 | 5 | 4 | 0 | 81.2 | 28.1 | 4/4 | False | False |
| 2 | 32 | 23 | 5 | 4 | 0 | 81.2 | 28.1 | 4/4 | False | False |
| 3 | 30 | 23 | 4 | 3 | 0 | 80.0 | 23.3 | 4/4 | False | False |

`%seed` = `pct_fuera_seed`, `%emerg` = `pct_emergentes`; `hitos` es el 4/4 de
§3.1. El **veredicto KPI** es `hitos && pct_fuera_seed >= 50 && pct_emergentes >= 50`
y da **0/3 semillas**; el **estructural** de gate-f2 (K=5 nodos fuera, al menos
un `llm`, concentración top-3 y rechazo demostrado) también da **0/3**.

El modelo **sí respondió** en esta corrida —la era está puesta
(`Epipaleolítico`/`Paleolítico`) y la cola mide su latencia—, pero no dejó
ningún nodo suyo (`llm: 0` en los 3 casos): de sus propuestas, 0 se aceptaron y
las que llegaron a contar se rechazaron por `prerrequisito` (seed 2) o `formato`
(seed 3):

| seed | enviadas | aplicadas | descartadas | fallos | latencia n | primera ms | mediana ms | p95 sin 1ª ms |
|---|---|---|---|---|---|---|---|---|
| 1 | 15 | 3 | 12 | 0 | 12 | 1123.5 | 991.7 | 1117.5 |
| 2 | 16 | 1 | 15 | 0 | 14 | 992.3 | 989.3 | 1149.2 |
| 3 | 10 | 0 | 11 | 0 | 9 | 1060.6 | 1078.0 | 1190.3 |

`latencia` es por decisión resuelta (media de 1 s en esta máquina); `primera` es
el cold start, aparte. Tiempo total de pared del comando completo (3 semillas):
**70.9 s**. Las `descartadas` incluyen lo que queda en vuelo al cerrar la
partida; no se esconden.

**Por qué cambia la cifra.** La fórmula anterior medía **solo**
`pct_emergentes` (14.8 % histórico). La vigente exige los cuatro hitos **y** los
dos umbrales del 50 % a la vez: `pct_fuera_seed` **y** `pct_emergentes`. Con
1200 ticks y reloj real la tribu acumula tradiciones (`interaccion`), así que
`pct_emergentes` sube a 23-28 %, pero sigue por debajo del 50 %: el veredicto
es `False` por el canal del modelo y por la procedencia por origen, no por los
hitos. Las cifras históricas de §7 y del criterio de hecho **no se sustituyen**:
siguen ahí como serie anterior.

**No son comparables por duración.** Esta corrida es **3 semillas × 1200 ticks**;
el 14.8 % histórico es **una** partida de **3000 ticks** (seed 1, §11) y la
puerta por defecto corre **5 × 3000**. Más ticks son más ocasiones de acumular
tradiciones y de que el modelo llegue a tiempo, así que el salto 14.8 → 23-28 %
**no se atribuye solo a la fórmula**: cambian a la vez la duración, el número de
semillas y el resolver asíncrono, y §7.1 no aísla ninguno de los tres.

### 8. Comprobar que se reproduce

```bash
uv run pytest tests/test_final.py -q
# ..........                                                               [100%]
# 10 passed in 60.11s
```

El test corre **10 semillas** con `--llm stub --llm-sincrono`, 1200 ticks y una
base temporal, y exige que dos procesos dejen el resumen y el `report kpi
--json` **byte a byte iguales**: mismos hitos, mismo porcentaje y mismo
veredicto.

### 8.1. Rendimiento de la suite (2026-12-01)

La suite completa (**1502 tests**) tarda unos 11 min. Tres barridos de 8000
ticks concentraban el coste (229 s, 32 % del total):

| Test | Antes | Después |
|---|---|---|
| `test_divergencia::test_la_crisis_no_es_el_regimen_favorable` | 94.36 s | 93.18 s |
| `test_puerta_f1::test_el_barrido_reproduce_el_limite_del_reparto` | 84.56 s | 85.31 s |
| `test_reproduccion::test_la_crisis_no_es_mas_fertil_que_la_calma` | 49.50 s | reusa (0 s) |
| **Total suite** | **713.09 s** | **657.65 s** |

Se aceleró **sin cambiar ninguna aserción ni semilla**, verificando resultados
idénticos:

- `test_reproduccion` reusa las 6 corridas de 8000 ticks (semillas 1-3, calma y
  crisis) que ya hace `test_divergencia`: misma configuración y la auditoría de
  energía dentro del mismo motor. Se comprobó que el `Brazo` completo, los
  nacimientos y el balance (0 en cada nacimiento) coinciden corrida a corrida.
- `test_export` corre la partida de 600 ticks una vez por módulo y cada test
  recibe una copia de la SQLite (antes: 4 corridas idénticas).
- `test_llm_cola` y `test_saliencia` comparten el par de procesos
  `run --llm stub --llm-sincrono --ticks 300`: se lanzan dos procesos
  independientes una vez y ambos tests verifican que coinciden.

**No se puede acelerar sin perder el test:** los tres barridos no son
reducibles porque el baseline exacto `(1,1)`, el `(0,3)` con reparto y el
margen 1.10 sobre 3 semillas *son* la aserción; y las comparaciones entre
procesos (`test_final` con 40 procesos, `test_semillas`, `PYTHONHASHSEED`)
necesitan el intérprete separado como sujeto. Tampoco se paraleliza la suite:
los tests que miden reloj (`test_f2_http`, `test_llm_cola`) se volverían
inestables.

### 9. Paquete de reproducción por experimento (PAPER-025)

Una corrida con LLM puede dejar su propio paquete, no solo un número:

```bash
uv run python -m tribal replay grabar \
  --dir agents/workspace/replay/mi-corrida --ticks 300 --seed 42
# paquete mi-corrida  motor 0.1.70  modelo tribal-llm
# decisiones 20/28 entradas  tape 94297 bytes (471485 por 100 decisiones)  truncado False

uv run python -m tribal replay reproducir --dir agents/workspace/replay/mi-corrida --json
# {"id": "mi-corrida", ..., "consumidas": 28, "coincide": true}
```

El directorio tiene `tape.jsonl` (una línea por petición con modelo, motor, hash
y prompt exacto, candidatas, esquema, traza, respuesta cruda y validada),
`meta.json` (semilla, ticks, `SimConfig`, tamaños y `hash_resumen`) y un
`README.md`. `reproducir` corre la misma partida **solo desde el tape**: no
abre conexión con Ollama y exige que cada `hash_prompt` y el `hash_resumen`
final coincidan. Si el prompt o el resultado cambian, falla en vez de devolver
otra corrida; si el motor grabado era otro, el informe trae `advertencias` con
las dos versiones. El detalle y los límites están en
`vault/01_PROYECTO/veredicto-baltes-2026.md`.

### 10. Indexar la memoria del arnés (extra opcional)

```bash
uv run python -m agents run rag index
# ✘ [rag.index] chromadb no está instalado. Ejecuta: uv sync --extra rag
uv sync --extra rag        # instala chromadb y repite el comando
```

Sin el extra el índice no se crea, pero el resto del proyecto funciona: el RAG
es una ayuda de búsqueda, no una dependencia del juego.

Las rutas del índice se guardan en POSIX, así que `--file_type vault|prompt` y
`--source harness/progress/` funcionan igual en Windows y en Linux. `agents/tests/`
no se indexa. Un fichero que no esté en UTF-8 se relee como cp1252 y se avisa en
`warnings` (y en `warning_count` del resultado de `index`) en vez de quedar
fuera del índice en silencio.

## Estado tras Fase 1

La Fase 1 está cerrada y **no usa LLM**: todo lo de abajo sale del motor de
reglas y del azar de la semilla.

- **Árbol de conocimiento** con cinco ramas iniciales (lítica, fuego, lenguaje,
  roles y simbólico) —hoy clústeres que se derivan del grafo, no una tabla—,
  niveles, prerrequisitos y `origen` por nodo. Cada rama avanza con una práctica
  real (comer/tallar, frotar madera, hablar, enseñar/cuidar, pintar), no con una
  recompensa al rasgo. → `report culture`.
- **Genoma y habilidades**: ocho rasgos heredables con mutación; las
  habilidades se enseñan e imitan y cambian el rendimiento de la acción.
- **Divergentes y conformistas**: `divergencia` solo elige conducta (radio de
  paseo, experimentar en crisis, memoria condicional a la migración); no toca
  comida, sed, cría ni genoma.
- **Utilidad situacional**: el beneficio de una combinación depende de la
  escasez del recurso, la estación y la densidad de portadores.
- **Gradiente ambiental**: parches que se agotan, migran en crisis y estaciones
  que cambian la regeneración.
- **Puerta F1→F2 medida en la descendencia**: `report gate-f1` compara calma y
  crisis sobre 10 semillas. Veredicto publicado: `S_fec > 0` en crisis 7/10 y
  `S_fec < 0` en calma 7/10 (primaria); el `div%` secundario (4/10) no decide.
- **Sensibilidad al censo (Page & French, 2020)**: `report sensibilidad` barre N
  (8/12/15/25/50), movilidad (paso de cada individuo) y composición familiar
  (zonas de residencia de los fundadores) en las dos puertas y publica
  veredicto, recuentos y estabilidad (población y muertes, media ± desviación)
  por celda. En la corrida publicada (10 semillas, 2000 ticks de F1) el veredicto
  primario de F1 solo se sostiene con N=12: 12 es el escenario del juego, no una
  constante antropológica.
- **Método de sensibilidad (ten Broeke et al., 2016)**: `report cribado` hace
  primero un cribado OFAT (un parámetro cada vez sobre N, movilidad, familias y
  reparto), descarta los ejes que no mueven el veredicto ni el censo, y después
  un factorial 2^k acotado **construido desde los supervivientes** (N y
  movilidad; crisis como contraste fijo), con tamaños de efecto e interacciones
  sobre `div%`. Los supervivientes que no son eje se declaran; si no queda
  ninguno, el factorial no corre. No es Sobol: no publica varianza explicada por
  factor.
- **Calibración ABC contra varios patrones (De Visscher et al., 2024)**:
  `report calibracion` muestrea un prior acotado de N, movilidad y familias y
  puntúa cada candidata contra **seis patrones a la vez** (población final,
  muertes, `pct_fuera_seed`, `pct_emergentes`, `div%` y nodos activos), cada uno
  con su tolerancia. Una candidata que solo reproduce el porcentaje final de
  nodos no previstos se rechaza aunque su distancia salga buena: el ajuste
  necesita al menos un patrón estructural (población, muertes o `div%`). Es ABC
  por rechazo, no ABC completo (sin posterior ni verificación predictiva), y la
  referencia es pseudo-observada por el propio motor, no un dato arqueológico.
- **Telemetría**: `report telemetry` muestrea por intervalo, no por tick; con
  `--db` lee la tabla `telemetria` de una partida guardada y `--csv` la vuelca.

La Fase 2 (LLM) está cerrada y se apoya en lo anterior: la capa de modelo solo
entra cuando hay algo que decidir, y todo lo de esta lista sigue funcionando sin
red ni modelo.

## Capa LLM local (Fase 2)

`tribal/llm/` es la capa aislada que habla con Ollama. `cola.py` es la cola
asíncrona: un hilo daemon (`tribal-llm`) consume una `queue.Queue` acotada,
llama al cliente y deposita la respuesta en otra cola acotada. **El LLM nunca se
llama desde el hilo del bucle**: el tick encola hasta `max_pensando` peticiones
(4 por defecto, por saliencia) —solo si hay dilema real (sed y energía en
conflicto, o salud crítica)— y recoge al final lo que haya llegado.

El prompt de decidir no es el mismo para todos: el estado lleva una `persona`
con los rasgos del genoma (`inteligencia`, `divergencia`, `fuerza`), el
temperamento, las habilidades aprendidas, la saliencia y los hitos propios del
individuo (`tribal/llm/persona.py`). El motor no lee esa descripción —la
validación sigue mirando solo el estado físico—, así que sin `--llm` nada
cambia; con él, dos individuos en el mismo dilema reciben prompts distintos y
pueden elegir distinto, aunque el modelo no «sea» ninguno de los dos: aplica una
heurística sobre el estado y esa persona.

### El modelo es un selector acotado, no un sustituto de una persona

`SISTEMA` (`tribal/llm/esquema.py`) presenta el rol de decisión como **selector
heurístico acotado** entre las candidatas: no simula experiencia, intención ni
emociones humanas, y el motor valida la elección. La distinción no es cosmética:
Gao et al. (2025) midieron ocho LLM como sustitutos de participantes humanos y
encontraron que no reproducen sus distribuciones ni su sensibilidad al diseño,
y que la razón que declaran no coincide con lo que hacen. De ahí la regla de
encuadre que Tribal adopta y que fija `tests/test_paper_gao_2025.py`: el modelo
**elige**, no interpreta a nadie. El veredicto completo, con lo que el paper sí
y no sostiene, está en
[`veredicto-gao-2025.md`](vault/01_PROYECTO/veredicto-gao-2025.md).

Los prompts de texto —cronista, diálogo, relato, era y propuesta— siguen pidiendo
estilo y registro, pero **redactan** la escena en vez de vivirla; ninguno de esos
canales cambia la acción ni el grafo por sí mismo.

**Elección y narración se validan por separado.** `llm eval` publica el acierto
de la elección (`aciertos`, `acierto`, `corregidas`, `sin_decision`) y, en su
propia sección, `narracion {corridas, ok, fallos}` del cronista, que recibe un
hecho ya decidido. La narración no suma ni resta al acierto: una frase que
nombre otra acción no cambia la elección, una frase vacía no convierte una
elección válida en fallo, y una elección inválida se corrige por reglas sin
mirar el texto. Las tres direcciones están en `tests/test_paper_gao_2025.py`.
En la partida, el canal simbólico tiene su propio contador
(`Simulacion.relatos_llm`: solicitados, aplicados, rechazados).

**El `acierto` de `llm eval` no mide calidad.** Está saturado: el instinto sin
LLM acierta 20/20 en la batería y el backend competente también. Ese número
prueba el contrato y el filtrado; la calidad del modelo real no tiene métrica
publicada y aquí se declara **no medida**.

**La conformidad del JSON tampoco mide la calidad de la decisión.**
`tests/test_paper_geng_2025.py` adopta el marco de Geng et al. (2025,
JSONSchemaBench): una tabla de casos válidos e inválidos por cada esquema real
—con cobertura de campos publicada— y la latencia de validar la respuesta, sin
LLM. Un JSON impecable que elige siempre la misma candidata no rompe el esquema
y, aun así, no acierta más que el instinto; la viabilidad la sigue decidiendo
el motor. Veredicto y límites en
[`veredicto-geng-2025.md`](vault/01_PROYECTO/veredicto-geng-2025.md).

**El benchmark de dilemas separa elección, acierto, cumplimiento y justificación.**
`tribal/llm/benchmark.py` carga 20 casos congelados de `tribal/llm/dilemas.json`
—mismo estado, mismas candidatas y semilla 42 para todos los backends— y publica
por backend: elección (respondió una candidata), acierto (era la `esperada`),
cumplimiento (la acción pasa `_violacion`), justificación (la `razon` cita un
hecho verdadero y relevante del estado) y latencia por decisión. La justificación
es un criterio léxico acotado, no una prueba de razonamiento, y se prueba con
casos positivos y negativos. El backend competente elige 20/20 pero justifica
0/20; el control positivo justifica 20/20. Con Ollama (timeout 120 s) `tribal-llm`
elige 20/20, acierta 12/20 y justifica 18/20, con mediana 840,7 ms y p95 979,4 ms:
la primera decisión paga la carga del modelo y con el timeout por defecto de 3 s,
en frío, todas se degradan; en caliente el reviewer midió 19/20 decisiones (1
abstención). Tabla, corrida y límites en
[`veredicto-patil-2025.md`](vault/01_PROYECTO/veredicto-patil-2025.md).

**El enum no cambió nada en esta batería (2026-12-01, GPU, n=20, semilla 42).**
`llm benchmark --backend http --timeout 120` corrió los mismos 20 dilemas con
`--enum` y con `--no-enum` (el `format` conserva el contrato y omite la lista de
candidatas) tras un calentamiento descartado. La GPU está confirmada por
`/api/ps` después de la primera inferencia: `size_vram = 3674336132`, el modelo
entero en VRAM.

| Brazo | n | Elección | Fuera de candidatas | Acierto | Cumplimiento | Justificación | Primera | Mediana | p95 (sin primera) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `--enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 1109,4 ms | 791,2 ms | 921,3 ms |
| `--no-enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 836,5 ms | 808,4 ms | 930,7 ms |

Las dos corridas eligen lo mismo caso a caso; repetidas en orden inverso dan
las mismas cifras (mediana 805–819 ms). Lectura: el modelo ya obedece la lista
de candidatas que viaja en el prompt, así que el `enum` del decodificador no
aporta ni quita aciertos aquí; el `cumplimiento` 20/20 se satura y **no** mide
calidad. La primera decisión de una corrida en caliente cuesta 0,84–1,73 s; la
carga del modelo medida aparte costó 10,58 s. La latencia se publica sin la
primera porque esa no representa la decisión en caliente.

El presupuesto son dos cosas: como mucho `--llm-max-en-vuelo` peticiones
aceptadas sin respuesta (4 por defecto; si está lleno, el individuo sigue por
instinto) y una sola inferencia a la vez, porque el hilo es único. En modo
síncrono la respuesta se resuelve dentro de `encolar`: nunca hay nada en vuelo,
así que ese tope —y el campo `max_en_vuelo` del resumen— solo miden con la cola
asíncrona. Una decisión
vale una **ventana** de 180 ticks (~3 s a 60 fps): si llega más tarde se
descarta en silencio y el individuo sigue por instinto. Una decisión vigente
manda ese tick; si la acción elegida no se puede hacer, el instinto recupera el
turno —una intención no puede congelar a nadie—.

```bash
uv run python -m tribal run --headless --json --llm stub --ticks 1200
uv run python -m tribal run --headless --json --llm stub --llm-sincrono --ticks 1200
uv run python -m tribal run --headless --json --llm http --llm-max-en-vuelo 2 --ticks 1200
```

`--llm off` (default) es la partida de Fase 0/1 y el resumen **no** lleva el
bloque `llm`: nada cambia. Con `stub` un backend falso elige candidata con un
hash del prompt —determinista entre procesos— y sirve para probar el cableado
sin GPU ni red; `--llm-sincrono` resuelve en el mismo tick y es el modo
exactamente reproducible (solo vale con `stub`: con `http` congelaría el tick
hasta el timeout). En asíncrono, el tick en que aterriza una decisión y los
propios contadores `llm` dependen del reloj real: la corrida es reproducible en
el modelo, no en el `resumen()` completo. `--llm http` habla con Ollama y, por
defecto, **calienta el modelo antes del primer tick** (`--warmup`): una
inferencia trivial de ~2,8 s que evita perder la primera decisión por el cold
start. `--no-warmup` lo apaga y deja el comportamiento antiguo.

`resumen()["llm"]` publica `{peticiones, aplicadas, descartadas, fallos,
corregidas, en_vuelo}`; `fallos` son errores del transporte, `corregidas` las
elecciones que el motor tuvo que sustituir por inválidas y `descartadas` lo que
llegó fuera de ventana o quedó pendiente al cerrar. Al acabar la partida la cola se
cierra: deja de aceptar, descarta lo que no había empezado y espera al hilo como
mucho `en_vuelo * (timeout + 1)` —con Ollama caído y 4 en vuelo, ese es el tope
del cierre—, así que `en_vuelo` queda a 0 y no hay hilos vivos. Si el LLM no
responde —Ollama caído, timeout de 3 s, JSON inválido— no hay excepción: el
fallo se cuenta en `fallos` y la tribu sigue por instinto indefinidamente. **No
hay backoff**: el presupuesto de peticiones en vuelo es el único freno.

### Cuánto decide el LLM (telemetría de decisiones)

Las peticiones no son decisiones. `resumen()["llm"]["acciones"]` mide cuántas
acciones aplicó realmente el LLM frente a las que resolvió el instinto, en total
y por tramo de `ticks_telemetria` (60 ticks por defecto):

```json
"acciones": {"llm": 1407, "instinto": 13210, "total": 14617, "pct_llm": 9.6,
             "por_tramo": [{"tramo": 0, "llm": 0, "instinto": 720, "pct_llm": 0.0}, ...]}
```

Una acción cuenta para el LLM **solo si aplicó una `intencion_llm` vigente**. Encolar
una petición no cuenta; tampoco una elección que el motor tuvo que corregir. El
experimento de un divergente y cualquier respaldo del instinto cuentan instinto.
Cada tramo cumple `llm + instinto == total` y `pct_llm` es su porcentaje redondeado
a una décima; los tramos sin acciones (tribu extinta) aparecen con total 0, y sin
capa LLM el bloque `llm` no aparece.

```bash
uv run python -m tribal run --headless --json --llm stub --llm-sincrono \
  --ticks 1200 --seed 42
# stub: 9.6 % (1407/14617)
uv run python -m tribal run --headless --json --llm http --ticks 2000 --seed 1 --crisis
# modelo real: 0.0 % (0/24972); 1 petición enviada y 3 descartadas al cerrar
```

Con `--llm http` el tick corre mucho más rápido que la inferencia: en una partida
corta el modelo puede no llegar a decidir ninguna acción. La métrica lo deja a la
vista en vez de contarlo como uso del LLM.


### Saliencia y pensamiento selectivo (concepto §9b y §10b)

**Divergencia no es saliencia.** `divergencia` (§9b) es temperamento heredado:
cuánto se desvía alguien del grupo. La **saliencia** (§10b) es peso narrativo
**ganado**: cuánto protagonismo ha acumulado por sus actos. Un conformista que
guarda la tradición puede ser más saliente que un divergente cuyas ideas nunca
cuajaron. El motor sube saliencia por hitos —ser el primero en un escalón de
una rama (el primer fuego, la primera palabra, el primer líder), descubrir una
combinación, crear la primera tradición, enseñar una habilidad, sacar a un
herido del pozo o sobrevivir 600 ticks de crisis— y la deja decaer
`0.999` por tick, con techo `SALIENCIA_MAX = 10`. Nunca se calcula desde el
genoma, así que dos historias iguales dan la misma saliencia con cualquier
divergencia (`tribal/agents/saliencia.py`).

Cuando hay más dilemas que presupuesto, `_encolar_dilema` ordena a los
individuos con dilema por `(-saliencia, id)` y encola hasta `max_pensando`
(config, 4 por defecto) y hasta `max_en_vuelo`; los demás siguen por instinto y
se reevalúan el tick siguiente. Así el LLM atiende primero a los protagonistas
emergentes sin que nadie se congele ni el tick se bloquee.

```bash
uv run python -m tribal run --headless --json --llm stub --llm-sincrono --ticks 1200
# ... "saliencia": {"top": [[5, 0.657], [2, 0.455], [8, 0.304]],
#                   "pensamientos": {"2": 1, "3": 287, "5": 173, "9": 307, ...},
#                   "max_pensando": 4, "max_en_vuelo": 0}, ...
```

El modo `--llm-sincrono` es el reproducible: misma semilla, mismo JSON. Con
`--llm stub` **asíncrono** los contadores de `pensamientos`, `llm` y
`max_en_vuelo` varían entre corridas porque el instante en que aterriza cada
respuesta depende del reloj; el top de saliencia puede moverse con ellos. Sin
`--llm-sincrono`, no compares números exactos.

`resumen()["saliencia"]` publica el **top 3** de los vivos con saliencia
positiva, las peticiones aceptadas por individuo (`pensamientos`) y los máximos
observados de individuos que pensaron en un tick y de peticiones en vuelo (este
último, solo con la cola asíncrona; en síncrono vale 0). El
bloque sale también sin LLM —la saliencia se gana igual—, con `pensamientos`
vacío; `sum(pensamientos) == llm.peticiones` siempre.

### Diario y narración (concepto §10)

El motor escribe **lo que pasó**; el LLM solo pone la frase. El diario
(`tribal/culture/diario.py`) anota el primer fuego (`observar_rayo`), la primera
caza en grupo (`caza_cooperativa`), la primera palabra (`proto_palabras`), el
primer rito (`ritual`), la primera tradición y la muerte de cada anciano
(≥ `UMBRAL_ANCIANO = 1500` ticks), más cada diálogo que devuelve una decisión.
Cada hito se ata al nodo que representa el hecho, no al primer escalón de su
rama: `gestos` no es una palabra ni `arte_rupestre` un rito. Cada entrada guarda
`tick`, `tipo`, `texto`, `individuo_id`, `narrador_id` y `narrada`.

**Quién narra lo decide la saliencia (F2-006).** El sujeto del hito cuenta su
propia historia si está en el top-3 de peso narrativo; si no, la cuenta el
individuo con más saliencia, y sin nadie con peso positivo no se pide frase. El
peso es el **área acumulada bajo la curva de saliencia** (cuánto protagonismo
sumó cada individuo en toda la partida), no el valor del tick ni un área
descontada: la instantánea decae, el área que mide la historia no. Así el techo
`SALIENCIA_MAX` no convierte el top-3 en un empate de ids. `narrador_id` queda
en la entrada y es la columna con la que se mide la concentración narrativa de
la puerta F2→F3.

La entrada se registra **siempre**; la narración es opcional:

- Con capa LLM (`--llm stub|http`) el hito encola una petición al cronista —
  una sola frase en español, sin diálogo— sin bloquear el tick. La frase llega
  a la entrada por su propia cola y se guarda **tal cual** la devolvió el
  modelo; `narrada=true`.
- Sin LLM, con el servicio caído, con un timeout, con JSON inválido o sin
  hueco en la cola, el hito queda con `texto=""` y `narrada=false`. El diario
  no pierde nada: la historia es del motor, no del modelo.
- `--llm stub --llm-sincrono` es el modo reproducible: el stub elige la frase
  por hash del prompt, así que misma semilla y mismos ticks dan el mismo
  diario.

La narración es **best-effort**: comparte con las decisiones el presupuesto en
vuelo (4 por defecto), así que en partidas largas una parte de los hitos queda
sin frase (p. ej. 34 entradas / 18 narradas en 6000 ticks) y lo que llega
después de cerrar la cola se descarta. El hecho nunca se pierde; la frase sí.

**El diálogo es de dos turnos cuando hay interlocutor.** El turno 1 es el
`dialogo` que ya traía la decisión y entra en el diario **en el instante en que
se habla**, ya recortado al registro: si la réplica llega, se le pega debajo
(una sola entrada `A: …` / `B: …`, `tipo="dialogo"`, `individuo_id` =
hablante); si no llega —cierre, guardado, timeout o error del modelo—, el turno
1 se queda solo y no se inventa contestación. El texto se indexa dos veces
—`dialogo_N` para el hablante y `dialogo_N_b` para el oyente—, así que los dos
lo recuperan de su propia memoria. Sin vecino, sin hueco en vuelo o sin
cadencia, se anota el turno 1 solo. Un diálogo no se narra: es lo que alguien
dijo, no la frase del cronista, así que su entrada queda con `narrada=false` y
sin `narrador_id`.

**El registro lo impone la rama `lenguaje`, no el modelo**
(`tribal/culture/lenguaje.py`): sin `proto_palabras` no hay palabras —el motor
pone el gesto—, con `proto_palabras` la frase se recorta a tres palabras y con
`vocabulario` pasa entera. Un modelo elocuente no adelanta el lenguaje de la
tribu ni cuando la réplica no llega ni en las últimas palabras de quien habló
antes de morir. La réplica es una inferencia más, con cadencia propia
(`DIALOGO_CADA_TICKS`) y el mismo presupuesto en vuelo, y no caduca: no decide
nada, completa un turno 1 que ya está anotado.

`Diario.ultimas(n)` ordena **por `tick`** (estable para empates), no por orden
de llegada: una decisión asíncrona que aterriza tarde puede anotar un tick
anterior al último hito, y el diario sigue cronológico.
`resumen()["diario"]` publica `{entradas, narradas,
dialogos, ultimas}` con las últimas tres entradas ya ordenadas; el `resumen()`
legible de `run` imprime esas tres y `report diary` usa la misma vista.

```bash
uv run python -m tribal report diary --json --last 5
uv run python -m tribal report diary --llm stub --llm-sincrono
```

```
seed 42  ticks 600  llm stub  entradas 5  narradas 5  dialogos 0
      2  primer_fuego       ind 3   la presa cayó entre varios y la carne alcanzó para todos
      6  primer_rito        ind 3   el grupo reconoció en sí mismo lo que antes solo hacía
      7  primera_tradicion  ind 9   el humo subió y nadie volvió a mirar atrás
     13  primera_caza_grupo ind 3   el gesto se repitió sin que nadie lo mandara
     86  primera_palabra    ind 11  el viejo se fue y su memoria se quedó en los suyos
```

`report diary` corre una partida headless (acepta `--seed`, `--ticks`,
`--last`, `--config`, `--crisis`, `--llm` y `--llm-sincrono`) y publica las
últimas `--last` entradas (5 por defecto). Todavía no lee una partida
persistida: cuando exista `tribu.db` leerá la tabla `diario`.

## Memoria cultural: recuperación, origen y contradicciones

`report memoria` mide la memoria cultural sobre el grafo, el diario y los
últimos eventos de transmisión (`tribal/culture/memoria.py`). Genera casos con
respuesta esperada en tres categorías: **recuperación** (quién descubrió cada
nodo, cuándo nació y si sigue vigente), **atribución** (de qué nodos nace una
combinación, de qué fuente viene un recuerdo y de quién se aprendió un rasgo) y
**contradicción temporal** (dos recuerdos de la misma clave con ticks
distintos). Publica aciertos, fallos y tasa por categoría; sin casos, la tasa es
`None`, no `0.0`.

La consulta no copia el registro: reformula («¿Quién fue el autor de Fricción?»)
y compite contra **distractores** con título y clave parecidos. Por eso el
informe separa `top1` (el reclamo esperado es el primero) de `topk` (está entre
los tres recuperados). `acierto` significa que el reclamo esperado apareció en
el top-3 y que `leer()` filtró por su clave exacta; no se presenta como si
fuera un top-1. De los 13 fallos de top-1, 12 son artefacto de la normalización
por longitud del puntuador (`coincidencias / sqrt(len(tokens))`: el reclamo
real, más largo, pierde contra el distractor aunque comparta los términos) y 1
es ambigüedad real del diario (`muerte_ancestro` repetido); el top-k no los
sufre.

La regla es la de Wu et al. (2025, LongMemEval): recuperar un recuerdo no
demuestra que sea cierto. Una sonda tribal que contradice al diario se publica
con sus dos fuentes y `resolver()`/`leer()` devuelven `None`; una sonda que
coincide no se marca solo por venir de la tribu. El test
`test_un_leer_que_cree_a_la_tribu_rompe_el_benchmark` sustituye `leer()` por uno
que devuelve el recuerdo tribal y comprueba que el caso falla. El detalle y lo
que no sostiene el paper están en
[`veredicto-wu-2025.md`](vault/01_PROYECTO/veredicto-wu-2025.md).

```bash
uv run python -m tribal report memoria --json
uv run python -m tribal report memoria --seed 42 --ticks 2000
```

Salida real (semilla 42, 2000 ticks; a 600 no hay nodos apagados y la rama de
sustitución no se ejecuta):

```
memoria cultural  seed 42  ticks 2000
  recuperacion  60/60  100.0%  top1 50/59  topk 59/59  abst 1
  atribucion    39/39  100.0%  top1 35/39  topk 39/39
  contradiccion 7/7  100.0%  abst 1
  total         106/106  100.0%  top1 85/98  topk 98/98  abst 2
  reclamos 82  consultas 98  coste 106 casos / 10 eventos de transmision
  contradiccion hito:primer_fuego: diario tick 2, tribu tick 52
```

El contrato sale de [`viabilidad-modelo.md`](vault/01_PROYECTO/viabilidad-modelo.md)
y está implementado en `tribal/llm/candidatas.py` + `decision.py`: el modelo
**no genera la acción desde cero**, elige una de las **2–4 candidatas** que
filtran las reglas para ese estado, con few-shot y temperatura 0.3. `candidatas()`
solo ofrece lo físicamente posible —sin agua al alcance no hay `beber`, sin
comida no hay `comer`, sin depredador encima no hay `huir`—; si el filtro deja
una sola opción añade `moverse` a un tile pisable y, si no hay mundo transitable,
deja esa única candidata con el borde documentado: en ese caso no se pide
decisión y manda el instinto. La invariante es 2–4 **siempre que existan al
menos dos acciones viables**. El campo `format` lleva un JSON schema con `accion`
restringida al `enum` de esas candidatas, más `objetivo`, `razon` y `dialogo`;
los textos quedan libres. Es una guía del decodificador, no una garantía (Ollama
puede ignorarla o no implementar todos los campos): por eso el cliente vuelve a
comprobar el `enum` y la viabilidad la decide el motor.

Después de la respuesta, el motor **valida y solo corrige lo inválido**: una
acción fuera de las candidatas o una restricción dura (`huir` sin amenaza,
`beber` sin agua, `comer` sin comida) se sustituye por la mejor candidata por
reglas y se cuenta en `corregidas`; una elección válida no se segundea. Un
fallo de transporte no es una elección que corregir: se cuenta en `fallos` y el
individuo sigue por instinto.

```bash
uv run python -m tribal llm eval --json                    # CI: backend simulado
uv run python -m tribal llm eval --backend http --json     # modelo real
uv run python -m tribal llm eval --replicas 5 --json       # cinco pasadas, no una
```

`llm eval` corre 20 escenarios simples con una acción claramente correcta y
publica `escenarios`, `replicas`, `corridas`, `aciertos`, `acierto`,
`baseline`, `corregidas`, `sin_decision` y `narracion`. En CI usa un **backend
simulado competente** (elige la candidata de mayor utilidad): eso prueba el
contrato y el filtrado, no la calidad de `tribal-llm`; el acierto del modelo
real se mide aparte con `--backend http`, y sin servicio el comando no revienta:
las decisiones quedan `sin_decision` y la tribu sigue por instinto.

`narracion` cuenta el otro canal por separado: `{corridas, ok, fallos}` del
cronista, al que se le pasa un hecho que el motor ya decidió. No entra en
`acierto` ni en `corregidas`; que la frase sea buena, mala o vacía no repara ni
invalida una elección.

`baseline` es lo que elegiría el **instinto sin LLM** en esos mismos escenarios.
Acierta **20/20** porque la batería es trivial —20 estados con una respuesta
claramente correcta—, no por el backend falso: con `--backend http` sin
servicio el baseline sigue en 20/20 y el modelo baja a 0/20. Un 100 % en esta
batería no distingue calidad; sin baseline, se leería como evidencia del
modelo. `--replicas N` repite la batería y reparte el acierto
sobre `corridas` (`escenarios × réplicas`); el valor por defecto es 1, y una
sola pasada no es una medición robusta.

### Contenido simbólico: el mito lo cuenta el modelo (E3)

El árbol trae una **descripción** de cada nodo, pero un mito no es su
descripción: es el relato que la tribu cuenta. Cuando nace un nodo simbólico
—`ritual` o `mito`— la simulación encola una petición más
(`cola.solicitar_relato`) con el nodo y **la historia de la partida** —hitos
vistos, población, tick, estación, semilla— y, cuando llega, el texto se escribe
en el `Nodo` (`Grafo.anotar_contenido`) y se indexa como memoria **tribal**
(`relato_<nodo>`, `tipo="relato"`), así que cualquiera lo recupera.

El motor valida antes de escribir (`tribal/culture/relato.py`): solo los nodos
simbólicos, solo mientras el nodo siga activo y con la descripción del árbol
—un mito ya contado no se reescribe—, y el texto se recorta a
`MAX_TEXTO = 240`. `origen`, `autor` y `tick` no cambian: el relato no toca el
KPI de procedencia. Sin hueco en la cola, sin LLM o con el servicio caído el
nodo se queda con su descripción y no se pierde nada del motor. El contenido
viaja con la partida porque vive en el `Nodo`: SQLite (`nodos.contenido`), el
volcado markdown y la memoria lo conservan; el informe JSON sigue publicando
solo los metadatos del nodo. `Simulacion.relatos_llm` cuenta solicitados,
aplicados y rechazados del canal.

**El relato prueba realismo del diálogo, no validez del mecanismo social.** Que
el texto lo escriba el modelo y persista demuestra que el modelo habla y que el
motor lo guarda; no demuestra que la cultura se transmita. El relato no cambia
`origen`, `autor` ni `tick`, y el KPI sigue midiendo procedencia. El inventario
de qué sostiene cada afirmación sobre cultura está en
[`veredicto-larooij-tornberg-2025.md`](vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md).

El texto lo aporta el modelo; el motor no tiene plantilla. Con `--llm stub` el
texto sale de un banco fijo de seis frases elegidas por hash del prompt: la
corrida es reproducible, pero **dos semillas pueden acabar con el mismo
relato**. Que el contenido siga a la historia se prueba en los tests con un
backend guionizado que responde a lo que lee del prompt
(`test_dos_partidas_con_historia_distinta_escriben_relatos_distintos`), no con
el stub.

### Arranque de Ollama y el modelo `tribal-llm`

Ollama va **como proceso aparte** en `127.0.0.1:11434` (en Windows suele
quedar como app de bandeja). El modelo vive en el almacén de Ollama, no en el
repo; `tribal.Modelfile` (raíz del repo) es la receta reproducible:

```bash
ollama serve                                  # servicio local en 127.0.0.1:11434
ollama pull qwen2.5:3b-instruct-q8_0          # base del Modelfile (~3,4 GB)
ollama create tribal-llm -f tribal.Modelfile  # alias que usa el cliente
uv run python -m tribal llm selfcheck --json
```

`tribal.Modelfile` hereda de `qwen2.5:3b-instruct-q8_0` y fija `num_ctx 8192`,
`temperature 0.7`, `top_p 0.9` y `repeat_penalty 1.1` (stack §2). Las
peticiones de decisión llevan además `temperature 0.3` en `options`, que
**sobreescribe** el default del alias (medido: a `temperature 0` la misma
petición sale idéntica con semillas distintas); el 0.7 solo aplica a quien no
manda `options`.

Cada petición fija además `num_predict` (stack §8): **64** tokens en decisión,
narración y diálogo, **128** en relato, era y propuesta. Una decisión llega a 51
tokens y un relato a 112 (máximos observados en una muestra pequeña), así que 64
deja ≥ 13 de margen; con 32 el modelo corta el JSON a media cadena
(`done_reason: length`) y la respuesta se pierde.

`selfcheck` publica `disponible`, `endpoint`, `modelo`, **`modelo_presente`**
(`true` si `tribal-llm` aparece en `/api/tags`, `false` si el servicio responde
sin él, `null` si no se pudo preguntar), `latencia_ms`, `error` y
`embeddings: {backend, usa_gpu, dim}`. Que no haya servicio **no es un fallo
del comando**: la tribu sigue por instinto.

Sin LLM no se pierde nada del motor: un timeout (3 s), una conexión rechazada
o un JSON inválido se devuelven como `degradado`/`error`, el cliente
**nunca lanza** y la petición se descarta. **No hay backoff**: el presupuesto
de peticiones en vuelo es el único freno, así que con Ollama caído se sigue
encolando dentro de ese tope y cada respuesta que no llega cuenta en `fallos`.

En los tests no se abre red: `--llm stub` usa un backend falso que elige la
candidata por hash del prompt (determinista entre procesos, sin GPU) y
`backend_falso(...)` inyecta respuestas guionizadas; `tests/conftest.py`
bloquea `urllib.request.urlopen` para toda la suite. `--llm-sincrono` resuelve
en el tick y es el modo reproducible; con `http` se rechaza porque congelaría
el bucle hasta el timeout.

Coste esperado en la RTX 2060 (6 GB): **66 tok/s**, **3,6 GB** de VRAM con
contexto 8192 y ~**0,5–1,5 s** por decisión de 3B; `keep_alive` de 5 min deja
la GPU al 0 % entre peticiones pero retiene la VRAM. Por eso `latencia_ms_media`
de `report telemetry` solo es representativa con `--llm http`: con `stub` mide
el tiempo real del backend falso (≈0 ms).

### Cold start del modelo (2026-12-01, GPU)

Con el modelo descargado (`/api/ps` vacío) la primera inferencia paga la carga
en VRAM: **2,8–3,7 s** medidos hoy, por encima del timeout de decisión (3 s) y
de la ventana de validez (180 ticks ≈ 3 s a 60 fps). La cifra de ~6,9 s que
publicó PAPER-024 no se reproduce: hoy el GGUF ya está en la caché de página del
sistema y la carga tarda 3,7 s; lo que decide es que **sigue sin caber en 3 s**.

El camino del motor (`ColaLLM` → `ClienteLLM` → Ollama, ventana de 180 ticks) se
midió contra el servicio real, dos veces por brazo:

| Estrategia | Coste | Primera decisión | ¿Se pierde? |
|---|---|---|---|
| timeout 3 s, sin nada | — | 3003 / 3017 ms, `timed out` | **sí**, 2 de 2 (la 2ª también) |
| `--warmup` al arrancar (elegida) | 2765 / 2917 ms una vez + 3,67 GB VRAM retenidos | 949 / 966 ms | **no** |
| reintento tras timeout | 3,64–3,79 s en el tick | 637–755 ms el 2º intento | sí: el acumulado no cabe en la ventana |
| timeout 10 s o 120 s | 3,7 s en la primera petición | 3729 / 3745 ms | sí: 3,7 s > ventana |

Caliente: mediana **755–790 ms**, p95 **807 ms**, primera tras el warmup
**993 ms**. `size_vram = 3674336132` sobre `size = 3674336132`: etiqueta **GPU**.
La medición en frío se hace con `POST /api/generate
{"model":"tribal-llm","keep_alive":0}` y confirmando `/api/ps` vacío; es
reversible, la siguiente inferencia recarga el modelo. El warmup usa
`TIMEOUT_PRECALENTADO = 10 s` (≈3× la carga medida, y se paga antes de que exista
bucle donde perder un tick). Si el servicio no responde, `run` avisa por stderr
y arranca igual: el motor sigue por instinto.

### Memoria y embeddings (CPU)

`tribal/llm/embeddings.py` indexa los hitos de cultura —nodos del árbol,
combinaciones y tradiciones de `origen=interaccion`— y, además, lo que produce el
LLM: la frase del cronista y el diálogo de cada decisión se indexan al entrar en
el diario. Una petición al LLM lleva así los recuerdos relevantes **con su
texto**, no solo su id: el contexto publica `memoria: [{id, texto, score}]` con el
texto recortado a `MAX_TEXTO_RECUERDO`. `IndiceRecuerdos.buscar()` devuelve top-k
por coseno con orden estable (score y luego id) y **nunca corre en el hilo de
render ni en el del LLM**: se consulta al construir el contexto, en el hilo del
bucle. La guarda lo comprueba por nombre de hilo y por pila de llamadas.

Cada recuerdo se asocia a un individuo (`individuo_id`) o a la tribu (`None`).
`IndiceRecuerdos.recuperar(consulta, individuo, k)` devuelve solo lo propio y lo
tribal: la consulta de un individuo no trae recuerdos de otro. Los vínculos que
ampliarían esa visibilidad (familia, alianzas) llegan con el motor social
(`SOCIAL`).

El backend por defecto es `EmbedderHashing`: bag-of-words con hash estable
(blake2b, no `hash()`) en 256 dimensiones y L2 normalizado, así que mismo texto →
mismo vector **en cualquier proceso**. `EmbedderOllama` es el backend real
opcional (`POST /api/embed`, sin dependencias); se pide en CPU porque la VRAM es
del LLM (stack §2 y §7) —`usa_gpu=false` es la intención declarada, el
dispositivo lo decide Ollama— y si el servicio no está devuelve un vector nulo en
vez de lanzar. Sin capa LLM el índice no se crea y el resumen publica
`memoria: {recuerdos, recuperaciones}` a cero.

## Ejecutar (Fase 0)

La Fase 0 es una tribu de 8–15 individuos en un mapa top-down de 60×34 tiles
(960×544 px) con cuatro necesidades —energía, sed, salud y social— que
evolucionan por tick. Cada individuo nace con un **genoma** de ocho rasgos heredables
(velocidad, metabolismo, longevidad, fuerza, resistencia, inteligencia, salud
y divergencia) que modula cuánto avanza, cuánto gasta y cuánto vive. Las
parejas adultas y bien alimentadas tienen crías junto al agua, que heredan la
media de sus progenitores con una mutación pequeña; con la edad llega la
muerte. Un **depredador** recorre el mapa, persigue a la presa viva más cercana
y la muerde: quien lo ve cerca huye en un sprint. De ahí salen dos
comportamientos que nadie guioniza —la tribu se agolpa en los lagos y huye en
manada— y que la puerta F0→F1 mide. Cada individuo sabe hacer cosas
(**habilidades**) que se aprenden enseñando o imitando, nunca por genoma.
Todavía **no** hay LLM: en Fase 1 el árbol de conocimiento se recorre con
prácticas reales de la tribu —comer y tallar, frotar madera, hablar,
enseñar/cuidar y pintar— y se consulta con `report culture` (siguiente
apartado).

```bash
uv run python -m tribal run                                      # ventana 60 fps, 12 individuos
uv run python -m tribal run --headless --ticks 600 --json        # una partida, resumen JSON
uv run python -m tribal run --seed 7 --benchmark --headless --ticks 600
```

![Fase 0: la tribu junto al lago con un depredador acechando](docs/img/fase0-puerta.png)

En la ventana se ve el mapa a 960×632 px (60×34 tiles de 16 px + 14 de HUD
+ 60 de crónica + 14 de ayuda).
Desde el 2026-12-01 los **tiles, personajes y props salen del kit de
`docs/art/kit-16px`**: los tilesets Wang cubren hierba, agua y bosque directos
por `TipoTile`; los cuatro personajes del kit se eligen con un mapeo
determinista (anciano por edad, chamán si el genoma es divergente o si sabe
enseñar, recolectora o cazador según sexo) y se dibujan a **24×24 px con los
pies anclados al borde inferior del tile**, usando una de las **8 rotaciones**
de la hoja según su último movimiento (al pararse conservan la última); la
dirección vive en la vista, no en el individuo, así que no entra en `resumen()`
ni cambia la partida. El centro de cada parche de comida lleva su
prop (bayas, rocas). El **campamento** añade tres tipis, una hoguera compartida,
una cueva y un sílex del kit (`render.campamento(mundo)` expone sus celdas): los
centros salen de `_centros_familia` con un `Random(seed)` propio, el fuego se
pone en el centroide ponderado por tierra habitable y la cueva y el sílex se
eligen por hash del mapa, así que la misma semilla da siempre el mismo campamento
incluso cambiando `PYTHONHASHSEED`. Del fuego a cada tipi va un **sendero de
tierra** del tileset `tierra-hierba.png`: es un overlay dibujado en la capa
cacheada, no un `TipoTile` nuevo —no cambia `pisable`, ni `tiles`, ni el JSON de
la partida—. Si falta un PNG —o todo `docs/art`— cada pieza cae al
dibujo procedural de siempre, ampliado ×2, sin excepción. El depredador sigue
siendo el cuadrúpedo oscuro de ojo rojo y el HUD mantiene tick, población y
media de energía y sed; la estación solo aparece cuando hay una activa y, sin
LLM, el campo `era` no se muestra (ni el guion). La ayuda de teclas ocupa su
propia banda de 14 px debajo del mapa, sin tapar la última fila; entre el mapa
y la ayuda va la **banda de crónica** de 5 líneas (60 px): pinta las entradas
del diario —hitos, muertes, tradiciones y diálogos— con su tick y su tipo, en
cola FIFO y durante 180 ticks (3 s a 60 fps) cada una, sin tapar el mapa. Sin
LLM el texto va vacío, pero el tick y el tipo siguen viéndose. Un parche
agotado se marca con el punto gris de 2×2 y, con estaciones, otoño e invierno
tiñen el mapa y el HUD dice cuál toca.
La **hierba pura** ya no es un verde plano: 16 niveles de **dithering por
píxel** reparten los tres verdes de `docs/art/palette.json` (`grass-dark`,
`grass-light`, `leaf`) según un ruido continuo normalizado y un hash
determinista de (x, y); el grano se ve dentro de cada tile de 16×16 y las
transiciones no forman bloques (las celdas de transición siguen saliendo del
kit). Todo lo que se dibuja procedural
—terreno, props, marcadores y personajes— usa solo los 20 colores de la
paleta, también en otoño e invierno (el tinte recolorea dentro de la paleta,
sin alfa). Cada personaje y prop proyecta una **sombra de 1 px abajo-derecha**
(color `shadow`) y árboles, parches, actores y marcadores se pintan por frame
**ordenados por la y de su base**: lo que está más abajo tapa a lo que está más
arriba. Solo el terreno, los senderos y el tinte de estación se cachean **una
vez por mapa, campamento y estación** y se reutilizan entre frames: con 73
individuos `dibujar_frame` tarda ~1,4 ms de media sobre 200 frames. Lo que cambia cada tick (árboles,
parches, tribu, depredadores, marcadores de recursos y HUD) se pinta por frame;
a 5x el coste dominante es `step()` del motor, no el render.
**ESC** o cerrar la ventana termina la partida.

Salida real de `uv run python -m tribal run --headless --ticks 600 --json`
(recortada a las claves de la partida; el resumen completo añade genoma,
habilidades, parches, nodos y aristas):

```jsonc
{"seed": 42, "ticks": 600, "poblacion_inicial": 12, "poblacion_final": 16, "
 "nacimientos": 4, "muertes": 0, "media_energia": 75.23, "media_sed": 34.51,
 "tradiciones": 5, "intentos_divergentes": 0, "combinaciones_logradas": 0,
 "escasez": {"agua": 0.0, "bayas": 0.075, "caza": 0.125}, "migraciones": 0,
 "pct_fuera_seed": 78.6,
 "nodos_semilla": ["arte_rupestre", "cazador", "gestos", "guijarro",
                   "observar_rayo", "recolectora"],
 "nodos_por_origen": {"arbol": 23, "combinacion": 0, "interaccion": 5, "llm": 0},
 "nivel_max": 2, "memoria": {"recuerdos": 0, "recuperaciones": 0},
 "diario": {"entradas": 5, "narradas": 0, "dialogos": 0},
 "era": {"texto": "", "tick": 0, "clusters": [{"rama": "litica", "nodos": 6,
          "nivel_max": 4}, "..."]},
 "config": {"seed": 42, "individuos": 12, "crisis": false, "ticks_guardado": 300,
            "ticks_telemetria": 60, "...": "..."}}
// recortado: el resumen completo añade genoma, habilidades, parches, nodos y aristas
```

`--seed 7 --benchmark --headless --ticks 600` (comprueba el presupuesto de
16,67 ms/tick; sale con código != 0 si no cabe):

```
seed 7  ticks 600  poblacion 12 -> 14
muertes 1  nacimientos 3  individuos movidos 13
depredadores 1  ataques 5  agrupamiento max 10  huidas 105
media energia 70.93  media sed 39.51
estacion sin estacion  parches 17  migraciones 0
diario entradas 5  narradas 0  dialogos 0
     14  primera_caza_grupo (sin narracion)
     60  primera_palabra    (sin narracion)
    433  primera_tradicion  (sin narracion)
```

y en **stderr** (el `ms/tick` no entra en el resumen, que es determinista; su
valor varía unas centésimas entre ejecuciones):

```
benchmark: 0.65 ms/tick, cabe en 16.67 ms
```

Opciones de `run`: `--seed` (default 42), `--individuos` (8–15, default 12),
`--config` (fichero JSON), `--ticks` (`0` = sin límite en ventana; obligatorio
> 0 con `--headless`), `--crisis` (sequía: menos capacidad de carga de agua y
bayas, más sed y más intentos divergentes), `--headless`, `--json`, `--db`
(escribe la partida en SQLite y la reanuda si ya existe), `--fresh` (borra esa
base y empieza de cero), `--resume` (sigue desde el tick guardado) y
`--benchmark`.

## Árbol de conocimiento (Fase 1)

El **árbol de plausibilidad** de concepto §8 vive en `tribal/culture/arbol.py`:
cinco ramas iniciales (lítica, fuego, lenguaje, roles y simbólico) con niveles y
prerrequisitos. Los nodos de nivel 0 no exigen nada; el resto pide los
anteriores de su rama y dos cruzan ramas a propósito (el `mito` necesita
`proto_palabras` y `ritual`: sin palabras ni ceremonia sería una anécdota, y el
`lider` necesita `anciano` y `caza_cooperativa`).

En Fase 1 cada rama avanza con una **práctica** que el instinto elige en el
tramo ocioso, no con una recompensa al rasgo. La tabla está en
`PRACTICAS` (`tribal/sim.py`) y los verbos en `tribal/core/acciones.py`:

| Rama | Práctica | Condición | Efecto |
|---|---|---|---|
| `litica` | comer | bayas o caza al alcance | recupera energía (y exige `recolectar`) |
| `litica` | tallar | junto a bosque | gasta 0,5 de energía |
| `fuego` | frotar_madera | junto a bosque | gasta 1,0 de energía |
| `lenguaje` | hablar | otro individuo a ≤2 tiles | con `proto_palabras` activo, puede transmitir una habilidad |
| `roles` | enseñar | aprendiz a ≤2 tiles **y** `proto_palabras` activo | transmite una habilidad |
| `roles` | cuidar | herido a ≤2 tiles (salud < 100) | +0,5 de salud al atendido, −0,2 al cuidador |
| `simbolico` | pintar | junto a bosque o agua | consume el tick y 0,2 de energía |

El **reparto** (`compartir`) no es una práctica cultural ni una recompensa:
quien tiene excedente por encima de 75 de energía transfiere una ración de 10
al vecino con hambre (≤30) a ≤2 tiles. La energía sale de su propia reserva,
así que el dador no gana saliencia, habilidad ni aptitud; lo que cambia es la
distribución. El resumen publica `reparto` —eventos, energía transferida,
varianza y CV del consumo neto, CV de la energía entre vivos y muertes por
inanición—. Viene **apagado por defecto** (`reparto=false`): sin capturas
independientes por forager —la premisa del paper— a 1200 ticks apenas se
activa, y en crisis acelera el agotamiento de reservas. En el barrido F1 de
8000 ticks el **exceso crisis − calma** de extinciones pasa de 0 (1/1 en el
baseline) a +3 (0/3 con reparto), y el reparto también mueve la calma (semilla
1: 18 → 36 vivos; semilla 3: 4 → 51). `reparto=true` lo enciende para medir el
contraste con la misma semilla
(`vault/01_PROYECTO/veredicto-winterhalder-1986.md`).

La **novedad estructural** sigue la idea de `novelty search` (Lehman & Stanley,
2011): un grafo no es nuevo por sumar nodos, sino por distinguirse de las formas
que ya aparecieron. `tribal/culture/novedad.py` describe el estado activo con
las etiquetas de clúster que ya deriva `ramas` —una marca por rama y una por
arista entre ramas distintas— y mide la distancia Jaccard mínima a un archivo
acotado de formas anteriores (200, FIFO). Un nodo redundante en una rama
existente no mueve la huella; un clúster nuevo o una arista entre ramas sí. El
archivo viaja con la partida y `resumen()["novedad"]` publica `distancia_min`,
`aporta_estructura`, `archivo` y `estructura`; `report culture` lo incluye. Con
semilla 42, 12 individuos y crisis durante 1200 ticks el grafo llega a 33 nodos
pero solo a 7 formas (`vault/01_PROYECTO/veredicto-lehman-stanley-2011.md`).

La **calidad** se publica aparte. Pugh, Soros & Stanley (2016) definen
*quality-diversity* como dos ejes que se reportan a la vez y no se funden: qué
región se ocupa y cómo de bien se hace dentro. Siguiendo esa regla,
`tribal/culture/efecto.py` mide el otro eje sobre lo ocurrido en la partida —la
utilidad media realmente aplicada a cada nodo, los vivos que saben su habilidad
y su energía media— y `resumen()["efecto"]` lo publica por nodo con una nota de
atribución. `report culture` enseña `novedad` y `efecto` en secciones hermanas,
sin índice combinado: una cultura puede ser nueva y no servir para nada (0.0 de
novedad y ninguna técnica con efecto), o útil y vieja (raedera en una rama que
ya existía). El motor no premia ninguna de las dos: la saliencia solo sube por
hitos narrativos, no por novedad ni por utilidad
(`vault/01_PROYECTO/veredicto-pugh-2016.md`).

La **trayectoria** responde a la pregunta que ninguna foto responde: ¿sigue
produciendo el sistema formas nuevas o se quedó quieto? Dolson, Vostinar, Wiser
& Ofria (2019) proponen sus medidas como series temporales, y
`tribal/culture/trayectoria.py` anota cada 10 ticks la novedad del archivo, la
complejidad (tamaño de la huella: clústeres más aristas entre clústeres) y los
nichos ocupados (clústeres con una técnica con efecto cuyo portador sigue vivo).
Publica el acumulado de patrones no redundantes y su **pendiente en la última
ventana, por 100 ticks**: 0 = dejó de producir formas, positiva = sigue
produciendo, y `None` mientras no haya dos ventanas. Con semilla 42, 12
individuos y crisis durante 1200 ticks la tribu produce sus 7 formas distintas
en los primeros ~50 ticks y pasa los 1150 restantes sin ninguna:
`pendiente 0.0`, `veredicto estanca`, aunque la complejidad suba de 3 a 9
(`vault/01_PROYECTO/veredicto-dolson-2019.md`). La serie está acotada a 300
muestras y viaja con la partida guardada.

Los **motivos** de 2 a 5 nodos (Pržulj, 2007) comparan la forma del grafo sin
quedarse en una foto global: `tribal/culture/graphlets.py` cuenta subgrafos
conexos inducidos y los clasifica por el clúster de cada nodo y por si la arista
cruza clústeres (`=` interna, `x` entre clústeres). Cada tamaño se normaliza por
los subconjuntos posibles `C(N, k)` y se compara con el árbol inicial de
`arbol.ARBOL` y con 20 nulos que conservan tamaño, tipos y grados de
entrada/salida (semilla fija). `report culture` publica `graphlets` con la
distribución, la distancia al inicial, la distancia al nulo, la z máxima por
motivo y la banda **leave-one-out** del real frente a las réplicas.
Con semilla 42, 12 individuos y crisis durante 1200 ticks (CLI por defecto) el
grafo final tiene 33 nodos y 35 aristas: distancias al nulo
`0.082576/0.014819/0.003793/0.001109`; la banda LOO deja el real fuera en
pares (z=9.05), tríos (6.71) y cuádruplas (3.01, rango 2/21 de 21) y dentro en
quíntuplas (-0.65). La z máxima por motivo no es estable entre semillas (con
semillas 1-10 va de 13.0 a 45.65 en k=4), así que la decisión se toma con la
banda LOO, no con ese máximo. El nulo **no conserva** la proporción de aristas
internas/cruzadas (real 28/7; el nulo mezcla ambos tipos): parte de la
separación tipada viene de ahí y se declara como límite. Se acota a 60 nodos y
20.000 subgrafos por tamaño; si recorta, el informe lo declara con
`acotado`/`truncado`. El informe de 33 nodos tarda ~1.8 s la primera vez y
queda memoizado por estructura
(`vault/01_PROYECTO/veredicto-przulj-2007.md`).

Las **tres dimensiones de emergencia** que pide
`vault/01_PROYECTO/kpi-emergencia.md` —novedad estructural, retención y efecto
conductual— se publican juntas desde `tribal/culture/emergencia.py` con
`report emergencia`, un informe aparte que no toca `run --json`. El documento
era una propuesta; la medición del **2026-11-30** (semilla 42, 1200 ticks,
`--llm off`, sin crisis) da: **novedad media al seed 0.019345** (z 0.4391;
45.0 % de los 20 nulos superados; 28 nodos frente a un seed de 6 sin aristas,
sin separación clara del nulo); **retención medida solo en los nodos con
habilidad**: la corrida no descubre ninguno (`nodos_con_habilidad: 0`), así que
`portadores_verificables` es **0** y `pct_retenidos_verificable` es **`n/a`**
con motivo `sin HABILIDAD_POR_NODO` — el 100 % de `pct_retenidos` y la vida
media de 1067.1 son **triviales** porque los nodos sin habilidad nunca pierden
portador; **efecto `n/a`** en esa corrida porque no termina con ningún nodo con
efecto. Con `--crisis` la retención verificable sí se mide (5 nodos con
habilidad, 5 con portador real, 100.0 %) y el efecto también, como
**asociación** y no como causalidad: `caceria_dirigida` +19.09 de energía media
(14 portadores), `canto_ritual` +11.58, `raedera` +11.58, `turnos_de_vigilia`
+19.09 y `cuchillo_al_fuego` −8.76. Dos corridas seguidas dan el mismo JSON byte
a byte (3152 bytes, SHA-256 `5D0C6041…13D04B278`) y el informe publica `huella`,
el mismo digest calculado solo sobre contenido estable (sin la ruta de la base);
los nulos usan su propio `random.Random(42)`, no el de la partida
(`vault/01_PROYECTO/kpi-emergencia.md` §10).

El árbol sigue decidiendo el nivel: una práctica solo descubre el siguiente
escalón si sus prerrequisitos están activos, y como mucho nace **un nodo por
tick**. En calma, la lítica, el fuego, el lenguaje y el símbolo se recorren
en los primeros ticks; los roles esperan a que alguien esté herido (o haya un
aprendiz al que enseñar). El KPI de `objetivo.md` §3.2 mide dos cosas:
`pct_fuera_seed`, cuánto de ese grafo no estaba en el arranque mínimo —sube con
las combinaciones (nivel 1), las tradiciones (nivel 2) **y** los escalones del
catálogo que la tribu ganó jugando— y `pct_emergentes`, el recuento de
procedencia por `origen` que ya se publica en `nodos_por_origen` y en la puerta F2.

Cada nodo nace con su **origen** —`arbol | combinacion | interaccion | llm`,
los niveles de **procedencia** de concepto §8b— escrito en el momento de crearlo
y sin setter para cambiarlo después: es el dato de procedencia con el que se
mide si la cultura se sale del guion. `tribal/culture/grafo.py` es el guardián: un nodo cuyos
prerrequisitos no estén activos **no se descubre** (`PrerequisitoFaltante`), y
redescubrirlo es idempotente. En esta fase el motor recorre el árbol entero
—las prácticas de arriba alimentan las cinco ramas— y las tradiciones pueden
sacarlo del árbol. La Fase 3 lo intenta con dos capas honestas: más nodos de
nivel 1 validadas por el motor y un máximo de una tradición por rama, con efecto
propio y apagado si dejan de imitarse (ver `report kpi`).

### Ramas derivadas (`RAMAS-EMERGENTES`)

La tupla `RAMAS` ya no existe. Una **rama** es un clúster que se computa cuando
el nodo nace (`tribal/culture/ramas.py`): entre los clústers que el nodo toca
—los de sus requisitos y los de sus co-imitadores— gana el de mayor similitud
coseno entre el texto del nodo y el de sus miembros (`EmbedderHashing`,
determinista entre procesos); si ninguno llega al umbral, el nodo **funda su
propia rama** y la etiqueta es su id. La etiqueta es un dato de nacimiento
(`Nodo` es `frozen`): recalcularla al leer cambiaría etiquetas históricas, ids
`tradicion_<rama>_n` y el frontmatter del volcado. El catálogo (`ARBOL`,
`COMBINACIONES`) es el clúster inicial: sus cinco nombres son las **familias**
con efecto conocido, y `ramas.familia` resuelve por vecino o por texto cuál le
toca a un clúster nuevo (nunca lanza `KeyError`).

Medido con el backend guionizado (semilla 1, 3000 ticks), las 19 propuestas del
modelo caen en el clúster que tocan —su texto es casi el mismo en todas— y no
aparece ninguna rama nueva: el umbral solo se cruza cuando el texto no comparte
nada con lo que lo sostiene. El mecanismo está probado en
`tests/test_ramas.py`, que sí funda ramas.

**Por qué el guion no lo producía.** Tres cosas, medidas (2026-11-30): (1)
`_propuesta` recorre los pares de nodos activos en orden lexicográfico y
`ahuyentar_depredadores` es el primer id, así que las ~19 propuestas aceptadas
no salen de ese bloque; (2) `validar` ancla el texto a los padres («Une X y Y»),
de modo que 46 de los 378 pares de `ARBOL`+`COMBINACIONES` puntúan <0.25 (peor
0.203, `arte_rupestre`+`chaman`), pero ninguno incluye `ahuyentar_depredadores`;
y (3) la co-transmisión amplía los candidatos a los clústers que comparten
imitadores y sube el coseno de casi todos los pares, pero no reduce el censo de
los que fundan: en el grafo del tick 101 son exactamente cinco pares, y de ellos
el guion solo llega a proponer dos —`bifaz`+`ritual`, que funda en el tick 101,
y `bifaz`+`friccion`, que funda en el 301—; los otros tres nunca se proponen.

El fixture `backend_guionizado(diverso=True)` (determinista, sin azar) abre con
esos cinco pares y después sigue explorando el resto por hash. Partida real
(semilla 1, 500 ticks, crisis, 12 individuos): nacen dos clústeres derivados,
`llm_2542a0be2be7` (`bifaz`+`ritual`, tick 101) y `llm_a1219276c786`
(`bifaz`+`friccion`, tick 301), ambos con etiqueta fuera de las cinco familias.
`tests/test_puerta_f2.py::test_backend_diverso_funda_un_cluster_en_partida_real`
comprueba que dos corridas dan el mismo grafo byte a byte. El default
(`llm="script"`) no cambia.

### Sesgo de las propuestas por clúster (`SESGO-PROPUESTA`, 2026-11-30)

El prompt ya no restringía desde `RAMAS-EMERGENTES`: `SISTEMA_PROPUESTA` no
contiene rama, adyacencia ni nivel, y dos tests lo fijan —el prompt sin esas
palabras (mutación «solo de la misma rama» → rojo) y `propuestas.validar`
aceptando padres de ramas distintas (mutación «misma rama» → rojo)—. La
validación local sigue siendo la única puerta.

Se retiró `rama`/`nivel` del contexto **por coherencia**, con efecto no medible:
es un **no-op por construcción**, porque los backends que producen propuestas
aceptadas en la puerta no leen esos campos. `gate_f2._propuesta` filtra los
activos por `id` (`gate_f2.py:530-535`) y compone el par solo con ids, tanto en
`script` como en `diverse`. La tabla lo confirma: el reparto de propuestas
aceptadas por clúster es el mismo con el contexto viejo (`{id, rama, nivel}`) y
el nuevo (`{id}`) —mismo hash de la lista (id, clúster) por semilla.

| semilla | aceptadas | reparto por clúster | hash viejo = nuevo |
|---|---|---|---|
| 1 | 3 | `lenguaje` 1 · `llm_2542a0be2be7` 1 · `llm_a1219276c786` 1 | `015daa72c7e5` |
| 2 | 3 | `lenguaje` 1 · `llm_2542a0be2be7` 1 · `llm_a1219276c786` 1 | `015daa72c7e5` |
| 3 | 3 | `llm_2542a0be2be7` 1 · `llm_2f36221adb6e` 1 · `llm_a1219276c786` 1 | `4f7143fbd8d8` |

`backend_guionizado(diverso=True)`, 600 ticks, crisis, 12 individuos. El único
canal que podría repartir distinto es un modelo real, y con el modelo local no
hay propuestas aceptadas que repartir: en `ABLACION-001`, con `--llm http --fps
60 --timeout 120` y 1200 ticks, la cola da **18 enviadas / 0 aplicadas / 18
descartadas** por ventana (`history.md:2925`) —la decisión tarda 4.70 s y la
ventana es ~3.4 s—. El servicio responde; lo que no llega es la respuesta dentro
de la ventana.

El anclaje «Une <título> y <título>» de `validar` **se probó y se revirtió**.
Semillas 1-3, 1200 ticks, crisis, nodos `llm` por rama resultante:

| backend | semilla | HEAD | sin el anclaje |
|---|---|---|---|
| script | 1 | fuego 7 | litica 7 |
| script | 2 | fuego 7 | litica 6 + 1 fundada |
| script | 3 | fuego 7 | litica 3 + 4 fundadas |
| diverse | 1 | lenguaje 5 + litica 2 | litica 7 |
| diverse | 3 | lenguaje 2 + litica 1 + 2 fundadas | litica 6 + 1 fundada |

No reduce la concentración: la mueve de `fuego` a `litica` con el guion y
colapsa el reparto de `diverse`; además pone en rojo dos tests ajenos
(`test_una_propuesta_nueva_plausible_nace_como_llm` y
`test_backend_diverso_funda_un_cluster_en_partida_real`). Por eso no se aplica.
KPI igual en las dos variantes: `pct_fuera_seed` 87.9 / 83.3 / 83.8,
`pct_emergentes` 45.5 / 41.7 / 37.8, 4/4 hitos y veredicto `False`. Lo que queda
es que `etiquetar` solo deja competir los clústers que tocan los padres, con
`UMBRAL = 0.25`; está fuera de esta feature porque tocar cualquiera de los dos
mueve el censo dorado de pares (0.241-0.249, a menos de 0.01 del umbral) y
exige remedir y actualizar `PARES_E2E` y el escenario a la vez.

```bash
uv run python -m tribal report culture             # legible
uv run python -m tribal report culture --json      # nodos, pct_fuera_seed, novedad, efecto, trayectoria y graphlets
uv run python -m tribal report culture --seed 7 --ticks 900 --crisis
uv run python -m tribal report emergencia --seed 42 --ticks 1200 --llm off --json  # las tres dimensiones
```

El JSON incluye `fuera_arbol`: la lista de nodos que no son escalones del árbol
con su `origen` (`combinacion`, `interaccion` o `llm`), su `autor` y su `tick`
—la señal de procedencia—, y `pct_fuera_seed`, uno de los dos umbrales de §3.2,
con su `nodos_semilla`. Cada nodo lleva además `estado` (`activo`/`apagado`) y, si se
apagó, `tick_apagado` y `motivo_apagado`; el informe cuenta `activos`,
`apagados` y `nodos_por_estado`.

## Transmisión y nodos apagados

Una técnica vive mientras quede alguien vivo que pueda practicarla
(`tribal/culture/transmision.py`). Las combinaciones exigen la habilidad que
enseña su descubrimiento (`fabricar`, `fuego`, `cazar`, `ensenar`); el resto del
árbol son prácticas situacionales —tallar, hablar, cuidar, pintar— que puede
ejercer cualquier vivo, así que su portador es cualquier superviviente. Cuando
un nodo pasa `TICKS_SIN_PORTADOR` (120) ticks sin portadores, `Grafo.apagar` lo
deja en estado `apagado`: **no se borra**, conserva su `origen`, su `autor` y su
`tick` de nacimiento, y añade el tick y el motivo del apagado. La cultura
perdida se puede consultar igual que la viva. El apagado se persiste en la
tabla `nodos` (`tick_apagado`, `motivo_apagado`): cerrar y reabrir la partida
conserva cuándo y por qué se perdió la técnica.

Enseñar exige proximidad (≤2 tiles) **y** un nodo de lenguaje previo: sin
`proto_palabras` activo, ni `ensenar` ni `hablar` transfieren una habilidad —
antes de las palabras se puede señalar, pero no contar un procedimiento. La
imitación pasiva no depende del lenguaje ni del temperamento: quien ve usar una
habilidad a ≤2 tiles puede copiarla, y los conformistas también imitan.

**Prestigio propio y elección de modelo (SOCIAL-2).** El prestigio no se deriva
de la saliencia: es un estado del individuo (`tribal/agents/prestigio.py`) que
sube al enseñar (+0,5) o cuidar a un herido (+0,3) y decae `0,999` por tick, con
techo 10. Cuando quien observa tiene **dos o más practicantes visibles** de la
misma habilidad, copia al de más prestigio (desempatan cercanía e `id`); con uno
solo, la imitación es la de siempre y no cuenta como elección. La elección vale
para los dos canales: quien ve usar una habilidad y el conformista que practica
un nodo copiado. El resumen lo publica en `imitaciones_con_eleccion` /
`imitaciones_por_prestigio`.
`prestigio_medio` y `prestigio_max` miden el estado de la tribu.

**Necesidad social.** `Necesidades.social` (0 saciada, 100 aislado) sube 0,08
por tick y se sacia cuando hay un congénere a ≤2 tiles. Al llegar a 60 y no
tener a nadie cerca, el individuo **busca al más próximo** antes de practicar o
pasear: la carencia cambia la conducta, no la salud. El resumen la publica en
`media_social`. La rama es opt-in (`"necesidad_social": true` en el `--config`):
encendida por defecto movía la invariante de crisis de `test_divergencia`
(3/5 extinciones en crisis frente a 0 en calma), el mismo fallo que registra
`history.md` para el intento anterior; apagada, la carencia se sigue midiendo
pero no altera la trayectoria de F1/F2. Para el criterio de imitación con
elección se corre con el flag encendido.

```bash
echo '{"individuos": 15, "familias": 3, "crisis": true, "depredadores": 0,
       "necesidad_social": true}' > social.json
uv run python -m tribal run --llm off --ticks 8000 --seed 6 \
  --config social.json --db social.db --fresh --json
```

`report culture` todavía no lee una partida guardada, así que el informe sale
de simular `--ticks` ticks (600 por defecto) en headless con la semilla y el
`--config` pedidos: mismo seed y mismos ticks, mismo informe. Salida real de
`uv run python -m tribal report culture`:

```
seed 42  ticks 600
nodos 28  aristas 25  activos 28  apagados 0  pct_fuera_seed 78.6  nivel_max 2
  fuego     0  Observar el rayo     (arbol, autor 3, tick 2)
  fuego     1  Conservar brasas     (arbol, autor 3, tick 5)
  fuego     1  Vigilia del fuego    (interaccion, autor 9, tick 8)
  fuego     2  Fricción             (arbol, autor 3, tick 8)
  fuego     3  Cocinar              (arbol, autor 8, tick 9)
  fuego     4  Ahuyentar depredadores (arbol, autor 3, tick 11)
  lenguaje  0  Gestos y gruñidos    (arbol, autor 12, tick 85)
  lenguaje  1  Proto-palabras       (arbol, autor 11, tick 86)
  lenguaje  1  Decires del grupo    (interaccion, autor 11, tick 90)
  lenguaje  2  Vocabulario          (arbol, autor 11, tick 89)
  lenguaje  3  Transmisión eficaz   (arbol, autor 11, tick 90)
  litica    0  Guijarro             (arbol, autor 3, tick 1)
  litica    1  Lasca                (arbol, autor 3, tick 4)
  litica    1  Cantera del grupo    (interaccion, autor 9, tick 7)
  litica    2  Bifaz                (arbol, autor 3, tick 7)
  litica    3  Punta de lanza       (arbol, autor 3, tick 10)
  litica    4  Caza cooperativa     (arbol, autor 3, tick 13)
  roles     0  Cazador              (arbol, autor 14, tick 494)
  roles     0  Recolectora          (arbol, autor 14, tick 496)
  roles     1  Anciano              (arbol, autor 14, tick 498)
  roles     2  Chamán               (arbol, autor 14, tick 501)
  roles     2  Líder                (arbol, autor 14, tick 503)
  roles     2  Reparto aprendido    (interaccion, autor 6, tick 511)
  simbolico 0  Arte rupestre        (arbol, autor 3, tick 3)
  simbolico 1  Ritual               (arbol, autor 3, tick 6)
  simbolico 1  Rito heredado        (interaccion, autor 9, tick 9)
  simbolico 2  Mito                 (arbol, autor 3, tick 87)
  simbolico 3  Identidad del grupo  (arbol, autor 5, tick 88)
```

El orden de la tabla es `(rama, nivel, id)`: ya no hay una tabla de ramas que
dicte el orden —las etiquetas presentes se ordenan por su nombre—, y el
resultado sigue siendo determinista entre procesos.

## Telemetría por intervalo

`report telemetry` corre una partida headless y toma una muestra cada
`--intervalo` ticks (60 por defecto): una fila por intervalo, no por frame.
Cada muestra trae `tick`, `poblacion`, `divergentes`, `conformistas`, `neutros`,
`nodos`, `aristas`, `media_energia` y `media_sed`. Acepta `--seed`, `--ticks`,
`--intervalo`, `--config`, `--crisis`, `--llm` y `--llm-sincrono`. Con
`--llm stub|http` cada muestra añade su bloque `llm`:

```json
"llm": {"peticiones": 70, "aplicadas": 67, "descartadas": 0, "fallos": 0, "latencia_ms_media": 0.1}
```

`peticiones` son las aceptadas por la cola, `aplicadas` las que el motor usó,
`descartadas` las que llegaron fuera de ventana o quedaron pendientes al
cerrar y `fallos` los transportes que no devolvieron decisión.
`latencia_ms_media` es la media real de las inferencias resueltas: solo es
representativa con `--llm http`; con `stub` mide el tiempo del backend falso
(≈0 ms).

```bash
uv run python -m tribal report telemetry                        # tabla legible
uv run python -m tribal report telemetry --json                 # 10 muestras de 600 ticks
uv run python -m tribal report telemetry --seed 7 --ticks 300 --intervalo 30 --crisis
uv run python -m tribal report telemetry --llm stub --llm-sincrono --ticks 300 --intervalo 100
```

Es determinista: mismos `--seed`, `--ticks`, `--intervalo` y `--config`
producen las mismas muestras, y la última coincide con el resumen de `run`
para esa partida. Salida real (600 ticks, intervalo 60 → **10 muestras**, no
600):

```
seed 42  ticks 600  intervalo 60  crisis False  llm off
  tick  pob  div  conf  neut  nodos  aristas  energia  sed
    60   12    3     7     2     15       12    75.56  20.6
   120   12    3     7     2     22       19    71.49  30.32
   180   12    3     7     2     22       19     69.2  40.03
   240   12    3     7     2     22       19    70.71  49.74
   300   12    3     7     2     22       19    66.88  59.46
   360   12    3     7     2     22       19    56.78  58.2
   420   14    3     8     3     22       19    65.89  29.18
   480   14    3     8     3     22       19    60.66  33.85
   540   15    3     8     4     28       25    63.59  26.91
   600   16    3     8     5     28       25    75.23  34.51
```

En JSON es un objeto con `seed`, `ticks`, `intervalo`, `crisis`, `llm` y `muestras`
(recortado a la primera muestra):

```json
{"seed": 42, "ticks": 600, "intervalo": 60, "crisis": false, "llm": "off", "muestras": [{"tick": 60, "poblacion": 12, "divergentes": 3, "conformistas": 7, "neutros": 2, "nodos": 15, "aristas": 12, "media_energia": 75.56, "media_sed": 20.6}]}
```

`report telemetry` sigue simulando; la telemetría de una partida ya escrita se
lee con `--db` (siguiente apartado), que consulta la tabla `telemetria`.

### Telemetría de una partida guardada (F3-004)

`run --db` escribe una fila en `telemetria` cada `ticks_telemetria` ticks (60
por defecto) —100 filas para 6000 ticks, no 6000— con `tick`, `poblacion`,
`n_divergentes`, `n_conformistas`, `n_neutros`, `n_nodos`, `n_aristas`,
`media_energia` y `media_sed`. El muestreo es independiente del volcado
completo: este sigue yendo cada `ticks_guardado` ticks.

`report telemetry --db` **no simula**: lee esa tabla y la publica. `--csv`
escribe UTF-8 con LF, cabecera y una fila por muestra ordenada por tick (sin
PATH vuelca a stdout, también con LF); `--json` devuelve la lista; sin ninguno
de los dos, imprime una tabla legible. Una base sin la tabla `telemetria` o con
la tabla vacía sale con **2**. Abrir una base anterior a F3-004 migra las tres
columnas nuevas sin borrar filas: las muestras heredadas leen `neutros`,
`media_energia` y `media_sed` a 0. Si con `--db` se pasan `--seed`, `--ticks`,
`--intervalo` u otras opciones de simulación, se ignoran con un `warning`.

```bash
uv run python -m tribal report telemetry --db tribu.db               # tabla
uv run python -m tribal report telemetry --db tribu.db --json        # lista
uv run python -m tribal report telemetry --db tribu.db --csv         # CSV a stdout
uv run python -m tribal report telemetry --db tribu.db --csv out/telemetria.csv
```

## Persistencia: guardar y reanudar (F3-001, SAVE-001)

`run --db tribu.db` escribe la partida en una base SQLite (stdlib, sin
dependencias). El volcado es en lote —cada `ticks_guardado` ticks (300 por
defecto) y al cerrar—, no una fila por frame, y es una foto completa del estado:
sustituye lo anterior dentro de una transacción. La tabla `telemetria` se
muestrea aparte, cada `ticks_telemetria` ticks (60 por defecto): 10 filas para
600 ticks. `tribal/store/` es el **único** módulo que importa `sqlite3`; el
resto del producto trabaja contra `Repositorio` (`guardar`, `cargar`,
`instantanea`, `cerrar`).

El esquema es el de stack §5 (`tribal/store/esquema.py`): `individuos`,
`relaciones`, `recursos`, `mundo`, `nodos`, `aristas`, `recuerdos`, `diario` y
`telemetria`; `contadores` guarda el estado de `Simulacion` que no vive en el
mundo. `genoma`, `habilidades`, `personalidad`, `contenido`, `requisitos`,
`clima`, `config`, `tiles`, `rng`, `parches` y `depredadores` van como JSON;
`nodos` guarda además `origen`, `autor` y `tick` en columnas propias porque son
datos de nacimiento y de ellos sale el KPI. La base se abre con
`journal_mode=WAL`.

```bash
uv run python -m tribal run --headless --ticks 600 --db tribu.db
uv run python -m tribal report db --db tribu.db          # legible
uv run python -m tribal report db --db tribu.db --json   # recuentos
```

`run --db` **reanuda una partida existente**: si el fichero ya está, la abre
desde el tick guardado en vez de salir con 2. `tribal run` sin flags hace lo
mismo sobre `data/world.db`, y `--resume` lo pide explícitamente (en headless
sigue exigiendo `--db`). `--fresh` borra esa base y empieza de cero; es la única
vía destructiva de `run` y hay que pedirla explícitamente (`world reset` es la
otra).

### Reanudar (SAVE-001)

`run --db tribu.db --resume` abre la partida y sigue desde el tick guardado,
sumando `--ticks` a los ya vividos. La semilla, la configuración y el estado del
RNG salen de la base, así que reanudar no admite cambiarlos: 300 ticks + cerrar
+ reanudar otros 300 produce el mismo `resumen()` y el mismo `report kpi` que
600 seguidos (mismo seed, sin LLM). El volcado incluye individuos completos
(genoma, necesidades, habilidades, edad, cooldown, saliencia, prestigio,
posición, paseo e intención), mundo (tiles, recursos, parches, depredadores,
estación), grafo, diario, telemetría y los contadores de la simulación.

```bash
uv run python -m tribal run --headless --ticks 300 --db tribu.db   # primera sesión
uv run python -m tribal run --headless --ticks 300 --db tribu.db --resume
```

Junto a la base se escribe `save_meta.json` en cada volcado, **después** del
`COMMIT` y de forma atómica (temporal + `os.replace`). Es un resumen legible,
no la fuente de verdad: `nombre`, `version` del formato, `seed`, `tick`,
`poblacion`, `nodos`, `config` completa, `rng` (versión, 625 enteros y
`gauss_next` de `random.Random.getstate()`) y `creado`/`actualizado`. Si el
proceso muere antes de escribirlo, la base ya está consistente y se puede
reabrir; un fallo al escribirla solo emite un `warning`, no aborta la sesión,
porque la meta es un resumen y no la fuente de verdad.

Sin `--db`, `run --headless` sigue siendo una corrida solo en RAM (medición y
tests). La sesión con ventana usa `data/world.db` por defecto si no se pasa
`--db`.

### Nuevo mundo (RESET-001)

`world reset` deja la partida actual a un lado y crea una tribu nueva en tick 0
con 8-15 individuos (12 por defecto), según concepto §17:

```bash
uv run python -m tribal world reset --db data/world.db           # dice qué haría; sale con 2
uv run python -m tribal world reset --db data/world.db --yes     # archiva y crea otra
uv run python -m tribal world reset --db data/world.db --borrar --yes --seed 99
```

Por defecto **archiva**: mueve `world.db` (con sus `-wal`/`-shm`) y su
`save_meta.json` a `archivo/world-<marca UTC>.db` y
`archivo/world-<marca UTC>.meta.json` junto a la base; `--borrar` los elimina en
vez de archivarlos. Si no había partida, no crea `archivo/` y lo dice («no
habia partida previa»). Como es destructivo, sin `--yes` no toca nada y sale con
**2**. Sin `--db` usa `data/world.db` relativo al directorio actual y lo avisa.
La semilla nueva, si no se pasa `--seed`, sale de `random.SystemRandom()`
(entropía del sistema operativo) y se imprime para poder repetir el mundo.

Salida real de `report db` sobre la partida de 600 ticks:

```
seed 42  tick 600  poblacion 16  estacion sin estacion
nodos 28  aristas 25  arbol 23  combinacion 0  interaccion 5  llm 0
diario 5  telemetria 10  recursos 89  recuerdos 0
```

`report db` no simula ni escribe: abre la base y cuenta. Sale con **2** si el
fichero no existe, no es SQLite o no tiene las tablas de la partida.

`relaciones` y `recuerdos` se crean vacías: el motor todavía no guarda vínculos
y el índice de recuerdos no expone los textos. Reanudar con LLM encendido
reconstruye el mundo pero no la memoria indexada: la garantía de partida exacta
es con la capa LLM apagada.

Dos partidas con semilla distinta producen bases distintas; la misma semilla y
la misma configuración, el mismo estado. `ticks_guardado` se ajusta en el
`--config` y viaja en el resumen dentro de `config`.

## Export a Obsidian (F3-003)

`tribal/store/export.py` vuelca el grafo de cultura a Markdown: un fichero por
nodo con frontmatter (`id`, `rama`, `nivel`, `origen`, `estado`, `autor`,
`tick`, `tick_apagado`), el contenido y una sección **Relaciones** con un
`[[wikilink]]` por cada arista de entrada y de salida. `index.md` resume el
grafo (nodos por origen y estado) y enlaza a todos los nodos: es el mapa desde
el que se navega la constelación.

```bash
uv run python -m tribal export obsidian --db tribu.db --out vault-tribu/
```

Salida real sobre la partida de 600 ticks:

```
export obsidian: 28 nodos, 25 aristas, 29 ficheros -> vault-tribu
```

El slug de cada nota es el `id` del nodo saneado a ASCII (minúsculas, `-` y
`_`); dos títulos iguales no chocan porque el título nunca es el nombre del
fichero, y un choque de saneado se resuelve con sufijo `-2`. La escritura es
determinista e idempotente —nodos ordenados por id, aristas por extremos, UTF-8
sin BOM, LF—: dos ejecuciones seguidas dejan exactamente los mismos bytes. Los
`.md` viejos que ya no correspondan a ningún nodo **no se borran** (el vault
puede tener notas humanas); para un export limpio, vacía la carpeta antes. Sale
con **2** si la base no existe o no es una partida válida.

En Obsidian, **Abrir carpeta como bóveda** sobre `vault-tribu/`: `index.md` es
la nota de entrada y las relaciones ya son enlaces navegables.

## Consultar el grafo (F3-005)

Ver la constelación no basta: `culture ask` le pregunta al grafo guardado, sin
simular ni escribir. Reconoce dos intenciones por palabras clave:

- **ruta** (`ruta`, `camino`, `lleva`/`llevo`, `llega`/`llegar`/`llego`,
  `conecta`, `hasta`): busca el
  nodo por título o id, o la rama si la pregunta la nombra (`litica`, `fuego`,
  `lenguaje`, `roles`, `simbolico`), y devuelve el camino más corto de aristas
  tratadas como no dirigidas, desde la raíz de esa rama hasta el destino. Cada
  paso lleva su `origen` (de nacimiento), `autor`, `tick` y la arista usada.
- **apagados** (`apag*`, `perdid*`, `murieron`/`murio`,
  `fallecieron`/`fallecio`, `desaparecieron`/`desaparecio`): lista los nodos
  `apagado` con
  el tick y el motivo de la pérdida, su autor (el portador original) y el
  último portador conocido; si la base no guarda ese dato, `desconocido`.

```bash
uv run python -m tribal culture ask --db tribu.db --query "que ruta llevo al fuego"
uv run python -m tribal culture ask --db tribu.db --query "que nodos se apagaron"
uv run python -m tribal culture ask --db tribu.db --query "que ruta llevo al fuego" --json
```

Salida real sobre una partida de 5000 ticks (semilla 2, crisis):

```
pregunta: que ruta llevo al fuego
intencion: ruta
destino: tradicion_fuego_1 - Vigilia del fuego
camino (6 pasos):
  1. observar_rayo - Observar el rayo  [rama fuego | origen arbol | autor 5 | tick 9]
  2. conservar_brasas - Conservar brasas  <- observar_rayo  [rama fuego | origen arbol | autor 5 | tick 12]
  3. friccion - Fricción  <- conservar_brasas  [rama fuego | origen arbol | autor 5 | tick 15]
  4. cocinar - Cocinar  <- friccion  [rama fuego | origen arbol | autor 5 | tick 18]
  5. ahuyentar_depredadores - Ahuyentar depredadores  <- cocinar  [rama fuego | origen arbol | autor 5 | tick 21]
  6. tradicion_fuego_1 - Vigilia del fuego  <- ahuyentar_depredadores  [rama fuego | origen interaccion | autor 7 | tick 67]
```

```
pregunta: que nodos se apagaron
intencion: apagados
apagados (3):
  - raedera - Raedera  [rama litica | autor 10 | tick_apagado 2892 | motivo sin portadores | ultimo portador desconocido]
  - caceria_dirigida - Cacería dirigida  [rama roles | autor 10 | tick_apagado 4880 | motivo sin portadores | ultimo portador desconocido]
  - turnos_de_vigilia - Turnos de vigilia  [rama roles | autor 12 | tick_apagado 4880 | motivo sin portadores | ultimo portador desconocido]
```

No inventa citas: cada paso sale de `nodos` + `aristas` y muestra el nodo, su
origen y la arista por la que se llegó. Una pregunta sin respuesta (un nodo o
una rama que no existen) devuelve la lista vacía con `motivo: no encontrado`
y **sale con 0**: preguntar no es un error. Una base que no existe o no es una
partida válida sale con **2**.

## Criterio de hecho: `report kpi` (F3-006)

`objetivo.md` §3 no se cierra con una impresión: se cierra con una consulta. Una
partida está hecha cuando su grafo guardado tiene **un nodo activo de cada uno
de los cuatro hitos** de §3.1 —fuego, herramienta compuesta (nódulo lítico con
≥ 2 aristas entrantes), proto-lenguaje (lenguaje con nivel > 0) y mito— y se
cumplen los **dos umbrales del 50 %** de §3.2: nodos activos fuera del seed
inicial **y** nodos de procedencia por origen (`combinacion`+`interaccion`+`llm`).
`tribal/culture/kpi.py` lee esa partida con `Repositorio` y `report kpi` publica
el veredicto:

```bash
uv run python -m tribal report kpi --db tribu.db
uv run python -m tribal report kpi --db tribu.db --json
```

**El KPI mide contra el seed, no contra un árbol fijo.** Desde
`RAMAS-EMERGENTES`, `objetivo.md` §3.2 cuenta como cultura ganada todo nodo
activo que no estaba en el arranque mínimo, incluidos los escalones del catálogo
que la tribu descubre jugando. El seed —los nodos sin prerrequisitos— se
persiste en cada volcado de la partida (`mundo.nodos_semilla`), así que una base
vieja se mide contra el arranque que tuvo y no contra la tabla de hoy: al abrirla,
la migración le rellena el seed con el arranque mínimo del catálogo. `origen`
sigue publicándose por nodo (`nodos_por_origen`) porque es el dato de nacimiento
que distingue una combinación de una tradición.

**El criterio es doble.** El umbral del 50 % se aplica a **dos** porcentajes, y
el veredicto es `4/4 hitos && pct_fuera_seed >= 50 && pct_emergentes >= 50`:
`pct_fuera_seed` mide lo que la tribu ganó jugando y `pct_emergentes` es el
recuento de procedencia por `origen` (`combinacion`+`interaccion`+`llm`). El
denominador de los dos son **todos** los nodos activos, incluidos los del seed.
Los tres motivos,
por escrito:

- `pct_fuera_seed` es **trivialmente alto** y no basta solo: el grafo nace casi
  vacío, así que con el backend guionizado da 85-88 % casi por construcción; mide
  contra un arranque mínimo, no contra lo que la tribu inventó.
- `pct_emergentes` es la **fórmula anterior** (`origen != 'arbol'`): mantiene la
  continuidad con el 14.8 % histórico y con el 50-55 % del mecanismo, así que la
  serie publicada no se rompe y las corridas viejas se pueden comparar.
- exigir los dos evita que bajar el listón del seed convierta en verde lo que
  antes era rojo: medir contra el arranque mínimo **no** puede ser una forma de
  aprobar una partida que se limita a recorrer el catálogo.

El SQL vigente es el de `objetivo.md` §3.2 y se ejecuta tal cual sobre la base
(si es anterior al cambio, abrirla ya la ha migrado: no hay que tocarla a mano):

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

**Evidencia real (la del modelo, no la del script).** La base de la corrida de
cierre —semilla 1, 3000 ticks, `--crisis`, `--llm http` contra `tribal-llm`—
está en `tribu.db` y se mide sin simular:

```bash
uv run python -m tribal report kpi --db tribu.db
# db tribu.db
#   fuego                  si
#   herramienta_compuesta  si
#   proto_lenguaje         si
#   mito                   si
#   pct_fuera_seed          77.8 % (21/27, umbral 50.0 %)
#   pct_emergentes          14.8 % (4/27, umbral 50.0 %)
#   era                    (sin era: sin LLM)
#   veredicto              False
```

`pct_fuera_seed` supera el umbral, pero `pct_emergentes` no: los 27 activos son
`{arbol: 23, combinacion: 4, interaccion: 0, llm: 0}` y las cuatro combinaciones
están en el catálogo. El modelo real no produjo ningún nodo que se quedara, así
que el veredicto es **`False` por la procedencia por origen**. Esa base es de antes del
canal de era (de ahí `sin era`) y no se ha vuelto a correr aquí: el KPI se ha
medido sobre el artefacto guardado, que es lo que el criterio pide. El
diagnóstico completo está en `vault/01_PROYECTO/arquitectura.md` §9.5.

**Test determinista del mecanismo (no es la evidencia del criterio).** Con el
backend guionizado y semilla fija, `tests/test_kpi.py` da **85.7 % (36/42)** de
`pct_fuera_seed` y **50.0 % (21/42)** de `pct_emergentes`, 4/4 hitos y
`veredicto True`: los dos umbrales, no uno. El barrido de 5 semillas del mismo
backend:

| seed | activos | arbol | comb | inter | llm | %seed | %emergentes | ok |
|---|---|---|---|---|---|---|---|---|
| 1 | 42 | 21 | 2 | 0 | 19 | 85.7 | 50.0 | True |
| 2 | 46 | 23 | 4 | 0 | 19 | 87.0 | 50.0 | True |
| 3 | 46 | 23 | 4 | 0 | 19 | 87.0 | 50.0 | True |
| 4 | 49 | 23 | 3 | 4 | 19 | 87.8 | 53.1 | True |
| 5 | 52 | 23 | 5 | 5 | 19 | 88.5 | 55.8 | True |

`%seed` y `%emergentes` son los dos umbrales de §3.2: activos que no estaban en
el arranque mínimo y recuento por `origen` (`comb` + `inter` + `llm`). No hay
cadenas `comb -> comb`
ni `comb -> llm`: la validación las rechaza (`propuestas.validar`) y el backend
solo propone parejas del árbol/catálogo. Hay como mucho **una tradición por
rama** (`tradicion_<rama>_1`), con identidad propia, efecto cultural (+0.25 de
saliencia al descubrir en su rama), sin `llm` y con apagado a los 1200 ticks
sin imitación. El canal del modelo tiene un turno de invención por reloj cada
100 ticks, además del experimento del divergente: 30 solicitadas, 19 aceptadas,
11 rechazadas por semilla.

El diagnóstico completo está en `vault/01_PROYECTO/arquitectura.md` §9.5. El
`tribu.db` de la raíz (artefacto local, `.gitignore` ignora `*.db`) es la corrida
real y mide 77.8 % de seed y 14.8 % de procedencia por origen, con veredicto `False`; el
test de mecanismo usa su propia base temporal. *Histórico, fórmula anterior; la
medición vigente está en §7.1.*

El `14.8 %` es la traza de **una** partida (seed 1, 3000 ticks): el control
`--llm off` existe en la puerta (misma semilla y ticks: **30.3 %** frente al
**50.0 %** del `script`), pero no se ha corrido sobre `tribu.db` a igual
configuración ni con el modelo real, y no hay réplicas. *Histórico, fórmula
anterior; la medición vigente está en §7.1.* `pct_emergentes` mide
procedencia, no transmisión ni conducta. No demuestra que el canal del modelo no
pueda generar cultura; demuestra que en esa corrida no dejó ningún nodo activo.
El inventario de afirmaciones y sus huecos está en
[`veredicto-larooij-tornberg-2025.md`](vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md).

## Ablaciones de los canales de cultura (ABLACION-001)

Cada canal que sostiene una afirmación de cultura se apaga de uno en uno
(`ensenanza`, `imitacion`, `combinacion`, `interaccion`, `persona`, `relato`,
`llm`) y se mide el KPI antes/después con semillas fijas (1-3 × 1200 ticks). La
tabla completa, con los deltas por semilla, está en
[`ablaciones.md`](vault/01_PROYECTO/ablaciones.md); se reproduce con
`uv run python -m tribal report ablacion --canal todos --seeds 1-3 --ticks 1200`.

Resultado: **8 de las 8 afirmaciones de cultura tienen ablación medida; A4, A5 y
A9 siguen sin ablación; 0 se sostienen como mecanismo social.** Apagar `llm`
(`script`) o `imitacion`/`interaccion`/`combinacion` mueve el KPI; `ensenanza` y
`relato` no lo mueven y se publica el delta exacto.

El modelo real (`--llm http`, `tribal-llm:latest`) se midió el 2026-11-29 con
`--fps 60 --timeout 120`, dos corridas de las semillas 1-3: el servicio contesta
(`/api/chat` ~2,7 s, sin fallos de JSON), pero a 1200 ticks **aporta 0 nodos
`llm` en las seis filas** y el delta no se repite (+2,2/+0,0/+2,3 en una corrida,
+2,2/-2,1/+0,0 en la otra). El motivo medido es la ventana: pedir la decisión en
el tick 236 y recibirla 4,70 s después no cabe en los 180 ticks de validez
(≈ 3,4 s a 60 fps) y `drenar` la descarta (18 enviadas, 0 aplicadas, 18
descartadas). Con `sincrona=True` sí se aplican (2 nodos en 400 ticks, 651 s),
pero 3 × 1200 ticks no caben. Las afirmaciones sobre `tribal-llm` siguen no
sostenidas, y ahora con el número delante.

`report ablacion` acepta `--fps` y `--timeout` y los pasa a `run(pausa_s=...)` y
a `ClienteLLM(timeout=...)`; sin `--fps` con `--llm http` avisa de que la fila
no mide el modelo.

## Configuración y semilla

Una partida se reproduce con **semilla + configuración**: la semilla fija el
azar del mundo y la configuración fija todo lo demás (población, tamaño del
mapa y tasas de desgaste). `SimConfig` (`tribal/config.py`) reúne esos
parámetros, es inmutable y se serializa a JSON; el resumen de la partida los
incluye en su campo `config`, así que una salida inesperada se puede volver a
ejecutar en vez de solo anotarse.

El fichero de ejemplo, commiteado como [`docs/config-ejemplo.json`](docs/config-ejemplo.json),
es exactamente una partida por defecto:

```json
{
  "seed": 42,
  "individuos": 12,
  "ancho": 60,
  "alto": 34,
  "tasa_sed": 0.16,
  "tasa_energia": 0.15,
  "tasa_salud": 0.6,
  "cooldown_reproduccion": 600,
  "depredadores": 1,
  "depredador_activo": true,
  "crisis": false,
  "sequia_ticks": 0,
  "crisis_temporal": true,
  "crisis_espacial": true,
  "migracion": true,
  "ticks_por_estacion": 0,
  "umbral_agotamiento": 0.25,
  "ticks_migracion": 3000
}
```

```bash
uv run python -m tribal run --headless --config docs/config-ejemplo.json --json --ticks 600
```

Las claves que falten toman su default. Es **error** —código 2, mensaje con la
clave y el valor, sin traza— una clave desconocida, `individuos` fuera de
8–15, un mapa menor que 9×9 tiles, una tasa o un `cooldown_reproduccion` ≤ 0,
un `depredadores` negativo, un `depredador_activo`, `crisis`, `crisis_temporal`,
`crisis_espacial` o `migracion` que no sean booleanos, un `sequia_ticks` o un
`ticks_por_estacion` negativos, un `ticks_guardado` ≤ 0, un `umbral_agotamiento`
fuera de (0, 1] o un valor de tipo equivocado (`"ancho": 60.7`,
`"seed": "hola"`, `"individuos": true`).

Precedencia: **CLI > fichero > defaults**. `--seed` y `--individuos` pasados a
mano mandan sobre el fichero (y el resumen refleja los valores efectivos):

```bash
uv run python -m tribal run --headless --config docs/config-ejemplo.json --seed 7 --individuos 9 --json --ticks 30
# ... "seed": 7, "poblacion_inicial": 9, "config": {"seed": 7, "individuos": 9, ...}
```

Una partida más larga enseña la puerta F0→F1 completa:
`uv run python -m tribal run --seed 2 --headless --json --ticks 3000` acaba
con `poblacion_final: 17`, `nacimientos: 16`, `muertes: 11` (ninguna por
mordisco: 0 ataques), `huidas: 1078`, `migraciones: 0` (en calma el parche se
regenera en el sitio) y un `agrupamiento_max: 13`: trece individuos a ≤2 tiles
de un lago en el mismo tick (no necesariamente bebiendo a la vez). Sin ningún
recurso la tribu se extingue; ese caso lo cubren los tests del motor.

## Gradiente ambiental: parches, migración y estaciones (AMB-001)

El mundo plano de la Fase 0 no hacía de «dónde y cuándo estás» una decisión.
Desde AMB-001 (eje 3 de la hoja de ruta) los recursos viven en **parches** y el
mundo tiene **estaciones**:

- **Parches.** Al sembrar el mapa, las fuentes se agrupan por tipo y cercanía
  (`RADIO_PARCHE = 4` tiles) en parches con centro, radio y sus fuentes. El
  agua es un parche por lago y **no migra**: es terreno.
- **Agotamiento local y migración.** Un parche de comida (bayas o caza) está
  agotado cuando su abundancia —`cantidad / capacidad`— cae por debajo de
  `umbral_agotamiento`. Tras un cooldown (240 ticks) la comida **se muda** a
  otra zona: se sortea con `Mundo.azar` el orden de las casillas del terreno
  que le toca (bosque para las bayas, hierba para la caza) y se toma la primera
  que queda a ≥6 tiles del centro viejo, con todas sus fuentes en casilla
  pisable (nunca agua ni fuera del mapa) y sin apilar una fuente sobre otra del
  mismo tipo. La cercanía se mide **fuente a fuente con 1 tile**, no con
  holgura: las bayas viven repartidas por los pocos tiles de bosque del mapa y
  pedir dos tiles libres alrededor de cada mata dejaba su migración en cero. El
  parche conserva tipo, forma y capacidad, y vuelve a estar lleno. Por qué migra
  —la estación cambia la vegetación, la manada se desplaza— es la excusa
  narrativa: el mecanismo es un **andamiaje** para que seguir la presa pague y
  quedarse en la zona agotada mate, no una ley del mundo.
- **Estaciones.** Con `ticks_por_estacion > 0` el mundo cicla
  `primavera → verano → otoño → invierno` cada esos ticks. En invierno la
  regeneración cae a la mitad (el intervalo se dobla) y las técnicas que
  explotan un recurso estacional valen un 25 % más, porque la escasez muerde
  más. Con `0` (default) no hay estaciones y el clima no cambia nada.

```jsonc
// estaciones de 150 ticks y migración: cuatro estaciones por cada 600 ticks
{"seed": 42, "individuos": 12, "ticks_por_estacion": 150}
```

```bash
uv run python -m tribal run --headless --ticks 600 --config mi-config.json
# seed 42  ticks 600  poblacion 12 -> 13
# ...
# estacion primavera  parches 17  migraciones 4
```

El resumen publica el estado del gradiente: `estacion` (`null` sin
estaciones), `parches` —`id`, `tipo`, `activo` (si su abundancia llega al
umbral), `abundancia`, `x`, `y`— y `migraciones` (cuántas reubicaciones ha
hecho el mundo). En el JSON, un parche de caza ya migrado y relleno se ve así:

```json
{"id": 10, "tipo": "caza", "activo": true, "abundancia": 1.0, "x": 15.0, "y": 3.0}
```

La verificación no premia rasgos: `tests/test_ambiente.py` monta **un solo
mundo**, dos individuos que arrancan en la misma casilla, con el **mismo
genoma y el mismo sexo**, y dos políticas de acción manuales; el que camina al
parche activo sigue vivo a los 1200 ticks y el que patrulla la zona agotada
muere en el 834. Dos procesos con la misma semilla dan el mismo resumen y otra
semilla reubica los parches en otro sitio. Además, el barrido de 6 semillas ×
2 mapas (60×34 y 80×50) deja **todos** los parches de bayas y de caza migrando
al menos una vez, el agua intacta y ninguna fuente en agua o fuera del mapa.

## Genoma y habilidades (Fase 1)

El genoma ([`tribal/core/genoma.py`](tribal/core/genoma.py)) tiene ocho rasgos:
siete funcionales en [0.5, 1.5] con 1.0 neutro —velocidad, metabolismo,
longevidad, fuerza, resistencia, inteligencia y salud— y `divergencia` en
[0.0, 1.0], el temperamento conformista ↔ divergente de concepto §9b que en
F1-003 decide quién experimenta y quién imita. La generación fundadora llega con los ocho rasgos repartidos al azar
(los siete funcionales entre 0.85 y 1.15, `divergencia` entre 0.2 y 0.8), y la
descendencia hereda la media de sus dos progenitores con una mutación normal
del 5 % acotada al rango del rasgo: la misma semilla produce los mismos
genomas. Un genoma por defecto se comporta como la Fase 0.

Las **habilidades** ([`tribal/core/habilidades.py`](tribal/core/habilidades.py))
no se heredan por genoma: se aprenden viviendo. El catálogo son `cazar`,
`recolectar`, `fabricar`, `fuego` y `ensenar`, cada una en su rama del árbol de
concepto §8. La tribu arranca sabiendo `recolectar`; un adulto que sabe algo se
lo **enseña** a quien no lo sabe a ≤2 tiles (la probabilidad crece con la
inteligencia del aprendiz y con la cercanía) y quien ve a otro usar una
habilidad puede **imitarla**. Si la enseñanza no prende, el adulto no se queda
clavado: sigue deambulando. Las habilidades pesan en la acción:
`recolectar`/`cazar` rinden un 50 % más de energía al comer bayas/caza, y la
`resistencia` modula la sed de forma simétrica (1.5 → 20 % menos; 0.5 → 20 %
más).

El resumen de `run --json` añade `media_genes` (los ocho rasgos),
`habilidades_distintas` y `habilidades` por individuo.

## Divergentes y conformistas (Fase 1)

El rasgo `divergencia` del genoma decide el temperamento de concepto §9b:
por encima de **0.6** el individuo es **divergente**, por debajo de **0.4**
**conformista**, y en medio **neutro**. El rasgo **solo elige conducta**, no
aptitud: no cambia el bocado, ni la sed, ni el ritmo de cría, y el genoma no se
edita en runtime. El conformista **imita** lo que ve funcionar: cuando usa una
técnica que no descubrió él, **cada nodo activo de esa rama** suma una
imitación (el resumen lo cuenta en `imitaciones`): la práctica ejercita la
técnica que está funcionando y todo lo que la sostiene. El divergente **prueba
cruces nuevos**: combinaciones de dos
técnicas ya activas que no están en el árbol, catalogadas en
[`tribal/culture/combinaciones.py`](tribal/culture/combinaciones.py) con su
rama, sus dos requisitos y su justificación (`raedera`, `cuchillo_al_fuego`,
`canto_ritual`, `caceria_dirigida`, `turnos_de_vigilia`). El cruce nace con
`origen: "combinacion"` —nivel 1 de §8b—, consume el tick (no come ni bebe ese
tick) y puede fallar.

Cuando el cruce cuaja, el nodo es **conocimiento tribal** y el autor aprende la
**habilidad de la técnica**. El efecto de la combinación lo disfruta quien sabe
esa habilidad, sea divergente o no; los conformistas la copian enseñando o
imitando como cualquier otra destreza. Esa es toda la ventaja del descubridor:
lo que hizo, no lo que es.

`resumen()["transmision"]` mide la fidelidad de la transmisión **por evento**,
con la división de Lewis & Laland (2012). `canales` separa `ensenanza` de
`imitacion` y cada uno publica `integro`, `degradado`, `perdido`, `eventos`,
`fidelidad` y `perdida`; sin eventos no hay denominador y las dos tasas salen
`null` (n/a), nunca `0.0`. `por_rasgo` lleva el mismo desglose por habilidad o
nodo y `ultimos` guarda los 40 eventos más recientes con emisor y receptor. Una
copia es `degradada` cuando el conformista imita un nodo sin saber la habilidad
que lo sostiene. `genealogia` separa los nodos activos por `invencion` (sin
padres), `modificacion` (un padre) y `combinacion` (dos o más), y lista cada
combinación con sus `padres`: son los requisitos que ya viajan en la partida,
así que el linaje sobrevive a guardar y reanudar. Las tasas del paper —su umbral
de pérdida 0.5— **no** se copian al motor: son de su modelo, no una medición de
homininos paleolíticos.

La presión ambiental dispara la experimentación: con `--crisis` (o
`"crisis": true` en el JSON) el agua y las bayas bajan su **capacidad de carga**
a la mitad, la sed sube un 25 % para todos y los divergentes intentan cruces;
`sequia_ticks` limita la sequía a esos ticks (`0` = toda la partida). **Sin
crisis no hay intentos ni nodos `combinacion`**: en calma prospera la tradición,
y el motor no gasta ticks en experimentar.

**TRANSMISION-VIVA** (`--transmision-viva`, apagada por defecto) enciende en
calma las dos piezas que faltaban. Sin crisis no había habilidad que enseñar:
todo vivo nace solo con `recolectar` y las combinaciones, la única otra vía,
exigen sequía. Con el flag, quien descubre un nodo aprende el oficio de su rama
—`HABILIDAD_POR_FAMILIA`— y quien ve a un vecino practicarlo (tallar, frotar
madera, hablar, cuidar, pintar) puede imitarlo, no solo quien lo ve comer.
Apagado (`--no-transmision-viva`, el default) no mueve ninguna trayectoria ni
cifra publicada.

Medido en calma (sin `--crisis`), `--llm off`, 1200 ticks, seeds 1-3
(2026-11-30):

```bash
uv run python -m tribal run --headless --ticks 1200 --seed N --llm off \
  --db data/viva.db --fresh --transmision-viva --json
```

| seed | enseñanza flag off | enseñanza flag on | imitación flag off | imitación flag on | imitación de habilidad flag on |
|------|--------------------|-------------------|--------------------|-------------------|--------------------------------|
| 1 | 0 / n/a | 106 / 0.368 | 12206 / 1.000 | 16027 / 0.999 | 22 (4 íntegras, 18 perdidas) |
| 2 | 0 / n/a | 105 / 0.267 | 19122 / 1.000 | 17638 / 0.999 | 15 (5, 10) |
| 3 | 0 / n/a |  48 / 0.354 |   704 / 1.000 |  8693 / 1.000 |  6 (2, 4) |

El cambio de **fidelidad** es el de la enseñanza: con el flag apagado no hay
denominador (n/a, no 0.0); con el flag, 0.368 / 0.267 / 0.354. En la imitación
no cambia la lectura: **aparece el canal de habilidad** (0 → 22 / 15 / 6
eventos); la fidelidad del canal de imitación sigue en ~0.999 porque el grueso
son copias de nodo. El mecanismo es de la calma: en crisis la transmisión ya
tenía sus dos fuentes y el guard `_en_crisis()` lo deja intacto (`test_divergencia`
(1,1) y el bloque de 8 eventos / 0.375).

La **reproducción** no subvenciona la crisis: el umbral es el mismo en calma y
en sequía (65 de energía) y la cría nace con 50 que paga la madre —y nunca más
de lo que tiene—, así que un nacimiento no inyecta energía neta en la población.
El resumen lo publica como `coste_reproduccion` y el test de población comprueba
que en crisis no nacen más crías por persona-tick que en calma.

### Conducta en calma

El rasgo no espera a la crisis: en el tramo ocioso el **paseo** también depende
de `divergencia` ([`tribal/agents/instinto.py`](tribal/agents/instinto.py)). El
radio del deambular va de **3 tiles** en el conformista a **10** en el
divergente (5 en el neutro), y el sesgo de cohesión es firmado: el conformista
apunta al vecino más cercano y el divergente se aparta de él. El destino se
recuerda hasta llegar, así que un radio grande es un rumbo largo y no una
difusión. La misma semilla da la misma trayectoria: todo sale de `Mundo.azar`.

La urgencia manda por encima del temperamento: con sed crítica los dos van al
agua y con un depredador encima los dos huyen. El paseo no cuesta energía ni
cambia la sed, el bocado, la cría o el genoma: el rasgo decide **qué hace**, no
**cuánto rinde**. Medido con 8 semillas × 120 ticks, mismo mapa y misma posición
de partida: el divergente explora un radio medio de 10.0 tiles y el conformista
6.2.

### Telemetría de la selección

`run --json` publica quién descubrió y qué le pasó (eje 6: no se puede refinar
lo que no se mide):

| Clave | Qué mide |
|---|---|
| `descubridores` | ids que descubrieron al menos una combinación |
| `supervivencia_descubridores` | fracción de esos ids que sigue viva |
| `supervivencia_no_descubridores` | lo mismo para el resto de quienes alguna vez vivieron |
| `diferencial_seleccion` | la resta: > 0 si descubrir sale a cuenta |

```bash
uv run python -m tribal run --headless --json --ticks 2000 --crisis
# ... "combinaciones_logradas": 5, "descubridores": [1, 7],
#     "supervivencia_descubridores": 0.5,
#     "supervivencia_no_descubridores": 0.895, "diferencial_seleccion": -0.395,
#     ... se lee como: uno de los dos que descubrieron sigue vivo, frente al
#     89.5 % de los demás; en esta semilla descubrir salió caro
```

La ventaja no se codifica: viene de la habilidad que el autor aprende al
descubrir (+25 % de bayas con `raedera`, −50 % de daño con
`turnos_de_vigilia`…) y de que su recurso escasee. Un divergente que no descubre
nada rinde exactamente igual que un conformista, y dos individuos con la **misma
divergencia** solo se diferencian por lo que saben hacer.

2000 ticks, 12 individuos, `crisis=true`; `div%` es la proporción de divergentes
vivos y `dif` el diferencial de selección:

```
seed | div% calma->crisis | descubridores | supD/supN (crisis) | dif (crisis)
   1 |   5.9 ->  16.7 | 2 | 1.000/1.000 | +0.000
   2 |  33.3 ->  35.3 | 3 | 0.667/1.000 | -0.333
   3 |  43.8 ->  55.6 | 4 | 0.750/0.938 | -0.188
   4 |  28.6 ->  40.0 | 2 | 0.500/0.692 | -0.192
   5 |  22.2 ->  37.5 | 3 | 0.333/0.882 | -0.549
   6 |  38.5 ->  33.3 | 3 | 0.667/0.889 | -0.222
   7 |  85.0 ->  64.7 | 2 | 0.500/0.889 | -0.389
   8 |  45.5 ->  23.5 | 4 | 0.750/0.875 | -0.125
   9 |   9.5 ->   5.6 | 1 | 1.000/0.810 | +0.190
  10 |  15.0 ->  15.0 | 2 | 1.000/0.900 | +0.100
```

Lectura honesta: el mecanismo ya es medible, pero con doce individuos la deriva
manda. El signo del diferencial cambia según la semilla (2/10 a favor, 1 empate
y 7 en contra), y la proporción de divergentes no sube de forma sistemática
(5/10 sube, 1 empata y 4 baja): descubrir cuesta ticks y
la técnica se transmite a los conformistas en cuanto se usa. Lo que sí es
estable es de quién es la ventaja cuando aparece —del descubridor que aprendió
la habilidad, no del rasgo—.

Las combinaciones activas no son multiplicadores fijos: su **utilidad depende
del estado del mundo** (eje 1 de la hoja de ruta). La tabla da el efecto
nominal, el que se cobra cuando el recurso que explota el nodo está agotado:

| Combinación | Habilidad | Recurso | Efecto nominal |
|---|---|---|---|
| `raedera` | `fabricar` | bayas | +25 % de energía de las bayas |
| `cuchillo_al_fuego` | `fuego` | caza | +25 % de energía de la caza |
| `caceria_dirigida` | `cazar` | caza | +50 % de energía de la caza |
| `turnos_de_vigilia` | `cazar` | caza | −50 % de daño del depredador |
| `canto_ritual` | `ensenar` | agua | −10 % de tasa de sed |

Además de esas cinco curadas, el motor acepta **combinaciones dinámicas**: una
propuesta del modelo que une dos nodos activos cualesquiera (la adyacencia de
ramas desapareció con `RAMAS-EMERGENTES`: la puerta es local, los padres activos).
Nace como `combinacion`, con id `comb_*`, contenido anclado a los dos requisitos
y un efecto de **−1 % o −2 % de sed** cuya magnitud sale de los dos ids. No toca
la comida: veinte cruces multiplicando bayas o caza desestabilizaban la ecología
de 8000 ticks. La habilidad que la disfruta es la de su **familia** —la rama del
catálogo por la que se resuelve el efecto—, no la que diga el modelo; el autor no
la aprende de regalo, la copia enseñando o imitando como cualquier técnica. Las
variantes de una misma rama no se apilan: el portador disfruta la mejor, no
`1.01^20`. Si el modelo propone el id de una de las cinco curadas, la validación
la reconoce como un **caso particular**:
exige que los padres sean los de su plantilla y nace con sus efectos y
habilidades.

### El inventor propone aunque quede catálogo (E2): limpieza de intención

E2 cambia **qué ve y con qué se valida**, no la magnitud del canal. Las cifras
con el backend de la puerta son **idénticas antes y después** de la feature: en
`HEAD` ya había **19 nodos `origen="llm"` de 42 activos** (semilla 1, 3000
ticks, crisis) y el primero nacía en el **tick 101** con `caceria_dirigida` y
`canto_ritual` todavía sin descubrir. Lo que arregla E2 es la intención: el
inventor propone sobre lo que la tribu tiene y el catálogo deja de ser la
primera opción; no multiplica los inventos. El sesgo de rama no estaba en
`SISTEMA_PROPUESTA` —lo quitó `RAMAS-EMERGENTES` y hoy un test lo fija— sino en
el contexto y en el anclaje del texto; `SESGO-PROPUESTA` (abajo) mide qué queda.

Un divergente sano que gasta el tick experimentando ofrece el cruce al
**inventor** (`_solicitar_propuesta_llm`) antes de intentar el catálogo, haya o
no cruces curados disponibles. El turno por reloj (`_proponer_si_toca`) pide en
el primer tick de la ventana de 100 y existe para que el nivel 1 no dependa del
censo de divergentes, así que se lleva casi todas las peticiones: el
experimento de un divergente abre el turno solo cuando cae en ese mismo tick
(semilla 1: 0 de 6 a 600 ticks, 2 de 30 a 3000). El catálogo no viaja en el
prompt: el modelo recibe los ids de los nodos activos y los ya descubiertos, y
la lista curada se queda en la validación del motor
(`propuestas.validar`), que es la misma puerta para toda propuesta —los dos
padres activos, comprobados antes que la plantilla— con el catálogo como caso
particular. En el mismo experimento, y con la probabilidad de siempre (15 % por
divergente y tick, 50 % de completarlo), el divergente puede descubrir un cruce
curado. Con un backend falso que copia el catálogo solo si el prompt se lo da
—el de `tests/test_inventor.py`— aparecen nodos `origen="llm"` sin que el
catálogo se haya agotado; con el prompt viejo, que sí lo llevaba, no nacería
ninguno.

La utilidad se interpola entre 1.0 (recurso lleno: no hay premio, lo que sobra
no distingue a nadie) y ese efecto nominal, según
`escasez = 1 − cantidad / capacidad`. Además se diluye con la **densidad de
portadores** (`1 / (1 + 0.1 · portadores)`): si todo el grupo sabe la técnica,
la ventaja de tenerla es de oportunidad, no de rasgo. El temperamento no entra
en la cuenta: dos individuos con la misma habilidad rinden igual.

El resumen publica la media aplicada en la corrida (`utilidad_media` por nodo),
la escasez de cada recurso y `estacion` —`null` mientras no haya estaciones
(`ticks_por_estacion = 0`); con estaciones, el invierno sube la utilidad de las
técnicas que explotan bayas o caza—.

Además, cuando una práctica se imita lo suficiente —tres imitadores distintos o
cinco imitaciones en 600 ticks— nace una **tradición** de nivel 2
(`tradicion_<rama>_1`, `origen: "interaccion"`). No es un alias del nodo
imitado: tiene título, contenido y efecto propios, hay como mucho **una por
rama** y nunca nace de un nodo `llm`. Persiste solo mientras el grupo la copie:
si pasan 1200 ticks sin una imitación, se apaga como cualquier técnica perdida.

| Rama | Efecto cultural de la tradición |
|---|---|
| cualquiera | +0,25 de saliencia al descubrir un nodo de esa rama |

El efecto es narrativo a propósito: diez tradiciones y veinte combinaciones
multiplicando comida a la vez desestabilizaban la ecología de 8000 ticks y
hacían que la crisis terminara en extinciones. Una costumbre cambia quién
protagoniza la práctica, no cuánto come la tribu.

`nivel_max` y `nodos_por_origen` resumen hasta dónde llegó la procedencia
(`arbol` = 0, `combinacion` = 1, `interaccion` = 2).

```bash
uv run python -m tribal run --headless --json --ticks 5000 --crisis
# ... "intentos_divergentes": 16, "combinaciones_logradas": 5, "tradiciones": 5,
#     "beneficios": {"bayas": 1.0, "caza": 1.0, "dano_depredador": 1.0, "tasa_sed": 1.0},
#     "utilidad_media": {"raedera": 1.0878, "caceria_dirigida": 1.0028,
#                        "cuchillo_al_fuego": 1.0033, "turnos_de_vigilia": 0.9947,
#                        "canto_ritual": 0.9683},
#     "escasez": {"agua": 0.5, "bayas": 0.503, "caza": 0.0}, "estacion": null,
#     "migraciones": 12,
#     "nodos_por_origen": {"arbol": 23, "combinacion": 3, "interaccion": 4, "llm": 0},
#     "pct_fuera_seed": 80.0
#     ... los cinco cruces, incluido "canto_ritual" (proto_palabras + ritual)
uv run python -m tribal run --headless --json --ticks 5000
# ... "intentos_divergentes": 0, "combinaciones_logradas": 0,
#     "utilidad_media": {}, "migraciones": 0,
#     "nodos_por_origen": {"arbol": 23, "combinacion": 0, "interaccion": 4, ...},
#     "pct_fuera_seed": 77.8
```

### Resultado medido del barrido (EMER-001)

10 semillas × 8000 ticks, 12 individuos, `crisis=false` frente a `crisis=true`.
`div%` es la proporción de divergentes vivos; media y σ son de `divergencia`
final; «nodos nuevos» suma `combinacion` + `interaccion`.

```
seed | div% calma->crisis | media calma/crisis | sigma calma/crisis | nacidos calma/crisis | nodos calma/crisis | poblacion calma/crisis | extinciones
   1 |  0.0 ->  0.0 | 0.460/0.431 | 0.025/0.026 | 29/34 | 1/2 |  5/15 | 0/0
   2 |  0.0 -> 23.5 | 0.486/0.545 | 0.036/0.056 | 36/40 | 1/2 | 13/17 | 0/0
   3 | 10.0 ->  0.0 | 0.545/0.508 | 0.040/0.022 | 92/40 | 1/2 | 50/13 | 0/0
   4 |  0.0 ->  0.0 | 0.400/0.412 | 0.030/0.029 | 34/17 | 1/2 | 11/ 4 | 0/0
   5 |  0.0 ->  0.0 | 0.564/0.000 | 0.024/0.000 | 38/13 | 1/2 | 16/ 0 | 0/1
   6 |  0.0 ->  0.0 | 0.357/0.301 | 0.100/0.014 | 56/28 | 1/1 | 26/12 | 0/0
   7 |  0.0 ->  0.0 | 0.420/0.000 | 0.020/0.000 | 25/ 5 | 1/2 |  8/ 0 | 0/1
   8 |  0.0 ->  0.0 | 0.000/0.447 | 0.000/0.017 | 16/26 | 1/1 |  0/ 7 | 1/0
   9 |  0.0 ->  0.0 | 0.000/0.407 | 0.000/0.020 |  2/31 | 1/2 |  0/10 | 1/0
  10 |  0.0 -> 31.9 | 0.534/0.587 | 0.023/0.031 | 62/90 | 1/1 | 17/47 | 0/0
```

**La puerta F1 no se alcanza con este mecanismo.** La proporción de divergentes
sube en 2/10 semillas, empata en 7 y baja en 1; la crisis no es más poblada que
la calma solo en 5/10. La lectura honesta: una única combinación alcanzable
(`raedera`) da una ventaja de un solo evento, la habilidad se transmite a los
conformistas y la herencia promedia `divergencia` hacia 0.5, así que el rasgo se
descuelga de la aptitud. Hacen falta más combinaciones alcanzables (o un canal
de selección que no edite el genoma); no una ventaja por decreto. Los detalles
están en `harness/progress/implementer-EMER-001.md`.

Ese barrido es anterior a CONNECT-001: entonces solo se alcanzaba `raedera`.
Desde CONNECT-001 las cinco ramas tienen práctica y los cinco cruces son
alcanzables en una partida corta con crisis —incluido `canto_ritual`, que exige
`proto_palabras` (lenguaje) y `ritual` (símbolo)—. Desde DIVERGENCIA-002 la
divergencia también cambia la conducta en calma y el resumen trae
`descubridores` y `diferencial_seleccion`, y el barrido de F1-006 (abajo) mide
la puerta entera con el mecanismo corregido.

### Puerta F1→F2 (F1-006): el barrido actual

`python -m tribal report gate-f1` corre los dos brazos —calma y crisis, la
misma configuración salvo `crisis`— sobre las semillas pedidas y publica la
tabla completa con un veredicto booleano por criterio. Los valores por defecto
son los de la puerta: 10 semillas × 8000 ticks.

```bash
uv run python -m tribal report gate-f1 --seeds 1-10 --ticks 8000
uv run python -m tribal report gate-f1 --seeds 1-10 --ticks 8000 --json
```

La **medida primaria es la respuesta en la descendencia**, no el porcentaje de
vivos: con 12 fundadores ese porcentaje es binomial por construcción. El
barrido publica:

- `nac_div`: media de `divergencia` de **todos los nacidos** acumulados.
- `S_fec` (`S`): fecundidad = media de los reproductores (una vez por individuo)
  menos la media de la población **inicial** del brazo. Base: tick 0, común a
  calma y crisis.
- `S_via`: viabilidad = media de los vivos al terminar menos la media inicial;
  0 si no queda población (no es medible).
- `desc/d` y `desc/c`: combinaciones descubiertas por individuo registrado
  divergente / conformista. Los conformistas no experimentan por diseño, así
  que `desc/c` vale 0; es un dato, no un fallo.
- `imit/desc`: imitaciones totales / combinaciones descubiertas; 0 si no hubo
  descubrimientos (la razón no existe).
- `long_d` y `long_c`: edad media al morir (ticks vividos) de descubridores y
  conformistas.
- `media` / `sigma`: distribución de `divergencia` entre los vivos al terminar,
  no solo el corte 0.55.
- `div%`: proporción de divergentes vivos, **secundaria**.

**Criterio corregido (ronda 6):** en crisis `S_fec > 0` en ≥6/10 (rastrear el
parche migrado gana); en calma **`S_fec < 0`** en ≥6/10 (en estabilidad manda
la tradición, concepto §15). La neutralidad (|S| ≤ 0.01) era un **error de
criterio**: no es una propiedad del mundo, y pedirla convertía una selección
normal en un fallo. El `div%` sigue publicado pero no decide.

El mecanismo es percepción → conducta → aptitud: el temperamento decide **qué
radio de comida ve** (4 / 8 / 14 tiles para conformista / neutro / divergente;
el agua es terreno y se ve desde lejos). La **memoria social es condicional a la
migración**: si el parche recordado no ha migrado desde que se formó/copió, la
memoria es precisa aunque el consumo lo deje temporalmente vacío (el
conformista vuelve y espera la regeneración); si el parche migró, la copia está
obsoleta y el conformista copia la memoria —también vieja— del parche que
recuerda la **mayoría** de sus vecinos, no la del que más energía tiene. El
divergente rastrea el parche migrado más reciente o el menos visitado.
Explorar solo se activa cuando no hay comida en el radio y cuesta
0.05 por tick; no hay bonificación al rasgo. Umbrales 0.55 / 0.45.

**La migración solo ocurre en crisis.** En calma un parche agotado se regenera
**en el sitio**: el recurso vuelve donde estaba y la memoria del conformista
sigue siendo válida. En crisis el agotamiento dispara la migración, con espera
proporcional a la escasez (lleno `ticks_migracion` = 3000, agotado 1/5 = 600) y
una reubicación de **≥11 tiles** (`DISTANCIA_MINIMA_MIGRACION`): fuera del
horizonte del conformista (4) y dentro del divergente (14). Si un mapa no tiene
casilla válida a esa distancia, ese parche no migra. `migracion=false` apaga la
migración en los dos regímenes. Así la memoria se degrada con el **cambio
ambiental**, no con el tiempo: calma = sin cambio, crisis = cambio.

**La crisis tiene dos ejes separados.** `crisis_temporal` recorta la capacidad y
la regeneración del sitio (sequía); `crisis_espacial` mueve los parches agotados
y obliga a migrar. Con `crisis=true` los dos están activos, como antes; los
tests los encienden por separado y el resumen publica cada uno con sus ticks en
`resumen()["crisis"]`. `migracion=false` apaga la reubicación en todos los casos.

**La información social se mide, no se supone.** Cada copia de la memoria de un
vecino cuenta en `resumen()["social"]`: `copias`, `utiles`, `fiabilidad`
(copias que apuntaban a un parche vigente con comida / copias), la
`experiencia_media_demostrador` (ticks del que enseña con el parche recordado a
la vista o usado) y la `tasa_tras_migracion` frente a la `tasa_fuera_migracion`.
Sin copias no hay denominador: `fiabilidad` y `experiencia_media_demostrador`
salen `null` (no disponible), no `0.0`; igual que `tasa_tras_migracion` sin
ticks tras una migración. Con semilla 42 y 1200 ticks, la crisis temporal deja
0 copias y la espacial 4 (fiabilidad 0.75); la proporción de divergentes se
publica sin imponer que suba (`vault/01_PROYECTO/veredicto-deffner-2020.md`).

**La conformidad se mide aparte (Morgan, Suchow & Griffiths, 2022).** Copiar no
es una sola cosa: `resumen()["conformidad"]` publica **copia social**
(`eventos`, `utiles`, `obsoletas`), **experimentación individual** (`intentos`
de cruce, `exploraciones` propias y `descubrimientos`) y **cambio ambiental**
(`temporal`, `espacial`, ticks y migraciones) por separado, sin fundirlos en un
índice. La copia del conformista es **por frecuencia del grupo**: se adopta el
parche que recuerda la mayoría de los vecinos, no el del vecino con más
energía; si hay memorias todavía fiables, la mayoría se calcula entre ellas y
la copia no es vieja. **El bloqueo conformista —copiar información obsoleta—
solo puede emerger cuando ningún vecino tiene una memoria útil**.
`obsoletas_no_superan_experimentacion` compara la copia social no fiable con la
prueba propia y sale `null` si no hubo ninguna de las dos. Con semilla 42 y
1200 ticks, la crisis temporal deja 0 copias obsoletas frente a 16
experimentos; el escenario controlado del test —cuatro conformistas copiando un
parche vacío y un divergente explorando— da 4 copias obsoletas frente a 1
exploración, que es el bloqueo conformista del paper
(`vault/01_PROYECTO/veredicto-morgan-2022.md`).

**La fuerza de la conformidad se publica aparte, antes y después de migrar
(CONFORMIDAD, 2026-11-30).** `resumen()["conformidad"]["fuerza_mayoria"]`
publica cuántas copias tenían un grupo **estrictamente mayoritario**
(`eventos_con_mayoria_estricta`), cuántas fueron un empate
(`eventos_con_empate`), el `margen_medio` (tamaño del grupo mayoritario menos el
segundo en el momento de copiar) y `pct_mayoria_estricta`. Sin eventos, el
porcentaje y el margen salen `null`, no `0.0`. La medida no decide nada: el
margen ya se calculaba para elegir y antes se tiraba; no consume azar. Con
`--llm off`, 12 individuos, 1200 ticks y `ticks_migracion=600`, la misma semilla
con migración (`crisis_espacial=true`, `crisis_temporal=false`) y su control
(`migracion=false`):

| Semilla | Brazo | Copias | Fuera migr. | Tras migr. | Estrictas | Empates | % estricta | Margen medio | Ticks tras |
|---|---|---|---|---|---|---|---|---|---|
| 42 | migra | 4 | 0.0 | 0.0164 | 4 | 0 | 1.000 | 3.250 | 244 |
| 42 | control | 0 | 0.0 | — | 0 | 0 | — | — | 0 |
| 1 | migra | 29 | 0.0 | 0.1422 | 29 | 0 | 1.000 | 3.276 | 204 |
| 1 | control | 0 | 0.0 | — | 0 | 0 | — | — | 0 |
| 2 | migra | 13 | 0.0 | 0.0148 | 11 | 2 | 0.846 | 3.000 | 881 |
| 2 | control | 0 | 0.0 | — | 0 | 0 | — | — | 0 |

`—` es `null`. El resultado es el observado: **no hay copias antes de migrar**
(la memoria solo se vuelve obsoleta cuando el parche se mueve), así que la
fuerza «antes» no existe (0 copias en 600 ticks) y se publica `null`; tras
migrar, las tres semillas copian con mayoría estricta (0.846–1.000). El control
no permite atribuir **ni descartar** el efecto del sitio: sin migración no hay
copias, pero el flujo RNG diverge (sin `shuffle`) y no es un contrafactual
apareado. No se puede separar el efecto del sitio del de la trayectoria
distinta; se declara. Test:
`tests/test_conformidad_fuerza.py`.

```
seed | div% c->x | nac_div c/x | S_fec c/x | S_via c/x | desc/d c/x | desc/c c/x | imit/desc c/x | long_d c/x | long_c c/x | media c/x | sigma c/x | nac c/x | nodos c/x | pob c/x | ext
   1 |   0.0->  0.0 | 0.415/0.458 | -0.039/+0.003 | -0.053/-0.012 | 0.000/1.250 | 0.000/0.000 | 0.00/18464.60 | 0/3480 | 3040/3195 | 0.407/0.448 | 0.029/0.027 | 40/38 | 5/1 | 18/ 8 | 0/0
   2 |  26.3->  0.0 | 0.508/0.412 | +0.022/-0.042 | +0.011/-0.139 | 0.000/0.714 | 0.000/0.000 | 0.00/15880.80 | 0/2861 | 3046/2940 | 0.496/0.346 | 0.075/0.017 | 46/15 | 4/7 | 19/ 3 | 0/0
   3 |   0.0-> 10.0 | 0.504/0.529 | -0.053/-0.035 | -0.065/-0.044 | 0.000/0.278 | 0.000/0.000 | 0.00/13066.20 | 0/2839 | 2996/3010 | 0.504/0.524 | 0.026/0.051 | 20/42 | 0/4 |  4/10 | 0/0
   4 |   0.0-> 100.0 | 0.377/0.590 | -0.038/+0.129 | +0.000/+0.150 | 0.000/0.294 | 0.000/0.000 | 0.00/3775.80 | 0/2778 | 2657/2717 | 0.000/0.595 | 0.000/0.024 | 10/14 | 0/3 |  0/ 6 | 1/0
   5 |   0.0-> 71.4 | 0.383/0.534 | -0.072/+0.064 | -0.120/+0.090 | 0.000/0.278 | 0.000/0.000 | 0.00/8314.80 | 0/2261 | 3239/2780 | 0.352/0.562 | 0.036/0.034 | 58/24 | 4/4 | 24/ 7 | 0/0
   6 |   3.1->  0.0 | 0.469/0.461 | -0.039/-0.026 | -0.050/+0.000 | 0.000/0.714 | 0.000/0.000 | 0.00/8625.20 | 0/2814 | 2788/2959 | 0.453/0.000 | 0.050/0.000 | 82/14 | 5/0 | 32/ 0 | 0/1
   7 |  100.0-> 93.3 | 0.617/0.603 | +0.018/+0.013 | +0.013/-0.005 | 0.000/0.122 | 0.000/0.000 | 0.00/2927.40 | 0/2969 | 2740/2740 | 0.613/0.594 | 0.030/0.037 | 89/41 | 0/5 | 43/15 | 0/0
   8 |   0.0-> 88.9 | 0.000/0.519 | +0.000/+0.019 | +0.000/+0.111 | 0.000/0.312 | 0.000/0.000 | 0.00/8159.40 | 0/2940 | 3077/2898 | 0.000/0.612 | 0.000/0.054 | 0/26 | 0/4 |  0/ 9 | 1/0
   9 |   0.0->  0.0 | 0.362/0.381 | -0.014/+0.005 | -0.069/+0.001 | 0.000/2.500 | 0.000/0.000 | 0.00/55339.60 | 0/2607 | 2938/2915 | 0.311/0.380 | 0.020/0.050 | 29/51 | 5/10 |  8/21 | 0/0
  10 |   0.0->  0.0 | 0.372/0.443 | -0.032/+0.030 | -0.056/+0.073 | 0.000/1.000 | 0.000/0.000 | 0.00/16497.00 | 0/2994 | 2932/2890 | 0.355/0.484 | 0.015/0.022 | 25/28 | 4/5 |  9/ 6 | 0/0

VEREDICTO PRIMARIO (S): S crisis>0 7/10 | S calma<0 7/10 | PRIMARIA True
SECUNDARIO (div%, no decide): sube 4/10 | empata 3/10 | baja 3/10 | sube>=8/10 False | no baja False | crisis<=calma>=6/10 True | extinciones crisis<=calma True | SECUNDARIA False
```

**La puerta cumple a N=12 con la medida primaria:** `S_fec > 0` en crisis en
7/10, `S_fec < 0` en calma en 7/10, crisis ≤ calma y extinciones en crisis ≤
calma. `senal` (alias `primaria`) es el **veredicto de la puerta**; el antiguo
`pasa` se llama ahora `secundaria` y **no decide**. El `div%` secundario sigue
sin pasar (4/10) y no cambia el resultado. La calma es estable (parche se
regenera en el sitio, memoria válida); en crisis el parche nuevo cae a ≥11
tiles, fuera del horizonte del conformista y dentro del divergente, así que la
copia vieja cuesta.

**Confirmación N=50 (medición histórica):** el motor admite `--individuos`
hasta 100 como parámetro de medición; el default del juego sigue en 12
(concepto §1b). Es una corrida anterior al tope de una tradición por rama de
F3-006: las columnas de nodos e imitaciones no se han vuelto a medir y se
conservan como registro; los veredictos S sí se reprodujeron con el barrido
actual. La señal S se
refuerza (`S_fec > 0` en 9/10, `S_fec < 0` en 6/10), pero **crisis ≤ calma no
se replica** (4/10) y hay una extinción en crisis: la condición de régimen
favorable es dependiente de escala. Se publica como límite, no se oculta; la
puerta se cierra con el N=12 del juego y esta salvedad documentada.

```
--individuos 50 (confirmación)
seed | div% c->x | nac_div c/x | S_fec c/x | S_via c/x | desc/d c/x | desc/c c/x | imit/desc c/x | long_d c/x | long_c c/x | media c/x | sigma c/x | nac c/x | nodos c/x | pob c/x | ext
   1 |  14.8-> 25.7 | 0.469/0.505 | +0.002/+0.031 | -0.005/+0.049 | 0.000/0.070 | 0.000/0.000 | 0.00/7957.60 | 0/3030 | 3024/2811 | 0.469/0.522 | 0.083/0.047 | 172/187 | 19/24 | 61/70 | 0/0
   2 |  66.0-> 52.4 | 0.539/0.542 | +0.011/+0.013 | +0.036/+0.019 | 0.000/0.049 | 0.000/0.000 | 0.00/5847.20 | 0/3190 | 2963/2706 | 0.561/0.544 | 0.109/0.057 | 139/165 | 9/14 | 50/63 | 0/0
   3 |   5.3-> 34.8 | 0.477/0.525 | -0.034/+0.001 | -0.073/+0.003 | 0.000/0.053 | 0.000/0.000 | 0.00/7751.20 | 0/3242 | 3016/2878 | 0.447/0.523 | 0.053/0.076 | 194/199 | 8/13 | 75/69 | 0/0
   4 |   0.0-> 41.3 | 0.470/0.526 | -0.049/+0.004 | -0.096/+0.008 | 0.000/0.058 | 0.000/0.000 | 0.00/8135.60 | 0/2991 | 3064/2876 | 0.430/0.534 | 0.053/0.092 | 108/149 | 13/18 | 30/46 | 0/0
   5 |  10.0->  0.0 | 0.470/0.503 | -0.012/+0.024 | -0.068/+0.000 | 0.000/0.128 | 0.000/0.000 | 0.00/3085.80 | 0/3251 | 3069/2704 | 0.418/0.000 | 0.089/0.000 | 103/58 | 11/16 | 30/ 0 | 0/1
   6 |  32.9-> 28.3 | 0.495/0.514 | +0.014/+0.025 | +0.010/+0.039 | 0.000/0.075 | 0.000/0.000 | 0.00/9809.00 | 0/3137 | 2906/2673 | 0.494/0.523 | 0.096/0.051 | 209/154 | 17/21 | 82/46 | 0/0
   7 |  55.9-> 56.4 | 0.559/0.569 | +0.005/+0.006 | -0.026/-0.003 | 0.000/0.025 | 0.000/0.000 | 0.00/5835.60 | 0/3085 | 3063/2875 | 0.536/0.559 | 0.115/0.062 | 174/280 | 9/14 | 59/78 | 0/0
   8 |   8.5-> 70.6 | 0.456/0.547 | -0.037/+0.029 | -0.076/+0.059 | 0.000/0.056 | 0.000/0.000 | 0.00/3458.60 | 0/2809 | 3052/2987 | 0.439/0.574 | 0.071/0.057 | 147/124 | 19/24 | 59/34 | 0/0
   9 |   9.8-> 23.1 | 0.426/0.420 | -0.010/-0.016 | +0.001/-0.008 | 0.000/0.083 | 0.000/0.000 | 0.00/23803.40 | 0/2780 | 3013/2927 | 0.437/0.429 | 0.099/0.110 | 159/237 | 17/23 | 51/104 | 0/0
  10 |   4.5-> 35.3 | 0.439/0.513 | -0.047/+0.015 | -0.072/+0.034 | 0.000/0.053 | 0.000/0.000 | 0.00/10484.60 | 0/2932 | 2957/2791 | 0.422/0.528 | 0.077/0.055 | 196/218 | 16/21 | 66/85 | 0/0

VEREDICTO PRIMARIO (S): S crisis>0 9/10 | S calma<0 6/10 | PRIMARIA True
SECUNDARIO (div%, no decide): crisis<=calma>=6/10 False | extinciones crisis<=calma False | SECUNDARIA False
```

No se tocaron canales prohibidos: sin penalización al comer, la sed o la cría
por temperamento, sin ventaja reproductiva, sin editar el genoma y sin umbrales
por régimen. El conformismo pierde por **copiar información vieja**, que es una
desventaja de conducta, no un decreto. Los tests
`test_la_informacion_del_conformista_es_precisa_si_el_parche_no_migra`,
`test_en_calma_el_parche_se_regenera_en_el_sitio_y_en_crisis_migra`,
`test_la_migracion_en_crisis_deja_el_parche_fuera_del_horizonte_conformista`,
`test_la_migracion_se_acelera_con_la_escasez` y
`test_sin_crisis_explorar_no_mejora_la_energia_media` fijan el mecanismo; los
de `Simulacion` fijan nacidos, reproductores, descubrimientos por temperamento,
imitaciones y longevidad.

### Puerta F2→F3 (F2-006): nodos fuera del árbol y narración

`report gate-f2` corre una partida por semilla con un **backend guionizado**
determinista y publica nodos totales y por origen, nodos fuera del árbol con su
autor y su tick, el porcentaje fuera del seed (`pct_fuera_seed`) y el de
procedencia por origen (`pct_emergentes`), las narraciones por individuo, la
concentración top-3 y el veredicto. Los valores por defecto son los de la
puerta: semillas 1-5 × 3000 ticks, en crisis, con la capa `script` y resolución
síncrona.

```bash
uv run python -m tribal report gate-f2
uv run python -m tribal report gate-f2 --seed 1 --ticks 3000 --crisis --llm script --llm-sincrono --json
uv run python -m tribal report gate-f2 --seeds 1-5 --ticks 3000 --llm stub
```

**Con el modelo real, el reloj.** `--llm http` no duerme por sí solo: `--fps 60`
pausa 1/60 s entre ticks para que la ventana de 180 ticks dure 3 s, como en el
juego, y `--timeout` da más plazo que los 3 s por defecto para que el cold start
del modelo no pierda la primera decisión. Sin `--fps` el comando avisa por
stderr y las respuestas llegan tarde:

```bash
uv run python -m tribal report gate-f2 --llm http --no-llm-sincrono \
  --fps 60 --timeout 120 --seeds 1-3 --ticks 1200 --json
```

La tabla publica `%seed` **y** `%emerg` (los dos umbrales del KPI vigente), una
sección `KPI VIGENTE` con los hitos y el veredicto de la fórmula actual
(`hitos && pct_fuera_seed >= 50 && pct_emergentes >= 50`), y una sección
`LLM REAL` con enviadas/aplicadas/descartadas/fallos y la latencia por decisión
(n, primera —cold start—, mediana y p95 sin la primera). El veredicto separa
`estructural=` (K nodos, `llm>=1`, concentración, rechazo) de `kpi=`.

El backend guionizado no inventa desde cero: propone combinaciones del catálogo
(`combinaciones.py`) cuando sus dos requisitos ya están activos, propone cruces
nuevos de dos nodos activos cualesquiera (la puerta es local: no hay adyacencia
de ramas que comprobar), e intercala propuestas imposibles (prerrequisitos
inexistentes o un id ya descubierto). La variante
`backend_guionizado(diverso=True)` no reinicia en el primer par de cada turno:
abre con los pares que fundan un clúster antes de que la imitación cierre la
ventana (`RAMAS-E2E`) y sigue explorando el resto por hash, siempre sin azar.
El motor
**valida** con `tribal/culture/propuestas.py`: un id del catálogo o un `comb_*`
de la regla de plausibilidad nace con `origen="combinacion"`; un cruce del
modelo nace con `origen="llm"`, que también es nivel 1 de §8b. Un `comb_*` **no
puede encadenarse**: sus requisitos no pueden ser otro `comb_*` ni un `llm_*`;
esa cadena era inflación. Lo demás se rechaza y se cuenta por motivo
(`prerrequisito`, `rama`, `duplicado`, `cadena`, `formato`, `catalogo`). El
inventor no escribe en el grafo.

El **K de la puerta es 5**: las cinco combinaciones del catálogo, el nivel 1
completo de §8b. Es no trivial porque no basta un cruce afortunado —todos los
cruces posibles tienen que cuajar en cada semilla— y además se exige al menos
una propuesta nueva del modelo que no esté en el catálogo, para que el canal se
haya ejercitado de verdad. El canal se cuenta en `propuestas_llm`.

La narración se mide con el **área acumulada** de saliencia (la suma de lo
ganado en toda la partida), no con el valor instantáneo ni con un área
descontada: con `SALIENCIA_MAX = 10` media tribu empata al final y el top-3 por
id sería un empate arbitrario. El cronista es el sujeto del hito si está en el top-3 de peso
y, si no, el individuo con más peso; solo se narra cuando algún vivo tiene peso
positivo. La concentración es `líneas de los tres más salientes / líneas
narradas` y debe ser ≥ 50 %.

```
seed | activos | arbol comb inter llm | nuevos | fuera | %seed | lineas | top3 (peso narrativo) | conc | propuestas sol/ok/rech | ok
   1 |      42 |   21    2     0  19 |     21 |    21 |  85.7% |     12 | 4:9700.6 2:9064.9 9:4275.5     |   1.0 |  30/19/11 | True
   2 |      46 |   23    4     0  19 |     23 |    23 |  87.0% |     15 | 5:10860.6 11:7163.5 3:4557.5    |   0.7 |  30/19/11 | True
   3 |      46 |   23    4     0  19 |     23 |    23 |  87.0% |     17 | 15:13913.3 12:11012.3 1:10847.0 |   0.9 |  30/19/11 | True
   4 |      49 |   23    3     4  19 |     22 |    26 |  87.8% |     16 | 8:10081.0 2:7806.4 4:4892.2    |   0.8 |  30/19/11 | True
   5 |      52 |   23    5     5  19 |     24 |    29 |  88.5% |     15 | 12:15547.2 1:14581.2 13:12657.6 |   0.9 |  30/19/11 | True

VEREDICTO F2->F3: 5/5 semillas | K=5 nodos fuera | concentración top-3 >= 50% | SUCCESS True
```

**Ese `SUCCESS` es del backend guionizado, no de `tribal-llm`.** El guion
propone, el motor valida y la tabla mide procedencia y reparto de frases; el
`llm_ok` no dice nada de la calidad del modelo real hasta que la puerta se corra
con `--llm http`. El control del canal **sí existe**: con `--llm off` y la misma
semilla (seed 1, 3000 ticks) quedan 33 activos
`{arbol: 23, combinacion: 5, interaccion: 5, llm: 0}`, `pct_emergentes`
**30.3 %** y `success=false`, frente al **50.0 %** del `script`. Lo que falta es
la ablación con el modelo real y la métrica conductual; se lee como prueba del
mecanismo del motor, no como validez del modelo (ver
[`veredicto-larooij-tornberg-2025.md`](vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md)).

Todo en **activos**: `activos` es el denominador; `nuevos` es `comb` + `llm`
(el K de la puerta) y `fuera` es el recuento por origen (`comb` + `inter` +
`llm`). `%seed` es uno de los dos umbrales de `objetivo.md` §3.2 (activos que no
estaban en el arranque mínimo); el otro, `pct_emergentes`, es justo el recuento
de procedencia por origen y va en el JSON de la puerta. `%seed` es mucho más
alto porque los escalones del catálogo ganados jugando también cuentan. La tabla
completa, con la lista de cada nodo fuera
del árbol y su autor/tick, sale en la misma orden, y una sección **ERA** publica
la frase que el modelo puso a lo que ya pasó (no una etapa impuesta). Las cinco
semillas pasan la puerta F2, con 19 propuestas aceptadas y 11 rechazadas por
semilla.

## Principios

1. **La magia es la sorpresa de la dinámica, no el contenido.** El LLM hace legible la emergencia; no la fabrica. Se constriñe la coherencia, nunca la dirección.
2. **Complejidad cuando la ganes.** Python + Pygame + SQLite; sin Mongo, Docker ni Rust hasta que aporten algo.
3. **El cuello de botella manda.** Se optimiza para la inferencia del LLM, no para la CPU.
4. **Capas desacopladas.** Motor de reglas, genética, memoria y LLM son piezas intercambiables.
5. **Observar es el producto.** El grafo de cultura (Obsidian y, en su día, D3) es la ventana al sistema, no un extra.

## Fases

| Fase | Qué añade | Puerta de salida |
|---|---|---|
| **0** | Motor de reglas continuo + 2D, sin LLM | La tribu vive y muestra comportamiento emergente de las puras reglas |
| **1** | Genoma + habilidades + árbol de conocimiento | Descubre algo no trivial **sin** LLM |
| **2** | Capa LLM por saliencia + diálogo + narración | Propone nodos fuera del árbol a ritmo no trivial |
| **3** | Memoria colectiva + transmisión + roles emergentes | Fin de película: criterio de éxito |

## Estructura

```
tribal/                 ← código de Tribal (motor, agentes, capa LLM)
tests/                  ← tests
tools/                  ← mutation testing (mutate.py) y guardrail de patrones peligrosos
agents/                 ← arnés de build (25 agentes Python)
harness/                ← backlog y memoria del arnés
vault/                  ← conocimiento del proyecto (Obsidian)
AGENTS.md               ← protocolo del arnés
init.sh                 ← la puerta
```
