# explorer · HABLA

- **Fecha:** 2026-11-20
- **Veredicto:** ok

# Explorer — HABLA (A1+A2 de auditoría §4)

Fecha: 2026-11-20 · Veredicto: **ok** (todo verificado en código; nada modificado)

## 1. Habla actual

- `tribal/core/acciones.py:331-340` `hablar()`: busca `vecino()` (`:290-304`, radio `DISTANCIA_SOCIAL`, desempata por id) y delega en `ensenar()`; devuelve `False` si no hay vecino. No toca necesidades (no gasta energía; `tests/test_practicas.py:236`).
- `ensenar` `acciones.py:240-271`: `if not lenguaje: return False` (`:248`); exige `maestro.edad >= madurez`, distancia ≤ `DISTANCIA_ENSENANZA`, y `PROB_ENSENANZA = 0.5` (`:70`) × inteligencia × cercanía (`:265-271`), con `mundo.azar`. **No hay texto: solo transferencia de habilidad.**
- `acciones.aplicar` despacha `"hablar"` en `:430-431`.
- El gate de lenguaje real es un nodo: `tribal/sim.py:362`, `:378`, `:396` pasan `lenguaje=self.grafo.activo("proto_palabras")`.
- `PRACTICAS["hablar"] = Practica("lenguaje")` (`sim.py:88`); `_practicar` (`sim.py:1239-1284`) anota uso en toda la rama activa y avanza el árbol (`gestos` → `proto_palabras`, hito `primera_palabra` por `HITO_POR_NODO` `sim.py:124`).
- **Quién genera el texto**: el LLM. `Decision.dialogo` (`tribal/llm/esquema.py:133`), pedido por `SISTEMA` (`esquema.py:55-62`: «`dialogo` es lo que dice (cadena vacía si no habla)») y validado en `validar` (`:143-170`). Los stubs/clientes lo ponen a `""` (`cliente.py:295`, `decision.py:108,118`).
- **Qué se hace con él**: solo `Simulacion._drenar` (`sim.py:787-837`): `dialogo` no vacío (`:814`) → `diario.registrar(respuesta.tick, "dialogo", individuo_id=respuesta.individuo_id, texto=...)` (`:818-823`) y `_registrar_recuerdo(f"dialogo_{indice}", ..., tipo="dialogo")` (`:824-830`). Después `intencion_llm` (`:831-837`). Es un monólogo: `individuo_id` = quien decidió, sin segundo participante ni turnos.

## 2. Patrón async existente (molde del canal)

`tribal/llm/cola.py`:

| Pieza | Líneas |
|---|---|
| `PeticionNodo` (id, tick, individuo_id, contexto, valida_hasta) | `:83-92` |
| `PropuestaNodo` (id, individuo_id, tick, propuesta, error) | `:94-102` |
| `solicitar_nodo()` — no bloquea; comparte `_en_vuelo` | `:241-265` |
| `drenar_propuestas(tick)` — ordena `(tick,id)`, filtra ventana | `:267-282` |
| `_resolver_propuesta()` → `cliente.proponer` | `:470-480` |
| rama del worker (`isinstance(trabajo, PeticionNodo)`) | `:415-429` |
| cola acotada `_propuestas` / lista síncrona `_propuestas_sincronas` | `:129`, `:144` |
| `_descartar_propuestas()` en `cerrar()` | `:327-328`, `:362`, `:501-508` |

Narración (el mismo molde, más simple): `PeticionNarracion` `:65-73`, `TextoNarrado` `:75-81`, `narrar()` `:203-226`, `drenar_textos()` `:228-239`, `_resolver_narracion()` `:466-468`, rama del worker `:405-414`, `_textos` `:128`, `_descartar_textos` `:492-499`. La unión del tipo de `_peticiones` está en `:124`.

Lado simulación: `_solicitar_propuesta_llm` (`sim.py:857-889`) construye **contexto plano** (ids, ramas, niveles) y `PeticionNodo`; `_aplicar_propuesta` (`:891-919`) valida antes de escribir. El disparo por reloj `_proponer_si_toca` (`:839-855`) usa `PROPUESTA_CADA_TICKS=100` (`:114`) y `_propuesta_pedida_tick` (`:251`, persistido en `:520`/`:588`).

**Replicar exactamente** en `cola.py`: `PeticionDialogo`/`Dialogo` (frozen, slots), `_dialogos` + `_dialogos_sincronos`, `solicitar_dialogo()`, `drenar_dialogos()`, rama en `_bucle`, `_resolver_dialogo()` (llama a `cliente.conversar`), `_descartar_dialogos()` en `cerrar`; en `sim.py`: `_solicitar_dialogo()` + rama en `_drenar` + contadores de presupuesto.

## 3. Esquema y prompts

- `SISTEMA` (`esquema.py:55-62`), `ESQUEMA_RESPUESTA` (`:29-39`), `CAMPOS_TEXTO` (`:25`), `esquema_para()` (`:42-52`).
- `SISTEMA_NARRACION` (`:65-69`) + `ESQUEMA_NARRACION` = `{texto}` (`:71-76`) + `construir_prompt_narracion` (`:221-241`).
- `SISTEMA_PROPUESTA` (`:79-84`) + `ESQUEMA_PROPUESTA` (id, rama enum, requisitos 2, titulo, contenido) (`:86-102`) + `construir_prompt_propuesta` (`:244-262`).
- `validar()` (`:143-170`) es **solo de decisión** (whitelist de claves + vocabulario). La narración no tiene validador propio: `cliente._texto_de` (`cliente.py:379`) y `_mensaje_json` (`:392`) hacen de comprobación.

Para un rol «conversador»: añadir `SISTEMA_DIALOGO` (recibe `nivel_lenguaje` y lo obedece: gestos → onomatopeya/gesto, `proto_palabras` → 2-3 palabras, `vocabulario` → sintaxis), `ESQUEMA_DIALOGO` y `construir_prompt_dialogo(hablante, oyente, nivel, turno_previo, memoria)`, más `ClienteLLM.conversar()` con `ResultadoDialogo` (calcado de `ResultadoNarracion`, `cliente.py:66-72`) y su rama en `_bucle`. Con `{texto}` el coste es mínimo; con `{turnos:[{quien,texto}]}` hay que tocar los dos backends de test (ver §8).

## 4. Rama `lenguaje`

`tribal/culture/arbol.py`: `gestos` nivel 0 (`:147-153`), `proto_palabras` nivel 1, req `gestos` (`:154-161`), `vocabulario` nivel 2, req `proto_palabras` (`:162-169`), `transmision_eficaz` nivel 3, req `vocabulario` (`:170-177`). **Los tres nombres existen** y `mito` exige `proto_palabras` + `ritual` (`:239`). `Nodo` es frozen con `id, rama, nivel, titulo, contenido, requisitos, origen, estado, autor, tick` (`:43-62`).

`tribal/culture/grafo.py`: `activo(id)` (`:63-65`), `activos_en_rama(rama)` ordenados por `(nivel, id)` (`:67-78`), `nodos: dict[str, Nodo]` (`:52`), `avanzar(rama, ...)` (`:151-162`), `contar()` (`:178-181`). **No existe helper de «nivel de lenguaje»**; lo más cercano es el patrón de `sim.py:362` (`grafo.activo("proto_palabras")`). Derivarlo sería `max(nodo.nivel for nodo in grafo.activos_en_rama("lenguaje"))` o tres `activo()` encadenados; conviene un helper puro en `culture` (o en `esquema`) para no repetir la escala en prompt y en tests.

## 5. Diario y memoria

- `Diario` (`tribal/culture/diario.py`): `TipoEntrada`/`TIPOS` (`:21-30`), `Entrada(tick, tipo, texto, individuo_id, narrador_id, narrada)` (`:33-57`), `registrar()` valida `tipo` y devuelve índice (`:66-87`), `narrar()` (`:89-96`), `ultimas()` ordena por tick (`:98-108`), `a_json` cuenta `dialogos` (`:113-119`).
- **Un solo sujeto**: no hay `oyente_id`. `narrador_id` no sirve (gate_f2 lo usa para concentración narrativa, `gate_f2.py:289-296`). Sin tocar el esquema: una entrada `dialogo` con texto `"A: ...\nB: ..."` e `individuo_id=A`; o dos entradas (una por participante) si se quiere filtrado por individuo en memoria.
- `Recuerdo` (`llm/embeddings.py:63-76`): `id, texto, individuo_id, tick, tipo, score`. `IndiceRecuerdos.recuperar` (`:213-234`) devuelve propios + tribales (`individuo_id is None`). **Un diálogo solo lo recupera su dueño** salvo que se indexe como tribal o se duplique con dos ids (`dialogo_{n}` y `dialogo_{n}_b`).
- `sim._registrar_recuerdo` (`:718-740`) y `_recuperar_memoria` (`:704-716`, top-3 `MAX_RECUERDOS_CONTEXTO=3` `:118`).

## 6. Presupuesto y determinismo

- `SimConfig.max_pensando = 4` (`config.py:90`, validado > 0 en `:165-167`); `_encolar_dilema` corta en `:672` y publica `_max_pensando_visto` (`:702`).
- Cola: `MAX_EN_VUELO_POR_DEFECTO = 4` (`cola.py:36`), `VENTANA_POR_DEFECTO = 180` (`:34`); `encolar`/`narrar`/`solicitar_nodo` rechazan con `False` si `_en_vuelo >= max_en_vuelo` (`:159-160`, `:217`, `:256`); la ventana se aplica al drenar (`:192`, `:281`). CLI pasa `--llm-max-en-vuelo` (`cli.py:699`).
- **Riesgo de inundación**: una conversación son 2+ inferencias que compiten con decisiones y narraciones en el mismo `_en_vuelo`. Hay que (a) dispararla con cadencia propia (patrón `PROPUESTA_CADA_TICKS`, `sim.py:114`) y contador persistido, (b) aceptar `False` sin reintentar el tick siguiente, (c) no encadenar el turno 2 hasta tener el turno 1 (o el presupuesto lo come todo). Nada de esto es gratis: sin cadencia, un grupo de 12 vecinos pide 12 diálogos por tick y las decisiones mueren de hambre.

## 7. Tests de referencia

- `tests/test_diario.py`: mundo mínimo `_mundo` (`:29-39`), `_individuo` (`:42-57`), sobre Ollama `_ollama` (`:60-63`), cola síncrona `_sincrona(*respuestas)` = `ColaLLM(ClienteLLM(transporte=backend_falso(...)), sincrona=True)` (`:66-67`), cuerpo de decisión `_cuerpo_decision` (`:70-71`). Con `sincrona=True` el resultado está disponible en el mismo tick: no hay `sleep`.
- `tests/test_memoria.py`: `ColaGrabada` (hereda `ColaLLM`, `sincrona=True`, intercepta `encolar`, `:14-23`), `_backend_dialogo` (`:26-28`), y asertos sobre `indice.recuperar(..., id, k=5)` (`:91-116`).
- `tests/test_llm_cola.py`: `_cuerpo(accion)` (`:24-26`), `_peticion` (`:44-52`), `_esperar` para el modo hilo (`:55-61`); usa `sincrona=True` solo donde no prueba concurrencia (`:166`, `:179`).

## 8. Riesgos (tests que pueden romperse)

1. `tests/test_diario.py:373-381` `test_la_narracion_sincrona_es_determinista`: `run(600, 42, ...)` con stub y `assert all(entrada["narrada"] for entrada in primera)`. Cualquier entrada `dialogo` nueva con `narrada=False` **rompe el test**. Igual en `test_diario.py:348`.
2. `test_diario.py:365-370`: `diario.ultimas(1)[0]` debe ser el diálogo de la decisión; un diálogo de conversación en el mismo tick lo desplaza.
3. `test_diario.py:189-191`: `all(entrada.texto == "")` en la partida sin LLM → el canal debe exigir `self.cola is not None`.
4. `backend_stub` (`cliente.py:262-300`) y `backend_guionizado` (`gate_f2.py:326-363`) despachan por `format.properties`: `"texto"` → narración, `"requisitos"` → propuesta, resto → decisión. Un esquema `{texto}` para conversar recibe una frase de `FRASES_STUB` (funciona, indistinguible); un esquema `{turnos}` cae en la rama de decisión, `_candidatas_del_prompt` devuelve `()` y responde **500** (conversación siempre fallida). Si se elige `{turnos}`, hay que añadir la rama en los dos backends.
5. `gate_f2._fila` (`:289-296`) solo cuenta entradas `narrada and narrador_id is not None`: los diálogos no ensucian el KPI, pero conviene no reutilizar `narrador_id` como oyente.
6. Persistencia: el diario se escribe/lee con columnas fijas (`store/repositorio.py:250-264` y `:545-560`; DDL sin `CHECK` en `store/esquema.py:136-145`). Añadir campos a `Entrada` sin tocar ambos lados pierde datos al reanudar.
7. `tests/test_memoria.py:119-132` compara tuplas de recuerdos entre corridas: los recuerdos nuevos del diálogo deben ser deterministas (ids por índice/tick, no por orden de llegada).
8. `tests/test_practicas.py:227-241` fija el contrato de `acciones.hablar` (transmite con `lenguaje=True`, `True` sin él): no cambiarlo.

## Propuesta mínima

1. `llm/esquema.py`: `SISTEMA_DIALOGO` + `ESQUEMA_DIALOGO = {texto}` + `construir_prompt_dialogo(hablante, oyente, nivel, turno_previo)` + helper `nivel_lenguaje(grafo)` (0 `gestos` / 1 `proto_palabras` / 2 `vocabulario`). El nivel va **dentro del prompt**; el motor no reescribe la frase.
2. `llm/cliente.py`: `ResultadoDialogo` y `conversar()`, calcados de `narrar`.
3. `llm/cola.py`: `PeticionDialogo`/`Dialogo` + `solicitar_dialogo`/`drenar_dialogos` + rama en `_bucle` + descarte en `cerrar` (copiar `PeticionNodo`).
4. `sim.py`: `_solicitar_dialogo` con cadencia (`DIALOGO_CADA_TICKS`), solo con `cola`, dos vivos y vecino; en `_drenar`, cada `Dialogo` → `diario.registrar(tick, "dialogo", individuo_id=A, texto="A: …\nB: …")` + dos recuerdos (`dialogo_{n}` de A, `dialogo_{n}_b` de B) con el mismo texto.
5. **No tocar** `acciones.hablar`, `ensenar`, el esquema de decisión, `Recuerdo`, `Diario.Entrada`, ni la persistencia.
6. Tests deterministas nuevos: (a) `sincrona=True` con `backend_falso([{"message": {"content": json.dumps({"texto": "..."})}}])`, dos turnos del mismo par → `diario.entradas` con un `dialogo` que contiene ambas frases y `indice.recuperar(..., ambos_ids)` lo devuelve; (b) mismo backend con `grafo` sin `proto_palabras` vs con `vocabulario` → prompts capturados (`ColaGrabada`) con `nivel` distinto y salida con/sin sintaxis; el gate de complejidad se verifica sobre el prompt enviado, no sobre el texto del stub.
