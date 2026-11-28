# reviewer · PAPER-016

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-016

- **Veredicto:** aprobado
- **Fecha:** 2026-11-28

## Criterios

1. **Metadatos verificados — cumplido.** Leídos en la copia `docs/papers/md/grimm-2020.md`: título L1-4, 19 autores L5-10, JASSS 23(2) 7, 2020 con fechas L41-48 y DOI `10.18564/jasss.4259` en L42/L66. El manifiesto `grimm-2020` marca los cuatro campos `true` y cita esas líneas; el texto del veredicto coincide con la copia. `manifest.json` parsea como JSON válido (25 entradas).

2. **Seis bloques del ODD — cumplido.** Paso continuo §3.1 (`ui/app.py::bucle`, `FPS=60`, `Clock.tick`), gestión de eventos §3.3 (`pygame.event.get`, `QUIT`/`ESC`, `Diario.registrar`), hilo asíncrono §3.4 (`NOMBRE_HILO="tribal-llm"`, `_arrancar`/`_bucle`, `put_nowait`/`get_nowait`), caducidad §3.5 (`VENTANA_POR_DEFECTO=180`, tabla por canal), transmisión §7.4 (enseñanza/imitación, `TICKS_SIN_PORTADOR=120`, `TICKS_SIN_IMITACION=1200`) y criterio SQL §8.2 (consulta literal sobre `nodos`/`mundo.nodos_semilla`).

3. **El ODD no sustituye la validación — cumplido.** Cabecera L6 «Este documento describe; no valida» y §8.3 explícita: la validación son `pytest`, la consulta SQL de §8.2 y el gate; si ODD y código discrepan manda el código. §8.2 presenta el SQL como criterio de hecho (umbral doble `UMBRAL_PCT=50.0`) y remite a `tests/test_kpi.py`, que ejecuta la consulta literal y la compara con `kpi.evaluar` (verificado en `tests/test_kpi.py`: `test_la_consulta_literal_de_objetivo_coincide_con_evaluar`). No se presenta la prosa como prueba.

4. **Descartar el PDF si no encaja — no aplica, correcto.** El veredicto es «encaja como documentación»; el PDF sigue en `docs/papers/pdf/grimm-2020.pdf`, `status="descargado"` y el motivo queda en `veredicto_odd`. Mover el PDF habría sido el error.

5. **Veredicto en `vault/` y manifiesto — cumplido.** `vault/01_PROYECTO/veredicto-grimm-2020.md` con metadatos, veredicto, mapa de elementos y límites; `manifest.json` → `veredicto_odd` con `veredicto`, `motivo`, `como_encaja` y `no_sostiene`.

6. **Suite y gate — cumplido.** Ejecutado en esta sesión: `harness gate` → `success=true`, 0 errores, 0 warnings, `pytest 667 passed in 506.86s`. Sin fallos.

## Muestreo de referencias (fichero/símbolo → código)

Verificadas contra el árbol, todas existen y dicen lo que el ODD afirma:

- `tribal/llm/cola.py`: `VENTANA_POR_DEFECTO=180` (L34), `MAX_EN_VUELO_POR_DEFECTO=4` (L36), `NOMBRE_HILO="tribal-llm"` (L38), `drenar` descarta y cuenta si `tick_actual > respuesta.tick + ventana` (L285-286), `drenar_propuestas` filtra sin contar (L374), `cerrar` con centinela y plazo acotado (L535-587), `_arrancar`/`_bucle` (L622-630).
- `tribal/llm/cliente.py`: `TIMEOUT_POR_DEFECTO=3.0` (L45), `TEMPERATURA=0.3` (L46), `MAX_TOKENS=64` (L52), endpoint `127.0.0.1:11434`, modelo `tribal-llm`.
- `tribal/core/modelos.py`: `ANCHO_TILES=60`, `ALTO_TILES=34`, `TILE_PX=8` (L24-26), `MADUREZ_TICKS=300`, `LONGEVIDAD_TICKS=3000` (L29-30), `Mundo.pisable` (L167).
- `tribal/config.py`: `seed=42`, `individuos=12`, `tasa_sed=0.16`, `tasa_energia=0.15`, `tasa_salud=0.6`, `cooldown_reproduccion=600`, `max_pensando=4`, `ticks_guardado=300`, `ticks_telemetria=60`, `MIN/MAX_INDIVIDUOS=8/15`.
- `tribal/core/mundo.py::crear`: `random.Random(seed)` (L54), `N_LAGOS=4`/`N_BOSQUES=12` (L33-34), edad `randint(MADUREZ_TICKS, MADUREZ_TICKS+600)` (L176).
- `tribal/culture/transmision.py`: `TICKS_SIN_PORTADOR=120` (L41), `Resultado` con `degradado` (L89), `MAX_ULTIMOS=40` (L95).
- `tribal/culture/tradiciones.py`: `MAX_POR_RAMA=1` (L45), `TICKS_SIN_IMITACION=1200` (L48).
- `tribal/culture/ramas.py::nodos_semilla()`: devuelve exactamente `('arte_rupestre','cazador','gestos','guijarro','observar_rayo','recolectora')` (6 nodos, ejecutado).
- `tribal/culture/kpi.py`: `UMBRAL_PCT=50.0` (L67), `evaluar` y cuatro hitos fuego/herramienta_compuesta/proto_lenguaje/mito (L71-88).
- `tribal/culture/social.py`: `VENTANA_TRAS_MIGRACION=300` (L29).
- `tribal/sim.py`: orden de `step` coincide con la tabla §3.2 (reloj→saliencia→crisis/recursos→necesidades→depredador/enterrar/transmisión→`_encolar_dilema`→acciones→social/reproducción/red/era→`_drenar`→novedad/telemetría); `_encolar_dilema` ordena por `(-saliencia, id)` y corta en `max_pensando`; `_intencion_llm` comprueba `tick > hasta`; `_drenar` guarda `(accion, respuesta.tick + ventana)`; `PROPUESTA_CADA_TICKS=100`, `ERA_CADA_TICKS=500`, `DIALOGO_CADA_TICKS=30`.
- `tribal/ui/app.py::bucle`: `FPS=60`, `pygame.event.get()` con `QUIT`/`K_ESCAPE`, un `step()` y un dibujo por frame, `reloj.tick(FPS)`.
- `tribal/cli.py`: `--llm-sincrono` solo con `--llm stub` (rechaza `http` en L757-759 y repite en 1020, 1166, 1316).
- `tribal/core/acciones.py`: `DISTANCIA_ENSENANZA=2.0`, `RADIO_IMITACION=2.0`, `DISTANCIA_SOCIAL=2.0`, `RADIO_APRENDIZAJE_SITIO=6.0`, `PROB_ENSENANZA=0.5`, `PROB_IMITACION=0.4`; `ensenar`/`_imitar` solo emiten `integro`/`perdido`.
- `tribal/llm/decision.py`: `TEMPERATURA=0.3`, `num_predict=MAX_TOKENS=64`, `corregida`; `tribal/llm/candidatas.py`: `MAX_CANDIDATAS=4`, 2-4 con `moverse` si queda una; `tribal/llm/embeddings.py`: `hashlib.blake2b` (L116).
- `tribal/culture/relato.py`/`era.py`: `MAX_TEXTO=240` y `validar`; `tribal/culture/propuestas.py::validar`; `tribal/store/repositorio.py::Repositorio`, `_migrar_nodos_semilla`.

Números clave, todos ciertos: ventana 180, 4 en vuelo, `max_pensando=4`, timeout 3.0 s, tiles 60×34, 12 individuos, seed de 6 nodos, `TICKS_SIN_PORTADOR=120`, `TICKS_SIN_IMITACION=1200`.

## Las 7 discrepancias del implementer

1. **`degradado` sin camino — cierta.** `transmision.py` lo declara en el `Literal` (L89) pero `core.acciones.ensenar`/`_imitar` solo producen `integro`/`perdido`; ningún módulo emite ese valor para el registro de transmisión.
2. **`cliente.py` no es el hilo — cierta.** `arquitectura.md` L81 lo llama «el hilo de cliente»; el hilo lo crea `cola.py::ColaLLM._arrancar` (`threading.Thread(... name=NOMBRE_HILO)`).
3. **`seleccion.py`/`aplicar.py` no existen — cierta.** Comprobado: no están en `tribal/llm/`; `arquitectura.md` los lista en L121/L124 y L428. La selección está en `_encolar_dilema`, candidatas en `candidatas.py`, aplicación en `_intencion_llm`/`_drenar`.
4. **«paralelo» es concurrencia con la simulación — cierta.** `concepto.md` L297 dice «se atienden en paralelo»; `_bucle` es un hilo único que resuelve una inferencia cada vez.
5. **180 ticks ≈ 3 s solo a 60 fps — cierta.** El comentario de `cola.py` L33 lo afirma; en headless `range(ticks)` no espera al reloj.
6. **Borde de la ventana de decisión — cierta.** `drenar` acepta `tick_actual == respuesta.tick + ventana`, guarda `hasta = tick + ventana` y `_intencion_llm` rechaza en `tick > hasta`; ventana efectiva de aplicación 179 ticks y no se cuenta como `descartada`.
7. **Propuestas tardías sin contador — cierta.** `drenar_propuestas` filtra caducadas (L374) sin tocar `_descartadas`.

No he encontrado ninguna discrepancia material adicional no anotada. Solo una imprecisión menor propia del ODD (ver «No bloqueante»).

## Certeza

Certeza: 0.88

Alta porque ejecuté el gate en esta sesión (667 passed, `success=true`), muestreé más de 15 referencias contra el código y las siete discrepancias son reproducibles línea a línea. Bajaría si el ODD se leyera como validación (no es el caso: §8.3 lo niega explícitamente) o si alguna referencia citada no existiera (ninguna falló). No llega a 0.95 por la imprecisión del plazo de `cerrar` y porque la suite nocturna depende de tests largos no inspeccionados uno a uno.

## Bloqueantes

_(ninguno)_

## No bloqueante

- **Cota de `cerrar` imprecisa en el ODD.** §3.4 dice que espera «como mucho `en_vuelo * (timeout + 1)`», pero `cola.py` L582 usa `en_vuelo * (timeout + 1.0) + 1.0`. La diferencia es 1 s de más; conviene corregir la frase en otra pasada de documentación.
- **`secrets scan` reporta 13 hallazgos**, todos en `agents/tests/test_redaction.py` y `agents/tests/test_secrets_agent.py`: son fixtures de test del propio detector, preexistentes y fuera del diff de esta feature. No son secretos reales ni los introduce PAPER-016.
- **`review review_package`** devuelve smells preexistentes en el motor (`cli.py`, `sim.py`, `cola.py`, etc.); ninguno es de este cambio, que solo toca `vault/`, `docs/papers/manifest.json` y `README.md`.
- `docs/papers/README.md` no se actualizó; no es criterio y el estado de la copia no cambia (`descargado`).
