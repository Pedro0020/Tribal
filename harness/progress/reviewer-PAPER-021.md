# reviewer · PAPER-021

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

## Criterios

1. **Ya no es tautológico — CUMPLIDO.** Volqué las 100 preguntas que pasan por
   el índice: **0/100 son subcadena literal** de su reclamo (en la ronda 1 eran
   121/122). Hay 7 distractores con la misma etiqueta que un reclamo real
   (título + id) y clave distinta `:eco`; 5 cubren una rama y 2 el diario y la
   transmisión. De los 13 fallos de top-1, 12 son un
   `distractor:nodo:*` ganando el primer puesto y el reclamo real quedando en
   el segundo; el restante es `atribucion:fuente:muerte_ancestro:1943`, donde
   el top-1 es otra entrada del diario (`diario:5`), no un distractor. Las
   preguntas son paráfrasis («¿Quién fue el autor de…?», «¿En qué tick
   nació…?», «¿Qué prácticas son antecesoras de…?»).

2. **Que muerde — CUMPLIDO, con un matiz de nombre.** Parcheé la guardia real
   (`leer_detalle`) para que devuelva el recuerdo tribal ante una clave en
   contradicción: el benchmark pasa de **7/7 a 6/7** y falla exactamente
   `contradiccion:tribu-falsa:sonda:tribu:desfasada`. Mutar **solo** el wrapper
   `leer()` no rompe el benchmark, porque el benchmark llama `leer_detalle`; el
   test y el vault dicen «cambia `leer()`» pero sobrescriben `leer_detalle`.
   La guardia que importa sí está cubierta por el benchmark, no solo por el
   test unitario.

3. **Top-1 vs top-k — CUMPLIDO.** El informe publica por categoría
   `recuperacion top1 50/59 topk 59/59`, `atribucion top1 35/39 topk 39/39`,
   `total top1 85/98 topk 98/98`. Recomputé los casos uno a uno y coinciden.
   `acierto` está definido en README y vault: «el reclamo esperado apareció en
   el top-3 y `leer()` filtró por su clave exacta; no se presenta como top-1».
   El CLI imprime `top1`/`topk` y `abst` en la misma línea.

4. **Sustitución — CUMPLIDO.** A 2000 ticks (semilla 42) `tradicion_roles_1`
   queda `apagado` con `tick_apagado=1711` y `motivo=sin imitaciones`. El caso
   `recuperacion:sustitucion:tradicion_roles_1` existe, obtiene `1711` y rango
   1. La partida de 600 ticks no lo ejecutaba; ahora el default del CLI es
   2000.

5. **Duplicados del diario — CUMPLIDO.** `_pares_de_diario` comparte clave para
   los `TIPOS_UNICOS`; con dos `primer_fuego` en ticks 10 y 20 la memoria
   publica la contradicción `hito:primer_fuego: [10, 20]`. `dialogo` y
   `muerte_ancestro` conservan clave por índice y no inventan conflictos.

6. **Cifras — CUMPLIDO.** `uv run python -m tribal report memoria --seed 42
   --ticks 2000` reproduce: 106 casos (60 recuperación, 39 atribución, 7
   contradicción), 82 reclamos, 98 consultas, 85/98 top-1 y 98/98 top-k. Coincide
   con README y con `vault/01_PROYECTO/veredicto-wu-2025.md`.

7. **`pytest -q` y `harness gate` — CUMPLIDO (gate).** `harness gate`:
   `success: true`, `ready: true`, `errors: 0`, `warnings: 0`, check `pytest`
   = `713 passed in 547.53s (0:09:07)`. `uv run pytest -q` (raíz, incluye
   `agents/tests`): `1369 passed, 15 skipped in 630.38s (0:10:30)`. Suite en
   verde.

## Certeza

Certeza: 0.86

La ronda 2 corrige los tres bloqueantes con medición reproducible: 0/100
preguntas copiadas, distractores con la misma etiqueta que ganan el top-1 en 13
casos, y la guardia de la tribu cubierta por el benchmark (6/7 al mutarla).
Baja de 0.95 por dos sombras menores: el benchmark llama `leer_detalle` y no
`leer()`, y los fallos de top-1 son en parte un artefacto de la normalización
por longitud del documento (el reclamo real, más largo, pierde contra el
distractor aunque comparta los mismos términos). Ninguna de las dos cambia la
respuesta correcta ni oculta un fallo: están publicadas.

## Bloqueantes

_(ninguno)_

## No bloqueante

- El texto del test y del vault dice «cambia `leer()`» pero la mutación
  sobrescribe `leer_detalle`. Si se quiere que el benchmark muerda también al
  wrapper, `contradiccion:tribu-falsa` debería usar `control.leer(...)` en vez
  de `control.leer_detalle(...)`.
- 12 de los 13 fallos de top-1 son el efecto de `_lexico = coincidencias /
  sqrt(len(tokens))`: el reclamo real tiene más contenido que el distractor y
  paga el denominador. El número es honesto, pero la causa es la normalización,
  no que el distractor sea más plausible. El decimotercero es la ambigüedad del
  diario (`muerte_ancestro` repetido), que sí es una consulta ambigua real. Un
  distractor de longitud comparable o una normalización por máximo haría el
  top-1 más informativo.
- Solo 5 nodos reciben distractor (uno por rama); los otros 23 no tienen
  competencia en top-1, así que su 1/1 está garantizado. La discriminación se
  concentra en esos 5 nodos y en la ambigüedad del diario.
- `acierto` sigue recibiendo la clave esperada como argumento de
  `leer_detalle`; mide top-3 + clave, no una respuesta end-to-end. Está
  declarado en README y vault, pero conviene repetirlo junto al 106/106.
- La pregunta de `contradiccion:tribu-falsa` usa la clave cruda («¿Qué tick
  tiene hito:primer_fuego?»), no lenguaje natural.
- `harness/progress/current.md` sigue con la bitácora en `_(pendiente)_` y los
  criterios sin marcar; el protocolo pide una línea por paso.
- `test_las_preguntas_no_son_copias_del_registro` solo comprueba que la
  pregunta completa no sea subcadena; no impide una near-copy con los mismos
  tokens. La prueba empírica (0/100) es más fuerte que el test.
- `secrets scan` sale con `success: false`, pero los hallazgos son los
  fixtures ya existentes de `agents/tests/test_redaction.py` y
  `agents/tests/test_secrets_agent.py`; ninguno está en `memoria.py`, en el
  test nuevo ni en el diff. No bloquea.
