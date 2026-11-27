# Pugh, Soros & Stanley (2016): novedad y calidad, dos ejes que no se funden

> Documento de veredicto. Nace de `PAPER-012` y del apartado 2 de
> `investigacion-bibliografica-tribal.md`: *quality-diversity* (QD) reporta a la
> vez **diversidad** —qué región del espacio de posibilidades ocupa una
> solución— y **calidad** —cómo de bien lo hace dentro de la suya—, y no las
> funde en una puntuación. Una cultura puede ser novedosa y no servir para
> nada, o útil y vieja. Fija qué parte de esa idea entra en el motor, qué se
> mide y qué **no** se puede afirmar. El estado de la copia y el veredicto
> también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/pugh-2016.md`, la conversión de la
copia descargada:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Quality Diversity: a new Frontier for evolutionary computation* | L5-6 |
| Autores | Justin K. Pugh, Lisa B. Soros y Kenneth O. Stanley | L8 |
| Año | 2016 (publicado el 12 de julio) | L2 |
| DOI | `10.3389/frobt.2016.00040` | L3 |

PDF: `docs/papers/pdf/pugh-2016.pdf`. Aquí sí aparece el DOI en la copia, así
que `manifest.json` verifica los cuatro campos.

## 2. Veredicto: encaja

El paper defiende que optimizar un único objetivo mezcla dos preguntas que no
son la misma: *¿esto es distinto de lo ya visto?* y *¿esto funciona?*. Su
propuesta es devolver un archivo de comportamientos diversos **con su calidad
medida por separado**, en vez de colapsarlo todo en una nota. Es exactamente la
regla que este proyecto necesitaba para el KPI de emergencia: novedad
estructural y efecto conductual son dimensiones distintas y se publican por
separado (`vault/01_PROYECTO/kpi-emergencia.md` §2).

Se adopta la **separación**, no los algoritmos: Tribu no copia MAP-Elites ni
novelty search con competición local, ni sus experimentos de laberintos.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Eje de diversidad | `tribal/culture/novedad.py`: huella de clústeres y aristas, `ArchivoNovedad` (PAPER-011) |
| Eje de calidad | `tribal/culture/efecto.py`: utilidad media aplicada por nodo, portadores vivos y su energía |
| Sin puntuación combinada | `resumen()` y `report culture` publican `novedad` y `efecto` como secciones hermanas |
| Calidad sin premio | el motor no lee la novedad ni la utilidad para subir saliencia ni para ordenar nodos |
| Fuente del efecto | `beneficios.perfil_de`/`utilidades` (catálogo y combinaciones), ya usado para consumir |
| Tradiciones aparte | su efecto es narrativo (saliencia), no un multiplicador de recursos: no entra en `efecto` |

`efecto.reporte` solo mira nodos **activos con efecto** y lo hace sobre lo que
ocurrió: la utilidad media realmente aplicada —que varía con la escasez y los
portadores, no es la tabla nominal— y la energía media de quienes saben la
habilidad al terminar. No calcula un índice: publica los valores por nodo y una
`atribucion` que avisa de que es **asociación, no atribución causal**.

## 4. Lo que dicen los números

`tests/test_paper_pugh_2016.py` construye grafos mínimos y prueba las dos
direcciones de la separación:

```
cultura útil (raedera, misma rama)   novedad frente al archivo: 0.0   efecto: raedera
cultura inútil (lasca, misma rama)   novedad frente al archivo: 0.0   efecto: {}
cultura vieja (raedera + lasca)      novedad: 0.0                    efecto: raedera
cultura novedosa (raedera + clúster) novedad: > 0.0                  efecto: raedera (idéntico)
```

Partida completa con semilla 42, 12 individuos, crisis y 1200 ticks:

```
nodos en el grafo: 33

novedad (estructural)
  formas distintas archivadas: 7
  distancia_min del último tick: 0.0
  aporta_estructura: false

efecto (conductual, por nodo)
  raedera            utilidad_media 1.0891  portadores 11  energia_media 68.13
  cuchillo_al_fuego  utilidad_media 1.0089  portadores  5  energia_media 57.86
  caceria_dirigida   utilidad_media 1.0076  portadores 14  energia_media 67.41
  turnos_de_vigilia  utilidad_media 0.9836  portadores 14  energia_media 67.41
  canto_ritual       utilidad_media 0.9673  portadores 11  energia_media 68.13
```

La novedad dice «7 formas en 33 nodos»; el efecto dice «cinco técnicas, con sus
portadores y su energía». Son dos lecturas distintas de la misma partida y
ninguna de las dos se convierte en juicio de valor. Un `utilidad_media` menor
que 1 no es «peor»: el canto ritual y los turnos de vigilia bajan el consumo
(tasa de sed y daño del depredador), así que su multiplicador menor es su
efecto.

## 5. Lo que no se sostiene

- No hay contrafactual ni réplicas: la energía de los portadores es una
  asociación observada, no el efecto causal de portar el nodo. Por eso el
  informe la etiqueta como tal y no la suma a la novedad.
- No se copian MAP-Elites, NSLC, sus *behavior characterizations* ni sus
  laberintos. La adaptación a un grafo cultural es nuestra, no validada por el
  paper.
- El eje de calidad mide el efecto **de diseño aplicado** (multiplicador de
  recursos modulado por escasez), no descendencia ni supervivencia atribuible
  por nodo: esa medida sigue pendiente (`kpi-emergencia.md` §5).

Por eso el veredicto es **encaja**: aporta la regla de separación que el
proyecto aplica, sin convertirse en una métrica de emergencia cultural.
