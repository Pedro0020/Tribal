# explorer · DOC-DISCREPANCIAS

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# explorer — DOC-DISCREPANCIAS

Fecha: 2026-11-30. Solo lectura. Veredicto: ok.

## Respuesta

El ODD (§10, `vault/01_PROYECTO/odd-tribal.md:567-605`) anotó exactamente **7**
desajustes. Hoy **6 siguen vigentes y 1 ya es falso**: `degradado` sí tiene
camino desde 2026-11-21 (`tribal/sim.py:2035`, commit PAPER-001), antes incluso
de escribirse el ODD (28-11); `tests/test_transmision_fidelidad.py:205` lo ancla
con `degradado > 0`. El criterio del backlog («ningún camino lo emite») parte de
una premisa falsa: hay que corregir la doc, no añadir código.

Los dos módulos inexistentes son `seleccion.py` y `aplicar.py`: no existen en
ningún sitio del árbol. «Paralelo» es `concepto.md:297` (y `:78`); el código usa
un único hilo daemon (`tribal/llm/cola.py:698`) que resuelve una inferencia a la
vez, con hasta 4 aceptadas en vuelo. La ventana efectiva de 179 sale del salto
drenar(fin de tick) → aplicar(tick siguiente) contra `hasta = R+180`.

| # | Desajuste (ODD §10) | Doc | Código | Vigente |
|---|---|---|---|---|
| 1 | `degradado` sin camino | odd-tribal.md:416, :572-576 | sim.py:2035 (emite), acciones.py:348/557 solo íntegro/perdido | **NO** (ODD obsoleto) |
| 2 | `cliente.py` no es «el hilo de cliente» | arquitectura.md:81, :515 | cola.py:693-698 crea el hilo; cliente.py no importa threading | Sí |
| 3 | `seleccion.py`/`aplicar.py` no existen | arquitectura.md:121-124, :431 | selección en sim.py `_encolar_dilema`; no hay ficheros | Sí (matizado: bloque :405 es «propuesta») |
| 4 | «en paralelo» entre inferencias | concepto.md:297 (y :78) | cola.py:1-13, :698-703: un hilo, serie | Sí |
| 5 | 180 ticks = 3 s solo a 60 fps | odd-tribal.md:190-192; arquitectura.md:351; README:532 | cola.py:34-35; headless sin `Clock.tick` (ui/app.py:12,41) | Sí (solo en ventana) |
| 6 | borde de ventana: 179 efectivos | odd-tribal.md:197 | cola.py:308 (`>`, acepta `==`); sim.py:1049 (`tick > hasta`) | Sí |
| 7 | propuestas tardías sin contador | odd-tribal.md:198, :601-605 | cola.py:383-399 no toca `_descartadas` | Sí |

## Dónde está

- ODD y lista literal: `vault/01_PROYECTO/odd-tribal.md:567-605`; informe de la
  feature: `harness/progress/implementer-PAPER-016.md:132-146`.
- Constante y comentario de 180: `tribal/llm/cola.py:34-35`.
- Descarte de decisiones + contador: `tribal/llm/cola.py:308-309`.
- `drenar_propuestas` (filtro silencioso): `tribal/llm/cola.py:383-399`.
- Hilo único: `tribal/llm/cola.py:693-703`; `NOMBRE_HILO` y docstring :1-13.
- `hasta` al encolar: `tribal/sim.py:969`; comprobación: `tribal/sim.py:1049`;
  asignación de la intención: `tribal/sim.py:1103-1105`.
- Orden del tick (aplicar antes de drenar): `tribal/sim.py:492` y `:587`.
- Emisión de `degradado` en imitación de nodo: `tribal/sim.py:2027-2036`;
  tipo: `tribal/culture/transmision.py:88-91`.
- `core.acciones` solo íntegro/perdido: `tribal/core/acciones.py:348`, `:557`,
  `:559`.
- Módulos citados: `vault/01_PROYECTO/arquitectura.md:121`, `:124`, `:431`;
  «No hay módulo aparte»: `:126-128`.
- «En paralelo»: `vault/01_PROYECTO/concepto.md:297`, `:78`.
- Hilo atribuido a cliente: `vault/01_PROYECTO/arquitectura.md:81`, `:515`;
  también `vault/01_PROYECTO/stack-tecnologico.md:238`.
- `ui/app.py`: `FPS = 60` y `reloj.tick(FPS)` en `:12`, `:41`.

## Riesgos y sorpresas

- **#1 no se arregla en código.** Ya existe `sim.py:2035`; añadir otro camino
  duplicaría. El test `test_la_perdida_y_la_supervivencia_estan_ancladas_a_la_semilla`
  (`tests/test_transmision_fidelidad.py:187-205`) fija `imitacion.degradado > 0`
  y caería si se «arregla» la doc quitando ese camino.
- **#6 no es `>` vs `>=` en la misma comprobación**, es el desfase de un tick:
  `drenar` corre al final del tick T y `_intencion_llm` al principio de T+1.
  Una respuesta drenada en `R+180` se acepta y al tick siguiente se tira sin
  sumar a `descartadas`. Las propuestas sí se aplican en el mismo `_drenar`, así
  que su ventana real sí es 180: la asimetría decisión/propuesta no está dicha.
- Cambiar el borde altera `estadisticas["descartadas"]` y la tabla de
  `odd-tribal.md:197-198`; **ningún test fija hoy el borde exacto** (los tests
  usan 16 vs 10+5), así que el cambio pasaría la suite sin cubrirse.
- El bloque `arquitectura.md:405-437` se titula «Estructura de directorios
  propuesta», así que `seleccion.py`/`aplicar.py` pueden ser planificados; pero
  §2.3 (`:121-124`) los describe en presente y el párrafo `:126-128` se
  contradice con la lista. Decidir si se corrigen o se marcan como propuesta.
- El ODD también dice `en_vuelo * (timeout + 1)` (`odd-tribal.md:182`) y el
  código usa `en_vuelo * (timeout + 1.0) + 1.0` (`cola.py:653`); el reviewer ya
  lo anotó (`reviewer-PAPER-016.md:72`).
- `sim.py` y `transmision.py` se tocaron el 30-11 (features posteriores al ODD):
  revalidar números de línea si otro agente sigue mutando el árbol.

## Sin verificar

- No ejecuté tests ni gate (solo lectura; además `harness/progress/current.md`
  muestra RAMAS-E2E en curso y `git diff --stat` solo lista featureslist/current).
- No comprobé si `degradado` se alcanza en todas las configuraciones; solo que
  el camino existe y un test de partida normal exige `> 0`.
- No audité el ODD entero: acepto su cifra de 7 y verifico esos 7.
- No revisé si el contenido de `sim.py` en el índice coincide byte a byte con
  HEAD (el diff mostrado no incluía código).
