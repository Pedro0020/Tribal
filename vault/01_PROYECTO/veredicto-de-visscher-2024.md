# De Visscher, De Baets & Baetens (2024): ABC contra varios patrones, no contra un número

> Documento de veredicto. Nace de `PAPER-019` y del apartado 6 de
> `investigacion-bibliografica-tribal.md`: cómo calibrar un ABM por ABC sin
> reducir el ajuste al porcentaje final. El paper no trae un parámetro que
> copiar; trae una advertencia metodológica. Se adopta la parte que Tribal puede
> usar y se dice con claridad qué no se ha hecho. El estado de la copia y el
> veredicto también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/de-visscher-2024.md`, la conversión de
la copia descargada, y en los metadatos del PDF:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *A critical review of common pitfalls and guidelines to effectively infer parameters of agent-based models using Approximate Bayesian Computation* | L1-3 y `/Title` del PDF |
| Autores | Lander De Visscher, Bernard De Baets y Jan M. Baetens | L5 y `/Author` del PDF |
| Año | 2024 | `/CreationDate` del PDF (`D:20240109`) |
| Revista y DOI | *Environmental Modelling & Software* 172, 105905; `10.1016/j.envsoft.2023.105905` | ficha Crossref del editor |

La copia es el **preprint aceptado**: imprime título y autores, pero no el año,
la revista ni el DOI. Por eso el año se verifica en la fecha de creación del PDF
y el DOI en la ficha Crossref, y la fuente del manifiesto lo dice en vez de
fingir que está impreso. No se ha usado ninguna cifra del paper que no esté
también en la copia.

PDF: `docs/papers/pdf/de-visscher-2024.pdf`. **No se descarta**: no hay motivo
para mover la copia a `descartados/`.

## 2. Veredicto: encaja como método, no como parámetro

El paper revisa cómo se aplica ABC a los ABM y señala dos prácticas que Tribal
puede usar tal cual:

- **La distancia se calcula sobre un vector de estadísticas resumen**, no sobre
  un solo número (`L202-205`). La aproximación ABC sustituye la verosimilitud
  por un conjunto de estadísticas observadas.
- **Estadísticas pocas o poco informativas sesgan la inferencia** (`L423-429`).
  Reducir la dimensionalidad ayuda a la eficiencia, pero pierde información si
  las estadísticas no son suficientes.

Eso se traduce en una regla concreta: una candidata de parámetros se puntúa
contra **todos** los patrones a la vez. Reproducir solo el porcentaje final de
nodos no previstos no es un buen ajuste, aunque ese número coincida.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Vector de estadísticas resumen | `tribal/calibracion.py`: seis patrones por candidata |
| Prior sobre parámetros | `muestrear_candidatos()`: N 8-15, movilidad 0.5-2.0, familias 0-3, con semilla |
| Distancia escalada | `Patron.distancia()`: relativa para tamaños, absoluta para porcentajes y muertes |
| Rechazo por umbral | `motivo_rechazo()`: mínimo 3/6 patrones y distancia conjunta ≤ 1 |
| No ajustar un solo número | prohibición explícita: sin población, muertes o `div%`, no hay aceptación |
| Publicar el coste | `Calibracion`: número de corridas, semillas, ticks y tiempo real |

Los seis patrones y sus tolerancias:

| Patrón | Escala | Tolerancia |
|---|---|---|
| `poblacion_final` | relativa | 15 % |
| `muertes` | absoluta | 1.0 |
| `pct_fuera_seed` | absoluta | 8 puntos |
| `pct_emergentes` | absoluta | 8 puntos |
| `div_pct` | absoluta | 8 puntos |
| `nodos_activos` | relativa | 20 % |

La distancia de cada patrón es `|valor − observado| / escala`; se cumple si es
≤ 1. La distancia conjunta es la **media** de las seis, no el máximo: ningún
patrón domina el veredicto por sí solo. Una candidata se acepta si cumple al
menos 3 de 6, la media no supera 1 y no se apoya únicamente en
`pct_fuera_seed`.

**La prohibición** (criterio 3): si `pct_fuera_seed` está dentro de tolerancia
pero población, muertes y `div%` están los tres fuera, la candidata se rechaza
con el motivo «el porcentaje final de nodos no previstos no puede ser el único
ajuste». Así, subir el porcentaje a costa de vaciar la población o disparar la
mortalidad no se celebra como un buen ajuste.

## 4. Lo que dicen los números

Corrida publicada: **2 semillas (1-2)**, F1 con 200 ticks por brazo, F2 con 120
ticks, backend `script`, **16 candidatas** y semilla de muestreo 2024. No es el
barrido oficial de las puertas (10 × 8000): es el alcance que cabe en la sesión
y se dice cuál es. **102 corridas, 20.2 s**.

```
N  | mov  | fam | distancia | cumplidos | aceptada | motivo
12 | 1.00 |   0 |     0.000 | 6/6        | True     | -
11 | 1.83 |   3 |     0.436 | 5/6        | True     | -
11 | 1.80 |   0 |     0.438 | 5/6        | True     | -
12 | 1.30 |   3 |     0.473 | 5/6        | True     | -
13 | 1.35 |   3 |     0.614 | 5/6        | True     | -
11 | 0.99 |   3 |     0.655 | 5/6        | True     | -
13 | 1.44 |   3 |     0.657 | 5/6        | True     | -
13 | 1.12 |   1 |     0.824 | 3/6        | True     | -
11 | 0.81 |   1 |     0.854 | 4/6        | True     | -
12 | 1.32 |   2 |     0.878 | 4/6        | True     | -
15 | 1.89 |   1 |     0.904 | 3/6        | True     | -
13 | 1.09 |   2 |     0.918 | 4/6        | True     | -
 9 | 1.59 |   1 |     0.972 | 4/6        | True     | -
 9 | 1.60 |   1 |     0.972 | 4/6        | True     | -
15 | 0.77 |   2 |     1.102 | 3/6        | False    | distancia conjunta 1.102 > 1.000
 8 | 1.96 |   2 |     1.206 | 3/6        | False    | distancia conjunta 1.206 > 1.000
```

Lectura:

- **La referencia se recupera**: la candidata nominal (N=12, movilidad=1.0,
  familias=0) sale con distancia 0.000 porque generó los datos. No es un
  hallazgo empírico: es el control de que la distancia y los patrones funcionan.
- **14 de 16 candidatas se aceptan** con este presupuesto y estas tolerancias.
  La aceptación es alta porque el prior está acotado a la escala del juego y la
  referencia es el centro del prior; no se presenta como una tasa de aceptación
  de ABC real.
- **Las dos rechazadas caen por distancia conjunta** (1.102 y 1.206): sus
  patrones no son absurdos uno a uno, pero la media de las seis desviaciones
  supera el umbral. Es el tipo de candidata que un ajuste de un solo número
  habría dejado pasar.
- **La trampa se demuestra en el test**, no en esta corrida: una candidata con
  `pct_fuera_seed` exacto pero población al 25 %, 30 muertes y `div%` 55 puntos
  por encima se rechaza aunque cumpla 3/6. El caso está en
  `tests/test_paper_de_visscher_2024.py`.

## 5. Lo que no se sostiene

- **No es ABC completo.** No hay posterior, ni muestreo secuencial (ABC-SMC),
  ni regresión, ni verificación predictiva. Es ABC por rechazo con un prior
  discreto y acotado, y así se publica en la nota del método. Llamarlo «ABC» a
  secas sería mentira.
- **La referencia es sintética.** No hay datos empíricos de una tribu
  paleolítica; los patrones observados los genera el propio motor en la
  configuración nominal. Sirve para demostrar el método y comprobar la puerta,
  no para calibrar el mundo real.
- **El prior es pequeño y discreto.** N entre 8 y 15, movilidad entre 0.5 y 2.0,
  familias entre 0 y 3. No se muestrea el espacio completo de `SimConfig` ni
  tasas internas que las puertas no aceptan.
- **El estadístico no es suficiente.** Los seis patrones son los que las puertas
  ya publican; el paper advierte que la suficiencia rara vez se garantiza
  (`L423-429`). La aceptación alta de esta corrida es un síntoma de un prior
  estrecho, no una prueba de suficiencia.
- **No se copian cifras del caso de estudio** (wolf-sheep-grass, número de
  agentes, rangos de la Tabla): lo que se adopta es la advertencia sobre las
  estadísticas resumen, no sus parámetros.

## 6. Nota para futuras features

La herramienta queda en el arnés y se puede repetir con más presupuesto sin
tocar código:

```bash
uv run python -m tribal report calibracion
uv run python -m tribal report calibracion --seeds 1-5 --candidatas 40 --ticks-f1 500 --ticks-f2 300
uv run python -m tribal report calibracion --json
```

Si una futura feature necesita inferencia de verdad —posterior, intervalos de
credibilidad, verificación predictiva—, el paso no es añadir esos nombres a
este módulo: es decidir antes qué datos observados existen y si los seis
patrones son suficientes para el parámetro que se quiere estimar. Mientras no
los haya, la referencia sintética y el rechazo son el método que el paper
respalda y el coste permite.
