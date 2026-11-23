# Page & French (2020): N=12 es un escenario de grupo pequeño, no la escala humana

> Documento de veredicto. Nace de `PAPER-009` y del apartado 5 de
> `investigacion-bibliografica-tribal.md`. El paper no aporta un modelo que
> copiar: advierte contra aplicar una sola cifra etnográfica —la mediana de
> 25-30 personas— a cualquier grupo paleolítico. Se adopta el método (barrer el
> censo), no la cifra. El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/page-french-2020.md`, la conversión de
la copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Reconstructing prehistoric demography: What role for extant hunter-gatherers?* | L11-12 |
| Autoras | Abigail E. Page y Jennifer C. French | L14, L18 |
| Año y revista | *Evolutionary Anthropology* 29, 2020 | L130 |
| Páginas | 332-345 | L130 |
| DOI | `10.1002/evan.21869` | L7 |

PDF: `docs/papers/pdf/page-french-2020.pdf`. Se cita con esos campos; no se ha
usado ninguna cifra del paper que no esté también en la copia.

## 2. Veredicto: encaja_parcial (como método, no como parámetro)

El paper es una revisión, no un experimento: no publica parámetros que
importar. Su tesis es negativa y por eso se puede comprobar: aplicar la mediana
etnográfica de **25-30 individuos** a cualquier grupo, «independientemente de la
especie de hominino o del contexto geográfico», es **«desaconsejable y poco
informativo»** (L993-1004). El tamaño del grupo depende de la movilidad, la dieta
y el entorno (L1014-1015), la variabilidad documentada entre cazadores-recolectores
debe hacer «pausar antes de aplicar esta mediana a todos los cazadores pasados»
(L864) y su hipótesis nula es que los grupos prehistóricos fueran «igual, si
no más, variables» que los actuales (L902-907).

Eso no se traduce en un número: se traduce en una obligación de medir. Tribal
vive en 8-15 individuos y arranca con 12. **12 es un escenario de grupo
pequeño**, el que el juego elige para caber en pantalla y en un frame, no una
constante antropológica ni una estimación de ningún yacimiento. La feature lo
trata como un eje que se barre.

**No se descarta el paper**: no hay motivo para mover la copia a
`descartados/` porque de él se adopta una práctica verificable (sensibilidad al
censo), no una cifra que no encaje.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| El censo es un escenario, no una constante | `SimConfig.individuos` sigue con 12 por defecto; `report sensibilidad` lo barre 8/12/15/25/50 |
| El tamaño depende de la movilidad (L1014-1015) | `SimConfig.movilidad`: multiplica el paso de cada individuo (`acciones.moverse` → `PASO * velocidad * movilidad`); 1.0 = el de siempre |
| La composición del grupo importa (L860, L985) | `SimConfig.familias`: número de zonas de residencia en que se reparten los fundadores (0 = dispersos). Cambia la red de contactos del arranque, no el genoma |
| Las dos puertas deben responder al censo | `medir_brazo`/`medir_barrido` (F1) y `medir_semilla`/`medir_puerta` (F2) aceptan `individuos`, `movilidad` y `familias`, y los publican en su JSON |
| Medir en vez de discutir | `report sensibilidad`: producto cartesiano N × movilidad × familias con veredicto, recuentos y estabilidad por celda |

`familias` no modela parentesco —no hay campo de familia en el individuo—:
modela **cómo llega el grupo**, junto o disperso. Es la parte que el paper
señala como relevante (el balance pariente/no pariente cambia la cooperación y el
intercambio de información, L91-93) sin inventar genealogías que el motor no
tiene.

El veredicto de F1 exige 6 de 10 semillas. Una celda con menos semillas que esas
publica `f1_primaria = None` (no medible) y solo sus recuentos: un `False` ahí
sería un artefacto del tamaño de la muestra, no un resultado.

## 4. Lo que dicen los números

Corrida publicada: **10 semillas (1-10)**, F1 con 2000 ticks en calma y en
crisis, F2 con 1000 ticks y backend `script`. No es el barrido oficial de la
puerta (10 × 8000): es el alcance que cabe en una sesión y se dice cuál es.
`población` y `muertes` son media ± desviación entre las corridas de la celda.

### Sensibilidad al censo (movilidad 1.0, familias 0)

```
N  | F1 primaria | S cr/cl | sube/baja | ext cr-cl | poblacion mu+-sd | muertes mu+-sd | F2 ok
 8 | False       | 4/6     | 5/4       | +0        |   9.2+- 3.7      |  2.3+- 1.7     | 10/10
12 | True        | 6/6     | 7/3       | +0        |  18.8+- 3.8      |  2.6+- 1.4     |  9/10
15 | False       | 3/6     | 5/4       | +0        |  22.5+- 4.7      |  3.0+- 1.9     | 10/10
25 | False       | 6/5     | 5/5       | +0        |  43.1+- 6.4      |  4.8+- 2.6     |  9/10
50 | False       | 5/4     | 4/6       | +0        |  87.0+-10.7      |  7.8+- 2.5     | 10/10
```

Lectura:

- El veredicto primario de F1 (`S > 0` en crisis y `S < 0` en calma, 6/10) **solo
  se sostiene con N=12**. Con 8, 15, 25 y 50 no llega al umbral. No es que 12
  sea especial: es que el umbral, medido con 10 semillas y 2000 ticks, se cumple
  en el escenario con el que se diseñó la puerta y no en los demás. **Ese es el
  hallazgo, y se publica tal cual.**
- La población crece con N pero no linealmente desde los fundadores (con 50
  fundadores acaban ~87 vivos: nacen, no es solo el censo inicial), y la
  dispersión entre semillas también crece (+-3.7 con 8, +-10.7 con 50).
- Muertes: suben con N en términos absolutos (2.3 → 7.8) y se mantienen
  pequeñas por corrida; no aparece exceso de extinciones crisis − calma en
  ningún censo (+0 en los cinco).
- F2 es insensible al censo: 9-10 de 10 semillas pasan en todos los N. Los
  nodos fuera del árbol no son un problema de tamaño de grupo.
- A N=50 el modelo **no se rompe** (no hay extinciones, F2 verde), pero el
  veredicto de F1 cambia de signo en `div%` (`sube/baja` 4/6): el régimen se
  degrada lo justo para que la puerta deje de pasar.

### Sensibilidad a la movilidad (N=12, familias 0)

```
mov  | F1 primaria | S cr/cl | sube/baja | ext | poblacion mu+-sd | muertes mu+-sd
0.50 | False       | 5/4     | 8/2       | +0  |  14.1+- 4.3      |  4.8+- 2.6
1.00 | True        | 6/6     | 7/3       | +0  |  18.8+- 3.8      |  2.6+- 1.4
2.00 | False       | 7/3     | 5/5       | +0  |  22.1+- 4.2      |  2.0+- 1.3
```

Más movilidad sube la población y baja las muertes (2.6 → 2.0): encontrar comida
cuesta menos. Pero el veredicto primario solo pasa con movilidad 1.0: con 0.5 la
señal de calma no llega (S calma negativo 4/10) y con 2.0 tampoco (3/10). El
`div%` sube con 8 de 10 en el grupo lento y empata con 2.0 — la puerta mide algo
que depende de cuánto se mueve el grupo.

### Sensibilidad a la composición familiar (N=12, movilidad 1.0)

```
fam | F1 primaria | S cr/cl | sube/baja | ext | poblacion mu+-sd | muertes mu+-sd
  0 | True        | 6/6     | 7/3       | +0  |  18.8+- 3.8      |  2.6+- 1.4
  2 | False       | 2/1     | 4/6       | +0  |  13.1+- 4.4      |  2.7+- 1.3
  4 | False       | 3/3     | 2/8       | +0  |  14.1+- 3.2      |  3.1+- 2.2
```

Agrupar a los fundadores en dos o cuatro zonas de residencia **baja la
población** (18.8 → 13-14) sin subir las muertes: con los fundadores juntos
compiten por el mismo vecindario y nacen menos crías. Y el veredicto de F1 deja
de pasar, con `div%` que encima baja en 6 y 8 de 10 semillas. La composición del
arranque no es un detalle cosmético: cambia lo que la puerta mide.

## 5. Lo que no se sostiene

- **No se adopta el 25-30 del paper.** Ni como censo, ni como umbral, ni como
  «el» tamaño paleolítico. Tribal sigue en 8-15 por defecto con 12 de arranque;
  la sensibilidad muestra que la cifra no es lo que hace funcionar la puerta.
- **No se presenta N=12 como constante antropológica.** Es el escenario del
  juego y, en esta corrida, el único donde el veredicto primario de F1 se
  cumple. Eso no demuestra nada sobre grupos humanos pretéritos: demuestra que
  el veredicto depende del censo.
- **No se copian las cifras demográficas del paper** (tasas de fertilidad,
  esperanza de vida, tamaños por población): su revisión es el argumento, no la
  fuente de parámetros.
- **La composición familiar es nuestra**: `familias` agrupa el arranque en zonas,
  no modela parentesco, herencia ni reparto de tareas. Llamarla «composición
  familiar» es una licencia consciente, no una réplica de un sistema de
  parentesco real.
- **El alcance está acotado**: 2000 ticks de F1 y 1000 de F2 con 10 semillas, no
  el barrido oficial de 8000. Los recuentos son de esta corrida y no se presentan
  como el veredicto definitivo de las puertas.

## 6. Nota para futuras features

El resultado incómodo es útil: si el veredicto de F1 solo pasa con N=12, la
puerta está midiendo el escenario, no una propiedad del mecanismo. Antes de
cambiar el umbral, conviene subir el alcance (10 × 8000) para ver si N=8 y N=15
recuperan la señal con más ticks o si el efecto del censo es real. Si se
confirma, el siguiente paso no es tocar el motor: es declarar en la puerta con
qué censo se mide y por qué.

Para reproducir las tres tablas:

```bash
uv run python -m tribal report sensibilidad
uv run python -m tribal report sensibilidad --ns 12 --movilidades 0.5,1,2
uv run python -m tribal report sensibilidad --ns 12 --familias 0,2,4
```
