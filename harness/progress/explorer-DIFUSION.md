# explorer · DIFUSION

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# explorer · DIFUSION

- **Fecha:** 2026-11-30
- **Veredicto:** ok
- **Alcance:** solo lectura.

## Respuesta

1. **Red.** `Simulacion._medir_red` (`tribal/sim.py:1619`) corre al final de cada tick sobre las posiciones ya resueltas. Arista = pareja de vivos a `DISTANCIA_SOCIAL=2.0` (`tribal/core/acciones.py:59`) en ese tick; se acumula como par de ids distinto (`sim.py:1642`). `resumen()["red"]` (`sim.py:2369`) publica `nodos`, `poblacion_media`, `aristas`, `pares_posibles`, `aristas_por_individuo`, `densidad_global`, `contactos`, `densidad`, `heterogeneidad`. PAPER-004 midió densidad/cobertura y CV de parches; **no** grado, clustering ni componentes. Cifras seed 42, 12 ind., 1200 ticks (vault §5): calma 19/0/81/0.1839/0.4737/0.1969; espacial+mov 20/3/61/0.1006/0.2641/0.1375; espacial quieto 19/0/48/0.0990/0.2286/0.1629; temporal fijo 17/0/43/0.0826/0.3162/0.5182 (población/migraciones/aristas/densidad/densidad_global/heterogeneidad).
2. **Portadores.** `transmision.portadores` (`tribal/culture/transmision.py:50`) cuenta vivos que saben la habilidad del nodo. `HABILIDAD_POR_NODO` solo mapea las 5 combinaciones (`transmision.py:47`, `tribal/culture/beneficios.py:142`); para el resto devuelve **todos los vivos** (`transmision.py:53-54`). No hay set "quién tiene el nodo". Historia parcial: `Nodo.autor`+`Nodo.tick` (`tribal/culture/arbol.py:71-72`), `Grafo.imitadores` (set de ids), `imitaciones_tick` (lista de ticks) y `ultimo_imitador` (`tribal/culture/grafo.py:73-75,112-114`), pero solo de conformistas que no son autores (`grafo.py:109-111`) y sin pareja individuo→tick. `genealogia` lista padres de combinaciones, no portadores (`grafo.py:248`). `ultimos` guarda solo los 40 eventos finales (`transmision.py:95,185-186`). No reconstruyen la difusión completa.
3. **Propagación.** `_practicar` (`sim.py:1948`) copia nodo: `registrar_uso` y, si el usuario es conformista no autor, `transmision.anotar(canal="imitacion", rasgo=nodo.id, emisor, receptor, resultado, tick)` (`sim.py:1998`). `_imitar` (`acciones.py:511`) copia habilidad; emisor = practicante elegido por prestigio (`acciones.py:542`); anota `rasgo=habilidad` (`acciones.py:560`). `ensenar` (`acciones.py:296`) anota maestro→aprendiz y `integro`/`perdido` (`acciones.py:332,342`). `Evento` = tick, canal, rasgo, emisor, receptor, resultado (`transmision.py:121-129`).
4. **Telemetría.** `resumen()["transmision"]` = `Registro.a_json()` + `genealogia` (`sim.py:2352`): `canales` (`ensenanza`/`imitacion` con `integro/degradado/perdido/eventos/fidelidad/perdida`), `por_rasgo`, `ultimos`, `imitaciones_con_eleccion`, `imitaciones_por_prestigio`, `genealogia` (`clases`, `combinaciones`). **No** hay alcance (nodos alcanzados) ni velocidad (ticks) de difusión. `red` mide contactos, no propagación.
5. **Migración.** `SimConfig.migracion` (`tribal/config.py:95`) y `crisis_espacial` (`config.py:81`); el paso está en `sim.py:404-418` y llama a `recursos.migrar`, cuyo `_reubicar` consume `Mundo.azar.shuffle` (`tribal/core/recursos.py:326`). Todo el azar sale de un único `random.Random(seed)` (`tribal/core/mundo.py:54`). Con la misma semilla el flujo es idéntico **hasta la primera migración**; a partir de ahí diverge, así que no es una comparación emparejada. Solo permanece alineado si ninguna partida migra.
6. **PAPER-004.** Entrada en `harness/progress/history.md:2250`; veredicto en `vault/01_PROYECTO/veredicto-garg-2021.md` (§2-§5, cifras en 83-108). Afirmó que la movilidad sube aristas y cobertura global (61/0.2641 vs 48/0.2286) sin mover apenas la densidad por tick, y que la heterogeneidad cambia con el régimen. Quedaron fuera el modelo central-place, las escalas 50/100/200 familias y **la difusión**, que no se midió.
7. **Tests.** `tests/test_red_garg.py` (5: metadatos, denominador, densidad vs posición, movilidad/heterogeneidad, determinismo/reanudar). `tests/test_transmision.py` (sin portadores/apagado, enseñanza, conformista, determinismo). `tests/test_transmision_fidelidad.py` (canales, pérdida, genealogía, anclaje a semilla, reanudar). `tests/test_transmision_viva.py` (flag apagado, volumen, canal, guard de crisis, determinismo). `test_divergencia.py:455-470` fija `(extinciones_calma, extinciones_crisis)==(1,1)` con seeds 1-5 y 8000 ticks: cualquier tirada nueva o cambio de orden lo rompe. `test_final.py:37` compara el JSON de dos procesos (no valores): instrumentación determinista no lo rompe, pero un campo no determinista sí. `test_cli_run.py:97` exige el set exacto de claves top-level (`:64` `transmision`, `:75` `red`): una clave nueva fuera de ellas rompe; dentro de `red`/`transmision` no.
8. **Innovación.** No existe entidad "innovación". Lo más cercano es un nodo con `origen` emergente (`combinacion`/`interaccion`/`llm`), `autor` y `tick` (`arbol.py:71-72`; `grafo.py:223`). `descubrimientos` cuenta solo `origen=="combinacion"` (`sim.py:2260-2262`) y `genealogia` lista combinaciones ordenadas por id (`grafo.py:259-272`). No hay selector de "la innovación"; los órdenes deterministas ya usados son `sorted` por id (`genealogia`) y por `(rama,nivel,id)` (`Grafo.a_json`).

## Dónde está

- `tribal/sim.py:1619` `_medir_red`; `:2369` bloque `red`; `:2352` bloque `transmision`; `:1948` `_practicar`; `:404` migración.
- `tribal/core/acciones.py:59` `DISTANCIA_SOCIAL`; `:296` `ensenar`; `:511` `_imitar`; `:542` elección por prestigio.
- `tribal/culture/transmision.py:50` `portadores`; `:58` `sostener`; `:95` `MAX_ULTIMOS`; `:142` `Registro`; `:218` `a_json`.
- `tribal/culture/grafo.py:94` `registrar_uso`; `:248` `genealogia`; `:73-75` `imitadores`/`imitaciones_tick`.
- `tribal/culture/arbol.py:56-72` `Nodo` (`autor`, `tick`).
- `tribal/config.py:81,95` `crisis_espacial`/`migracion`; `tribal/core/mundo.py:54` RNG; `tribal/core/recursos.py:326` shuffle.
- `harness/featureslist.json:1681` DIFUSION; `:1127` PAPER-004.

## Riesgos y sorpresas

- `transmision.portadores` no es "quién tiene el nodo": para nodos situacionales devuelve la población viva entera, y para combinaciones solo distingue 5 habilidades (`cazar` sirve a 2 nodos). Un conteo de alcance basado en portadores puede dar 1.0 en el tick 0.
- `Grafo.registrar_uso` solo marca imitación si el usuario es conformista y no es el autor; neutros y divergentes no dejan rastro de adquisición. `_imitar`/`ensenar` anotan la **habilidad**, no el id del nodo.
- `ultimos` es una ventana móvil de 40 eventos y se persiste así (`a_contadores`): no hay log completo de (tick, emisor, receptor, nodo).
- `imitaciones_tick` guarda ticks por nodo pero no a qué individuo corresponde cada tick.
- La comparación con/sin migración a misma semilla no es pareada: `shuffle` de `_reubicar` (`recursos.py:326`) consume el mismo RNG (`mundo.py:54`) y la divergencia empieza en la primera migración.
- `test_divergencia.py:469` fija el baseline exacto `(1,1)`; es el test más frágil ante cualquier tirada u orden nuevo.
- `test_final.py:37` compara bytes de dos ejecuciones: una instrumentación con orden de dict/set inestable o un contador de reloj lo rompe.
- `test_cli_run.py:97` compara el set exacto de claves top-level.

## Sin verificar

- No ejecuté la suite ni `run`, así que las cifras de PAPER-004 son las publicadas en `vault/01_PROYECTO/veredicto-garg-2021.md:83-108`, no reproducidas por mí.
- No comprobé si `IndiceRecuerdos` (solo activo con LLM/`cola`) conserva eventos de transmisión recuperables; `MemoriaCultural` indexa únicamente el `Registro` (40 últimos).
- No verifiqué el efecto exacto de `transmision_viva=True` sobre las cifras de crisis más allá de lo que dicen sus tests.
- No medí el coste de añadir instrumentación en `_practicar`/`_medir_red`.
