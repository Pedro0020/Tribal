# Geng et al. (2025): conformidad del esquema, cobertura y latencia de validación

> Documento de veredicto. Nace de `PAPER-023` y del apartado 8 de
> `investigacion-bibliografica-tribal.md`: JSONSchemaBench evalúa la
> decodificación restringida en tres dimensiones separadas —eficiencia,
> cobertura de las restricciones y calidad de la salida— y publica una tabla de
> conformidad por esquema. Tribal no implementa el benchmark, pero adopta su
> marco para probar los esquemas reales que envía en `format`. El estado de la
> copia y el veredicto también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/geng-2025.md`, la conversión de la
copia descargada:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *JSONSchemaBench: A Rigorous Benchmark of Structured Outputs for Language Models* | L1-2 |
| Autores | Saibo Geng, Hudson Cooper, Michal Moskal, Samuel Jenkins, Julian Berman, Nathan Ranchin, Robert West, Eric Horvitz y Harsha Nori (EPFL, Microsoft y JSONSchema) | L3-5 |
| Año | 2025 (preprint; sello arXiv v3 del 27 de febrero) | L39 y L40-44 |
| DOI | **no aparece en la copia** | — |
| arXiv | 2501.10868 | L40-44 (sello lateral invertido) |

PDF: `docs/papers/pdf/geng-2025.pdf` (3800079 bytes, que coincide con
`motivo` en el manifiesto). El sello lateral del PDF está girado: las líneas
L40-44 invertidas dan `arXiv:2501.10868v3 [cs.CL] 27 Feb 2025`. La copia es el
preprint (`L39: Preprint. Underreview.`); no imprime DOI, así que el
identificador verificable es el arXiv. Los DOI que aparecen en el texto son de
la bibliografía, no del paper.

## 2. Veredicto: encaja

El paper no habla de tribus ni de evolución cultural: evalúa **cómo de bien
cumplen los marcos de decodificación restringida un JSON Schema**, cuántas
restricciones del lenguaje cubren y cuánto cuesta generar con ellas. Su
evaluación separa tres preguntas (Q1 eficiencia, Q2 cobertura, Q3 calidad) y
empareja JSONSchemaBench con la suite oficial de JSON Schema, donde cada caso
es un esquema con instancias marcadas como válidas o inválidas.

Eso es exactamente el hueco de verificación que tenía el contrato de Tribal.
`tribal/llm/esquema.py` fija los esquemas que viajan en `format`, pero no había
una tabla que dijera qué campos cubre cada uno, qué violaciones típicas rechaza
y cuánto cuesta validar la respuesta. La conclusión operativa es la de este
veredicto: **adoptar la separación entre conformidad y calidad**, no presentar
un JSON válido como una buena decisión. Como encaja, el PDF se queda en
`docs/papers/pdf/` y no se mueve a `descartados/`.

## 3. Cómo encaja en Tribal

| Pieza del paper | Dónde se aplica |
|---|---|
| Conformidad por esquema (válido / inválido) | `tests/test_paper_geng_2025.py::test_conformidad_del_esquema_real` |
| Cobertura de restricciones y campos | `test_la_tabla_cubre_todos_los_campos_del_esquema` |
| Eficiencia de la generación (GCT/TTFT/TPOT) | **no se copia**; aquí se mide el coste de validar, no el del modelo |
| Separación conformidad ↔ calidad (Q3) | `test_un_json_conforme_no_es_una_buena_decision` y §5 |
| Suite oficial de JSON Schema | **no se descarga**; se usa un validador de referencia del subconjunto que Tribal emplea |

La tabla se genera desde los esquemas reales, no desde copias: `ESQUEMA_RESPUESTA`,
`esquema_para(candidatas)`, `ESQUEMA_NARRACION`, `ESQUEMA_DIALOGO`,
`ESQUEMA_RELATO`, `ESQUEMA_ERA` y `ESQUEMA_PROPUESTA`. Para cada uno se
construye una instancia válida típica y, por cada campo declarado, un caso de
campo faltante, un tipo erróneo, un valor fuera del `enum` (solo `accion`), una
longitud fuera de `minItems`/`maxItems` (solo `requisitos`) y una propiedad
extra. En total son **50 casos sobre 16 declaraciones de campo en 7 esquemas**.
Los mismos casos del esquema de decisión pasan por `esquema.validar`, de modo
que la tabla no es autorreferencial: el validador de referencia y el del motor
coinciden.

## 4. Cobertura y latencia publicadas

**Cobertura de campos.** Cada propiedad declarada tiene al menos un caso
*dirigido* (faltante, tipo erróneo, enum fuera o longitud fuera); el caso
válido no cuenta para la cobertura. El test falla si un esquema gana un campo
sin caso, y `test_un_campo_nuevo_sin_caso_rompe_la_cobertura` lo demuestra
mutando una copia de `ESQUEMA_NARRACION` con un `nuevo_campo`.

| Esquema | Campos cubiertos | Cobertura |
|---|---|---|
| `ESQUEMA_RESPUESTA` | 4/4 (`accion`, `objetivo`, `razon`, `dialogo`) | 100 % |
| `esquema_para(candidatas)` | 4/4 | 100 % |
| `ESQUEMA_NARRACION` | 1/1 (`texto`) | 100 % |
| `ESQUEMA_DIALOGO` | 1/1 (`texto`) | 100 % |
| `ESQUEMA_RELATO` | 1/1 (`texto`) | 100 % |
| `ESQUEMA_ERA` | 1/1 (`era`) | 100 % |
| `ESQUEMA_PROPUESTA` | 4/4 (`id`, `requisitos`, `titulo`, `contenido`) | 100 % |
| **Total** | **16/16** | **100 %** |

Qué combinaciones cubre la tabla: objetos planos con campos `string`, un campo
`array` de `string` con longitud fija y los modificadores `required`,
`additionalProperties: false` y `enum`. Qué **no** cubre: objetos anidados,
números, booleanos, `pattern`, `format`, `$ref` ni `if/then/else`; los esquemas
reales de Tribal no usan esos constructos y el validador de referencia solo
interpreta el subconjunto que sí usan. Tampoco se cubren las 45 categorías de la
suite oficial del paper.

**Latencia de validación.** 500 repeticiones por esquema sobre la misma
instancia válida, con `time.perf_counter`, sin LLM ni red; se ejecuta el
validador que el motor usa de verdad en cada canal: `esquema.validar` para la
decisión y `_texto_de` / `_mensaje_json` para los canales de texto y la
propuesta, con el sobre de `/api/chat` ya serializado (lo que hace
`ClienteLLM` después del transporte, sin construir el prompt). Windows, CPython
3.12; valores de una corrida local:

| Esquema | Mediana | p95 |
|---|---|---|
| `ESQUEMA_RESPUESTA` | ≈1,8 µs | ≈3,2 µs |
| `esquema_para(candidatas)` | ≈1,8 µs | ≈1,9 µs |
| `ESQUEMA_NARRACION` | ≈4,5 µs | ≈4,6 µs |
| `ESQUEMA_DIALOGO` | ≈4,5 µs | ≈4,6 µs |
| `ESQUEMA_RELATO` | ≈4,5 µs | ≈4,6 µs |
| `ESQUEMA_ERA` | ≈4,5 µs | ≈4,6 µs |
| `ESQUEMA_PROPUESTA` | ≈5,1 µs | ≈5,2 µs |

Es el coste de **validar la respuesta ya recibida**, no el de generarla: el
paper mide GCT, TTFT y TPOT con Llama-3.1-8B y una A100, y nada de eso se
replica aquí. Los canales de texto pagan el `json.loads` del sobre y del
contenido; la decisión solo recorre el objeto ya parseado. El test fija un techo
holgado (mediana < 1 ms, p95 < 5 ms) que detecta una regresión catastrófica —de
microsegundos a milisegundos—, no variaciones finas; no es una cifra de
rendimiento del modelo.

## 5. Lo que un JSON válido no demuestra

El paper lo dice en Q3: la decodificación restringida garantiza la estructura,
y la calidad de la salida es una pregunta aparte. Tribal mantiene la misma
frontera, y este veredicto la deja escrita:

- **La conformidad no mide la calidad de la decisión.** Que `{"accion":
  "descansar", "objetivo": "", "razon": "", "dialogo": ""}` cumpla el esquema
  solo dice que tiene la forma pedida. Si `descansar` era la acción correcta lo
  decide el estado del mundo y lo comprueba el motor, no el esquema.
- **El contador se llama conformidad, no calidad.** Los casos se clasifican
  como conformes o no conformes; en ningún sitio se etiqueta un JSON válido
  como buena elección.
- **La prueba lo demuestra sin depender del texto.** Un backend que siempre
  devuelve JSON impecable pero elige la misma candidata deja `sin_decision=0`
  (ninguna respuesta rompió el esquema) y, aun así, `acierto < 1.0` frente al
  `baseline` 20/20 del instinto sin LLM
  (`test_un_json_conforme_no_es_una_buena_decision`).
- **La puerta semántica sigue en el motor.** Una respuesta de esquema válido
  pero inviable (`huir` sin amenaza) la corrige `tribal/llm/decision.py`; ese
  caso ya lo fija `test_paper_willard_louf_2023.py` y aquí no se duplica.

## 6. Lo que no se sostiene

- **No se implementa JSONSchemaBench.** No se descargan sus 10K esquemas ni se
  corre la suite oficial: se prueba el subconjunto de JSON Schema que Tribal
  usa, con un validador de referencia en el test y sin añadir `jsonschema`.
- **No se mide el decodificador.** La latencia publicada es la de validar en
  Python, no la de Ollama ni la del `format`. El efecto de la guía sobre el
  modelo real sigue sin medirse en esta máquina.
- **La cobertura es la de Tribal, no la del paper.** 16 campos en 7 esquemas no
  son una medida de las 45 categorías de la suite oficial; es una tabla de
  regresión para que un campo nuevo sin caso rompa el test.
- **El cliente no revalida el esquema entero.** En los canales de texto solo
  comprueba que exista su campo, y en la propuesta solo que sea un objeto
  (`test_el_cliente_no_revalida_el_esquema_entero`). El `additionalProperties:
  false` de esos esquemas es una instrucción para el decodificador; el motor
  ignora lo que no necesita. No se presenta como una segunda validación.
- **No se usa como proxy de calidad.** Ni el número de casos ni la latencia
  dicen si `tribal-llm` elige bien; la calidad del modelo real sigue sin métrica
  publicada (ver `veredicto-larooij-tornberg-2025.md` y `veredicto-gao-2025.md`).

## 7. Qué se demuestra

`tests/test_paper_geng_2025.py` fija seis bloques:

1. **Metadatos.** Título, autores y sello arXiv se leen en la copia; el DOI no
   está y el manifiesto lo declara `doi: false`.
2. **Conformidad.** Los 50 casos de la tabla se clasifican como válidos o
   inválidos según el esquema real.
3. **Cobertura.** Cada campo declarado tiene un caso dirigido; el test falla si
   aparece uno sin cubrir, y la mutación con `nuevo_campo` lo demuestra.
4. **Validador del motor.** Los casos del esquema de decisión dan el mismo
   veredicto en `esquema.validar` que en la tabla.
5. **Latencia.** Mediana y p95 del validador real de cada canal, con un techo
   que solo detecta una regresión catastrófica.
6. **Conformidad ≠ calidad.** JSON impecable con elección fija: cero rechazos de
   esquema y acierto por debajo del instinto; el veredicto y el test lo dicen
   con todas las letras.
