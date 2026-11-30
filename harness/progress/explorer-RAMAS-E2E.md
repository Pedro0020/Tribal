# explorer · RAMAS-E2E

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# explorer · RAMAS-E2E (2026-11-30)

## Respuesta
Hoy "rama" y "clúster" son lo mismo: el conjunto de nodos que comparten `Nodo.rama`, una etiqueta `str` que se fija al nacer (`tribal/culture/ramas.py:4-8,146-151`). El catálogo `ARBOL` aporta 5 etiquetas y 25 plantillas (`arbol.py:79-270`); fundar una rama es que `ramas.etiquetar` no encuentre ningún clúster tocado con coseno ≥ `UMBRAL=0.25` y devuelva el id del nodo como etiqueta propia (`ramas.py:105-124`). No hay registro ni enum: `Nodo.rama: str` (`arbol.py:62`), y `ramas_del_grafo` lista los derivados después de las familias (`ramas.py:77-87`). El camino e2e ya está cableado (`sim._aplicar_propuesta` → `propuestas.validar` → `etiquetar` → `grafo.agregar`, `sim.py:1299-1328`): lo que falta es un productor de propuestas cuyo texto sea ajeno a los clústers de sus padres. El guion no lo produce porque su primer bloque de pares siempre incluye `ahuyentar_depredadores` (fuego) y la corrida publicada no agota ese bloque. `RAMAS-EMERGENTES` no midió clústers nuevos en partida real: midió etiquetas presentes y 0 derivados (informe reviewer:20,62-64); fundar solo está en unit tests.

## Dónde está
- `tribal/culture/arbol.py:33` `ORIGENES` (4), `:37` `ORIGENES_EMERGENTES` (3), `:62` `rama: str`, `:79-263` catálogo, `:266-270` `ARBOL`.
- `tribal/culture/ramas.py:58` `UMBRAL=0.25`; `:64` `FAMILIAS`; `:77-87` `ramas_del_grafo`; `:90-124` `etiquetar`; `:127-143` `familia` (mapa a familia del catálogo para efectos, nunca `KeyError`); `:146-151` `_clusters` privado (etiqueta→nodos).
- `tribal/culture/era.py:42-55` `era.clusters` (lista pública `{rama,nodos,nivel_max}`); viaja al prompt en `tribal/sim.py:1450` y se publica en `:2528`. Ojo: no es el `_clusters` de `ramas.py`.
- Nacimiento: `grafo.py:123-146` `descubrir` (catálogo/combinación, conserva la `rama` de la plantilla); `grafo.py:148-163` `agregar` (tradición/LLM); `grafo.py:180-191` `avanzar`; `sim.py:2059` avance de rama; `sim.py:1881-1889` combinación curada por divergente; `tradiciones.py:105-129,163-182` tradición (`origen="interaccion"`, `rama` copiada del original: nunca funda).
- Validación: `tribal/culture/propuestas.py:105-176`. Rechaza id en `ARBOL`/grafo, cadena `comb_*`→emergente, padre inexistente o apagado. No exige rama ni adyacencia. `:138-145` catálogo → `descubrir` (sin `etiquetar`); `:147-176` no catálogo → `etiquetar` + `agregar`, `origen="llm"` (`comb_*` → `combinacion`).
- Guion: `tribal/gate_f2.py:458-498` transporte; `:501-548` `_propuesta`; `:531` base solo ids de `ARBOL`/`COMBINACIONES`; `:532-547` pares lexicográficos; `:573-580` id `llm_<sha>`.
- Tests: `tests/test_ramas.py:105-132` funda clúster en unit test; `:135-146` sin padres; `:293-299` determinismo de clustering. `tests/test_puerta_f2.py:213-233` e2e solo exige nodos `llm`/`combinacion`, no clústers; `:249-260` determinismo. `tests/test_era.py:44-77` clústers como filas del resumen.
- "7 formas": `README.md:1067-1068` y `:1091-1095`; `harness/progress/history.md:2419,2509`; `harness/progress/implementer-PAPER-013.md:37`; descriptor en `tribal/culture/novedad.py:52-61`.

## Riesgos y sorpresas
- **"7 formas" no son 7 clústers.** El descriptor es un set de `rama:<etiqueta>` + `arista:<rama_i>-><rama_j>` de nodos activos (`novedad.py:52-61`); "forma" = huella distinta frente al archivo Jaccard, no rama nueva. La partida publicada es semilla 42, 12 ind., crisis, 1200 ticks, 33 nodos y 7 formas; complejidad 3→9. Los 19 nodos `llm` son otra corrida: semilla 1, 3000 ticks, 42 activos.
- **El guion no está bloqueado por código, sino por orden y longitud.** Fuerza bruta propia sobre los 378 pares de `ARBOL`+`COMBINACIONES`: 46 puntuarían <0.25 (peor 0.203, `arte_rupestre`+`chaman`); ninguno incluye `ahuyentar_depredadores`, que es el primer id ordenado y llena el primer bloque de pares. Con 19 propuestas aceptadas no se agota ese bloque. La co-transmisión solo añade candidatos, así que 46 es cota superior.
- **El texto se ancla a los padres**: `validar` añade "Une <titulo> y <titulo>" (`propuestas.py:150-151`), por eso un cruce normal se parece a su clúster. Medido ad hoc: `Cruce de ahuyentar_depredadores y cocinar` da coseno 0.33 con `ahuyentar_depredadores` y 0.43 con `cocinar`.
- **Las combinaciones del catálogo nunca fundan rama**: `descubrir` conserva la `rama` de la plantilla (`grafo.py:141-143`), no pasa por `etiquetar`.
- `test_divergencia.py:470` fija `(extinciones_calma, extinciones_crisis) == (1,1)` sobre semillas 1-5 y 8000 ticks: un nodo nuevo puede mover ese baseline.
- `test_final.py:60-83` exige bytes idénticos entre procesos (no un golden), hitos exactos (los 4 fijos de `kpi.py:72-90`, seguros) y `pct_* > 0`; corre con `--llm stub` (`cliente.py:401`), que no propone nodos, así que un e2e solo-guion no se vería ahí.
- `test_cli_run.py:97` `set(datos) == CLAVES`: añadir una clave nueva al `resumen()` rompe; un clúster nuevo no añade clave, pero cambia `nodos`, `nodos_por_origen["llm"]` y los porcentajes.
- `Grafo.a_json` ordena por `(rama,nivel,id)` (`grafo.py:277`): una etiqueta nueva cambia el orden de serialización y cualquier comparación byte a byte.
- RNG: `etiquetar` no usa azar (`ramas.py:25-26`) y `EmbedderHashing` es determinista, pero un nodo con `rama` nueva puede cambiar habilidades/efectos/tradiciones y con ello el flujo de acciones y el consumo del RNG. `PROPUESTA_CADA_TICKS=100` (`sim.py:140`) y `CADENCIA_RECHAZO=6` (`gate_f2.py:67`) hacen que el número de propuestas dependa de la semilla.

## Sin verificar
- No ejecuté la suite ni una partida completa; los 19 nodos/0 derivados y las 7 formas son cifras leídas de los informes y del README, no reproducidas por mí.
- Mi fuerza bruta de los 378 pares usa solo los clústers de los requisitos y `EmbedderHashing`, sin co-transmisión; con co-transmisión el máximo solo puede subir, pero no lo computé.
- Los números de línea de `tribal/sim.py` son del árbol de trabajo, que tiene cambios sin commitear de DIFUSION (+38 líneas); en HEAD están desplazados (~21 líneas antes de 1668 y ~33-37 después). El resto de ficheros no tiene cambios locales.
- No verifiqué si una corrida de más ticks con `script` llega de hecho a un par de los 46: lo deduzco del orden de `_propuesta` y del ritmo de propuestas.
