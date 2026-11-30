# Lewis & Laland (2012): fidelidad de transmisión y acumulación

> Documento de veredicto. Nace de `PAPER-001` y del apartado 4 de
> `investigacion-bibliografica-tribal.md`: la acumulación cultural depende más de
> transmitir y combinar que de inventar. Fija qué parte del paper entra en el
> motor, qué se mide con ello y qué **no** se puede afirmar con esa medida. El
> estado de la copia y el veredicto también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los cuatro campos se leyeron en `docs/papers/md/lewis-laland-2012.md`, la
conversión de la copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Transmission fidelity is the key to the build-up of cumulative culture* | L5-6 |
| Autores | Hannah M. Lewis y Kevin N. Laland (Universidad de St Andrews) | L9-10 |
| Año y revista | *Phil. Trans. R. Soc. B* (2012), 367, 2171-2180 | L1 |
| DOI | `10.1098/rstb.2012.0119` | L2 |

PDF: `docs/papers/pdf/lewis-laland-2012.pdf`. Se cita con esos cuatro campos; no
se ha usado ninguna cifra del paper que no esté también en la copia.

## 2. Veredicto: encaja

El paper separa **cuatro procesos** —invención de un rasgo nuevo, modificación
de uno existente, combinación de dos establecidos y **pérdida** en la
transmisión— y mide cuál pesa en la cultura acumulada. Sus resultados:

- la tasa de **pérdida** es el factor dominante: explica el **75 %** de la
  varianza del primer componente (coeficiente 26.7, p < 0.001);
- la **combinación** explica el **30 %** (coeficiente 4.3, p < 0.001);
- la **invención** de rasgos nuevos **no es significativa** (coeficiente 20.17,
  p ≈ 0.6);
- la cultura acumulada solo aparece cuando la pérdida baja del umbral **0.5**,
  con un salto al reducirla a 0.4;
- la **fidelidad** que separan los autores es la de los canales humanos
  —lenguaje, enseñanza, imitación precisa— frente a la copia de baja fidelidad
  del resto de especies.

Para Tribal la lectura es directa: **no optimizar el número de invenciones del
LLM**, sino si lo que nace se transmite, se conserva y se combina. Eso es
exactamente lo que mide `resumen()["transmision"]`.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Pérdida por evento de transmisión | `tribal/culture/transmision.py`: `Registro` anota cada intento con `integro`, `degradado` o `perdido` |
| Enseñanza e imitación como canales distintos | `canales.ensenanza` y `canales.imitacion`, cada uno con `eventos`, `fidelidad` y `perdida` |
| Invención / modificación / combinación | `tribal/culture/arbol.py`: `clase_creativa` deriva la clase de la forma del nacimiento |
| Genealogía de los rasgos combinados | `tribal/culture/grafo.py`: `genealogia()` publica los `padres` de cada combinación |
| Persistencia de la combinación | los padres son `Nodo.requisitos`, que ya viaja en la partida guardada |

La enseñanza (`core.acciones.ensenar`) exige lenguaje y proximidad; sin lenguaje
el intento se anota como pérdida, porque el canal existe y el procedimiento no
pasó. La imitación pasiva (`core.acciones._imitar`) anota también los intentos
que no prenden. En la copia de nodos que hace un conformista (`sim._practicar`)
la copia es `degradada` si imita una técnica sin saber la habilidad que la
sostiene: es la fidelidad baja del paper, medida a nivel de nodo.

## 4. Lo que el paper no sostiene en Tribal

- **No se copia su umbral de pérdida (0.5) ni sus coeficientes.** Pertenecen a su
  modelo y a sus supuestos; no son una medición de la fidelidad de transmisión
  de homininos paleolíticos. En Tribal son un contador descriptivo, no un
  parámetro que dispare o frene la acumulación.
- **La clase creativa es una lectura estructural, no la del paper.** En Tribal
  «invención» es nacer sin padres, «modificación» refinar uno y «combinación»
  cruzar dos o más; el paper usa esas categorías con sus propias definiciones y
  utilidades, que aquí no existen.
- **No se mide longevidad de linaje ni utilidad del rasgo**, dos de las medidas
  de cultura acumulada de la tabla 1 del paper. Quedan fuera de `PAPER-001`.
- **La pérdida observada no es cultural en sentido fuerte**: cuenta eventos de
  transmisión del motor, no rasgos extinguidos de una población real.

## 5. Qué se puede afirmar con la medida

Con `--crisis` y semilla fija, la partida deja ver pérdida y supervivencia
reproducibles: con `seed=1`, 900 ticks, el canal de enseñanza publica
`fidelidad 0.375` / `perdida 0.625` (8 eventos: 3 íntegros, 5 perdidos) y el de
imitación registra copias `degradadas`; la genealogía separa las combinaciones de
las invenciones y los refinamientos y conserva los padres de cada cruce.
`tests/test_transmision_fidelidad.py` fija esas cifras: misma semilla, mismo
resultado.

La cifra anterior de esta nota —`fidelidad 0.6` / `perdida 0.4`, 5 eventos, con
`seed=1`, 900 ticks, `--crisis`— era la medición de PAPER-001 y quedó obsoleta:
PAPER-007 (copia de memoria por mayoría) cambió a quién enseña y en qué orden.
Se conserva como referencia de la medición anterior, no como valor vigente.

**En calma también hay canal cuando se enciende** (TRANSMISION-VIVA,
`--transmision-viva`, apagada por defecto; sin `--crisis`, `--llm off`, 1200
ticks, 2026-11-30). Con el flag apagado la medición era 0 eventos de enseñanza
(sin
denominador: n/a, no 0.0) y la imitación solo copiaba nodos situacionales
(fidelidad 1.0, 0 de habilidad). Con el flag, el oficio que reparte el
descubrimiento da algo que enseñar e imitar:

| seed | enseñanza flag off | enseñanza flag on | imitación flag off | imitación flag on | imitación de habilidad flag on |
|------|--------------------|-------------------|--------------------|-------------------|--------------------------------|
| 1 | 0 / n/a | 106 / 0.368 | 12206 / 1.000 | 16027 / 0.999 | 22 |
| 2 | 0 / n/a | 105 / 0.267 | 19122 / 1.000 | 17638 / 0.999 | 15 |
| 3 | 0 / n/a |  48 / 0.354 |   704 / 1.000 |  8693 / 1.000 |  6 |

El cambio de fidelidad es el de la **enseñanza** (n/a → 0.368 / 0.267 / 0.354).
En la imitación no cambia la fidelidad: **aparece el canal de habilidad**
(0 → 22 / 15 / 6 eventos) sobre un canal que ya era ~1.0. `tests/test_transmision_viva.py`
ancla el bloque de la semilla 1 y que la imitación de habilidad existe;
`test_divergencia` y el bloque de crisis de `test_transmision_fidelidad` siguen
intactos porque el mecanismo es de calma y el flag está apagado por defecto.

Lo que **no** se puede afirmar: que Tribal reproduzca el modelo de Lewis y
Laland, ni que la pérdida medida sea la de una cultura paleolítica real.
