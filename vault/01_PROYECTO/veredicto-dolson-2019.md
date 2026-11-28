# Dolson, Vostinar, Wiser & Ofria (2019): trayectorias para saber si la cultura se estanca

> Documento de veredicto. Nace de `PAPER-013` y del apartado 1 de
> `investigacion-bibliografica-tribal.md`. MODES no pregunta cuánta cultura hay,
> sino si el sistema **sigue produciendo** cultura distinta. Fija qué parte de
> esa idea entra en el motor, qué se mide y qué **no** se puede afirmar. El
> estado de la copia y el veredicto también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

La copia anterior (`descartados/dolson-2019.pdf`) era otro paper: «Multi-
Granularity Representations of Dialog» (Mehri & Eskenazi, arXiv:1908.09890).
Se sustituyó por el manuscrito aceptado (`pdf/dolson-2019-modes.pdf`, NSF PAR
10104628, 817 101 bytes) y se leyó la conversión
`docs/papers/md/dolson-2019.md`:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *The MODES Toolbox: Measurements of Open-Ended Dynamics in Evolving Systems* | L1-6; también en los metadatos del PDF |
| Autores | Emily L. Dolson, Anya E. Vostinar, Michael J. Wiser y Charles Ofria | L1-54 |
| Año | 2019 | L64-65 |
| Revista y páginas | *Artificial Life* 25: 50-73 | L64-65 |
| DOI | `10.1162/artl_a_00280` | L65 |

La copia equivocada **no se borra**: sigue en `descartados/` con su motivo, tal
como exige la regla de `docs/papers/README.md`. Aquí el DOI sí aparece en la
copia, así que los cuatro campos quedan verificados.

## 2. Veredicto: encaja

MODES propone cuatro medidas —cambio, novedad, complejidad y potencial
ecológico— y, sobre todo, una forma de mirarlas: como **series temporales**. La
tesis operativa es que un sistema cerrado agota pronto lo que sabe producir, y
que una foto del estado final no lo delata porque el tamaño acumulado sigue
creciendo mientras la producción de formas nuevas se apaga. Esa es exactamente
la pregunta que faltaba: `novedad.py` (PAPER-011) mide el tick, `efecto.py`
(PAPER-012) mide la calidad, pero ninguno decía si el sistema **dejó de
producir** hace 300 ticks.

Se adopta la **forma de medir**, no las métricas literales: Tribal no copia la
actividad evolutiva de componentes, ni la entropía sobre genomas, ni los
*shadow runs*. La adaptación vive en `tribal/culture/trayectoria.py`.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Medir series, no fotos | `Trayectoria`: una muestra cada 10 ticks, tope de 300 (FIFO) |
| Novedad | `novedad.novedad(descriptor)` del tick, la misma medida de PAPER-011 |
| Complejidad | `len(novedad.descriptor(grafo))`: clústeres ocupados + aristas entre clústeres |
| Potencial ecológico | `trayectoria.potencial_ecologico`: clústeres con un nodo con efecto y un portador vivo |
| Producción de patrones no redundantes | `contar(registrar(...))`: formas distintas que entraron en el archivo, la primera incluida |
| ¿Se estanca? | pendiente del acumulado en la última ventana, por 100 ticks |
| Persistencia | `Simulacion._contadores_a_json`: serie y acumulado viajan con la partida |
| Consulta | `resumen()["trayectoria"]` y `report culture` |

Decisiones que el paper no fija y se tomaron aquí:

- **Complejidad = tamaño de la huella.** Se elige la huella de clústeres y
  aristas, no el número de nodos, para que un nodo redundante no cuente como
  cultura más compleja. Es la misma granularidad que usa la novedad, así que las
  dos series no pueden contar cosas distintas.
- **Potencial ecológico = nichos con portador vivo.** No se asigna cada parche
  de recurso a una rama: el motor no tiene esa correspondencia y crearla sería
  inventarla. Se mide lo que sí existe: clústeres con una técnica con efecto
  cuyo portador sigue vivo. Una técnica que nadie sabe no ocupa nicho.
- **Pendiente sobre el acumulado.** La novedad por tick vale 0 casi siempre
  —solo cambia cuando cambia la forma—, así que su media no distingue «dejó de
  producir» de «produce poco». El acumulado de patrones no redundantes sí: su
  pendiente en la última ventana es 0 si no hay formas nuevas y positiva si las
  hay. `cambio` compara esa pendiente con la primera ventana para ver el
  enfriamiento.

## 4. Lo que dicen los números

`tests/test_paper_dolson_2019.py` construye las dos direcciones con una serie
sintética de 400 ticks:

```
estancado (formas solo en los ticks 1-100)   primera 90/100   última 0/100   pendiente 0.0   estanca
produciendo (una forma por tick)             primera 100/100  última 100/100 pendiente 100.0 crece
```

Partida completa con semilla 42, 12 individuos y crisis durante 1200 ticks:

```
nodos en el grafo: 33   aristas: 35

trayectoria
  muestras: 120   intervalo 10   tope 300   ventana 100
  estructuras no redundantes: 7
  primera ventana (10-110):   4 estructuras  →  4.0 por 100 ticks
  última ventana (1100-1200): 0 estructuras  →  0.0 por 100 ticks
  pendiente 0.0   cambio -4.0   veredicto estanca
  complejidad 3 → 9   potencial ecológico 0 → 3
```

El resultado es el que el paper obliga a mirar: la tribu produce sus **7 formas
distintas en los primeros ~50 ticks** y después pasa 1 150 ticks añadiendo
nodos a clústeres que ya existían. La complejidad y los nichos suben (3 → 9 y
0 → 3) porque la cultura se **agranda**, pero la producción de formas nuevas se
apaga. Es exactamente la diferencia entre tamaño y dinamismo que separa una foto
de una trayectoria, y no se convierte en juicio de calidad: `estanca` describe
la producción de estructura, no el valor de lo producido.

## 5. Lo que no se sostiene

- Las métricas de MODES no se copian literalmente. `change`, la entropía de
  componentes y los *shadow runs* necesitan componentes comparables entre sí
  (genomas, alelos), y el grafo cultural de Tribal no los tiene: sus nodos son
  técnicas, no variantes de un mismo genoma.
- La pendiente mide **forma del grafo**, no emergencia cultural: una cultura
  puede estancarse en formas y seguir cambiando en conducta, y al revés.
- La ventana es corta (100 ticks) y el tope de muestras también (300): en
  partidas de más de 3 000 ticks el análisis mira solo la cola. La serie
  completa no se conserva, y el contador acumulado sí.
- No hay comparador nulo ni corrida sombra: que la pendiente sea 0 significa
  «no produjo formas nuevas en la ventana», no «no podría producirlas».

Por eso el veredicto es **encaja**: aporta la pregunta y la forma de responderla
—serie, pendiente y veredicto—, sabiendo que la adaptación mide la forma del
grafo de Tribal y no la apertura evolutiva del paper.
