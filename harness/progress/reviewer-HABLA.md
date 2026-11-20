# reviewer · HABLA

- **Fecha:** 2026-11-20
- **Veredicto:** aprobado

# reviewer · HABLA (ronda 2)

- **Fecha:** 2026-11-20
- **Veredicto:** aprobado

## Puerta y estáticos (ejecutados en esta sesión)

```
harness gate                       success=true   527 passed in 340.80s (0:05:40)
ruff check tribal/ tests/          All checks passed!             exit 0
ruff format --check tribal/ tests/ 96 files already formatted     exit 0
mypy tribal/ tests/                Success: no issues found in 96 source files
secrets scan                       13 hallazgos, todos fixtures preexistentes de agents/tests;
                                   0 coincidencias con tribal/, lenguaje o test_habla
review review_package              50 ficheros, 29 hallazgos: ninguno nuevo en lenguaje.py
                                   ni en _anotar_dialogo; los long_function de sim.py y
                                   cola.py son preexistentes (__init__, step, resumen, _bucle)
```

Alcance: el diff toca `sim.py`, `llm/{cliente,cola,esquema}.py`, `culture/diario.py`, `culture/lenguaje.py`
(nuevo), `README.md` y `tests/test_habla.py`. `tribal/core/acciones.py`, `tests/test_practicas.py`
y `store/*` siguen **sin tocar** (`git status`). Sin reformateos ajenos.

## Bloqueantes de la ronda 1, uno a uno

### 1. Turno 1 perdido con la réplica en vuelo — **cerrado**

Reproducido con `sincrona=False` y transporte bloqueado por un `Event` (nunca se libera):

```
B1) cierre con la replica en vuelo (sincrona=False, transporte bloqueado)
   tras drenar la decision: dialogos=['1: no cruces el rio sin fuego']
   en_vuelo=1
   recuerdos 1=['dialogo_0']
   recuerdos 2=[]
   cola.cerrar() en 5.01s -> tras cerrar: dialogos=['1: no cruces el rio sin fuego']
   sigue sin turno 2 (oyente): []
```

Guardado con la réplica en vuelo y reapertura de la base (`_guardar()` + `Repositorio.cargar`):

```
B1b) guardado con la replica en vuelo y reapertura
   dialogos en memoria antes de guardar=['1: no cruces el rio sin fuego']
   en_vuelo=1
   tras reanudar: dialogos=['1: no cruces el rio sin fuego']
```

`_anotar_dialogo` formatea, anota (`_anotar_turno`: entrada + recuerdo `dialogo_N`) y **después**
pide la réplica con `entrada`; `_cerrar_dialogo` solo completa. La premisa del docstring de
`drenar_dialogos` («completa un turno 1 que el diario ya anotó») ahora es cierta.

### 2. Réplica fallida inventaba un gesto — **cerrado**

```
B2) replica HTTP 500 en vocabulario
   dialogos=['1: no cruces el rio sin fuego']
   recuerdos 1=['dialogo_0']  2=[]
   formatear(VOCABULARIO, '', 2, 1, replica=True)=''
```

El diario queda con una sola voz y el oyente sin recuerdo `_b`. La rama «texto vacío → gesto»
ya no existe en `formatear`: con texto vacío devuelve `''` y quien llama decide (nivel 0 sigue
poniendo los dos gestos, que ahí no es invención sino el registro).

### 3. Guardia de `max_en_vuelo` sin test — **cerrado**

Mutación de la guardia (`_en_vuelo >= max_en_vuelo` → `if False:`) sobre `solicitar_dialogo`:

```
FAILED tests/test_habla.py::test_la_replica_respeta_el_presupuesto_en_vuelo_y_lo_libera
tests\test_habla.py:416: AssertionError
1 failed, 18 passed in 0.52s
```

Restaurado byte a byte (hash `103FF91F…`). El test usa un `Event` que confirma que la primera
réplica ya está en el worker, así que el `False` solo puede venir de la guardia.

### 4. Hablante muerto anotaba el texto crudo — **cerrado**

```
B4) hablante muerto en proto_palabras
   dialogos=['no cruces el']
```

`formatear(nivel, texto, hablante_id)` con `oyente=None` recorta igual (nivel 1 → 3 palabras;
nivel 0 → «N gruñe»).

### 5. Informe truncado — **cerrado**

`implementer-HABLA.md` tiene 125 líneas, cubre los cinco bloqueantes con salidas literales y una
sección de decisiones no obvias. Coincide con lo que he ejecutado.

## Criterios (re-verificados tras el cambio de orden)

**1. Dos turnos, dos individuos, indexado para ambos — cumplido.**

```
   hablante=1 dialogos=['1: no cruces el rio sin fuego\n2: el fuego espanta a los lobos']
   recuerdos={1: ['dialogo_0'], 2: ['dialogo_0_b'], 3: []}
   hablante=2 dialogos=['2: no cruces el rio sin fuego\n1: el fuego espanta a los lobos']
   recuerdos={1: ['dialogo_0_b'], 2: ['dialogo_0'], 3: []}
```

Un tercer individuo no recupera nada. La reindexación al completar reemplaza el recuerdo del
hablante (mismo id, texto completo), sin duplicados: `IndiceRecuerdos.agregar` sobrescribe por id.

**2. Complejidad según la rama `lenguaje` — cumplido.**

```
   None            ['1: 1 señala a 2 y gruñe\n2: 2 responde con un gesto']
   gestos          ['1: 1 señala a 2 y gruñe\n2: 2 responde con un gesto']
   proto_palabras  ['1: no cruces el\n2: el fuego espanta']
   vocabulario     ['1: no cruces el rio sin fuego\n2: el fuego espanta a los lobos']
```

Sin `proto_palabras` no se gasta cola; con él, 3 palabras; con `vocabulario`, la frase entera.
El caso del hablante muerto ya cumple (B4).

**Determinismo entre corridas — cumplido.**

```
   diario igual=True  recuerdos iguales=True
   diario=[(1, 'dialogo', '1: no cruces el\n2: el fuego espanta', 1)]
   recuerdos=[('dialogo_0', '1: no cruces el\n2: el fuego espanta', 1, 1),
              ('dialogo_0_b', '1: no cruces el\n2: el fuego espanta', 2, 1)]
```

**Guardias nuevas, mutadas por separado:**

| Mutación | Resultado |
|---|---|
| guardia `max_en_vuelo` fuera | falla `test_la_replica_respeta_el_presupuesto…` |
| `if not dialogo.texto.strip(): return` fuera | falla `test_una_replica_fallida_no_inventa_el_segundo_turno` |
| cadencia `DIALOGO_CADA_TICKS` fuera | falla `test_sin_presupuesto_para_la_replica…` |
| `accion == hablar` fuera en la elección de oyente | falla `test_una_accion_que_no_es_hablar_no_abre_intercambio` |

Las cuatro vuelven a verde tras restaurar (hashes `5447A711…`, `103FF91F…`).

## `Diario.completar`: esquema y persistencia

```
   antes: tipo=dialogo individuo=3 narrada=False tick=7
   completar ok=True texto='3: hola\n4: que tal'
   despues: tipo=dialogo individuo=3 narrada=False tick=7
   fuera de rango (99)=False  negativo (-1)=False  vacio=False
   texto tras los no-op='3: hola\n4: que tal'
   campos de Entrada: ['individuo_id', 'narrada', 'narrador_id', 'texto', 'tick', 'tipo']
```

`completar` es un método, no un campo: `Entrada` conserva sus seis campos, `store/esquema.py` y
`store/repositorio.py` no aparecen en el diff, así que la DDL y el volcado de columnas fijas
siguen intactos. Intercambio completo persistido y reanudado:

```
   dialogos en memoria=['1: no cruces el rio sin fuego\n2: el fuego espanta a los lobos']
   tras reanudar=['1: no cruces el rio sin fuego\n2: el fuego espanta a los lobos']
   tipo de Entrada persistida: dialogo
```

Volcado de la versión anterior (quitando `dialogo_pedido_tick` de `contadores`, la única clave
nueva persistida) y reapertura:

```
   volcado con la clave nueva: True; clave eliminada para simular la version anterior
   reanudada: tick=1 dialogos=['no cruces el rio sin fuego'] dialogo_pedido_tick=-30
```

Reanuda sin error y la cadencia arranca como en una partida nueva (`.get`).

## No bloqueante

- `Diario.completar` no comprueba `entrada.tipo == dialogo` y su docstring dice «no reescribe
  nada» aunque concatena el texto. Hoy solo lo llama `_cerrar_dialogo` con índices de diálogo;
  una guarda de tipo evitaría un uso futuro incorrecto.
- La rama `if decision.accion == hablar` dentro de `hablante is None` (formatear o no las
  últimas palabras de un muerto) no tiene test propio: mutarla a `if True:` no rompe nada.
  El caso probado (hablar) sí está cubierto.
- Si una decisión se drena un tick después de pedirse, la entrada queda en `respuesta.tick` y los
  recuerdos se re-registran con `dialogo.tick` (tick de la petición). Diferencia de un tick como
  mucho, sin efecto en textos ni en el orden de `ultimas`.
- El test del presupuesto espera con `_esperar(..., 2.0)` y un `Event`: correcto en local
  (0.5 s), pero es el único test nuevo dependiente de tiempos; si algún día corre en CI muy
  cargado, 2 s es el primer sitio donde mirar.
- Monólogo de una acción distinta de `hablar` o sin vecino: conserva el texto del modelo. Es la
  política ya aceptada en la ronda 1 y sigue documentada en el README.
- `harness/progress/reviewer-PERSONA.md` sigue modificado por otra sesión; fuera del alcance.
