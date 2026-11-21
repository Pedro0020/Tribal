# explorer · RAMAS-EMERGENTES

- **Fecha:** 2026-11-20
- **Veredicto:** ok

# RAMAS-EMERGENTES — exploración (2026-11-20)

## A) Acoplamiento a RAMAS / rama (por fichero)
- core/habilidades.py:19 `Rama` Literal de 5; :25 `Habilidad.rama`. Solo tipado; en runtime son strings.
- culture/arbol.py:26-27 `RAMAS` tupla (orden de informes); :48 `Nodo.rama`; las 25 plantillas llevan rama y nivel.
- culture/grafo.py:69-80 `activos_en_rama` (la práctica imita la rama entera); :111-134 `descubrir(..., origen="arbol")` por defecto; :167-178 `avanzar` filtra `ARBOL` por rama = la escalera real; :219-221 `a_json` ordena por `RAMAS.index`; :236 publica `rama`.
- sim.py:79-105 `Practica.rama` + `PRACTICAS` (acción→rama) = motor que hace avanzar el árbol; :1492-1503 `_practicar`→`activos_en_rama`/`avanzar`; :1045 contexto de propuesta manda `rama`; :1116/:1147/:1469 textos de memoria y relato incluyen rama.
- culture/consulta.py:36 importa `RAMAS`; :290-292 pregunta que nombra una rama; :345-358 `_por_rama`/`_raiz_de` agrupan por rama; :100-136 y :183/:194 publican `rama`. La consulta SÍ agrupa por rama; el camino es BFS por aristas.
- culture/beneficios.py:63-69 `HABILIDAD_POR_RAMA` (5 claves) usado en :208 → `KeyError` con etiqueta derivada; :327-346 `_agrupar` deduplica por `(origen, rama)`. La **adyacencia no se usa** en el efecto: solo el label para agrupar/habilidad.
- culture/tradiciones.py:31 importa `RAMAS`; :36 id `tradicion_<rama>_<n>`; :48-84 `_VARIANTES` (5 claves) → `KeyError`; :87-121 `_tradiciones_de`/`activa_en`/`evaluar` recorren `RAMAS`; MAX_POR_RAMA=1.
- culture/propuestas.py:69-70 exige rama ∈ RAMAS; :144-147 y :173-180 `_ramas_plausibles` = |RAMAS.index diff|==1 (objetivo F2).
- llm/esquema.py:19 importa `RAMAS`; :124 `enum: list(RAMAS)`; :113-117 prompt "misma rama o adyacentes"; :331 contexto plano con ramas.
- gate_f2.py:38 importa `RAMAS`; :366-415 `_propuesta` elige rama de los padres y filtra por `_adyacentes` (:402); :429-448 `_lejana` hardcodea litica/fuego/lenguaje vs simbolico/roles; :452-456 `_adyacentes` con `RAMAS.index`; :199 imprime rama.
- store/esquema.py:99-116 `nodos.tipo TEXT NOT NULL` = rama (doc :10-11). Sin CHECK; no hace falta migración si sigue siendo texto.
- store/repositorio.py:225 escribe `tipo=nodo.rama`; :429 lee `rama=cast(Rama, fila["tipo"])` (cast es no-op en runtime).
- store/export.py:115 frontmatter `rama`; :171 índice `(rama, estado)`. No hay ficheros por rama (slug = id).
- cli.py:199 ayuda, :496 ayuda export, :1281 columna rama de la tabla.
- culture/kpi.py:119-129 los 4 hitos se definen por rama (`fuego`, `litica`+nivel, `lenguaje` nivel>0, id `mito`).
- ui/: ningún uso (solo render.py:22, palabra "trama"). gate_f1.py y agents/saliencia.py:27 solo comentarios.

### Qué se rompe exactamente si `RAMAS` desaparece
1. Seis imports: gate_f2:38, consulta:36, grafo:29, propuestas:29, tradiciones:31, llm/esquema:19.
2. `RAMAS.index`: orden de `Grafo.a_json` (grafo:220), adyacencia (propuestas:179, gate_f2:454) y `avanzar` no (usa comparación de rama).
3. Iteraciones `for rama in RAMAS`: consulta:290, tradiciones:106.
4. Diccionarios con las 5 claves: beneficios:63 (habilidad) y tradiciones:48 (variantes) → excepción con labels nuevos.
5. Enum del JSON schema (esquema:124) y prompt (113-117) siguen imponiendo 5 categorías.
6. Tipo `Rama` (habilidades:19, `Nodo.rama`, `Habilidad.rama`) deja de ser exhaustivo.
7. Tests que importan `RAMAS`: test_arbol:22, test_inventor:37, test_practicas:18.
8. Persistencia: `nodos.tipo`, frontmatter y ids `tradicion_<rama>_<n>` guardan el label; un recálculo lo deja obsoleto.

## B) Infra reutilizable
- llm/embeddings.py: `EmbedderHashing` (:98-119) es el default de producto y suite: 256 dims, blake2b por token (estable entre procesos), bag-of-words sin stopwords/IDF, L2 normalizado, coste O(tokens) — 25-50 nodos es trivial. `EmbedderOllama` (:122-169): 1024 dims, `/api/embed`, timeout 3 s, **vector nulo + `ultimo_error` si falla** (nunca lanza) → clustering silenciosamente degenerado. `embedder_por_defecto()` (:172-174) = hashing. Vectores falsos: `IndiceRecuerdos` acepta cualquier objeto con `.dim/.usa_gpu/.emb` (Protocol :87-95); test_embeddings:176 incluso sustituye el embedder tras construir. Textos cortos: viable y determinista, pero comparten "de/la/un" → clusters débiles semánticamente.
- Similitud coseno ya existe: `_normalizar` :259, `_producto` :267, `IndiceRecuerdos._top` :221-234 (ordena por -score y desempata por `str(id)`). `_comprobar_contexto` :248-256 prohíbe llamarla desde render y desde el hilo `tribal-llm`; el hilo del bucle sí puede.
- No hay clustering en el repo (grep cluster|kmeans|knn: 0). `consulta` usa `difflib.SequenceMatcher` (léxico, no reutilizable para clusters).
- Co-transmisión: `Grafo.imitadores: dict[nodo, set[individuo]]`, `imitaciones_tick`, `ultimo_imitador` (grafo:60-63, :100-102; persistidos en esquema:112-115 y repositorio:238-240). **No se guarda quién copió de quién**: solo quién imitó qué. Matriz de co-ocurrencia sí: `|imitadores[a] ∩ imitadores[b]|`; alternativa estructural ya existente: `aristas` prerrequisito→nodo.
- Patrón "texto del LLM validado por el motor": `culture/relato.py` — `pendiente()` :40-48 (nodo activo y aún con el texto del árbol), `validar()` :51-60 (puro, recorta a 240, excepción tipada). Flujo: `sim._solicitar_relato` :1134-1157 (contexto = historia, no azar) → cola → `_aplicar_relato` :1159-1179 (si falla, contador de rechazo y el grafo no cambia). `diario.py` :68-98 es el otro patrón: el hecho se anota primero y la frase llega después con `narrada`/`texto=""`.

## C) "Era"
No existe. `grep '\bera\b|etapa|fase'` en tribal/ solo da prosa (gate_f1:32,204; genoma:35; sim:898; persona:4; propuestas:115; relato:5). Solo aparece en la auditoría (auditoria-llm.md:378,390-392,452-454,481). Encaje: `Simulacion.resumen()` (sim.py:1695-1791) publica hoy seed, ticks, población, medias genéticas, S, descubrimientos, tradiciones, imitaciones, beneficios, parches, **grafo.a_json()** (nodos, aristas, pct_fuera_arbol, nodos_por_origen, nivel_max), memoria, saliencia, diario, config. Una "era" sería una clave nueva junto al grafo (:1760) y se imprime en `gate_f2._fila` :280-323 y `cli._texto_cultura` :1273-1289 / `report kpi`.

## D) KPI contra el seed — medido
Hoy "árbol" = plantilla de `ARBOL` (25). `origen="arbol"` lo pone `Grafo.descubrir` por defecto (grafo:111) desde `_practicar`→`avanzar`. Medido sin LLM (seed 1, 3000 ticks, API `run`, 3.9 s): grafo vacío en tick 0 (`tick0=[]`), 33 activos = arbol 23, combinacion 5, interaccion 5. Primeros `arbol`: arte_rupestre t1, guijarro t2; últimos: chaman t1158, lider t1159. Es decir: nodos de nivel 0-3 del catálogo nacen durante la partida y **no cuentan como emergencia**, y el denominador los incluye.
No se persiste el seed: `Grafo()` nace vacío (sim:199); la tabla `mundo` guarda `seed`, `config`, `tiles`; `nodos` guarda `tick` y `origen`. Fuente de verdad mínima propuesta: al crear el mundo, escribir la lista de ids semilla (columna nueva en `mundo` o clave en `config` JSON) y medir contra ese conjunto; `tick==0` no sirve hoy (vacío ⇒ 100 %).
Baseline capturado ahora, sin tocar ficheros:
`uv run python -m tribal report gate-f2 --seed 1 --ticks 3000 --llm script --json` → **10 s**; seed 1: `nodos_totales 42`, `{arbol 21, combinacion 2, interaccion 0, llm 19}`, `pct_fuera_arbol 50.0`.
`--seed 2` → **6 s**: `46`, `{arbol 23, combinacion 4, interaccion 0, llm 19}`, `50.0`.
Sin LLM (mismo run por API, 3.9 s): 33 activos, 10 fuera / 33 = **30.3 %**.
Nota: gate_f2 cuenta solo activos; `interaccion 0` porque las tradiciones nacidas murieron (`TICKS_SIN_IMITACION=1200`). `tests/test_kpi.py` pasa (8 passed, 19 s) porque cuenta filas de la BD sin mirar `estado`.

## E) Riesgos
- Tests con ramas fijas que caen: test_arbol:22,66-70,94-96; test_practicas:18,72-73,86-115,168-184; test_inventor:37,162-182; test_tradiciones:48,82; test_puerta_f2:118-130,199; test_kpi:105-123 (tope por rama vía columna `tipo`); test_consulta:28-37,66-70,288-292; test_export:118-128; test_habilidades:87-88; test_divergencia:139-150,181; test_saliencia:114-120,152; test_habla:35-103,252; test_contenido:93.
- Invariantes: crisis calma/crisis (test_divergencia:153-183) exige 0 intentos y 0 combinación en calma pero ≥1 interacción; ancla del KPI en test_final:69-78; determinismo de `Grafo.a_json` depende del sort con `RAMAS.index`.
- `Nodo` es frozen y solo se reescribe `contenido` (grafo:153-165): "clúster recalculado al entrar nodos" choca con `rama` como dato de nacimiento. Hay que decidir derivar al leer (sin persistir) o guardar snapshot; si no, quedan labels viejos en BD/frontmatter/ids.
- Determinismo del clustering: hashing es seguro; con Ollama un fallo da vectores nulos (todo coseno 0) y el orden queda al desempate. Evitar `set`, k variable y RNG no sembrado; desempatar por id ordenado; cualquier azar, de `mundo.seed`.
- `beneficios.perfil_de` solo deriva efecto para `origen=="combinacion"` (llm/tradición no); `_perfil_combinacion` indexa `HABILIDAD_POR_RAMA[nodo.rama]` → primera excepción con label derivado.

## Sin verificar
- Que `test_habla`/`test_contenido` caigan por el label y no por otra cosa (no ejecuté esas suites).
- Coste de `EmbedderOllama` real (no hay servicio levantado; no lo llamé).
- Que gate-f1 (calma/crisis) sea insensible al clustering (no lo corrí).
