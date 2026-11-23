# Morgan, Suchow & Griffiths (2022): la conformidad puede agravar el descenso

> Documento de veredicto. Nace de `PAPER-007` y del apartado 3 de
> `investigacion-bibliografica-tribal.md`: la conformidad no es gratis bajo
> cambio temporal. El paper mide cómo la transmisión conformista —adoptar lo
> que hace la mayoría— bloquea los rasgos raros y puede **agravar** el descenso
> de aptitud cuando el entorno cambia. Fija qué parte de esa lectura entra en
> el motor, qué se mide y qué **no** se puede afirmar. El estado de la copia y
> el veredicto también viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/morgan-2022.md`, la conversión de la
copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *The experimental evolution of human culture: flexibility, fidelity and environmental instability* | L1-5 |
| Autores | Thomas J. H. Morgan, Jordan W. Suchow y Thomas L. Griffiths | L7-8 |
| Año y revista | *Proc. R. Soc. B* 289: 20221614 (2022) | L16, L22-23 |
| DOI | `10.1098/rspb.2022.1614` | L25 |

PDF: `docs/papers/pdf/morgan-2022.pdf`. Se cita con esos cuatro campos; no se
ha usado ninguna cifra del paper que no esté también en la copia.

## 2. Veredicto: encaja

El paper separa tres cosas que Tribal hasta ahora podía confundir:

- **copia social**: la transmisión conformista adopta lo mayoritario; por eso
  bloquea la difusión de rasgos raros, que necesariamente empiezan en baja
  frecuencia (L126-131);
- **experimentación individual**: la innovación propia es la alternativa a
  copiar, y el paper mide su frecuencia y su efecto;
- **cambio ambiental**: en su experimento el entorno cambia de estado y la
  información social de antes deja de ser cierta (L309-338).

Su resultado principal es que la conformidad puede **exacerbar** el efecto de
aptitud del cambio ambiental (L44-46): no basta con que exista aprendizaje
social; si copia información obsoleta, el descenso se agrava.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Copia por frecuencia del grupo, no por prestigio | `tribal/agents/instinto._referente_mayoritario` |
| Copia social medida aparte | `resumen()["conformidad"]["copia_social"]`: `eventos`, `utiles`, `obsoletas` |
| Experimentación individual medida aparte | `resumen()["conformidad"]["experimentacion_individual"]`: `intentos`, `exploraciones`, `descubrimientos`, `total` |
| Cambio ambiental medido aparte | `resumen()["conformidad"]["cambio_ambiental"]`: `temporal`, `espacial`, `ticks_temporal`, `ticks_espacial`, `migraciones` |
| Comparación entre copia obsoleta y experimentación | `resumen()["conformidad"]["obsoletas_no_superan_experimentacion"]` (`null` si no hubo ninguna de las dos) |

La conformidad es mínima y explícita: los vecinos se agrupan por el parche que
recuerdan y se copia el grupo mayoritario. Si hay memorias todavía fiables, la
mayoría se calcula solo entre ellas; si ninguna lo es, se recurre al conjunto
completo. Dentro del grupo mayoritario se copia al que más energía tiene, pero
eso es desempate del demostrador, no la regla: **la frecuencia manda sobre el
prestigio**. Si ninguna memoria es estrictamente mayoritaria, se conserva el
criterio anterior para no convertir un empate en una elección arbitraria.

## 4. Lo que dicen los números (semilla 42)

Corrida temporal de 1200 ticks, 12 individuos, `crisis_temporal=true` y
`crisis_espacial=false` (`tests/test_conformidad_morgan.py`):

```
copia_social:              eventos 0, utiles 0, obsoletas 0
experimentacion_individual: intentos 16, exploraciones 0, descubrimientos 5, total 16
cambio_ambiental:           temporal true, ticks_temporal 1200, espacial false
obsoletas_no_superan_experimentacion: true
```

Sin cambio espacial el parche recordado no migra y el conformista no copia
memoria ajena: la información obsoleta es 0 y no supera a la experimentación.

El **bloqueo conformista** se demuestra en el escenario controlado del mismo
test: cuatro conformistas recuerdan un parche que la sequía temporal ha dejado
vacío y un divergente busca por su cuenta un parche con comida. Tras un tick:

```
copia_social:              eventos 4, utiles 0, obsoletas 4
experimentacion_individual: intentos 0, exploraciones 1, descubrimientos 0, total 1
obsoletas_no_superan_experimentacion: false
```

La copia social obsoleta (4) supera a la experimentación individual (1): ésa es
la lectura del paper —la conformidad agrava el descenso— y se publica como tal,
sin forzar el resultado contrario.

## 5. Lo que no se sostiene

No se copian los parámetros del experimento (4800 participantes, cinco
condiciones, entorno azul/amarillo) ni se presenta Tribal como una réplica de
sus tasas. La conformidad implementada es una regla mínima de conducta, no una
medición de psicología humana. El resultado del escenario controlado es del
motor de Tribal; lo que aporta el paper es el criterio para separar las tres
medidas y la predicción de que copiar lo obsoleto puede pesar más que probar.

## 6. Nota para CONFORMIDAD

La feature `CONFORMIDAD` del backlog puede apoyarse en esto: ya existe la copia
por frecuencia del grupo, su medida separada en `resumen()["conformidad"]` y un
test que fija el bloqueo bajo cambio temporal. Lo que queda para esa feature es
extender la conformidad a los rasgos culturales (no solo a la memoria de
parches) y medir la difusión de una innovación bloqueada.
