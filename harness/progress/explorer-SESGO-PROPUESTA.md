# explorer · SESGO-PROPUESTA

- **Fecha:** 2026-11-30
- **Veredicto:** ok

## Respuesta
- **La premisa está desfasada.** En HEAD `SISTEMA_PROPUESTA` ya no dice «misma rama o adyacentes»: lo quitó RAMAS-EMERGENTES. Hoy solo pide combinar dos técnicas activas y no pide rama. No hay ninguna instrucción de rama, adyacencia ni nivel en el prompt.
- El sesgo que queda **no es del prompt**: (a) el contexto manda `rama` y `nivel` por nodo activo; (b) `ramas.etiquetar` solo deja competir clústers tocados por los requisitos/co-imitadores y ancla si el coseno ≥0,25; (c) `validar` añade «Une <título> y <título>» al contenido, reforzando el léxico de los padres.
- La validación no exige misma rama ni adyacencia: la puerta es local (dos padres activos, id nuevo, sin cadena). Una propuesta solo se rechaza por `prerrequisito`, `duplicado`, `cadena`, `formato` o `catalogo`.
- No existe métrica de reparto de propuestas por clúster. Solo `propuestas_por_origen` (`combinacion`/`llm`) y `ramas_del_grafo` (usado por consulta/tradiciones, no por propuestas).
- Backend real: 0 aceptadas está medido; lo medido son rechazos por prerrequisito/formato y latencia. El prompt no aparece como causa medida.

## Dónde está
- `tribal/llm/esquema.py:136-141` — `SISTEMA_PROPUESTA`: «Redactas la propuesta… combina exactamente dos técnicas que ya están activas. No propongas una técnica que ya exista…». Sin rama/adyacencia/nivel. Comentario `:134-135`: «No lleva `rama`: el modelo no elige categoría».
- `tribal/llm/esquema.py:143-158` — `ESQUEMA_PROPUESTA`: id, requisitos (exactamente 2), titulo, contenido. Sin `rama`.
- `tribal/llm/esquema.py:370-387` — `construir_prompt_propuesta`: serializa el contexto y añade `SISTEMA_PROPUESTA` + «Estado: …». No conoce el catálogo.
- `tribal/sim.py:1279-1287` — contexto que viaja: `seed`, `tick`, `individuo`, `nodos_activos[{id,rama,nivel}]`, `nodos` (todos los ids). **No viajan `clusters` ni `era`** (esos van al prompt de era: `sim.py:1445-1457`).
- `tribal/culture/propuestas.py:105-176` — `validar`: `:114-133` duplicado/cadena/prerrequisito; `:138-145` catálogo como caso particular; `:150-151` `contenido = f"{propuesta.contenido} Une {enlaces}."`; `:161-167` la rama la deriva `ramas.etiquetar`.
- `tribal/culture/ramas.py:58` — `UMBRAL = 0.25`; `:90-124` `etiquetar`; `:114-117` solo compiten clústers de requisitos o co-transmisores; `:124` si nadie llega al umbral, el nodo funda su rama.
- `tribal/culture/ramas.py:77-87` — `ramas_del_grafo`; llamada en `consulta.py:292` y `tradiciones.py:114`. No hay contador de propuestas por clúster.
- `tribal/sim.py:350-354, 659, 1487-1495` — contadores y `propuestas_llm`: solicitadas/aceptadas/rechazadas/por_origen/rechazos.
- Docs desfasadas: `README.md:2022-2024` y `vault/01_PROYECTO/arquitectura.md:834` siguen atribuyendo la restricción a `SISTEMA_PROPUESTA`.

## Riesgos y sorpresas
- **El criterio 1 de SESGO-PROPUESTA ya está cumplido en código**; si se toca el prompt para «quitar» algo, se puede introducir una restricción nueva sin querer. El sesgo real está en `etiquetar` y en el `Une …` de `validar`.
- Cambiar el texto del prompt no rompe tests literales: `tests/test_paper_gao_2025.py:126-143` solo comprueba que no haya antropomorfismo en `SISTEMA_PROPUESTA`.
- No hay hash de prompt congelado en el repo. `tests/test_paper_baltes_2026.py:118-132,214-229` hashea prompts generados en la propia corrida; los `tape.jsonl` de `agents/workspace/replay/` no tienen canal `propuesta` (solo era/narracion/relato/decision). Cambiar el prompt invalidaría un tape viejo con propuestas, pero hoy no existe en el repo.
- Los backends falsos despachan por `format.properties`: si `requisitos` desaparece o cambia, hay que tocar `tests/test_inventor.py:189-208` y `tribal/gate_f2.py`. `test_inventor.py:356` exige que `catalogo` siga ausente del estado.
- `tests/test_inventor.py:332-363` depende de `nodos_activos[].id`; si se cambia el contexto, el falso deja de inventar y el test cae.
- `tests/test_ramas.py:50-104` fija la herencia de clúster por coseno; tocar `etiquetar` o el umbral lo rompe.

## Sin verificar
- No ejecuté ninguna corrida con `--llm http`; las cifras de aceptación/rechazo son las publicadas en `README.md:318-328`, `history.md:2849` y `implementer-F3-006.md:56-79`.
- No medí cuántas propuestas se pierden por ventana: `cola.drenar_propuestas` las descarta en silencio (`tribal/llm/cola.py:394-398`), así que el reparto latencia/rechazo del canal de propuestas no está desglosado.
- No comprobé si la corrida de 1200 ticks registra el número de propuestas solicitadas; el README publica 0 aceptadas y los motivos de las que llegaron a contar, no el total enviado.
