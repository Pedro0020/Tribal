# ten Broeke, van Voorn & Ligtenberg (2016): OFAT primero, interacciones después

> Documento de veredicto. Nace de `PAPER-017` y del apartado 6 de
> `investigacion-bibliografica-tribal.md`: qué método de sensibilidad usar en un
> ABM. El paper no trae un parámetro que copiar; trae un **orden de trabajo**.
> Se adopta ese orden —cribado OFAT y después un factorial acotado— y se dice
> con claridad qué no se ha hecho (Sobol). El estado de la copia y el veredicto
> también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/ten-broeke-2016.md`, la conversión de
la copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Which Sensitivity Analysis Method Should I Use for My Agent-Based Model?* | L7 |
| Autores | Guus ten Broeke, George van Voorn y Arend Ligtenberg | L3 |
| Año y revista | *Journal of Artificial Societies and Social Simulation* 19 (1) 5, 2016 | L9, L13 |
| DOI | `10.18564/jasss.2857` | L11 |

PDF: `docs/papers/pdf/ten-broeke-2016.pdf`. Se cita con esos cuatro campos; no
se ha usado ninguna cifra del paper que no esté también en la copia.

## 2. Veredicto: encaja (como método, no como parámetro)

El paper compara tres familias de sensibilidad sobre un ABM —OFAT extendido,
regresión y Sobol— y concluye algo que Tribal puede usar tal cual:

- **OFAT primero**: revela la forma de la relación, los puntos de inflexión y
  los patrones que el modelo produce, y es barato (L181-190). Su límite es
  explícito: no considera interacciones (L993-995).
- **Después, un método global**: si se quiere examinar interacciones, OFAT
  «debe complementarse» con uno (L993-995), bajo condiciones —distribución de
  salida aproximadamente normal, buen ajuste de regresión, intervalos
  positivos— que en un ABM no se cumplen fácilmente (L1045-1056).
- **Sobol no es gratis**: 17 000 corridas, intervalos anchos y algunos
  negativos, sin interpretación válida como proporción de varianza
  (L1028-1044). Además, la varianza es mala medida de variabilidad cuando la
  salida está sesgada o tiene valores extremos (L1030-1036).

**No se descarta el paper.** No hay motivo para mover la copia a
`descartados/`: se adopta su recomendación metodológica, no una cifra.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| OFAT como punto de partida | `report cribado`, etapa 1 de `tribal/sensibilidad_metodo.py` |
| Un parámetro cada vez, resto fijo | `cribado()`: `individuos`, `movilidad`, `familias` y `reparto` desde el nominal |
| Medir el veredicto, no solo el número | cada fila publica F1 primaria, recuentos S, ratio de F2, población y muertes |
| Descartar lo que no mueve nada | `sobrevive = cambia_veredicto or efecto >= 0.05`; `reparto` cae en esta corrida |
| Interacciones globales después | `factorial()`: diseño 2^k construido desde `seleccionar_factores(cribado.supervivientes)`; N (8/15), movilidad (0.5/2.0) y crisis (calma/crisis) |
| Supervivientes que no son eje | `seleccionar_factores()` los declara en `no_factorizados` con su motivo; `familias` cae aquí en esta corrida |
| Sin supervivientes factorizables | `dos_etapas()` deja `factorial=None` y lo dice en texto y JSON |
| No fingir Sobol | `NOTA_METODO` y el veredicto dicen que no hay descomposición de varianza |

El factorial no es una constante: `dos_etapas()` lo construye con
`seleccionar_factores(cribado.supervivientes)`. `individuos` y `movilidad` son
los únicos parámetros con eje en el diseño; `crisis` entra como fijo porque es
el contraste calma/crisis que define la puerta F1. Los supervivientes sin eje
—`familias` en esta corrida— se publican en `no_factorizados` con su motivo; los
ejes que no sobrevivieron se publican en `no_sobrevivientes` para que no se
midan en silencio. Si no sobrevive ninguno factorizable, el factorial no se
ejecuta y el informe lo dice. La corrida publicada usa esa selección: los
factores efectivos son N y movilidad (los que sobrevivieron) más crisis, así que
el diseño publicado es 2³.

El factorial no sustituye a Sobol: estima **contrastes** (`alto − bajo`) de cada
factor y de cada interacción sobre `div%`, la población y las muertes. Responde
«¿el efecto de N depende de la movilidad o de la crisis?», no «¿qué porcentaje
de la varianza explica N?». La segunda pregunta no se contesta en esta feature.

**N × crisis × movilidad × divergencia**, en concreto: N, crisis y movilidad
son los tres factores del diseño; `divergencia` es la respuesta (el `div%` que
publica cada brazo de la puerta F1). Con dos niveles por factor salen ocho
celdas y siete contrastes (tres principales, tres de segundo orden y uno de
tercer orden).

## 4. Lo que dicen los números

Corrida publicada: **6 semillas (1-6)**, F1 con 500 ticks por brazo, F2 con 400
ticks y factorial con 500 ticks por celda, backend `script`. No es el barrido
oficial de la puerta (10 × 8000): es el alcance que cabe en una sesión y se dice
cuál es. **174 corridas, 82.0 s** (126 del cribado, 48 del factorial).

### Etapa 1 — cribado OFAT (base: N=12, movilidad=1.0, familias=0, reparto=False)

```
base: F1 prim False | S cr/cl 5/2 | div% 36.6 | pob 13.9 | muertes 0.0 | F2 5/6
parametro  | base -> variante | F1 prim | S cr/cl | div% | ddiv | pob | dpob | muertes | F2 ok | efecto | sobrevive
individuos |   12 -> 8        | False   | 2/1     |  36.4 |  -0.3 |   8.6 |  -5.3 |   0.0 | 5/6 |  0.386 | True
individuos |   12 -> 15       | False   | 4/4     |  34.3 |  -2.4 |  16.8 |  +2.9 |   0.2 | 6/6 |  0.233 | True
familias   |    0 -> 3        | False   | 3/3     |  42.6 |  +5.9 |  14.9 |  +1.0 |   0.1 | 6/6 |  0.131 | True
movilidad  |  1.0 -> 0.5      | False   | 1/2     |  34.3 |  -2.4 |  12.5 |  -1.4 |   0.2 | 6/6 |  0.126 | True
movilidad  |  1.0 -> 2.0      | False   | 2/5     |  33.8 |  -2.8 |  14.9 |  +1.0 |   0.0 | 5/6 |  0.100 | True
reparto    | False -> True    | False   | 5/2     |  36.6 |  +0.0 |  13.9 |  +0.0 |   0.0 | 5/6 |  0.000 | False
```

Lectura:

- **Sobreviven N, familias y movilidad**; `reparto` no mueve ni `div%` ni la
  población en esta corrida y se descarta como eje de sensibilidad (no como
  mecanismo del motor: sigue disponible y medido en `report sensibilidad`). El
  mecanismo sí se dispara —semilla 1, crisis, 500 ticks: **2 eventos y 15.17 de
  energía transferida**— y aun así el resultado de la puerta queda igual; por
  eso el 0.000 es del efecto medido, no de que el reparto esté apagado.
- **Ningún variante cambia el veredicto primario de F1**: con 500 ticks y 6
  semillas, el umbral 6/6 no se alcanza en ninguna configuración. El cribado,
  por tanto, ordena lo que mueve el estado del censo, no lo que hace pasar la
  puerta. Se publica tal cual: un `False` que no cambia no se vende como
  robustez.
- El efecto más grande es el censo: bajar a 8 deja `div%` casi igual (−0.3
  puntos) pero reduce la población de 13.9 a 8.6; subir a 15 la lleva a 16.8.
- `familias=3` es el cambio que más sube `div%` (+5.9 puntos) con la población
  casi intacta (14.9): agrupar a los fundadores cambia la red de contactos, no
  el tamaño del grupo.

### Etapa 2 — factorial 2³ (N × movilidad × crisis; respuesta `div%`)

```
N  | mov  | crisis | div% | pob  | muertes | S direccion
 8 | 0.50 | False  | 38.5 |  8.0 |     0.5 | 2/6
 8 | 0.50 | True   | 38.8 |  7.5 |     0.7 | 0/6
 8 | 2.00 | False  | 36.9 |  9.3 |     0.2 | 3/6
 8 | 2.00 | True   | 35.7 |  9.0 |     0.2 | 1/6
15 | 0.50 | False  | 32.1 | 16.2 |     0.2 | 5/6
15 | 0.50 | True   | 33.6 | 15.7 |     0.2 | 1/6
15 | 2.00 | False  | 33.3 | 17.8 |     0.2 | 3/6
15 | 2.00 | True   | 33.2 | 18.2 |     0.0 | 1/6

EFECTOS (alto - bajo; ordenados por |d div%|)
N                      | div%  -4.40 | pob  +8.50 | muertes -0.25
N x movilidad          | div%  +1.39 | pob  +0.33 | muertes +0.17
movilidad              | div%  -0.97 | pob  +1.75 | muertes -0.25
movilidad x crisis     | div%  -0.76 | pob  +0.25 | muertes -0.08
N x crisis             | div%  +0.55 | pob  +0.17 | muertes -0.08
crisis                 | div%  +0.12 | pob  -0.25 | muertes +0.00
N x movilidad x crisis | div%  +0.00 | pob  +0.17 | muertes +0.00
```

Lectura:

- **El efecto principal de N es el mayor** (−4.40 puntos de `div%` al pasar de
  8 a 15) y **la interacción N × movilidad es la mayor de las interacciones**
  (+1.39): con más individuos, la movilidad cambia el signo de su efecto sobre
  la divergencia. Un OFAT sola habría publicado «movilidad −0.97» y se habría
  perdido que ese efecto depende del censo.
- **La crisis sola casi no mueve `div%` (+0.12), pero interactúa con la
  movilidad (−0.76)**. Es el caso que el paper describe: el efecto de un factor
  no se entiende sin el otro. La interacción de tercer orden es 0.00.
- El veredicto de F1 en las cuatro esquinas es `False`: con 6 semillas el
  umbral 6/6 exige que todas las semillas coincidan, y ninguna esquina lo hace
  (S crisis 0-1/6, S calma 2-5/6). La tabla mide la interacción sobre `div%`,
  no una puerta que pase.
- **No se publica «varianza explicada»**: los contrastes no son índices de
  Sobol. Tampoco se publica significación estadística: 6 semillas fijas por
  celda y un diseño determinista por semilla no dan un error estándar.

## 5. Lo que no se sostiene

- **No se implementa Sobol.** El paper le atribuye 17 000 corridas y intervalos
  con valores negativos (L1028-1044); con la salida de Tribal —`div%` acotado y
  extinciones que llevan la población a cero— la varianza estaría dominada por
  los valores extremos. Un factorial 2³ es más barato y más legible, pero **no
  cuantifica la varianza explicada por factor**. Esta feature no responde a esa
  pregunta.
- **No se presenta el factorial como método global completo.** Es un diseño
  local en los dos extremos de cada factor, no un muestreo del espacio de
  parámetros. No estima índices de primer orden ni de orden total.
- **`familias` sobrevive al cribado pero no entra en el factorial.** El
  factorial se construye desde los supervivientes, pero `familias` no tiene eje
  en el diseño acotado: se declara en `no_factorizados` con su motivo, no se
  omite en silencio. Su interacción con N queda como el siguiente candidato, no
  como algo medido.
- **El alcance es corto**: 6 semillas, 500 ticks de F1 y 400 de F2, no el
  barrido oficial 10 × 8000. Los números son de esta corrida y no se presentan
  como el veredicto definitivo de las puertas. Que F1 salga `False` en todas las
  celdas es un resultado del presupuesto, no una refutación de la puerta.
- **No se copian los parámetros del caso de estudio** (curvas de captura,
  número de agentes, rangos de la Tabla 1): lo que se adopta es el orden de los
  métodos, no su modelo de recolección.

## 6. Nota para futuras features

La consecuencia útil es que **el método ya está en el arnés** y se puede repetir
con más presupuesto sin tocar código:

```bash
uv run python -m tribal report cribado
uv run python -m tribal report cribado --seeds 1-10 --ticks-f1 2000 --ticks-f2 1000
uv run python -m tribal report cribado --json
```

Si una futura feature necesita la pregunta que aquí no se contesta —qué
porcentaje de la varianza explica cada factor—, el paso no es añadir Sobol a
este módulo: es decidir antes si la salida de la puerta es lo bastante regular
para que la varianza signifique algo. Mientras no lo sea, el cribado + factorial
acotado es el método que el paper respalda y el que el coste permite.
