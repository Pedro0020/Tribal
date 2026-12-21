# Changelog

Todos los cambios relevantes del proyecto se documentan aquí.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es/1.0.0/).

El dueño de este fichero es el agente `documentation`: `git commit_feature`
añade aquí una entrada por cada feature cerrada del arnés.

---

## [Unreleased] — 2026-12-21

### Añadido

- campamento y senderos visuales derivados de la semilla (UI-ESCENA)
- cronica visible en pantalla con cola FIFO (UI-CRONICA)
- HUD fuera del mapa y sin campos muertos (UI-HUD-FIX)
- paleta cerrada, hierba texturada, sombras y orden por profundidad (ART-DIRECCION)
- personajes a 24 px con las 8 rotaciones del kit (UI-LEGIBILIDAD)
- cachear la capa de terreno y bajar el frame a 1,5 ms (UI-FRAME)

## [Unreleased] — 2026-12-01

### Añadido

- cerrar la fase con el ejecutable final y cero pendientes (CIERRE-FASE-2)
- ejecutable onedir para Windows con el arte empaquetado (EXE-WINDOWS)
- pausa, velocidad, zoom, guardar y salir desde la ventana (UI-CONTROLES)
- el HUD muestra nodos y era sin tocar el motor (UI-HUD)
- un comando para arrancar y cerrar, con mensaje claro sin ventana (UI-ARRANQUE)
- indice en POSIX: sin tests, file_type real y encoding avisado (hit 0.833) (RAG-WINDOWS-PATHS)
- orillas Wang y arboles en el bosque, sin tocar el arte (ART-CAMPO)
- la segunda partida reanuda en vez de salir con exit 2 (WORLD-RESUME)
- el bump mantiene tambien el ejemplo de version del README (CONFIG-BUMP)
- una sola fuente de version y env sin restos de otro proyecto (CONFIG-SYNC)
- cargar el kit de pixel art en el render con fallback procedural (ART-RENDER)
- el evaluador del RAG compara rutas normalizadas: hit real 0.75 (RAG-EVAL-WINDOWS)
- rag search y status dejan de caerse; status usa las mismas fuentes que index (RAG-SEARCH-FIX)
- cerrar la fase con cero pendientes y la puerta en verde (CIERRE-FASE)
- calentar al arrancar: el cold start deja de costar decisiones (LLM-COLD-START)
- medir el enum, el selector y la latencia con GPU: el enum no cambia nada (LLM-REAL)
- alinear doc y codigo: 6 discrepancias y un criterio falso (DOC-DISCREPANCIAS)
- compartir barridos y subprocess sin tocar aserciones (-7.8 por ciento) (PERF-TESTS)
- medir novedad, retencion y efecto con sus limites (EMERGENCIA-MEDIDA)

## [Unreleased] — 2026-11-30

### Añadido

- verificar que el prompt de propuesta no restringe y declarar el no-op (SESGO-PROPUESTA)
- fundar un cluster nuevo en partida real con backend diverso (RAMAS-E2E)
- alcance y velocidad de difusion por la red, con y sin migracion (DIFUSION)
- fuerza de conformidad por mayoria medida antes y despues de migrar (CONFORMIDAD)
- ensenanza e imitacion vivas fuera de la crisis, opt-in (TRANSMISION-VIVA)

## [Unreleased] — 2026-11-29

### Añadido

- ablacion medida de los canales que sostienen cultura (ABLACION-001)
- modelo social con prestigio propio y eleccion en el canal real (SOCIAL-2)
- medir la puerta F2 con el modelo real y publicar la cifra vigente (F2-HTTP)
- paquete de reproduccion con decision tape (PAPER-025)

## [Unreleased] — 2026-11-28

### Añadido

- benchmark de dilemas con el modelo real (PAPER-024)
- conformidad de esquema no es calidad de decision (PAPER-023)
- enum de candidatas en la peticion de decision (PAPER-022)
- benchmark de memoria cultural con distractores (PAPER-021)
- el LLM como selector acotado y separado de la narracion (PAPER-020)
- calibracion multi-patron sin ajuste tramposo (PAPER-019)
- cribado y factorial encadenados (PAPER-017)
- ODD de Tribal y discrepancias documentadas (PAPER-016)
- graphlets tipados contra arbol inicial y nulo (PAPER-014)
- trayectorias de novedad y deteccion de estancamiento (PAPER-013)
- guardrail de mutacion y gate de certeza (UPSTREAM-001)

## [Unreleased] — 2026-11-27

### Añadido

- novedad y efecto como ejes separados (PAPER-012)

## [Unreleased] — 2026-11-23

### Añadido

- metricas de novedad contra archivo de estados (PAPER-011)
- sensibilidad al censo, movilidad y familias (PAPER-009)
- reparto como reduccion de varianza sin premio al dador (PAPER-008)
- conformidad por frecuencia y bloqueo conformista (PAPER-007)
- inventario de afirmaciones sobre cultura y baseline (PAPER-005)

## [Unreleased] — 2026-11-21

### Añadido

- red de interaccion frente a movilidad y heterogeneidad (PAPER-004)
- crisis espacial y temporal separables (PAPER-003)
- fidelidad de transmision y genealogia de combinaciones (PAPER-001)
- procedencia no es emergencia (KPI-EMERGENCIA)
- timeout de cobertura configurable (TEST-COVERAGE)
- informes por content-file y linea de version (HARNESS-UTF8)
- reconciliar temperatura y presupuesto de tokens (LLM-CONFIG)
- ramas y eras emergentes con KPI contra el seed (RAMAS-EMERGENTES)

## [Unreleased] — 2026-11-20

### Añadido

- el catalogo deja de ser el primer filtro (INVENTOR)
- contenido simbolico contado por el modelo (CONTENIDO)
- dialogo de dos turnos con registro por rama (HABLA)
- prompt por individuo con genoma, habilidades, saliencia e hitos (PERSONA)
- feat: memoria con texto, narracion y filtro por individuo (MEM-LOOP)
- feat: estado discarded, revive y remove (HARNESS-REMOVE)
- feat: metrica medida de decisiones LLM por tramo (MEDIR-LLM)
- docs: versiona y enlaza el kit de pixel art (ART-001)
- feat: nuevo mundo con archivo y confirmacion (RESET-001)
- feat: guardar y reanudar con estado completo (SAVE-001)
- feat: endurecimiento final y README reproducible (HARD-3)
- feat: criterio de exito medido y publicado (F3-006)

## [Unreleased] — 2026-11-19

### Añadido

- feat: capa de consulta del grafo de cultura (F3-005)
- feat: telemetria historica consultable y CSV (F3-004)
- feat: export del grafo a Obsidian con wikilinks (F3-003)
- feat: transmision intergeneracional y nodos apagados (F3-002)
- feat: memoria colectiva persistida en SQLite (F3-001)
- feat: telemetria LLM, selfcheck con modelo y Modelfile (HARD-2)
- feat: puerta F2 con nodos fuera del arbol y narracion concentrada (F2-006)
- feat: diario de hitos con narracion y dialogo (F2-005)
- feat: saliencia y pensamiento selectivo (F2-004)
- feat: embeddings en CPU y recuperacion de memoria (F2-003)
- feat: contrato de decision entre candidatas viables (F2-CONTRATO)
- feat: cola asincrona de inferencia sin frenar el bucle (F2-002)
- feat: cliente LLM con esquema de acciones y backend falso (F2-001)
- feat: telemetria por intervalo y reproducibilidad a 10 semillas (HARD-1)
- feat: harness edit para corregir features sin tocar el JSON (HARNESS-EDIT)
- feat: puerta F1 medida en la descendencia (F1-006)

## [Unreleased] — 2026-11-18

### Añadido

- feat: parches que se agotan y migran, y estaciones (AMB-001)
- feat: utilidad situacional de las combinaciones (UTIL-001)
- fix: la reproduccion conserva la energia (FIX-ENERGIA)
- feat: divergencia como conducta en calma y seleccion medible (DIVERGENCIA-002)
- feat: practicas por rama y combinaciones alcanzables (CONNECT-001)
- feat: divergentes y conformistas con crisis (F1-003)
- feat: arbol de conocimiento con origen de nodo (F1-002)
- feat: genoma heredable y habilidades por ensenanza (F1-001)
- feat: puerta F0 con reproduccion y depredador (F0-002)
- feat: configuracion de simulacion reproducible por semilla (HARD-000)
- fix: el RAG indexa el paquete desde project_slug (FIX-002)
- fix: commit_feature idempotente y lock al dia (FIX-005)
- esqueleto del arnés (MeshHarmes) adaptado a Tribal: `project.yml`, backlog con SCOPE-001/DESIGN-001/CORE-001/QA-001 y vault del proyecto (`concepto.md`, `stack-tecnologico.md`)
- docs: define objetivo y criterio de hecho medible (SCOPE-001)
- docs: arquitectura del motor y renombra el paquete a tribal (DESIGN-001)
- feat: vertical slice de Fase 0 con mapa top-down a 60 fps (CORE-001)
- fix: bateria de calidad en verde en Windows y CI (QA-001)
