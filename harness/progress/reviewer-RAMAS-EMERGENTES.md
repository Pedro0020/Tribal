# reviewer · RAMAS-EMERGENTES

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

## Ejecutado en esta sesión (bytes finales)

- `uv run python -m agents --json run harness gate` → `success: true`, `"pytest": "566 passed in 359.86s (0:05:59)"`. La primera pasada, sobre los bytes previos a un cambio ajeno de comentarios, dio `566 passed in 376.26s`; ver nota del árbol.
- `uv run ruff check tribal/ tests/` → `All checks passed!`; `uv run ruff format --check tribal/ tests/` → `103 files already formatted`; `uv run mypy tribal/ tests/` → `Success: no issues found in 103 source files`.
- `uv run pytest -q tests/test_final.py tests/test_divergencia.py` → `35 passed in 146.06s`.
- `uv run pytest -q tests/test_ramas.py tests/test_era.py tests/test_kpi.py` → `30 passed in 18.84s`.
- `secrets scan` → solo fixtures preexistentes en `agents/tests/test_redaction.py` y `agents/tests/test_secrets_agent.py`; `review_package` → 19 smells / 14 deep_scan / 7 grupos duplicados, todos preexistentes o del patrón de canales LLM; `propuestas.validar` sigue en 72 líneas (umbral 60, preexistente).
- Medidas independientes, no leídas del informe: `report kpi` sobre una copia de `tribu.db` → `77.8 % (21/27)` / `14.8 % (4/27)` / `era (sin era: sin LLM)` / `veredicto False`; 1200 ticks stub (§3-§6) → 28 nodos, `78.6 %` / `17.9 %`, `False`, export 29 ficheros y `culture ask` de 5 pasos; `report gate-f2 --seeds 1-5 --ticks 3000` reproduce la tabla de §11 (42/46/46/49/52, 85.7/87.0/87.0/87.8/88.5, 50.0/50.0/50.0/53.1/55.8, `ok=True`).

## Criterios

### 1. Quitar la tabla `RAMAS` no rompe el motor — **cumplido**

- `grep RAMAS` no deja ningún import ni uso en `tribal/`; `Nodo.rama: str` y `FAMILIAS` se deriva de `ARBOL` (`test_el_catalogo_es_el_unico_origen_de_familias` y `test_el_arbol_cubre_las_familias...`).
- El motor corre entero con etiquetas derivadas: partida guionizada 3000 ticks, semilla 1 → 42 activos, etiquetas `{fuego 25, lenguaje 5, litica 8, roles 4, simbolico 6}`, sin errores. Las 19 propuestas aceptadas pasan por `ramas.etiquetar`; la co-transmisión y la fundación de rama están cubiertas por `tests/test_ramas.py`.
- Mutaciones verificadas (cada guarda por separado, restaurada byte a byte):
  - `UMBRAL 0.25 → 0.0` → `1 failed` (`test_un_texto_sin_contacto_funda_su_rama`, línea 116).
  - `mejor_similitud >= UMBRAL → >= 1.0` → `2 failed` (herencia de clúster y co-transmisión).
  - `_co_transmite → return False` → `1 failed, 12 passed`, exactamente `test_la_co_transmision_amplia_los_candidatos`.
  - `familia → return nodo.rama` → `4 failed, 9 passed`, con `KeyError: 'canturreo'` en `tradiciones.py:171`; caen también los dos tests de `familia`, beneficios y tradición derivada.
- Determinismo entre procesos: `tests/test_final.py` (10 semillas, dos procesos, 1200 ticks stub) y `tests/test_divergencia.py` (25 tests, crisis/calma) verdes en la pasada focalizada y en la puerta.

### 2. Validación por restricciones locales — **cumplido**

- `Propuesta` ya no lleva `rama`; `parsear` la ignora y `ESQUEMA_PROPUESTA`/`SISTEMA_PROPUESTA` no imponen categoría. `validar` solo comprueba duplicado, cadena `comb_*` y prerrequisito existente **y activo**; no queda `_ramas_plausibles` ni adyacencia.
- Mutación: quitar `or nodo.estado != "activo"` → `test_una_propuesta_con_un_padre_apagado_se_rechaza` falla con `PrerequisitoFaltante: piedra_que_canta: faltan prerrequisitos arte_rupestre`.
- `test_parsear_ignora_la_rama_que_el_modelo_insista_en_mandar` prueba el caso cross-family: el nodo se acepta y su etiqueta la deriva el clúster, no el modelo.

### 3. La era es un resumen, no una etapa — **cumplido**

- `culture/era.py` es puro (`validar`/`clusters`); `Simulacion` solo pide, valida y publica `_era`; ninguna decisión del motor lee `_era` (grep y revisión de `sim.py`).
- Sin LLM: `resumen()["era"]["texto"] == ""`, tick 0, clústeres derivados; `_aplicar_era` con texto vacío cuenta rechazo y no toca el grafo (`test_sin_llm...`, `test_una_era_vacia_no_cambia_nada`).
- Mutaciones: permitir vacío → `2 failed` (`DID NOT RAISE` y `assert 0 == 1`); quitar recorte → `1 failed` (`assert 290 == 240`).
- La era persistida se publica en `resumen()`, `report kpi` y `report gate-f2`; en la corrida real del artefacto sale vacía porque es anterior al canal, como dice el README.

### 4. El SQL de `objetivo.md` §3.2 mide contra el seed — **cumplido**

- SQL literal de §3.2 ejecutado sobre una copia de `tribu.db`: `pct_fuera_seed 77.8` y `pct_emergentes 14.8`; coincide con `kpi.evaluar` y con `Grafo.pct_fuera_seed`/`pct_emergentes`.
- Base sin `nodos_semilla` (copia con `ALTER TABLE mundo DROP COLUMN nodos_semilla`): antes de abrirla el SQL falla con `no such column: nodos_semilla`; al abrirla con `report kpi` la migración rellena el seed (`arte_rupestre, cazador, gestos, guijarro, observar_rayo, recolectora`) y el SQL da `(77.8, 14.8)`, **no el 100 %**. El caso `seed-vacio` (`'[]'`) da lo mismo. `tests/test_kpi.py` parametriza ambos.
- Mutaciones: `Grafo.pct_fuera_seed` calculado como emergentes → falla `test_arbol` y `test_la_consulta_literal...` (`85.7 != 50.0`); `kpi.evaluar` usando `pct_emergentes` → `assert 85.7 == 50.0`.
- El denominador es el mismo en los tres sitios (`grafo.cuenta_kpi`); `test_la_emergencia_por_origen_y_el_seed_son_medidas_distintas` fija que no son la misma medida.

## B1 — cerrado

- `README.md` §7 ya no publica «50-55 %» ni un veredicto que el código contradiga. Medido ahora sobre `tribu.db`: `77.8 %` fuera del seed, `14.8 %` emergentes, `era (sin era: sin LLM)`, `veredicto False`; la salida literal del README coincide.
- El 14.8 se publica como `pct_emergentes` (el recuento por `origen` que era la fórmula anterior, ahora **segundo** umbral), no como `pct_fuera_seed`; §11 lo explica y el veredicto `False` es lo que produce `kpi.evaluar` sobre el artefacto. §11 y el título distinguen los dos porcentajes.
- Se midió también el mecanismo (guionizado): tabla de 5 semillas exacta y `False` del artefacto real; no hay conclusión publicada que el código vigente desmienta.

## B2 — cerrado

- La migración **sí** rellena: `_migrar_nodos_semilla` añade la columna si falta y escribe `ramas.nodos_semilla()` en las filas `''`/`'[]'`; las pruebas `sin-columna` y `seed-vacio` exigen `pct < 100` y el mismo resultado que la partida original.
- `objetivo.md` §3.2 y `README` §11 dicen ahora la verdad: el seed se escribe en cada volcado y una base anterior lo recibe al abrirla; ya no dicen «al crear» ni prometen un 100 % calculado.
- Único matiz no bloqueante: `Grafo.pct_fuera_seed` sobre un `Grafo()` vacío sigue dando 100 %; es el comportamiento de los tests y no hay camino de producto que llegue ahí sin pasar por la migración.

## Caveat del backend guionizado (con números)

- Partida 3000 ticks, semilla 1, `--llm script`: 42 activos; etiquetas `{fuego 25, lenguaje 5, litica 8, roles 4, simbolico 6}`; **0 clústeres derivados**; 19 nodos `llm`, los 19 etiquetados `fuego`.
- El motivo es del guion, no del clúster: las 19 propuestas aceptadas son `Cruce de ahuyentar_depredadores y X` (30 solicitadas, 19 aceptadas, 11 rechazadas), así que todas tocan `fuego` por uno de sus padres. La derivación local funciona; lo que no se ejercita en e2e es **fundar** una rama.
- **Decisión:** el criterio 1 sigue sostenido como está escrito (quitar `RAMAS` no rompe el motor y las ramas se derivan por clustering + co-transmisión; la fundación está cubierta por tests unitarios). Lo que no está demostrado end-to-end es el titular «ramas nuevas»: para verlo haría falta un backend que proponga cruces sin un padre común o un embedder con stopwords/IDF. No lo considero bloqueante, pero debería quedar como limitación conocida y, si se quiere, con un test de integración que pase un texto realmente ajeno por `validar`.

## No bloqueante

- `ramas.familia` resuelve `mito` a `lenguaje`, no a `simbolico`, porque `proto_palabras` (lenguaje) es el primer requisito y `familia` no mira primero la etiqueta propia del nodo. Reproducido: una tradición de `mito` nace `tradicion_simbolico_1` con título «Decires del grupo» (`_VARIANTES["lenguaje"]`) en vez de «Rito heredado». En el artefacto publicado no se dispara (`tradicion_simbolico_1` es «Rito heredado»). Fix de una línea: `if nodo.rama in FAMILIAS: return nodo.rama` antes del vecindario; no afecta a los criterios ni a los tests actuales.
- `vault/01_PROYECTO/arquitectura.md` §9.5 sigue con el KPI viejo (`pct_fuera_arbol 14.8`, `50-55 %`, `4 hitos && pct >= 50`). Es documentación de `knowledge`, fuera del alcance de esta feature, pero el enlace del README apunta ahí.
- El criterio doble (`pct_fuera_seed` **y** `pct_emergentes`) es una decisión de rumbo tomada en el árbol mientras el implementer cerraba; está razonada, probada y no contradice el criterio 4, pero el líder debería confirmarla antes de `harness finish`.
- La procedencia del artefacto real no es re-verificable desde la base: no tiene contadores LLM ni líneas narradas; el README ya dice que no se ha vuelto a correr y publica el KPI medido sobre el artefacto. El veredicto y los porcentajes sí son los del código vigente; la atribución «la brecha es del modelo» es histórica.
- `propuestas.validar` 72 líneas (umbral 60 de `review_package`, preexistente); los hallazgos de `secrets scan` son fixtures de `agents/tests`, no de esta feature.
- **Árbol compartido:** durante la revisión otro proceso editó `tribal/culture/kpi.py`, `tribal/store/esquema.py` y `tests/test_arbol.py` a las 00:40 (solo comentarios/docstrings; sin cambio funcional). La puerta se repitió sobre los bytes finales (`566 passed`, 359.86 s) y el SHA-256 de `git diff` antes/después de esa segunda puerta es idéntico (`214C9234…`). `pyproject.toml`, `uv.lock`, `.gitignore`, `docs/papers/`, `vault/.obsidian/*` y `.playwright-mcp/` siguen con sus mtimes ajenos (20/11 23:xx) y no deben entrar en el commit de esta feature. Las mutaciones se restauraron byte a byte (SHA-256 de los cinco ficheros == backup).

## Resumen para el implementer

B1 y B2 están cerrados con evidencia ejecutada: el veredicto publicado (`77.8 %` / `14.8 %` / `False`) es lo que produce `kpi.evaluar` sobre el artefacto, y una base sin `nodos_semilla` se migra al arranque del catálogo y mide `77.8`, no `100`. Los cuatro criterios se sostienen y las guardas nuevas caen con su mutación. Aprobado; quedan como no bloqueantes el caso `mito` de `familia`, la documentación vieja de `arquitectura.md` y la confirmación del criterio doble por el líder.
