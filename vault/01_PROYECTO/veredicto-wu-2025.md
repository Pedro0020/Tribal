# Veredicto — Wu et al. (2025), LongMemEval

**Paper:** *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive
Memory* — Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang y Dong Yu.
ICLR 2025. Copia: `docs/papers/pdf/wu-2025.pdf` (arXiv:2410.10813).

**Metadatos verificados en la copia:** título y autores en
`docs/papers/md/wu-2025.md` L41-44, año en L39 («Published as a conference paper
at ICLR 2025»). La copia no imprime DOI, así que no se cita uno: el identificador
disponible es el arXiv 2410.10813 del sello lateral.

## Veredicto: encaja_parcial

LongMemEval convierte la memoria a largo plazo en un conjunto de preguntas con
respuesta esperada y mide por categoría: extracción de información, razonamiento
entre sesiones, razonamiento temporal, actualización de conocimiento y
abstención. Su hallazgo útil para Tribal no es una cifra: **recuperar un
recuerdo no demuestra que sea cierto**. Un sistema puede encontrar el pasaje
relevante y aun así contestar con una versión vieja o falsa.

Eso encaja con la memoria cultural que ya existe en el motor. El `Grafo` guarda
quién descubrió cada nodo y en qué tick; el `Diario`, los hitos con su
protagonista; `transmision.Registro`, los últimos eventos de imitación con
emisor y receptor. Faltaba la pregunta explícita: ¿el sistema recupera el hecho
correcto, atribuye de dónde viene y detecta cuándo dos recuerdos no pueden ser
verdaderos a la vez?

## Cómo encaja

`tribal/culture/memoria.py` construye `Reclamo`s con fuente (`grafo`, `diario`,
`transmision`, `tribu`, `distractor`), tick y sujeto, y los indexa con el mismo
`IndiceRecuerdos` que usa el contexto del LLM. La recuperación puntúa primero
por solapamiento de términos ponderado por IDF y usa el coseno solo para
desempatar; así «¿Quién fue el autor de Fricción?» compite con reclamos
parecidos sin que la consulta sea una copia literal del registro.

`BenchmarkMemoria` genera casos sobre una partida con semilla fija:

- **recuperación**: quién descubrió cada nodo, cuándo nació, si sigue vigente y
  cuándo se apagó (sustitución); incluye una abstención sobre un nodo que no
  existe;
- **atribución**: de qué nodos nace una combinación, de qué fuente viene un
  recuerdo del diario y de quién aprendió un receptor cada rasgo;
- **contradicción temporal**: dos reclamos de la misma clave con ticks
  distintos. `contradicciones()` publica todos y `resolver()`/`leer()` devuelven
  `None`. Una sonda tribal que desfasa `primer_fuego` se marca con sus dos
  fuentes; una sonda que coincide no se marca por ser tribal.

El corpus incluye **distractores** (una memoria falsa por rama, una del diario y
una de transmisión) para que el índice tenga que discriminar. Por eso el
informe separa `top1` (el reclamo esperado es el primero) de `topk` (está entre
los tres recuperados): `acierto` es la respuesta correcta tras filtrar por la
clave, no un top-1.

`report memoria` corre la partida headless (semilla, ticks, config y crisis) y
publica aciertos, fallos y tasa por categoría. Sin casos, la tasa es `None`, no
`0.0`.

## Resultado publicado (semilla 42, 2000 ticks)

```
memoria cultural  seed 42  ticks 2000
  recuperacion  60/60  100.0%  top1 50/59  topk 59/59  abst 1
  atribucion    39/39  100.0%  top1 35/39  topk 39/39
  contradiccion 7/7  100.0%  abst 1
  total         106/106  100.0%  top1 85/98  topk 98/98  abst 2
  reclamos 82  consultas 98  coste 106 casos / 10 eventos de transmision
  contradiccion hito:primer_fuego: diario tick 2, tribu tick 52
```

De las 98 recuperaciones reales, 85 aciertan el primer puesto y 98 están en el
top-3. De los 13 fallos de top-1, 12 son artefacto de la normalización por
longitud del puntuador (`coincidencias / sqrt(len(tokens))`: el reclamo real,
más largo, pierde contra el distractor aunque comparta los términos) y 1 es
ambigüedad real del diario (`muerte_ancestro` repetido); el top-k no los sufre.
Las dos abstenciones son la clave inexistente y el recuerdo tribal en
contradicción. La partida de 2000 ticks (no 600) es necesaria para que
`tradicion_roles_1` se apague en el tick 1711 y la rama de sustitución se
ejecute.

El coste es determinista: 106 casos, 82 reclamos y 98 consultas sobre 2000
ticks; la categoría de atribución se acota a los 10 eventos de transmisión más
recientes. No se publica tiempo de reloj de pared.

## Lo que no sostiene

- No se copian las 500 preguntas, las cinco habilidades ni la caída del
  30-60 %: eso mide asistentes de chat sobre historiales de usuario, no una
  tribu simulada.
- Los casos salen de una partida sintética del propio motor; no hay ground truth
  humano ni validación externa. La tasa mide si el sistema recupera sus propios
  registros, no si esos registros son antropológicamente ciertos.
- La contradicción de la partida es una **sonda de control** declarada (desfase
  de 50 ticks), no un evento observado. Sirve para probar que la fuente tribal
  no se cree por defecto; el test
  `test_un_leer_que_cree_a_la_tribu_rompe_el_benchmark` cambia `leer()` para
  creer a la tribu y comprueba que ese caso falla.
- Los distractores también son controles: no son memorias reales de la partida.
  Su efecto se publica como `top1` perdido, no se esconde en una tasa única; de
  los 13 fallos de top-1, 12 son artefacto de la normalización por longitud del
  puntuador y 1 es ambigüedad real; el top-k no los sufre.
- El benchmark no valida la calidad del LLM ni de la narración: mide la capa de
  memoria estructurada.

Tests: `tests/test_paper_wu_2025.py`. Manifiesto: `docs/papers/manifest.json`,
entrada `wu-2025`.
