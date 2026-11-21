# implementer · LLM-CONFIG

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié

- `tribal/llm/cliente.py` — comentario de `MAX_TOKENS`: deja escrito el máximo
  medido (51 tokens en una decisión, 112 en un relato, muestra pequeña) y por qué
  32 rompe el JSON. El valor se queda en 64 (`*2` en relato/era/propuesta).
- `tribal.Modelfile` — solo el comentario: `options.temperature` gana al 0.7 del
  alias (medido), así que se queda como default. Sin cambio de parámetros, no
  hace falta reconstruir el alias.
- `tests/test_llm_cliente.py` — nuevo `test_num_predict_cabe_en_lo_medido_contra_el_modelo`:
  fija el presupuesto por rol (64/64/64/128/128/128) para que nadie lo baje a
  32 sin darse cuenta de que trunca. El docstring avisa de que es un pin de
  constantes: la prueba del truncamiento es la medición, no el test.
- `vault/01_PROYECTO/stack-tecnologico.md` — §2: nota de que
  `options.temperature` sobreescribe el default. §8: fila `num_predict` pasa de
  `≤ 32` a **64** (128 en relato/era/propuesta) con el máximo medido; latencia
  real (~0,6 s caliente), ciclo de trabajo ~15 % (antes ~18 % sobre una base de
  32 tokens) y §12.
- `vault/01_PROYECTO/auditoria-llm.md` — §2.1: las dos observaciones, tachadas y
  resueltas con el número medido; §7: la decisión pendiente, cerrada; §B1:
  «~32 tokens» pasa a «el presupuesto actual de 64 tokens».
- `README.md` — el párrafo del Modelfile dice ahora que `options.temperature`
  sobreescribe el default y añade el presupuesto `num_predict` 64/128 con el
  máximo observado.
- `harness/memory.md` — la línea del presupuesto de GPU decía `≤ 32`; ahora 64/128.

Sin cambios: `tribal/llm/http.py`, `tribal/llm/esquema.py`, `tribal/config.py`,
`docs/config-ejemplo.json` (ahí no hay ninguna cifra de LLM; el presupuesto vive
en `cliente.py`).

## Criterios de aceptación

### 1. `options.temperature` sobreescribe el `temperature 0.7` del Modelfile — CUMPLIDO

Punto de partida, `/api/show` del alias:

```
parameters: "num_ctx 8192\ntemperature 0.7\ntop_p 0.9\nrepeat_penalty 1.1"
```

Medición (mismo prompt, `num_predict: 30`, `options.seed` fijo por repetición;
`uv run python $env:TEMP\medir_temperatura.py`):

```
-- options.temperature=0 (Modelfile dice 0.7)
  seed=1 http=200 sha256[:12]=4ad1a6b33412 :: Esta pequena tribu paleolítica, embelezada pela sua sabedoria ancestral e curiosidade inerente, descobri
  seed=2 http=200 sha256[:12]=4ad1a6b33412 :: Esta pequena tribu paleolítica, embelezada pela sua sabedoria ancestral e curiosidade inerente, descobri
  seed=3 http=200 sha256[:12]=4ad1a6b33412 :: Esta pequena tribu paleolítica, embelezada pela sua sabedoria ancestral e curiosidade inerente, descobri
-- options.temperature=0.7 (Modelfile dice 0.7)
  seed=1 http=200 sha256[:12]=b2442c473441 :: "En un claro de flores, los miembros de esta tribu paleolítica acampada descubrieron accidentalmente la chis
  seed=2 http=200 sha256[:12]=656e270590f6 :: Esta pequeña comunidade paleolítica, em busca de mais do que apenas uma fonte de iluminação, descobriu o f
  seed=3 http=200 sha256[:12]=373a2a86b2ef :: Esta tribu paleolítica, en un gesto de sabiduría ancestral, aprendió a controlar e inventar formas de acoger o
```

Lectura: con `temperature 0` las tres semillas dan el **mismo** sha256 (muestreo
codicioso: la semilla da igual). Con 0.7 —el valor del Modelfile— cada semilla da
una frase distinta. Si el 0.7 del alias mandara aunque se pida 0, el primer bloque
habría salido variado como el segundo. Además, `temperature 0` sin semilla (dos
peticiones) devolvió también el texto idéntico, y `temperature 1.5` varió en cada
semilla y en cada petición sin semilla. Conclusión: gana `options.temperature`.

### 2. «Si no, quitar el `temperature` del Modelfile» — NO APLICA (la condición no se da)

La medición del criterio 1 dice que sí sobreescribe, así que el
`PARAMETER temperature 0.7` se queda como punto de partida de quien no mande
`options`. Cambio únicamente el comentario del Modelfile para que quede escrito
(no altera el alias; `ollama create` no hace falta, y la medición posterior a la
edición del comentario —la de arriba— se hizo con el alias tal cual).

### 3. `MAX_TOKENS` reconciliado con stack §8 — CUMPLIDO (se actualiza stack con la cifra real)

`/api/chat` con los prompts reales de `esquema.py` (few-shot y JSON schema
incluidos), `temperature 0.3`, `seed 7`; `A` con `num_predict 256` para ver
cuántos tokens pide de verdad y `B` con el presupuesto de stack §8:

```
== A: holgado (num_predict=256), cuántos tokens necesita de verdad ==
{"caso": "decision_sed", "num_predict": 256, "http": 200, "eval_count": 36, "prompt_eval_count": 535, "done_reason": "stop", "ms": 1168, "json_completo": true, "motivo": "", "content": "{\"accion\": \"beber\", \"objetivo\": \"agua cerca\", \"razon\": \"la sed está aumentando rápidamente\", \"dialogo\": \"\"}"}
{"caso": "decision_amenaza", "num_predict": 256, "http": 200, "eval_count": 38, "prompt_eval_count": 538, "done_reason": "stop", "ms": 714, "json_completo": true, "motivo": "", "content": "{\"accion\": \"beber\", \"objetivo\": \"agua cercana\", \"razon\": \"la sed amenaza la salud del individuo\", \"dialogo\": \"\"}"}
{"caso": "narracion", "num_predict": 256, "http": 200, "eval_count": 29, "prompt_eval_count": 142, "done_reason": "stop", "ms": 588, "json_completo": true, "motivo": "", "content": "{\"texto\": \"El primer fuego iluminó la noche, marcando un hito en nuestra evolución colectiva.\"}"}
{"caso": "propuesta", "num_predict": 256, "http": 200, "eval_count": 71, "prompt_eval_count": 210, "done_reason": "stop", "ms": 1390, "json_completo": true, "motivo": "", "content": "{\n\"id\": \"fuego_caza\",\n\"requisitos\": [\n    \"fuego\",\n    \"lanzas\"\n],\n\"titulo\": \"Fuego de Caza\",\n\"contenido\": \"Un dispositivo que combina la llama para calentar y desarmar a los animales, junto con las lanzas para su captura.\"\n}"}
{"caso": "relato", "num_predict": 256, "http": 200, "eval_count": 112, "prompt_eval_count": 221, "done_reason": "stop", "ms": 1932, "json_completo": true, "motivo": "", "content": "{\"texto\": \"En la estación de invierno, cuando las temperaturas caían bajo cero y los hitos eran el primer fuego ardiendo en medio de la nieve, la tribu de 14 miembros celebraba con emoción el rito del fuego. Este ritual, que requería un fuego y una canción, era un momento sagrado donde se honraban a los antepasados y aseguraban la supervivencia en las duras condiciones climáticas.\"}"}
{"caso": "era", "num_predict": 256, "http": 200, "eval_count": 10, "prompt_eval_count": 236, "done_reason": "stop", "ms": 268, "json_completo": true, "motivo": "", "content": "{\"era\": \"Neolítico\"}"}
{"caso": "dialogo", "num_predict": 256, "http": 200, "eval_count": 13, "prompt_eval_count": 142, "done_reason": "stop", "ms": 302, "json_completo": true, "motivo": "", "content": "{\"texto\": \"Hay suficiente agua para todos.\"}"}
== B: al presupuesto de stack §8 (32; 64 = MAX_TOKENS*2) ==
{"caso": "decision_sed", "num_predict": 32, "http": 200, "eval_count": 32, "prompt_eval_count": 535, "done_reason": "length", "ms": 635, "json_completo": false, "motivo": "json roto: Expecting value: line 1 column 96 (char 95)", "content": "{\"accion\": \"beber\", \"objetivo\": \"agua cercana\", \"razon\": \"la sed está siendo aguda\", \"dialogo\":"}
{"caso": "decision_amenaza", "num_predict": 32, "http": 200, "eval_count": 32, "prompt_eval_count": 538, "done_reason": "length", "ms": 627, "json_completo": false, "motivo": "json roto: Unterminated string starting at: line 1 column 99 (char 98)", "content": "{\"accion\": \"beber\", \"objetivo\": \"agua cercana\", \"razon\": \"la sed amenaza la salud del individuo\", \""}
{"caso": "narracion", "num_predict": 32, "http": 200, "eval_count": 32, "prompt_eval_count": 142, "done_reason": "length", "ms": 577, "json_completo": false, "motivo": "json roto: Unterminated string starting at: line 1 column 11 (char 10)", "content": "{\"texto\": \"El primer fuego marcó un hito en la evolución de nuestra tribu, proporcionando calor, seguridad y energía para nuestras neces"}
{"caso": "propuesta", "num_predict": 64, "http": 200, "eval_count": 64, "prompt_eval_count": 210, "done_reason": "length", "ms": 1196, "json_completo": false, "motivo": "json roto: Unterminated string starting at: line 8 column 14 (char 107)", "content": "{\n\"id\": \"fuego_caza\",\n\"requisitos\": [\n    \"fuego\",\n    \"lanzas\"\n],\n\"titulo\": \"Fuego de Caza\",\n\"contenido\": \"Un dispositivo que combina la llama para generar un calor controlado y las lanzas para aumentar su alcance y"}
{"caso": "relato", "num_predict": 64, "http": 200, "eval_count": 64, "prompt_eval_count": 221, "done_reason": "length", "ms": 1071, "json_completo": false, "motivo": "json roto: Unterminated string starting at: line 1 column 11 (char 10)", "content": "{\"texto\": \"En la estación de invierno, cuando las temperaturas caían y los alimentos se hacían escasos, la tribu de 14 miembros celebró el rito del fuego para honrar a sus antepasados y asegurar una buena cosecha en prim"}
{"caso": "era", "num_predict": 64, "http": 200, "eval_count": 10, "prompt_eval_count": 236, "done_reason": "stop", "ms": 201, "json_completo": true, "motivo": "", "content": "{\"era\": \"Neolítico\"}"}
```

Decisión con el número delante: **32 no sirve** — corta el JSON a media cadena
(`done_reason: length`), `_contenido` devuelve `error` y la decisión se pierde;
pasa lo mismo en narración (32) y en relato/propuesta (64).

**Cifras publicadas (máximo observado, no horquilla):**
- **decisión: 51 tokens** — máximo de la muestra conjunta: mis 7 tiradas dieron
  35–38 con el estado reducido de `eval.py`, y las 15 del reviewer con `persona`
  y `memoria` completas dieron 41, 44, 47 y 51. Muestra pequeña (22 tiradas).
- **relato: 112 tokens** — máximo de mis tiradas; el reviewer vio 69–77 en las
  suyas, así que 112 es el máximo observado, no la media.
- narración 29, era 10, diálogo 13, propuesta 71.

Por eso:
- `MAX_TOKENS` se queda en **64** (cabe una decisión con **13 de margen** sobre
  el máximo observado) y el doble, **128**, en relato/era/propuesta (el relato
  necesita 112, 16 de margen).
- **stack §8 se actualiza**: `num_predict ≤ 32` → **64** (128 en relato, era y
  propuesta), con el máximo medido y el margen pegados en la tabla.

**El margen es justo y se dice**: 13 tokens sobre 51 es el 20 % del presupuesto,
y la muestra de decisiones con `persona`+`memoria` es de 15 tiradas. Si en F3
crecen el prompt o el `razon`, el número a vigilar es `eval_count` frente a 64;
no lo escondo detrás de una horquilla corta.

Latencia caliente para el ciclo de trabajo de §8 (5 decisiones seguidas, prompt
real de 535 tokens, `num_predict 64`):

```
200 35 stop 1120
200 35 stop 594
200 35 stop 610
200 35 stop 616
200 35 stop 623
mediana_ms 616 tokens [35, 35, 35, 35, 35]
```

15 × 0,6 s ≈ 9 s/min → **~15 %** de ciclo de trabajo (antes el documento decía
~18 % calculado sobre 0,7 s y 32 tokens); §8 y §12 quedan con el número medido.

## Enmiendas tras la revisión

1. **`auditoria-llm.md` B1 conservaba «~32 tokens».** Era el número que esta
   feature entierra, y resucitaba la contradicción al leer la propuesta de
   razonamiento escalonado. Ahora dice «el presupuesto actual de 64 tokens»,
   con el nivel (2) especificando «más tokens» sobre esa base.
2. **«35–38» era una muestra, no una cota.** El reviewer midió 41, 44, 47 y 51
   con `persona` y `memoria` completas. Publico el **máximo observado (51)**, el
   tamaño de la muestra y el margen real hasta 64 (13 tokens), en stack §8,
   auditoría §2.1, el comentario de `cliente.py`, el docstring del test y el
   README.

## Evidencia

```
$ uv run pytest -q
........................................................................ [ 86%]
..............s.ssssssssssss..s......................................... [ 92%]
........................................................................ [ 98%]
............                                                             [100%]
1150 passed, 15 skipped in 437.88s (0:07:17)

$ uv run pytest -q tests/test_llm_cliente.py tests/test_llm_decision.py
...........................                                              [100%]
27 passed in 0.43s

$ uv run ruff check
All checks passed!

$ uv run ruff format --check tribal\llm\cliente.py tests\test_llm_cliente.py
2 files already formatted

$ uv run ruff format --check   # repo completo
92 files would be reformatted, 334 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 103 source files
```

`ruff format --check` sobre el repo entero falla por 92 ficheros que esta feature
no toca (`agents/tools/*`, `docs/art/*`, `docs/source/conf.py`,
`harness/progress/implementer-MEDIR-LLM.md`): ya estaban sin formatear en HEAD.
Los ficheros que toco pasan el formateador.

## Qué falta

- Nada del alcance de la feature.
- Observación no accionada: la temperatura 0.3 está duplicada en `cliente.py` y
  `decision.py`; no la toco porque no entra en esta feature y el test ya la fija.
