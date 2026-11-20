# implementer · HABLA

- **Fecha:** 2026-11-20
- **Veredicto:** ok

## QuÃ© cambiÃ© (ronda 2, tras el rechazo)

- `tribal/culture/lenguaje.py` (nuevo): `nivel(grafo)` 0/1/2, `registro()`, `formatear(nivel, texto, hablante, oyente=None, *, replica)` y `turno()`/`intercambio()`.
- `tribal/culture/diario.py`: **nuevo `Diario.completar(indice, texto)`**. El turno 1 entra en el instante en que se habla y la rÃ©plica se le pega debajo; el docstring del mÃ³dulo explica ese orden. Sin esto no hay forma de registrar el hecho antes de que llegue la inferencia.
- `tribal/llm/esquema.py`: `SISTEMA_DIALOGO`, `ESQUEMA_DIALOGO = {texto}`, `construir_prompt_dialogo(hablante, oyente, nivel, previo, contexto)`.
- `tribal/llm/cliente.py`: `ResultadoDialogo` + `ClienteLLM.conversar()`, calcado de `narrar`.
- `tribal/llm/cola.py`: `PeticionDialogo`/`TextoDialogo` con `entrada` (Ã­ndice del diario ya anotado), `solicitar_dialogo`, `drenar_dialogos` (sin caducidad), rama del worker, descarte en `cerrar`. `TextoDialogo.previo` fuera: era un campo muerto tras el cambio.
- `tribal/sim.py`: `_anotar_dialogo` anota el turno 1 **antes** de pedir nada; `_anotar_turno`, `_anotar_oyente`, `_solicitar_dialogo(..., entrada)`, `_cerrar_dialogo` (completa o no hace nada), `dialogo_pedido_tick` persistido con `.get`.
- `tests/test_habla.py`: 19 tests (4 nuevos para los bloqueantes 1-4).
- `README.md`: el turno 1 entra al hablar y la rÃ©plica lo completa; una rÃ©plica caÃ­da no inventa contestaciÃ³n; el registro tambiÃ©n se impone al hablante muerto.

## Bloqueantes del reviewer, uno a uno

### 1. El turno 1 se perdÃ­a si la rÃ©plica no llegaba antes de cerrar/guardar â€” corregido

`_anotar_dialogo` ya no espera a la rÃ©plica para escribir: formatea el turno 1, lo anota con `_anotar_turno` (entrada de diario + recuerdo `dialogo_N`) y **despuÃ©s** pide la rÃ©plica, pasando el Ã­ndice de esa entrada (`PeticionDialogo.entrada`). Si la rÃ©plica llega, `_cerrar_dialogo` completa la misma entrada con `Diario.completar` y reindexa el texto entero para las dos voces. Si no llega (cierre, guardado, timeout, 500), el turno 1 queda solo y no se pierde nada.

Test: `test_el_turno_1_sobrevive_a_un_cierre_sin_replica` (`sincrona=False`, transporte bloqueado, `cola.cerrar()`): el diario tiene el turno 1 mientras `en_vuelo == 1` y sigue teniÃ©ndolo tras cerrar.

Sonda con el mismo escenario del reviewer (backend falso, rÃ©plica bloqueada, partida guardada y reabierta):

```
B1) cierre con la replica en vuelo
   tras drenar la decision: dialogos= ['1: no cruces el rio sin fuego']
   en_vuelo = 1
   cola.cerrar() -> True
   tras cerrar sin drenar la replica: dialogos= ['1: no cruces el rio sin fuego']
   recuerdos de 1: ['dialogo_0']
   recuerdos de 2: []
B1b) guardado con la replica en vuelo
   dialogos en memoria= ['1: no cruces el rio sin fuego']
   tras reanudar: dialogos en el diario= ['1: no cruces el rio sin fuego']
```

El docstring de `drenar_dialogos` pasa a ser cierto: completa un turno 1 que el diario **ya** anotÃ³.

### 2. Una rÃ©plica fallida se anotaba como gesto inventado â€” corregido

Si el texto de la rÃ©plica viene vacÃ­o (estado degradado, HTTP != 200, JSON roto), `_cerrar_dialogo` retorna sin tocar la entrada: no hay turno 2. AdemÃ¡s quitÃ© de `formatear` la rama Â«sin texto â†’ gestoÂ» que era la que inventaba, para que el registro no fabrique palabras por su cuenta; el gesto del nivel 0 lo pone solo el motor, que es quien habla en ese nivel.

Test: `test_una_replica_fallida_no_inventa_el_segundo_turno` (transporte `(500, ...)` en `vocabulario`): diario `'1: no cruces el rio sin fuego'`, `dialogo_0` del hablante y **nada** para el oyente.

```
B2) replica HTTP 500 en vocabulario
   dialogos= ['1: no cruces el rio sin fuego']
```

### 3. La guardia de `max_en_vuelo` en `solicitar_dialogo` no tenÃ­a test â€” corregido

Test: `test_la_replica_respeta_el_presupuesto_en_vuelo_y_lo_libera`, con `max_en_vuelo=1`, un `Event` que confirma que la primera rÃ©plica ya estÃ¡ en el worker (la cola de peticiones queda vacÃ­a, asÃ­ que el `False` solo puede venir de la guardia) y espera a `en_vuelo == 0` antes de comprobar que el hueco se liberÃ³.

MutaciÃ³n comprobada en esta sesiÃ³n (guardia `_en_vuelo >= max_en_vuelo` fuera, restaurada con copia byte a byte):

```
>       assert not cola.solicitar_dialogo(_peticion_dialogo(2))  # sin hueco no se acepta
E       AssertionError: assert not True
1 failed, 1 passed, 17 deselected in 0.43s
```

y ya restaurado: `2 passed, 17 deselected in 0.37s`.

### 4. Hablante muerto â†’ texto crudo â€” corregido

Cuando el sujeto de la decisiÃ³n ya no estÃ¡ entre los vivos no se puede buscar interlocutor, pero **sÃ­ se impone el registro**: con `accion == hablar` el texto pasa por `formatear(nivel, ..., oyente=None)`, que recorta igual (nivel 0 â†’ Â«N gruÃ±eÂ»).

Test: `test_el_hablante_muerto_tambien_respeta_el_registro` (proto_palabras, id decidido 1 y vivos 2/3): diario `'no cruces el'`, una sola inferencia (sin vivo no hay rÃ©plica que pedir).

```
B4) hablante muerto en proto_palabras
   dialogos= ['no cruces el']
```

### 5. Informe del implementer truncado â€” corregido

Este mismo informe lo sustituye, completo y con la salida literal de los cuatro comandos.

## Criterios (lo que el reviewer dio por bueno sigue en pie)

1. **Dos turnos, dos individuos, indexado para ambos.** `test_un_dialogo_de_dos_turnos_queda_en_el_diario_y_en_la_memoria_de_los_dos`: una entrada `'1: no cruces el rio sin fuego\n2: el fuego espanta'`, `individuo_id` del hablante, `dialogo_0` para A y `dialogo_0_b` para B con el mismo texto. Sonda propia:

```
C) camino normal en vocabulario
   dialogos= ['1: no cruces el rio sin fuego\n2: el fuego espanta a los lobos']
   recuerdos 1: ['dialogo_0']
   recuerdos 2: ['dialogo_0_b']
```

2. **Registro segÃºn la rama.** `test_el_registro_del_intercambio_depende_de_la_rama_lenguaje` (misma decisiÃ³n y rÃ©plica: `proto_palabras` â†’ `'1: no cruces el\n2: el fuego espanta'`; `vocabulario` â†’ frase entera; el prompt de la rÃ©plica declara `Registro: <nivel>`), mÃ¡s `test_sin_presupuesto_para_la_replica_el_turno_1_respeta_el_registro`, `test_el_nivel_0_cierra_el_intercambio_sin_pedir_nada_a_la_cola` y el test del hablante muerto.

## Decisiones no obvias

- **`Diario.completar`** es la pieza mÃ­nima para Â«registrar ya y completar despuÃ©sÂ»: la alternativa (volcar pendientes en `cerrar`/`_guardar`) dejaba el turno 1 fuera del diario justo durante la partida. AÃ±ade un mÃ©todo, no un campo: el esquema y la persistencia de `Entrada` siguen intactos.
- **El Ã­ndice de la entrada viaja en la peticiÃ³n** (`entrada`), como hace `PeticionNarracion`. Sin mapa de pendientes, sin ramas muertas y sin estado que perder al reanudar.
- **No se inventa turno 2**: un fallo del modelo se anota como lo que es, una sola voz. El nivel 0 sigue sintetizando las dos voces porque ahÃ­ no hay modelo: no es una invenciÃ³n, es el registro de la tribu.
- **`formatear` ya no cae en gesto cuando el texto viene vacÃ­o**: quien llama decide si la voz existe (`_cerrar_dialogo` retorna). Menos ramas y ninguna sin cubrir.
- **MonÃ³logo de una acciÃ³n distinta de `hablar` o sin vecino**: sigue con el texto tal cual. EstÃ¡ decidido y testeado (`test_diario.py:283/312/365`, `test_memoria.py:91`) y el reviewer lo dio por bueno; el criterio 2 se cumple en el canal de habla.
- **Cadencia (`DIALOGO_CADA_TICKS = 30`) y `False` de la cola**: no se reintenta y no se inventa nada; el turno 1 ya estÃ¡ anotado.
- **No toquÃ©** `tribal/core/acciones.py`, `tests/test_practicas.py`, el esquema de decisiÃ³n, `Recuerdo`, `store/*` ni el DDL.

## Evidencia (salida literal, esta sesiÃ³n)

```
$ uv run pytest -q
1109 passed, 15 skipped in 405.54s (0:06:45)

$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
96 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 96 source files
```

## QuÃ© falta

- Riesgo residual aceptado: si una rÃ©plica aterriza muy tarde, el intercambio se anota con el tick en que se hablÃ³ (el diario sigue cronolÃ³gico por `ultimas`). No se pierde nada.
- En el turno 1 solo, el oyente no tiene recuerdo `_b`: no hubo intercambio que recordar, solo una voz en el diario.
- La rama `vocabulario` no limita la longitud de la frase: es lo que pide el criterio.
