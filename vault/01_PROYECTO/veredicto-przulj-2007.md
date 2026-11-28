# Pržulj (2007): graphlets tipados contra un nulo de grados

> Documento de veredicto. Nace de `PAPER-014` y del apartado 1 de
> `investigacion-bibliografica-tribal.md`: comparar redes por la distribución de
> subgrafos pequeños (graphlets) en vez de por una foto global. Fija qué parte
> de esa idea entra en el motor, qué se mide y qué **no** se puede afirmar. El
> estado de la copia y el veredicto también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/przulj-2007.md`, la conversión de la
copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Biological Network Comparison Using Graphlet Degree Distribution* | L7-9 |
| Autora | Nataša Pržulj | L10 |
| Año | **no aparece en la copia** | — |
| DOI | **no aparece en la copia** | — |

PDF: `docs/papers/pdf/przulj-2007.pdf`. La copia es el preprint de arXiv
(`0901.4589`, L5), no la versión del editor: el año 2007 y el DOI
`10.1093/bioinformatics/btl301` constan en el documento de investigación, pero
no se pueden verificar en la copia y por eso `manifest.json` los deja en
`false`. Título y autora sí se leen en la copia y quedan en `true`.

## 2. Veredicto: encaja parcialmente

El paper propone una medida concreta: contar los **subgrafos conexos inducidos
de 2 a 5 nodos** (graphlets) que toca cada nodo y comparar sus distribuciones,
en lugar de resumir la red con un puñado de estadísticos globales. La idea que
se adopta es la de medir la **vecindad pequeña** y comparar su forma; no se
copia su implementación completa.

La adaptación es explícita porque el grafo de cultura tiene dos tipos que el
paper no tiene:

- **tipo de nodo**: el clúster (`Nodo.rama`) que fijó `ramas.etiquetar` al
  nacer el nodo, no una categoría recalculada al consultar;
- **tipo de arista**: interna al clúster (`=`) o entre clústeres (`x`).

Dos caminos de tres nodos son el mismo motivo solo si sus nodos y sus aristas
tienen los mismos tipos. Las aristas se tratan como no dirigidas para la forma;
la dirección de prerrequisito se conserva en el `Grafo`, pero el motivo tipado
mira si la relación cruza o no de clúster.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Graphlets de 2-5 nodos | `tribal/culture/graphlets.py`: `motivos` |
| Distribución normalizada | `distribucion`: cuenta / `C(N, k)` |
| Tipos de nodo y arista | firma canónica con clúster y `=`/`x` |
| Árbol inicial de referencia | `_estructura_inicial`: el catálogo `arbol.ARBOL` |
| Grafo nulo | `nulo`: intercambio de aristas con grados de entrada/salida conservados |
| Semilla y réplicas | `REPLICAS_NULO = 20`, `SEMILLA_NULO = 42` |
| Publicación | `report culture --json` → `graphlets` |
| Banda de decisión | `z_loo`, `rango_loo`, `fuera_banda`: leave-one-out de 21 grafos |
| Coste | memoizado por estructura; `MAX_MOTIVOS = 20_000` |
| Persistencia | no añade estado: se calcula del grafo, no se guarda |

El **árbol inicial** es el catálogo completo de `arbol.ARBOL` (23 nodos), no el
seed de cuatro raíces: cuatro nodos sin aristas no permiten hablar de motivos
de 2-5. El seed persistido (`mundo.nodos_semilla`) sigue siendo la referencia
del KPI, pero aquí la pregunta es otra: cuánto de la forma final ya estaba en
el catálogo.

El **nulo** conserva tamaño, tipos de nodo y grados de entrada/salida. Se genera
con intercambios `a→b`, `c→d` por `a→d`, `c→b`, rechazando self-loops y aristas
repetidas. Así se descuenta que el grafo final tenga más nodos: si la forma real
no se separa del nulo, lo que se mide lo explican los grados. **No conserva** la
proporción de aristas internas/cruzadas: el real de la corrida 42/1200 tiene 28
internas y 7 cruzadas, y el nulo mezcla ambos tipos. Parte de la separación
tipada viene de ahí; se declara como límite, no se presenta como estructura
pura.

## 4. Lo que dicen los números

`tests/test_paper_przulj_2007.py` fija las dos direcciones: un ciclo de cuatro
nodos y dos aristas sueltas tienen los mismos nodos y distribuciones distintas;
cambiar el clúster de un nodo o convertir una arista interna en cruzada cambia
la firma; el nulo conserva grados y tipos, y no reproduce la media real. También
fija la normalización exacta (camino de 4 nodos, k=3 → 0.5; camino de 6, k=3 →
0.2) y las cifras de la corrida publicada.

Partida con semilla 42, 12 individuos, crisis y 1200 ticks (CLI por defecto,
`report culture --json --ticks 1200 --seed 42 --crisis`):

```
nodos: 33    aristas: 35    acotado: false
tamaño 2: posibles 528      conectados 35    tipos 9
tamaño 3: posibles 5456     conectados 50    tipos 17
tamaño 4: posibles 40920    conectados 77    tipos 33
tamaño 5: posibles 237336   conectados 110   tipos 54

distancia al árbol inicial: 0.023798 / 0.006924 / 0.002426 / 0.000759
distancia al nulo:          0.082576 / 0.014819 / 0.003793 / 0.001109
z máxima por motivo:        5.2389   / 36.4771  / 27.3005  / 27.3005
motivos con |z| > 2:        9        / 8        / 13       / 12
banda LOO (z):              9.0500   / 6.7071   / 3.0131   / -0.6484
rango LOO (de 21):          1        / 1        / 2        / 13
fuera de la banda:          sí       / sí       / sí       / no
```

La lectura **no** se hace con `d(real, media)` frente a `d(real, réplica)`: por
convexidad ese estadístico queda siempre en la parte baja y no puede detectar
separación. Se usa una banda **leave-one-out**: para cada uno de los 21 grafos
(20 nulos + real) se mide su distancia a la media de los otros 20 y se compara
con las distancias de esos otros a la misma media. Con eso el real queda fuera
en k=2 (z=9.05), k=3 (6.71) y k=4 (3.01, segundo más extremo de 21); en k=5
queda dentro (-0.65). Es decir: la estructura tipada sí se separa de los grados
en los tamaños pequeños y medios, y no en los quíntuplos.

La **z máxima por motivo** no es estable entre semillas, así que no se usa como
única prueba. Semillas 1-10, 1200 ticks, crisis:

| semilla | k=2 | k=3 | k=4 | k=5 |
|---|---|---|---|---|
| 1 | 6.3246 | 18.1238 | 27.3005 | 18.1238 |
| 2 | 6.1926 | 24.8261 | 45.6537 | 41.0654 |
| 3 | 7.6012 | 14.6206 | 20.4180 | 41.0654 |
| 4 | 8.0741 | 22.7122 | 13.0000 | 29.6667 |
| 5 | 6.7155 | 18.1238 | 19.6667 | 19.6667 |
| 6 | 5.2389 | 36.4771 | 27.3005 | 27.3005 |
| 7 | 5.8525 | 31.8888 | 19.6667 | 19.6667 |
| 8 | 6.3246 | 19.2178 | 13.5355 | 18.1238 |
| 9 | 6.6522 | 22.7122 | 27.3005 | 27.3005 |
| 10 | 6.6522 | 22.7122 | 27.3005 | 27.3005 |

Rango observado: k=2 5.2389–8.0741; k=3 14.6206–36.4771; k=4 13.0–45.6537;
k=5 18.1238–41.0654. La banda LOO es mucho más estable: k=2 6.76–12.12, k=3
6.11–9.06, k=4 1.30–3.06 y k=5 siempre negativa; el real queda fuera en k=2 y
k=3 en las diez semillas, en k=4 en 7 de 10 y en k=5 en ninguna.

La distancia al árbol inicial es pequeña: la mayor parte de la forma final ya
está en el catálogo, y lo que añaden los 1200 ticks mueve la distribución poco
en términos absolutos. Se publica tal cual, sin convertir la cifra en un juicio
de calidad.

## 5. Lo que no se sostiene

No se implementan las **73 órbitas de automorfismo** del *graphlet degree
distribution* ni la medida de acuerdo entre redes del paper. La firma canónica
es una adaptación a los dos tipos de Tribal y la normalización es `C(N, k)`, no
la distribución de grados de graphlet completa. Tampoco se copia el modelo nulo
del paper: el de aquí es un intercambio de aristas diseñado para esta pregunta,
y no conserva la proporción interna/cruzada.

La medida es del motor, no una validación en redes biológicas. Con 20 réplicas
y grafos de decenas de nodos, una z alta en un motivo puede ser inestable; por
eso se publican la banda LOO, el rango, la distancia global y el aviso de
truncado (`truncado`) cuando la enumeración se acota. El coste de un informe de
33 nodos es ~1.8 s la primera vez y queda memoizado por estructura; el tope
`MAX_MOTIVOS = 20.000` acota el peor caso de k=5. El veredicto es **encaja
parcialmente**: la idea de comparar vecindades pequeñas se implementa y se
prueba, pero la métrica es una adaptación nuestra.
