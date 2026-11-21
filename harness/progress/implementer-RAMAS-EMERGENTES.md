# implementer · RAMAS-EMERGENTES

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié
- `tribal/culture/ramas.py` (nuevo): ramas derivadas. `etiquetar()` computa el clúster al descubrir el nodo (coseno con `EmbedderHashing` sobre título+contenido, entre los clústers de sus requisitos y de sus co-imitadores; umbral fijo `UMBRAL = 0.25`; desempate por etiqueta ascendente; sin RNG ni `set` en la decisión). Si ninguno llega al umbral, el nodo funda su rama (etiqueta = su id). `familia()` resuelve la rama de catálogo para los efectos sin `KeyError` (etiqueta propia → vecino conocido → texto más parecido). `nodos_semilla()` y `ramas_del_grafo()`.
- `tribal/culture/arbol.py`: fuera `RAMAS`; `Nodo.rama: str`; el catálogo queda como clúster/familia inicial («snapshot al nacer», como decidió el líder).
- `tribal/culture/grafo.py`: `Grafo(semilla=...)` + `fuera_del_seed()`/`pct_fuera_seed()`/`pct_emergentes()`; `nodos_semilla` en `a_json`; orden `(rama, nivel, id)` sin `RAMAS.index`.
- `tribal/culture/propuestas.py`: puerta local (`prerrequisito`/`duplicado`/`cadena`/`catalogo`); fuera `rama ∈ RAMAS` y la adyacencia por índice; `Propuesta` ya no lleva `rama`; la etiqueta la deriva `ramas.etiquetar`.
- `tribal/culture/tradiciones.py`: recorre `ramas.ramas_del_grafo`; texto/efecto por `ramas.familia`.
- `tribal/culture/beneficios.py`: `HABILIDAD_POR_FAMILIA[ramas.familia(...)]` (antes `HABILIDAD_POR_RAMA[rama]` → `KeyError` con etiqueta derivada).
- `tribal/culture/consulta.py`: la pregunta por rama usa las etiquetas presentes en el grafo.
- `tribal/culture/era.py` (nuevo) + `llm/{esquema,cliente,cola}.py` + `sim.py`: canal de era (`PeticionEra`/`TextoEra`, `solicitar_era`/`drenar_eras`, `SISTEMA_ERA`/`ESQUEMA_ERA`, `resumir_era`, `validar`), cada `ERA_CADA_TICKS=500`; se publica en `resumen()["era"]` (texto + tick + clústeres), en `report kpi` (leída de los contadores guardados) y en `report gate-f2` (sección ERA).
- `tribal/culture/kpi.py` + `store/{esquema,repositorio}.py`: KPI contra el seed persistido (`mundo.nodos_semilla`, columna nueva) y migración `_migrar_nodos_semilla`, que **rellena** el seed de una base anterior con el arranque mínimo del catálogo (sin ella quedaría en `'[]'` y el KPI daría 100 %); la era se lee de los contadores.
- `tribal/gate_f2.py`: backend guionizado sin adyacencia (rechazo por `duplicado` en vez de `rama`), responde a la era, publica `pct_fuera_seed`/`pct_emergentes`/`era`.
- `tribal/cli.py`: nombres y ayudas del KPI y de la puerta.
- Tests nuevos: `tests/test_ramas.py` (14), `tests/test_era.py` (6) y dos de migración en `test_kpi.py` (`sin-columna` / `seed-vacio`). Adaptados: `test_arbol`, `test_practicas`, `test_inventor`, `test_puerta_f2`, `test_kpi`, `test_final`, `test_divergencia`, `test_cli_run`.
- `README.md` y `vault/01_PROYECTO/objetivo.md` §3.2: SQL, prosa, tablas de la puerta y de `report culture`/`report kpi` contra el seed; sección «Ramas derivadas»; criterio doble razonado.

## Criterios de aceptación

### 1. Quitar `RAMAS` no rompe el motor; ramas por clustering + co-transmisión
- `RAMAS` ya no existe: `tests/test_ramas.py::test_el_catalogo_es_el_unico_origen_de_familias` (`assert not hasattr(arbol, "RAMAS")`).
- Los 6 imports sustituidos (grafo, propuestas, tradiciones, consulta, llm/esquema, gate_f2).
- Etiqueta derivada, no elegida por el modelo: `test_ramas.py::test_un_nodo_nuevo_hereda_el_cluster_mas_parecido_de_sus_padres` y `test_puerta_f2.py::test_parsear_ignora_la_rama_que_el_modelo_insista_en_mandar`.
- Co-transmisión como candidata: `test_la_co_transmision_amplia_los_candidatos` (un clúster que no es padre entra por imitadores compartidos y gana).
- Rama nueva: `test_un_texto_sin_contacto_funda_su_rama` (y el clúster aparece en `ramas_del_grafo`) y `test_un_nodo_sin_padres_funda_su_rama`.
- Determinismo: `test_misma_semilla_mismo_clustering` (×2 semillas) + medición directa:
  `gate_f2 600 ticks iguales: True` y `dos procesos iguales: True` (`report culture --json` dos veces).
- El motor no se mueve: la partida de 3000 ticks del backend guionizado da **exactamente** el grafo del baseline (42 nodos `{arbol 21, combinacion 2, interaccion 0, llm 19}`; seed 2 46 `{23,4,0,19}`).
- `ramas.familia` mira **primero la etiqueta propia** del nodo (ronda 3): `familia(mito)` es `simbolico`, no `lenguaje` por el id de `proto_palabras`; `test_ramas.py::test_familia_prefiere_la_etiqueta_propia_del_nodo` fija las dos cosas (la familia y la tradición del mito con el texto de símbolo).

### 2. Validación por restricciones locales, no por categorías
- `propuestas.validar` solo mira: padres existentes y activos, id no duplicado, cadena `comb_*`, y la plantilla curada como caso particular. `_ramas_plausibles`, `RAMAS.index` y la adyacencia están borrados.
- `test_puerta_f2.py::test_una_propuesta_con_un_padre_apagado_se_rechaza` (sustituye al viejo test de ramas no adyacentes): la puerta local es «el material existe **y** está activo».
- `test_parsear_ignora_la_rama_...`: el campo `rama` desapareció del esquema y del prompt; si el modelo lo manda, se ignora (el nodo nace en el clúster de sus padres).
- `gate_f2`: los rechazos del guion son `prerequisito` y `duplicado` (`test_gate_f2_e2e...` exige ambos motivos).

### 3. La era es un resumen narrativo, no una etapa impuesta
- Canal propio con el patrón de `relato.py`: petición asíncrona, validación en el motor, si falla no cambia nada (`test_era.py::test_una_era_vacia_no_cambia_nada`, `test_sin_llm_no_hay_era...`).
- Sale del grafo: `test_la_era_sale_de_los_clusters_del_grafo` (el texto cita el clúster dominante que calcula `era.clusters`, y `resumen()["era"]["clusters"] == era.clusters(grafo)`).
- Publicada en `resumen()` (medido: `era: "la tribu vivía de fuego hacia el tick 2501"`), en `report kpi` (`test_el_kpi_publica_la_era_del_modelo`, `report kpi --json` → `"era"`) y en `report gate-f2` (sección `ERA`).
- No decide nada: la era escribe `self._era` y nada más; el grafo no cambia (`test_una_era_vacia_no_cambia_nada` compara `grafo.a_json()`).

### 4. El SQL de `objetivo.md` §3.2 mide contra el seed
- `objetivo.md` §3.2 reescrito: el seed es el arranque mínimo (`ramas.nodos_semilla`), se escribe en `mundo.nodos_semilla`, y el SQL usa `json_each` sobre esa columna.
- El criterio es **doble** (§3.2): `4/4 hitos && pct_fuera_seed >= 50 && pct_emergentes >= 50`. El primer umbral es el de F4 (lo que la tribu no tenía al empezar, vía seed persistido); el segundo conserva el numerador viejo por `origen`. `kpi.evaluar` y `Grafo.fuera_del_seed`/`pct_emergentes` calculan los dos con la misma cuenta que los dos SQL publicados.
- `tests/test_kpi.py` ejecuta los SQL **literales** y compara con `kpi.evaluar`: `pct_fuera_seed` 85.7 = 85.7 y `pct_emergentes` 50.0 = 50.0; y medir solo contra el árbol fijo da otro número (50.0 vs 85.7) — el ancla del cambio.
- Persistencia verificada: `mundo.nodos_semilla = ["arte_rupestre","cazador","gestos","guijarro","observar_rayo","recolectora"]`; una base anterior al cambio (sin la columna, o con la columna ya en `'[]'`) se migra al abrirla con el arranque mínimo del catálogo (`_migrar_nodos_semilla`), así que el KPI no da el 100 % falso (`test_kpi.py`, parámetros `sin-columna` y `seed-vacio`).

## KPI antes/después (denominador estable)

Comando del baseline: `report gate-f2 --seed N --ticks 3000 --llm script --json`.

| medida | seed 1 | seed 2 |
|---|---|---|
| activos | 42 | 46 |
| `{arbol, combinacion, interaccion, llm}` | `{21, 2, 0, 19}` | `{23, 4, 0, 19}` |
| **antes** `pct_fuera_arbol` (`origen != arbol`) | **50.0 %** | **50.0 %** |
| **después** `pct_emergentes` (mismo numerador, segundo umbral) | 50.0 % | 50.0 % |
| **después** `pct_fuera_seed` (criterio 4, primer umbral) | **85.7 %** (36/42) | **87.0 %** (40/46) |
| veredicto de la puerta | True | True |

Sin LLM (seed 1, 3000 ticks, crisis): 33 activos `{arbol 23, combinacion 5, interaccion 5, llm 0}`.
- antes: 10/33 = **30.3 %** fuera del árbol (baseline del explorer, reproducido: mismo 33 y mismos 5+5).
- después: `pct_fuera_seed` = **81.8 %** (27/33).

El grafo es **idéntico** al baseline en las tres partidas (mismo número de nodos y mismo reparto por origen), así que el cambio no mueve la simulación: lo que cambia es la referencia. El salto (50.0 → 85.7) se explica: los escalones del catálogo que la tribu descubre jugando (21 nodos `arbol` en la semilla 1) ya no son «lo que sabíamos al empezar», y el seed persistido cubre solo 6 nodos (los de nivel 0). El 50.0 % viejo no desaparece: es el segundo umbral (`pct_emergentes`).

## Ronda 2 — lo que pedía el reviewer

- **B1 (evidencia publicada del modelo real).** §7 y §11 ya no afirman como vigente un «14.8 %, veredicto `False`» que el código no produce: el veredicto `False` real sale ahora de `pct_emergentes` (4/27) y la sección publica las dos cifras medidas sobre `tribu.db` (`77.8 % (21/27)` de seed y `14.8 % (4/27)` de emergentes). El «50-55 % del mecanismo» queda como serie histórica del numerador viejo, que es exactamente lo que `pct_emergentes` conserva; lo que se mide hoy son 85.7-88.5 % de `pct_fuera_seed` en la tabla de 5 semillas.
- **B2 (base sin seed ⇒ 100 %).** `repositorio._migrar_nodos_semilla` añade la columna si falta **y** rellena con `ramas.nodos_semilla()` las filas que estén en `''`/`'[]'`, así que una base anterior —o una que ya se abrió con el código intermedio— mide contra el arranque que tuvo. Cubierto por `test_kpi.py::test_una_base_sin_seed_se_migra_al_arranque_del_catalogo` (parámetros `sin-columna` y `seed-vacio`): exige `seed == list(ramas.nodos_semilla())`, `pct < 100` y que el SQL literal siga coincidiendo con `kpi.evaluar`. `objetivo.md` §3.2, `kpi.py` y `Grafo.pct_fuera_seed` dicen ahora lo mismo: el seed se escribe en cada volcado y la migración lo rellena al abrir una base vieja.
- No bloqueantes atendidos: el `assert` tautológico de `test_ramas.py` ahora agrega el nodo fundado y comprueba que el clúster aparece en `ramas_del_grafo`; `kpi.evaluar` reutiliza `Grafo.fuera_del_seed()` (una sola fórmula para el SQL, el grafo y el informe); el puntero «ver §4» apunta a §11.

## Ronda 3 — las dos cosas del cierre

1. **`ramas.familia` mira la etiqueta propia antes que los vecinos.** `mito` (rama `simbolico`) colgaba de `proto_palabras` (`lenguaje`), que gana por id, así que su familia salía `lenguaje` y una tradición del mito habría llevado el texto de lenguaje. La función comprueba `nodo.rama in FAMILIAS` antes de recorrer vecinos; el resto (vecino conocido → prototipo) sigue igual. Evidencia:

```python
# antes del arreglo el primer vecino mandaba:
etiqueta propia: simbolico
vecinos por id: [('proto_palabras', 'lenguaje'), ('ritual', 'simbolico'),
                 ('gestos', 'lenguaje'), ('arte_rupestre', 'simbolico')]
familia: simbolico        # después del arreglo; antes devolvía 'lenguaje'
```

   Test nuevo `test_ramas.py::test_familia_prefiere_la_etiqueta_propia_del_nodo`: exige `familia(mito) == "simbolico"` y que la tradición nacida del mito lleve `tradicion_simbolico_*` y el título de la variante de símbolo (no el de lenguaje). No mueve ningún número publicado: en el artefacto `mito` no genera tradición y `beneficios.familia` solo se usa para nodos `origen="combinacion"`, cuyas etiquetas ya son de catálogo — verificado con la puerta: seed 1 sigue en 42 nodos y 85.7 %.

2. **Criterio doble documentado con la razón del líder** en `README.md` §11 (tres motivos, viñetas) y en el docstring de `tribal/culture/kpi.py`: `pct_fuera_seed` es trivialmente alto (85-88 % con el backend guionizado) porque el grafo nace casi vacío; `pct_emergentes` es la fórmula anterior (`origen != arbol`) y mantiene la continuidad con el 14.8 % histórico y el 50-55 % del mecanismo; exigir los dos evita que bajar el listón del seed convierta en verde lo que antes era rojo. `veredicto = 4/4 hitos && pct_fuera_seed >= 50 && pct_emergentes >= 50`.

## Evidencia

```
$ uv run pytest -q --basetemp="$TEMP\pytest-c2"
1149 passed, 15 skipped in 437.26s (0:07:17)

$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
103 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 103 source files
```

Determinismo (bytes finales): dos `run --llm stub --llm-sincrono --ticks 1200` por semilla dan el
mismo SHA-256 del JSON de resumen — semilla 2 `59bc9f8b…` (×2) y semilla 7 `4cf60e38…` (×2) —, y
`gate_f2 600 ticks iguales: True` / `dos procesos iguales: True` sobre `report culture`.

Nota sobre dos pasadas rojas de la ronda 2: dieron `1 failed` y `6 failed` en
`test_final[...]` (`assert primera == segunda`) **mientras otro proceso editaba `kpi.py`, `grafo.py`,
`sim.py` y `README.md` en el mismo árbol**: cada `run` del test es un subproceso que importa lo que
haya en disco, así que dos invocaciones seguidas pueden correr con versiones distintas. Con el árbol
quieto no se reproduce (test aislado verde, `run` manuales idénticos) y la suite completa sale verde.

Medidas (script sobre el motor real):

```
== F1: etiquetas del grafo (gate seed 1, 3000 ticks, script) ==
por_origen: {'arbol': 21, 'combinacion': 2, 'interaccion': 0, 'llm': 19}
pct_fuera_seed: 85.7 | pct_emergentes: 50.0
seed 1: activos=42 ... pct_seed=85.7 pct_emergentes=50.0 ok=True
seed 2: activos=46 ... pct_seed=87.0 pct_emergentes=50.0 ok=True
== etiquetas y ramas derivadas (seed 1) ==
ramas del grafo: ('litica', 'fuego', 'lenguaje', 'roles', 'simbolico')
etiquetas: {'fuego': 25, 'lenguaje': 5, 'litica': 8, 'roles': 4, 'simbolico': 6}
nodos semilla: ('arte_rupestre', 'cazador', 'gestos', 'guijarro', 'observar_rayo', 'recolectora')
== F4: sin LLM (seed 1, 3000 ticks, crisis) ==
activos: 33 | por_origen: {'arbol': 23, 'combinacion': 5, 'interaccion': 5, 'llm': 0}
pct_fuera_seed: 81.8
== determinismo: mismo seed -> mismo Grafo.a_json ==
gate_f2 600 ticks iguales: True | dos procesos iguales: True
== F4: persistencia y SQL ==
kpi.evaluar: {"hitos": {...todos true...}, "pct_fuera_seed": 85.7, "fuera_seed": 36,
              "pct_emergentes": 50.0, "emergentes": 21, "activos": 42, "umbral": 50.0,
              "era": "la tribu vivía de fuego hacia el tick 2501", "veredicto": true}
SQL de objetivo.md: 85.7 | mundo.nodos_semilla: ["arte_rupestre", ...] | coincide: True
```

Invariantes:
- `tests/test_divergencia.py` — 25 passed (incluye `test_en_crisis...`, `test_sin_crisis_no_hay_intentos_ni_nodos_combinacion` y `test_la_crisis_no_es_el_regimen_favorable`, 5 semillas × 8000 ticks × 2 brazos): sin movimiento en el veredicto crisis/calma.
- `tests/test_final.py` — 10 passed: `kpi["pct_fuera_seed"] > 0.0`, `pct_emergentes > 0.0` y el veredicto doble, byte a byte entre procesos. El ancla se conservó cambiando solo el nombre del campo (documentado en el test).

## Qué falta / qué no se sostiene
- **No aparecen ramas nuevas con el backend guionizado.** En la semilla 1 las 19 propuestas del modelo caen en el clúster que tocan: sus textos («Cruce de X y Y») son casi idénticos entre sí y superan con holgura el umbral 0.25 frente a los 5 clústers del catálogo. El mecanismo de fundar rama está probado (`test_ramas.py`) pero no se dispara en una partida real; que eso sea deseable o que el umbral deba subir es una decisión de diseño, no la tomo yo.
- **Con `EmbedderHashing` el texto pesa poco.** Medido sobre el catálogo, el coseno intra-rama (media 0.197) y el inter-rama (0.165) se solapan: las palabras vacías dominan. Por eso la etiqueta se decide entre los clústers que el nodo **toca** (local) y no con un clustering global; un clustering sobre todo el grafo mezclaría ramas. Con `EmbedderOllama` y un fallo de servicio (vector nulo) todo coseno sería 0 y la etiqueta caería al desempate por orden: el clúster sigue siendo determinista pero deja de ser semántico.
- `vault/01_PROYECTO/arquitectura.md` (§9.5) sigue describiendo el SQL viejo y el clustering como pendiente: es documentación de decisiones, del agente `knowledge`; no la toco aquí. `objetivo.md` §3.2, que es el criterio, sí está al día.
- Los ejemplos del README de §3-§6 estaban desfasados respecto al código (versión 0.1.34 vs 0.1.45: 27→28 nodos). Están regenerados los que toca este cambio (`report db`, `report kpi`, `report culture`, `export`, tabla de la puerta F2); el resto queda como estaba.
- El árbol lo compartían otras sesiones (segunda pasada del reviewer sobre la misma feature). El estado final que he verificado incluye esos cambios; también hay cambios ajenos a esta feature en `pyproject.toml`, `uv.lock`, `.gitignore`, `vault/.obsidian/*`, `docs/papers/` y `.playwright-mcp/` que **no** deben entrar en el commit de RAMAS-EMERGENTES.
- `harness/featureslist.json` y `harness/progress/current.md` ya venían modificados por el líder; no los he tocado a mano.
