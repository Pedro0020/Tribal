# Garg, Padilla-Iglesias, Restrepo Ochoa y Knight (2021): la red, no solo el censo

> Documento de veredicto. Nace de `PAPER-004` y del apartado 5 de
> `investigacion-bibliografica-tribal.md`: la movilidad y la heterogeneidad
> ambiental cambian la **red de interacción** por la que se difunde la
> información. El paper mide esa red; Tribal hasta ahora solo publicaba
> población. Aquí queda qué se adopta, qué números salen y qué **no** se
> traslada. El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/garg-2021.md`, la conversión de la
copia descargada, no en una ficha externa:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Hunter-gatherer foraging networks promote information transmission* | L20-21 |
| Autores | Ketika Garg, Cecilia Padilla-Iglesias, Nicolás Restrepo Ochoa y V. Bleu Knight | L23-27 |
| Año | 2021; versión posteada el 6 de octubre de 2021 | L9, L36 |
| DOI de la copia | `10.1101/2021.04.29.442031` (bioRxiv) | L5 |

**Aviso de copia:** el PDF es el **preprint de bioRxiv**, no la versión
publicada en *Royal Society Open Science*. El DOI de la versión publicada
(`10.1098/rsos.211324`, el que figura en el manifiesto y en el documento de
investigación) **no aparece en la copia**, así que no se da por verificado:
en el manifiesto queda `doi: false` y se registra el DOI del preprint. Título,
autores y año sí están en la copia y se citan con su línea.

## 2. Veredicto: encaja parcialmente

El paper hace tres cosas que a Tribal le sirven:

- mide la **red de interacción** que emerge cuando los grupos coinciden al
  moverse, no solo el número de individuos;
- separa el efecto de la **movilidad** (radios y mudanzas residenciales) del
  de la **heterogeneidad** de recursos;
- muestra que, con heterogeneidad y movilidad intermedias, la red gana
  eficiencia global y local y la difusión de información mejora (L105-108).

Se adopta la **medida**, no el modelo. El modelo de referencia es
*central-place foraging* con familias nucleares y 50.000 parcelas; Tribal no
tiene ni esa unidad ni ese paisaje.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Arista = dos unidades que coinciden (L432-433) | Pareja de individuos a `DISTANCIA_SOCIAL` al final del tick |
| Densidad de la red | `resumen()["red"]["densidad"]` = media por tick de aristas / parejas posibles |
| Cobertura de la red completa | `resumen()["red"]["densidad_global"]` = aristas distintas / pares posibles entre todos los que vivieron |
| Movilidad | `resumen()["red"]` junto a `migraciones`; los tests comparan `migracion=true/false` |
| Heterogeneidad ambiental | `resumen()["red"]["heterogeneidad"]` = coeficiente de variación de la abundancia de los parches |
| Escala del grupo | `resumen()["red"]["nodos"]`, `poblacion_media`, `aristas_por_individuo` |

La red se mide sobre las posiciones ya resueltas del tick, después de decidir
y de reproducir; no se simula un grafo aparte. Una arista se cuenta una vez
aunque la pareja coincida en muchos ticks; `contactos` acumula las
coincidencias (pareja-tick) y `densidad` es la media del tick, de modo que el
tamaño del grupo no fabrica densidad. Si nunca hubo dos vivos, `densidad` es
`null`: sin denominador no se publica `0.0`.

## 4. Escalas del modelo de referencia y por qué no se copian

El paper no simula doce personas: simula unidades familiares en un paisaje
grande.

| Escala | Modelo de referencia | Tribal |
|---|---|---|
| Población | 50, 100 y 200 unidades familiares (L437-438): 200-250, ~500 y ~1000 individuos (L440, L442, L479) | 12 individuos (`SimConfig.individuos=12`) |
| Unidad | Familia nuclear monógama, 4-5 personas (L413-415, L1292-1293) | Individuo |
| Entorno | 50.000 parcelas continuas (L308) | Rejilla de 60x34 tiles |
| Repeticiones | 50 por combinación (L482); primeros 100 ticks (L486) | Una partida determinista por semilla |

No se copian porque **no son la misma cosa**: una unidad familiar no es un
individuo, 50.000 parcelas no son 2.040 tiles y una densidad de 50 familias en
un paisaje continuo no se convierte en la densidad de 12 individuos en una
rejilla. Tampoco se copian los radios `r` ni el resultado de que la movilidad
**intermedia** maximiza la eficiencia: en Tribal eso se mide, no se impone.

## 5. Qué se puede afirmar con la medida

Con semilla 42, 12 individuos y 1200 ticks, los regímenes dejan:

| Régimen | Población final | Migraciones | Aristas | Densidad por tick | Densidad global | Heterogeneidad |
|---|---|---|---|---|---|---|
| Calma | 19 | 0 | 81 | 0.1839 | 0.4737 | 0.1969 |
| Espacial, movilidad | 20 | 3 | 61 | 0.1006 | 0.2641 | 0.1375 |
| Espacial, sin movilidad | 19 | 0 | 48 | 0.0990 | 0.2286 | 0.1629 |
| Temporal, parches fijos | 17 | 0 | 43 | 0.0826 | 0.3162 | 0.5182 |

Lectura honesta:

- **La movilidad cambia la red, no solo el censo.** Con migración hay más
  aristas (61 frente a 48) y más cobertura global (0.2641 frente a 0.2286) que
  con los mismos parches quietos. La densidad media por tick apenas se mueve
  (0.1006 frente a 0.0990): en Tribal, con 12 individuos, la coincidencia
  media no la explica la migración, pero la conectividad acumulada sí.
- **La heterogeneidad medida no es la del paper.** Los parches fijos y
  mermados por la crisis temporal quedan más dispares (CV 0.5182) que los que
  se reubican llenos (0.1375). El número se publica; no se usa como umbral.
- **La densidad no es un sinónimo de población.** En calma hay 81 aristas y
  19 nodos; en espacial con movilidad, 61 aristas y 22 nodos. Más gente no
  garantiza más red.

Lo que **no** se puede afirmar: que Tribal reproduzca el experimento de Garg
et al., ni que estos números sean una medición de redes humanas. Son la traza
del mecanismo en el motor, reproducible con la semilla.

Tests: `tests/test_red_garg.py`.
