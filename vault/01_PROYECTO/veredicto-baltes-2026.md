# Baltes et al. (2026): paquete de reproducción por experimento

> Documento de veredicto. Nace de `PAPER-025` y del apartado 9 de
> `investigacion-bibliografica-tribal.md`: un estudio que usa un LLM tiene que
> publicar el modelo, su versión y configuración, el prompt, las trazas y las
> respuestas, no solo el código que las consume. Tribal ya era determinista con
> `--llm stub`; lo que faltaba era que cada corrida dejara ese contrato en
> disco. El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/baltes-2026.md`, la conversión de la
copia descargada:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Guidelines for empirical studies in software engineering involving large language models* | L6-7 |
| Autores | Sebastian Baltes, Florian Angermeir, Chetan Arora, Marvin Muñoz Barón, Chunyang Chen, Lukas Böhme, Fabio Calefato, Neil Ernst, Davide Falessi, Brian Fitzgerald, Davide Fucci, Junda He, Christoph Treude, Marcos Kalinowski, Stefano Lambiase, Daniel Russo, Mircea Lungu, Cristina Martinez Montes, Lutz Prechelt, Paul Ralph, Rijnard van Tonder y Stefan Wagner (22 autores) | L9-15 |
| Año | 2026 (aceptado el 29-06-2026; «© The Author(s) 2026») | L17-18 |
| DOI | `10.1007/s10664-026-10922-3` | L4 |
| arXiv | **no aparece en la copia** | — |

PDF: `docs/papers/pdf/baltes-2026.pdf` (6446992 bytes, que coincide con
`motivo` en el manifiesto). La cabecera imprime «Empirical Software Engineering
(2027) 32:64» (L3): el volumen es de 2027, pero el año de la copia —aceptación y
copyright— es 2026. Se cita como Baltes et al. (2026) y el matiz queda en el
manifiesto (`anio_copia`).

## 2. Veredicto: encaja

El paper no trae una métrica, un umbral ni un modelo que copiar. Trae un
**contrato de reporte**: siete tipos de estudio y ocho guías con requisitos
(*must*) y recomendaciones (*should*). Tres de ellas son exactamente el hueco que
Tribal tenía:

1. **Declarar el modelo y su versión.** Guía 2: versión, configuración y
   personalizaciones. Sin eso, un resultado con `tribal-llm` no se puede repetir
   ni comparar.
2. **Documentar el sistema y el prompt.** Guía 3: el prompt y el contexto, no
   solo el código. En Tribal el prompt lo construye `esquema.construir_prompt`
   con la persona, la memoria y las candidatas de ese tick.
3. **Publicar las trazas de sesión y las respuestas.** Guía 4: los registros de
   interacción y las trazas de ejecución. Una nota con «el modelo eligió beber»
   no es una traza.

El paper también advierte de por qué esto importa: de 18 estudios con artefactos
que usaban modelos de OpenAI, solo cinco se pudieron ejecutar y ninguno
reprodujo los resultados originales (L54-59); el formato del prompt puede mover
la precisión hasta 76 puntos y los modelos comerciales cambian por debajo del
identificador (L64-69). Eso no se convierte en una métrica de Tribal; se
convierte en un artefacto obligatorio por corrida.

Como encaja, el PDF se queda en `docs/papers/pdf/` y no se mueve a
`descartados/`.

## 3. El paquete: un directorio por experimento

`tribal/llm/replay.py` escribe un directorio con tres piezas:

| Fichero | Qué guarda |
|---|---|
| `tape.jsonl` | Una línea JSON por petición, en orden. |
| `meta.json` | Modelo, backend de grabación, versión del motor, semilla, ticks, `SimConfig` completa, decisiones, entradas, tamaño del tape, bytes por 100 decisiones, `truncado` y `hash_resumen`. |
| `README.md` | Cómo reproducir y qué significa cada fallo. |

Cada línea del tape guarda, por petición:

| Campo | Contenido |
|---|---|
| `n` | Orden de la petición en la corrida. |
| `canal` | `decision`, `narracion`, `dialogo`, `relato`, `era` o `propuesta`. |
| `modelo`, `motor` | Identificador del modelo y versión del paquete. |
| `hash_prompt` | SHA-256 canónico de los mensajes exactos. |
| `prompt` | Mensajes completos: sistema, few-shot y estado del tick. |
| `candidatas` | Las 2–4 acciones ofrecidas en este estado. |
| `estado` | El estado que viaja al prompt (solo en decisiones). |
| `esquema` | El `format` JSON enviado a Ollama, con su `enum`. |
| `traza` | Tick, individuo y estado HTTP. |
| `respuesta_cruda` | El sobre de `/api/chat` tal cual llegó. |
| `respuesta_validada` | Lo que el motor entendió: `accion` y textos, o el error de esquema. |

No se guardan binarios grandes ni la partida SQLite: el tape es texto y se puede
leer con `jq` o con `head`. Los prompts completos cuestan; el tamaño se publica
y se acota (abajo).

## 4. Reproducir sin volver a consultar al LLM

`tribal replay grabar` corre la partida con el backend que se le pida (stub
determinista por defecto, u Ollama real) y escribe el paquete:

```bash
uv run python -m tribal replay grabar \
  --dir agents/workspace/replay/baltes-2026-600 --ticks 600 --seed 42
# paquete baltes-2026-600  motor 0.1.70  modelo tribal-llm
# decisiones 668/677 entradas  tape 2801489 bytes (419385 por 100 decisiones)
# truncado False
```

`tribal replay reproducir` vuelve a correr la misma partida con un transporte
que **solo lee `tape.jsonl`**. No hay cliente HTTP en el camino:

```bash
uv run python -m tribal replay reproducir \
  --dir agents/workspace/replay/baltes-2026-600 --json
# {"id": "baltes-2026-600", ..., "decisiones": 668, "entradas": 677,
#  "consumidas": 677, "hash_resumen": "315bf2998ad1...", "coincide": true}
```

Cada petición se comprueba contra el `hash_prompt` grabado. Eso convierte la
reproducción en una verificación, no en una promesa:

- prompt distinto (código, ejemplos, persona) → `TapeDesalineada`;
- resumen distinto → `ReproduccionDivergente`;
- tape agotado → `TapeAgotada`: el fallback lanza en vez de consultar al
  modelo;
- paquete truncado → `TapeIncompleta`: no se presenta un prefijo como corrida
  entera.

`ClienteLLM` convierte en `degradado` cualquier excepción del transporte, así
que el tape guarda el primer fallo en un canal lateral (`Tape.error`) y
`reproducir` lo relanza con su tipo al terminar la partida. Sin eso, un hash
alterado o un tape cortado se disfrazarían de `ReproduccionDivergente` genérica.

La versión del motor también se compara: si `meta.json` grabó otra, el informe
publica `motor`, `motor_original` y una entrada en `advertencias`. No se falla
por eso —una subida de versión no invalida por sí sola el tape—, pero el cambio
no se silencia.

El resultado se compara con `hash_resumen` sobre `Simulacion.resumen()`, que no
incluye tiempos de reloj de pared. La semilla, los ticks y la `SimConfig`
completa salen de `meta.json`, no de la línea de comandos.

## 5. Tamaño publicado

Dos medidas reales, con semilla 42 y `tribal-llm` como etiqueta de modelo. Las
dos corridas de stub usan `backend_stub`; la de `http` usa el modelo real contra
Ollama con timeout 120 s:

| Corrida | Decisiones | Entradas | Tape | Bytes por 100 decisiones |
|---|---:|---:|---:|---:|
| 300 ticks, stub (la del test) | 20 | 28 | 94.297 B | 471.485 |
| 600 ticks, stub (paquete demo) | 668 | 677 | 2.801.489 B | 419.385 |
| 300 ticks, `tribal-llm` real | 20 | 28 | 106.915 B | 534.575 |

El coste es el prompt exacto: sistema, few-shot y estado con `persona` y
`memoria` en cada decisión. La corrida HTTP ocupa algo más porque el modelo real
redacta respuestas más largas, no porque el tape guarde otra cosa. Por eso
`grabar_partida` acepta `maximo_decisiones` (1000 por defecto). Al alcanzarlo
deja de grabar, marca `truncado=true` y `reproducir` se niega: es preferible un
paquete que dice que no cubre la corrida a uno que la reproduce a medias. Los
paquetes demo viven en `agents/workspace/replay/`, que está ignorado por git; el
repo no engorda con ellos.

## 6. Lo que no se sostiene

- **No se adopta la taxonomía ni el checklist completos.** Tribal es un caso de
  uso (un ABM con un selector LLM), no un estudio empírico con participantes.
- **No se valida la calidad del modelo.** El paquete conserva y reproduce lo que
  el motor recibió y devolvió; no dice si la elección era buena. La validación
  humana de salidas (guía 7) no está implementada.
- **El backend de las corridas cortas es el stub; la HTTP es una sola muestra.**
  La corrida de 600 ticks del paquete demo usa `backend_stub`; hay una de 300
  ticks con `tribal-llm` real (`agents/workspace/replay/baltes-2026-http-300/`)
  que se reproduce sin volver a consultar al modelo, pero una pasada no dice
  nada de su calidad: el paquete es procedencia, no evaluación.
- **El `hash_prompt` no es un sello criptográfico del modelo.** Verifica que el
  prompt es el mismo, no que el modelo sea el mismo binario: para eso están
  `modelo`, `motor` y la configuración en `meta.json`.

## 7. Qué se demuestra

`tests/test_paper_baltes_2026.py` fija cinco bloques:

1. **Metadatos.** Título, autores, año y DOI se leen en la copia; el manifiesto
   lo declara y el PDF no se mueve.
2. **El tape, campo a campo.** Cada decisión guarda modelo, motor, hash, prompt,
   candidatas, esquema, traza, respuesta cruda y validada; el hash se recalcula
   desde el prompt guardado.
3. **Reproducción sin LLM.** Se graba una corrida, se reproduce con un
   transporte LLM que cuenta llamadas y se exige que el contador quede en cero,
   que se consuman todas las entradas y que el `hash_resumen` coincida.
4. **Fallos explícitos desde `reproducir`.** Un hash alterado lanza
   `TapeDesalineada`; un tape cortado, `TapeAgotada`; un paquete truncado,
   `TapeIncompleta`; un `hash_resumen` manipulado o entradas de sobra,
   `ReproduccionDivergente`. Los tests mutan el paquete y llaman a
   `reproducir`, no solo al transporte, porque `ClienteLLM` degrada las
   excepciones y el tipo se perdería.
5. **Versión y CLI.** Una versión distinta se publica en `advertencias`;
   `tribal replay grabar` y `tribal replay reproducir` funcionan extremo a
   extremo y publican el mismo hash.
