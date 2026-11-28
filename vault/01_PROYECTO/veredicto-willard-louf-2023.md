# Willard & Louf (2023): el formato se fuerza en el decodificador, la semántica no

> Documento de veredicto. Nace de `PAPER-022` y del apartado 8 de
> `investigacion-bibliografica-tribal.md`: la generación guiada permite que el
> modelo no pueda emitir otra cosa que la estructura pedida. Tribal usa esa
> idea para el contrato de decisión —JSON con `accion` dentro del `enum` de
> candidatas—, pero **la guía es una ayuda del decodificador, no una
> garantía**: la viabilidad la sigue decidiendo el motor. El estado de la copia
> y el veredicto también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/willard-louf-2023.md`, la conversión
de la copia descargada:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Efficient Guided Generation for Large Language Models* | L1-2 |
| Autores | Brandon T. Willard y Rémi Louf (Normal Computing); la conversión imprime «R´emi» | L3-5 |
| Año | 2023 (preprint del 14 de julio; sello v4 del 19 de agosto) | L6 y L31-35 |
| DOI | **no aparece en la copia** | — |
| arXiv | 2307.09702 | L31-35 (sello lateral) |

PDF: `docs/papers/pdf/willard-louf-2023.pdf` (375946 bytes, que coincide con
`motivo` en el manifiesto). La copia es el preprint de `arXiv:2307.09702`; no
imprime DOI, así que el identificador verificable es el arXiv.

## 2. Veredicto: encaja

El paper no discute tribus ni evolución cultural; discute **cómo impedir que un
LLM escriba algo que no cumpla un formato**. Su propuesta es constructiva: en
vez de muestrear y confiar en que el modelo respete la estructura, se recorre
un autómata (de una expresión regular o una gramática) sobre el vocabulario y
se anulan los tokens que no llevan a un estado válido. El resultado, en sus
palabras, es que la estructura del texto generado queda garantizada y el
mecanismo es agnóstico al modelo, con poco coste añadido (L15-19). Entre los
formatos que menciona está JSON (L61).

Eso es justo lo que el contrato de Fase 2 necesita para la petición de
decisión: el modelo debe devolver un objeto con `accion`, `objetivo`, `razon` y
`dialogo`, y `accion` solo puede ser una de las 2–4 candidatas que las reglas
consideran viables. El `format` de Ollama permite pedir ese esquema con el
`enum` restringido, y esa es la pieza que este paper fundamenta.

Como el paper **encaja**, el PDF se queda en `docs/papers/pdf/` y no se mueve a
`descartados/`.

## 3. Cómo encaja en Tribal

| Pieza | Dónde vive |
|---|---|
| Esquema con el `enum` de candidatas y campos obligatorios | `tribal/llm/esquema.py::esquema_para` |
| `format` en **toda** petición de decisión | `tribal/llm/decision.py::decidir_con_candidatas` y `tribal/llm/cliente.py::ClienteLLM.decidir` |
| Revalidación del enum tras la respuesta | `tribal/llm/esquema.py::validar` y `tribal/llm/cliente.py::decidir` |
| Semántica que el esquema no puede expresar | `tribal/llm/decision.py::_violacion` (`huir` sin amenaza, `beber` sin agua, `comer` sin comida) |
| Rechazo sin romper el bucle | `tribal/llm/decision.py::_corregir` + `tribal/llm/cola.py` (`corregidas`, `fallos`) |
| Prueba de todo lo anterior | `tests/test_paper_willard_louf_2023.py` |

`esquema_para()` construye el mismo esqueleto que `ESQUEMA_RESPUESTA` pero con
`accion` limitada a las candidatas de ese tick; `required` exige los cuatro
campos y `additionalProperties: false` cierra el objeto. `ClienteLLM.decidir`
usaba el esquema del vocabulario completo: el hueco se cerró para que cualquier
camino que pida una decisión envíe el `enum` correcto, no solo el de
`decision.py`.

## 4. Qué sigue validando el motor

El esquema constrine la **forma**, no el **significado**. Que `accion` sea una
de las candidatas no dice que la acción sea posible en ese estado: el filtro de
candidatas ya descartó lo físicamente imposible, pero el modelo puede elegir
una candidata que el estado desmiente (por ejemplo `huir` cuando no hay
amenaza). Por eso:

- `validar()` comprueba el esqueleto: objeto JSON, campos exactos, `accion`
  dentro del vocabulario y los textos como cadenas.
- `_violacion()` comprueba la viabilidad contra el estado y `_corregir()`
  sustituye la elección inválida por la primera candidata que no viola nada,
  contándola en `corregidas`.
- Un fallo de transporte no es una elección: se cuenta en `fallos` y el
  individuo sigue por instinto.

El esquema nunca sustituye a esa puerta; solo reduce la probabilidad de que el
modelo gaste tokens en una respuesta que el motor va a rechazar.

## 5. Qué se demuestra

`tests/test_paper_willard_louf_2023.py` fija cuatro casos:

1. **La petición lleva el enum de las candidatas.** Se captura el cuerpo de
   `/api/chat` y se comprueba `format.properties.accion.enum`, `required` y
   `additionalProperties: false`.
2. **JSON malformado, acción fuera del vocabulario y acción fuera de
   candidatas.** Los tres se rechazan y se corrigen a la primera candidata
   viable; la cola cuenta `corregidas=1` y sigue vacía, sin excepción.
3. **JSON válido pero inviable.** `{"accion": "huir"}` con `amenaza: false`
   pasa el esquema y lo rechaza el motor: la decisión corregida es `beber` y
   su `razon` empieza por «corrección del motor».
4. **La partida sigue.** 400 ticks con un backend que solo devuelve JSON roto:
   el reloj llega a 400, hay correcciones y el resumen publica `en_vuelo=0`.

## 6. Lo que no se sostiene

- **No se midió contra Ollama real.** En esta máquina no hay servicio (`llm
  selfcheck` devuelve `disponible: false`), así que el efecto real de `format`
  sobre el decodificador no está medido: solo se verificó el contrato del
  cliente y del motor con backends falsos. `format` es una guía del
  decodificador, no una garantía.
- **No se implementa el paper.** Tribal no construye el índice sobre el
  vocabulario ni el autómata; usa el `format` de Ollama, cuyo decodificador
  restringido es una caja negra. El propio README lo dice: es una guía, y el
  cliente revalida el enum por si el backend la ignora.
- **No se mide la mejora.** El paper compara su implementación (Outlines) con
  Guidance en coste (L454-461); Tribal no replica ese benchmark ni mide la
  sobrecarga de `format` frente a generación libre.
- **No garantiza semántica.** El paper habla de estructura (JSON, Python, SQL);
  no dice que el contenido sea correcto. Presentar el JSON forzado como prueba
  de que la elección es buena sería exactamente lo que este veredicto evita.
- **No valida el modelo.** Que la respuesta sea JSON válido no mide la calidad
  de `tribal-llm`; esa sigue sin métrica publicada (ver
  `veredicto-larooij-tornberg-2025.md` y `veredicto-gao-2025.md`).
