# Lehman & Stanley (2011): novedad por distancia a un archivo, no por contar nodos

> Documento de veredicto. Nace de `PAPER-011` y del apartado 1 de
> `investigacion-bibliografica-tribal.md`: `novelty search` valora un estado por
> su distancia a los estados ya vistos, no por cuánto se acerca a un objetivo.
> Fija qué parte de esa idea entra en el motor, qué se mide y qué **no** se
> puede afirmar. El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/lehman-stanley-2011.md`, la conversión
de la copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Abandoning Objectives: Evolution Through the Search for Novelty Alone* | L12-15 |
| Autores | Joel Lehman y Kenneth O. Stanley | L18, L21 |
| Año | 2011 | L10, L37 |
| Revista y páginas | *Evolutionary Computation* 19(2): 189-223 | L96 |
| DOI | **no aparece en la copia** | — |

PDF: `docs/papers/pdf/lehman-stanley-2011.pdf`. La copia es el depósito
institucional STARS de la UCF, no la versión del editor: el DOI
`10.1162/EVCO_a_00025` consta en el documento de investigación, pero no se
puede verificar en la copia y por eso `manifest.json` lo deja en `false`.

## 2. Veredicto: encaja parcialmente

El paper define la novedad de un individuo como su **distancia conductual al
archivo de comportamientos anteriores** (L446 y siguientes). La consecuencia
metodológica es la que interesa: un estado no es nuevo por acumular piezas, sino
por ocupar una región distinta de la ya explorada. Añadir un nodo a una rama
que ya existe es «más de lo mismo»; abrir una rama o conectar dos ramas es
estructura nueva.

Eso se adopta como **medida**, no como algoritmo: Tribal no copia el bucle
evolutivo, ni los laberintos, ni el bipedismo del paper. La validación del paper
es en búsqueda evolutiva, no en evolución cultural humana, así que la métrica no
se presenta como validada para Tribal.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Archivo de estados anteriores | `tribal/culture/novedad.py`: `ArchivoNovedad` |
| Descriptor de estado | `novedad.descriptor(grafo)`: huella de clústeres y aristas entre clústeres |
| Distancia al archivo | `ArchivoNovedad.novedad(actual)`: Jaccard mínimo contra lo archivado |
| No contar piezas | un nodo de una rama existente no añade ninguna característica |
| Estructura nueva | clúster nuevo (`rama:<etiqueta>`) o arista entre ramas (`arista:A->B`) |
| Archivo acotado | `TOPE_ARCHIVO = 200`, FIFO; deduplica formas ya vistas |
| Persistencia | `Simulacion._contadores_a_json`: `novedad_archivo`, `novedad_ultima`, `novedad_aporta` |
| Consulta | `resumen()["novedad"]`: `distancia_min`, `aporta_estructura`, `archivo`, `estructura` |

El descriptor **reutiliza los clústeres que ya existen**: la `rama` de cada
nodo la fijó `tribal.culture.ramas.etiquetar` al nacer, con `EmbedderHashing`
(coseno entre textos y co-transmisión). No hay una fórmula de similitud nueva:
lo nuevo es la comparación de esas etiquetas contra un archivo, con Jaccard.

Solo cuentan los nodos **activos**. Una técnica apagada sale de la huella; si
vuelve y su forma sigue dentro de la ventana, el archivo la reconoce y no la
cuenta como novedad.

## 4. Lo que dicen los números

`tests/test_paper_lehman_stanley.py` construye un grafo base con lítica y fuego
y mide las dos direcciones del criterio:

```
base (rama:litica, rama:fuego)                  novedad frente al archivo: 0.0
+ lasca (litica, cuelga de guijarro)            novedad: 0.0   (misma huella)
+ ritual_nuevo (cluster nuevo)                  novedad: 0.3333
+ puente (litica que cuelga de fuego)           novedad: 0.3333 (arista entre ramas)
```

Partida completa con semilla 42, 12 individuos, crisis y 1200 ticks:

```
nodos en el grafo: 33
formas distintas archivadas: 7
distancia_min del último tick: 0.0
aporta_estructura: false
```

Es el resultado que el paper obliga a mirar: el grafo crece de 0 a 33 nodos,
pero solo pasa por **7 formas estructurales**; el resto de ticks añaden nodos
a clústeres que ya existían. El último tick no aporta estructura nueva y se
publica así, sin convertir la cifra en un juicio de calidad.

El archivo está acotado a 200 formas y descarta la más antigua al desbordar.
Es una ventana declarada: una forma que se cayó del archivo puede volver a
contar como novedad; mientras siga dentro, no.

## 5. Lo que no se sostiene

No se copian el algoritmo genético, los experimentos ni los parámetros del
paper. Tampoco se afirma que la huella de clústeres sea una medida de
emergencia cultural: mide **forma del grafo**, no comportamiento, retención ni
efecto conductual (`vault/01_PROYECTO/kpi-emergencia.md`). No hay comparador
nulo de grafos ni grafo del seed persistido como referencia; lo que hay es un
archivo de formas de la propia partida.

Por eso el veredicto es **encaja parcialmente**: la idea de archivo y distancia
se implementa y se prueba, pero la métrica es una adaptación nuestra a los
clústeres de Tribal, no una validación del paper sobre cultura.
