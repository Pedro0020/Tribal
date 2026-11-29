# Larooij & Törnberg (2025/2026): validar el mecanismo, no la verosimilitud del texto

> Documento de veredicto. Nace de `PAPER-005` y del apartado 7 de
> `investigacion-bibliografica-tribal.md`: la revisión sitúa la **validación**
> como el problema central de los ABM generativos y separa el realismo del
> diálogo de la validez del mecanismo social. Aquí queda qué se adopta, el
> inventario de afirmaciones que hoy se publican, qué las sostiene y qué falta.
> El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`; el inventario legible por máquina, en
> `vault/01_PROYECTO/afirmaciones-llm-cultura.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/larooij-tornberg-2025.md`, la
conversión de la copia descargada, no en una ficha externa:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Validation is the central challenge for generative social simulation: a critical review of LLMs in agent-based modeling* | L4-5 |
| Autores | Maik Larooij y Petter Törnberg (University of Amsterdam) | L7, L45 |
| Revista y volumen | *Artificial Intelligence Review* (2026) 59:15 | L1 |
| DOI | `10.1007/s10462-025-11412-6` | L2 |
| Año | publicado online el 18 de noviembre de 2025; volumen 2026 | L9, L1 |

Título, autores, DOI y año están **en la copia**; el DOI coincide con el del
documento de investigación y no hay que marcar `doi: false` como en el preprint
de Garg et al. El año se cita como **online 2025 / volumen 2026**, que es lo
que dice la copia; no se elige uno de los dos en silencio.

## 2. Veredicto: encaja como marco, no como evidencia

La revisión no aporta una métrica ni un umbral. Aporta un **criterio de validez
operativa** con tres condiciones (L386-391):

1. **Alineación con el propósito:** lo que se valida debe corresponder al
   mecanismo o al resultado que el modelo pretende informar.
2. **Anclaje externo:** evidencia con datos humanos o benchmarks
   preregistrados, no solo validez aparente.
3. **Robustez:** resultados en varias ejecuciones y, cuando sea posible,
   comprobaciones de sensibilidad.

Su diagnóstico es que muchas simulaciones generativas validan la **superficie**
-que el texto parezca realista- y no el mecanismo (L2436-2474), y que las
ejecuciones aisladas y la plausibilidad narrativa no bastan para acreditar
validez operativa (L573-574 y L2573-2574). Eso encaja en Tribal como **regla de reporte**:
no se adopta una métrica nueva, se adopta la obligación de decir qué sostiene
cada afirmación.

Lo que **no** sostiene: la revisión analiza 35 estudios ajenos (L584), no
Tribal; sus cinco categorías de validación son etiquetas heurísticas, no ejes
estrictos (L545-563); y no demuestra que un LLM no pueda ser útil. Se cita como
marco, nunca como medición propia.

## 3. Realismo del diálogo ≠ validez del mecanismo social

La separación es explícita y no se apoya una mitad en la otra:

| Qué prueba el texto del diálogo | Qué probaría el mecanismo social |
|---|---|
| Que el modelo **habla**: devuelve una frase, un mito o una réplica con la forma pedida. | Que la cultura **se transmite**: un nodo nuevo pasa de un agente a otro y persiste en el grupo. |
| Que el texto se guarda y se recupera: `contenido` del nodo, diario, SQLite, memoria. | Que la transmisión tiene **consecuencias conductuales** medibles, no solo procedencia. |
| Que el registro lo impone la rama `lenguaje` (sin `proto_palabras` no hay palabras). | Que el canal del modelo **contribuye** a esa cultura, comparado contra el mismo sistema con el canal apagado. |
| Evidencia: `tests/test_contenido.py`, `tests/test_habla.py`, `tests/test_diario.py`. | Evidencia: **no existe todavía con el modelo real**; los controles de A6/A7/A11 son del backend `script`. Ver §7. |

En Tribal, el relato de un mito no toca `origen`, `autor`, `tick` ni el KPI
(`README.md`, «Contenido simbólico»). Por tanto, que el mito lleve texto del
modelo prueba el **realismo del diálogo**, no la validez del mecanismo social.
El diario tampoco: la historia la escribe el motor y el LLM solo pone la frase.
La telemetría `resumen()["llm"]["acciones"]` mide **participación** (cuántas
acciones aplicó el modelo), no cultura.

## 4. Inventario de afirmaciones

Regla aplicada: una afirmación sobre cultura hecha con el LLM solo se marca
**sostenida** si publica baseline sin LLM, réplicas (más de una semilla o
corrida), ablación del canal y una métrica conductual. Si falta cualquiera,
queda **no sostenida** con el hueco nombrado; no se rellena con prosa. El
inventario completo, campo a campo, es
`vault/01_PROYECTO/afirmaciones-llm-cultura.json`; esta tabla lo resume.

**Resultado tras ABLACION-001: 11 afirmaciones inventariadas, 8 sobre cultura; las 8
de cultura ya tienen una ablación medida con semillas fijas (1-3, 1200 ticks) y las
3 restantes (A4, A5, A9) siguen sin ablación; 0 sostenidas como mecanismo social.**
La tabla completa, semilla a semilla, está en `vault/01_PROYECTO/ablaciones.md`.
A3 y A7 muestran que el texto y la narración desaparecen al apagar `relato`, pero
ninguna publica aún una métrica conductual; con `script`, la concentración de A7 no
llega al 50 % en la semilla 2 (0.4). El modelo real (`--llm http`) se corrió el
2026-11-29 con `--fps 60 --timeout 120` (semillas 1-3 × 1200, dos corridas): el
servicio contesta, pero **no aporta ningún nodo `llm`** y el delta no se repite
(+1.5 y 0.0); las decisiones se descartan por tardías. Detalle en
`ablaciones.md` § `llm` con `http`.

| ID | Afirmación publicada (dónde) | Baseline | Réplicas | Ablación | Métrica conductual | Veredicto |
|---|---|---|---|---|---|---|
| A1 | El modelo real no aportó ningún nodo nuevo: 27 activos `{arbol: 23, combinacion: 4, interaccion: 0, llm: 0}` (README §7/§11; artefacto local `tribu.db`) | no sobre `tribu.db`: el control `--llm off` existe (30.3 % vs 50.0 % con `script`), pero no con esta configuración ni con `--llm http` | 1 partida (seed 1, 3000 ticks) | **sí (ABLACION-001)**: canal `llm` con `stub`, semillas 1-3 × 1200 ticks: 22.2 → 29.6 (Δ +7.3); 0 nodos `llm` en los dos brazos. Con `http` (1-3 × 1200, fps 60), 0 nodos y Δ +1.5 / 0.0 según la corrida | no: `pct_emergentes` mide procedencia | **no sostenida** como capacidad del canal; sí como traza de esa partida |
| A2 | «La brecha es del modelo, no del KPI» (README §7) | no: el catálogo y el KPI también explican el 14.8 % | 1 partida | **sí (ABLACION-001)**: canal `llm` con `stub`, 22.2 → 29.6 (Δ +7.3); mueve el KPI pero no separa modelo de catálogo | no | **no sostenida** (atribución causal sin control) |
| A3 | El mito y el rito llevan texto del modelo y persisten (README «Contenido simbólico»; `test_contenido.py`) | no: el nodo existe sin LLM; cambia el `contenido` | 1 partida por test | **sí (ABLACION-001)**: canal `relato` con `stub`, 1-3 × 1200: líneas narradas 6 → 0, KPI 22.2 → 21.3 (Δ -0.9) | no: falta persistencia y conducta | **sostenida solo como realismo del texto**; no como mecanismo |
| A4 | Dos individuos con genomas distintos deciden como personas distintas (README «Capa LLM»; `test_persona.py`) | no | no: el test compara prompts, no decisiones | no: falta quitar `persona` | no | **no sostenida**: el test prueba prompts distintos |
| A5 | El stub decide el 9.5 % y el modelo real el 0.0 % (README «Cuánto decide el LLM»; auditoría §1) | sí: el instinto es el resto; falta el `off` con la misma semilla | 1 por backend; semillas 42 y 1 | no | sí: acciones aplicadas con denominador | **no sostenida** como comparación controlada; sí como traza de cada corrida |
| A6 | La puerta F2→F3 pasa con `llm_ok` (README F2-006; `gate_f2.py`) | **sí**: `--llm off` a igual semilla/ticks → `success=false` (control negativo) | 5 semillas | **sí**: `--llm off` (ya existía) + canal `llm` con `script` 1-3 × 1200: 41.7 → 30.3 (Δ -12.1); con `http`, 0 nodos en dos corridas: la puerta no tiene propuesta real que aceptar | no: cuenta nodos/procedencia | **no sostenida** para el modelo real: el `SUCCESS` es del guion |
| A7 | La narración se concentra en el top-3 (≥50 %) (README F2-006; `gate_f2.py`) | no: falta corrida sin narración; la referencia es el `script` normal | 5 semillas | **sí (ABLACION-001)**: canal `relato` con `script`, 1-3 × 1200: 5 → 0 líneas; concentración 1.0 / 0.4 / 1.0 (la semilla 2 no llega al 50 %) | no: reparto de frases, no conducta | **no sostenida** para el modelo real; con `script` falla una semilla |
| A8 | Un nodo `origen=llm` cuenta como cultura emergente (`kpi.py`; README §11) | n/a: definición | n/a | **sí (ABLACION-001)**: canal `llm` con `stub`: Δ +7.3; la definición no se mide | no: mide procedencia | **definición, no medición**; no dice si el nodo se transmite |
| A9 | `llm eval --backend http` mide la calidad del modelo (README «llm eval») | **sí desde PAPER-005**: instinto 20/20 (batería trivial) | **sí desde PAPER-005**: `--replicas N` (default 1) | no: falta apagar candidatas/esquema | sí: acierto con denominador `corridas` | **no sostenida** como calidad: el baseline acierta 20/20 |
| A10 | «El LLM hace legible la emergencia; no la fabrica» (README «Principios» §1) | no con el modelo real: `--llm off` existe (30.3 % vs 50.0 %), pero no con `--llm http` | 1 partida | **sí (ABLACION-001)**: canal `llm` con `stub`, 22.2 → 29.6 (Δ +7.3); con `http`, 0 nodos en dos corridas | no | **no sostenida** como propiedad medida: es un principio de diseño |
| A11 | Con el backend guionizado, 5 semillas × 3000 ticks dan 19 nodos `origen=llm` por semilla, `pct_emergentes` 50.0-55.8 % y `veredicto True` (README §11; arquitectura §9.5) | **sí**: `--llm off` → `llm: 0` y 30.3 % frente a 50.0 % (control negativo) | 5 semillas | **sí**: canal `llm` con `script` 1-3 × 1200: 41.7 → 30.3 (Δ -12.1); a 1200 ticks da 7 nodos, no 19; con `http`, 0 nodos en dos corridas | no: `pct_emergentes` mide procedencia | **no sostenida** como cultura del modelo real; a 1200 ticks no reproduce las cifras |

Lo que el inventario deja claro, sin adornos:

- **La procedencia no es conducta.** A1, A2, A6, A7, A8 y A11 hablan de nodos,
  autores o porcentajes; ninguna mide si la cultura se transmite o cambia la
  conducta.
- **El guion no es el modelo.** A6, A7 y A11 son del backend `script`; leerlos
  como evidencia de `tribal-llm` sería el error que el paper describe.
- **Una partida no es una réplica.** A1, A2, A5 y A10 apoyan afirmaciones
  generales en una sola corrida; el número es válido para esa corrida y para
  nada más.
- **La ablación ya existe en 8 de 11, pero no mide conducta.** Las 8 de cultura
  tienen su canal apagado con semillas 1-3 × 1200 y el KPI antes/después
  publicado en `vault/01_PROYECTO/ablaciones.md`. A6 y A11 usan además el
  `--llm off` trivial; A7 y A3 apagan `relato`; A1/A2/A8/A10 apagan `llm` con
  `stub`. El canal `llm` también se corrió con el modelo real (`http`, fps 60):
  0 nodos y delta que no se repite. Ninguna mide conducta: la regla pide las
  cuatro cosas, no solo una.

## 5. Qué cambia en los informes

- **`README.md` §7 y §11** dejan de presentar el `14.8 %` y el `False` como
  prueba de la capacidad del modelo: son la traza de una partida guardada
  (seed 1), sin baseline ni réplicas. La atribución «la brecha es del modelo»
  queda acotada a esa partida.
- **`README.md`, «Contenido simbólico»** dice explícitamente que el texto del
  modelo prueba que habla, no que la cultura se transmita; el relato no toca el
  KPI.
- **`tribal/llm/eval.py` y `tribal/cli.py`** publican `baseline` (instinto sin
  LLM) y `--replicas`; `acierto` se reparte sobre `corridas`
  (`escenarios × réplicas`). El baseline acierta **20/20** porque la batería es
  trivial (20 estados con una respuesta claramente correcta), no por el backend
  falso: con `--backend http` sin servicio sigue en 20/20 y el modelo baja a
  0/20. Un 100 % en esta batería no distingue calidad; ese hallazgo se publica,
  no se esconde.

## 6. Qué no se traslada

- No se copia ninguna tasa, umbral ni parámetro: el paper no los ofrece.
- No se usa como evidencia de que Tribal valide o deje de validar algo.
- No se convierte su tipología en una escala de puntuación: sus categorías son
  heurísticas (L545-563) y una afirmación se juzga por lo que la sostiene, no
  por la etiqueta que lleva.
- No se cita el volumen 2026 como si fuera la fecha de publicación online: la
  copia dice online 2025 y volumen 2026, y así se cita.

## 7. Pendientes (no implementados en PAPER-005)

1. **Ablación con el modelo real, no solo `off`/`stub`/`script`.** La tabla de
   ABLACION-001 mide el canal `llm` con `stub`, `script` y `http`
   (`--fps 60 --timeout 120`, 1-3 × 1200, dos corridas): el modelo real no
   aporta ningún nodo y sus decisiones llegan fuera de la ventana de 180 ticks.
   Falta la corrida larga con decisiones aplicadas (`sincrona=True`: 2 nodos /
   400 ticks / 651 s) y una métrica de retención. Es la prueba que hoy falta
   para A1/A2/A6/A10/A11.
2. **Métrica de persistencia y retención del relato.** La ablación de `relato`
   ya está medida (las líneas narradas caen a 0 y el KPI no se mueve), pero
   falta medir si el texto persiste en el nodo y si cambia la conducta (A3).
3. **Réplicas del KPI real.** La tabla ya usa semillas 1-3 × 1200 ticks y dos
   corridas con `--llm http`; falta repetir la corrida de cierre a 3000 ticks y
   publicar la distribución entera (A1/A5/A10/A11).
4. **Métrica conductual de cultura.** Retención, portadores y uso conductual,
   según `kpi-emergencia.md`; hoy ninguna afirmación del inventario la tiene.
5. **Puerta F2 con el modelo real.** `gate_f2` corre con `script`; su control
   `--llm off` ya existe (A6), pero es trivial. El modelo real a 1200 ticks no
   aporta nodos (respuestas fuera de ventana), así que su `llm_ok` no dice nada
   de `tribal-llm`.
6. **`llm eval` con una batería no trivial.** El baseline del instinto acierta
   20/20; hace falta un conjunto donde el instinto falle para que el acierto
   del modelo discrimine (A9).

Ninguno se implementa a medias aquí: son features con su propio criterio.

## 8. Tests

- `tests/test_validacion_llm_larooij.py` — metadatos en la copia, entrada del
  manifiesto, inventario JSON completo (campos, recuentos y veredicto) y
  presencia de la separación realismo/mecanismo en este documento.
- `tests/test_llm_eval.py` — `baseline`, `replicas`, `corridas` y rechazo de
  réplicas no positivas.
- `tests/test_contenido.py`, `tests/test_habla.py`, `tests/test_diario.py` —
  lo que sí prueba el texto (realismo), citado en §3.
