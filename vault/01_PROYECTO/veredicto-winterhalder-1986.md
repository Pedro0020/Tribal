# Winterhalder (1986): el reparto reduce la varianza del consumo, no da premio

> Documento de veredicto. Nace de `PAPER-008` y del apartado 5 de
> `investigacion-bibliografica-tribal.md`: en un entorno estocástico, agrupar y
> dividir las capturas reduce el riesgo de inanición sin que compartir rinda
> más al que da. Fija qué parte de esa lectura entra en el motor, qué se mide
> y qué **no** se puede afirmar. El estado de la copia y el veredicto también
> viven en `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/winterhalder-1986.md`, la conversión
de la copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Diet choice, risk, and food sharing in a stochastic environment* | L5 |
| Autor | Bruce Winterhalder | L17 |
| Año y revista | *Journal of Anthropological Archaeology* 5(4), 1986 | L11, L20 |
| Páginas | 369-392 | L39 |
| DOI | `10.1016/0278-4165(86)90017-6` | L23 |

PDF: `docs/papers/pdf/winterhalder-1986.pdf`. Se cita con esos campos; no se ha
usado ninguna cifra del paper que no esté también en la copia.

## 2. Veredicto: encaja

El paper define **riesgo** como la probabilidad de quedarse por debajo del
umbral de subsistencia, no como la media de energía (L1206 y siguientes). Su
resultado principal es que el reparto —agrupar las capturas de foragers
independientes y dividirlas— reduce esa probabilidad más que cambiar la dieta,
y que la reducción se consigue con **pocos participantes** (L88-93). La
condición es que las capturas sean independientes y variables: si todos tienen
el mismo día, no hay nada que repartir.

No hay bonificación al que comparte: la energía que uno cede es la que otro
recibe. Lo que cambia es la distribución del consumo per cápita, no su media.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Transferencia de excedente al que pasa hambre | `tribal/core/acciones.py`: `compartir`, `candidato_a_recibir` |
| Sin premio al dador | la energía sale de `dador.necesidades.energia` y entra en el receptor; la suma no cambia y `tribal/sim.py` no llama a `_premiar` para `compartir` |
| Riesgo compartido, no deuda contable | no hay libro de deudas: hoy recibe uno y mañana puede dar el que hoy recibió; el candidato se elige por necesidad actual |
| Varianza del consumo | `resumen()["reparto"]`: `consumo_varianza`, `consumo_cv`, `energia_varianza`, `energia_cv` |
| Muertes por inanición | `resumen()["reparto"]["muertes_inanicion"]`: salud a cero con energía o agua agotadas |
| Contraste con y sin mecanismo | `SimConfig(reparto=true)`: misma semilla, mismo mundo; por defecto viene apagado |

La política es deliberadamente conservadora: solo da quien tiene excedente
sobre 75 de energía, solo recibe quien está por debajo de 30, la ración es 10 y
hace falta distancia social (≤2 tiles). Así el dador nunca se queda al borde de
la inanición por dar, y el reparto mide reducción de varianza, no altruismo
suicida. `compartir` no es una práctica cultural: no avanza ninguna rama del
árbol ni tiene habilidad asociada.

## 4. Lo que dicen los números

### Escenario controlado (capturas independientes)

`tests/test_paper_winterhalder.py` genera una matriz de capturas con semilla
fija —ocho foragers, 1200 ticks, coste 15 por tick, captura 0 o 40 al 50 %— y
la usa **igual** en los dos brazos. La única diferencia es el reparto. Semilla
1:

```
sin reparto: media 17569.38  CV 0.00648  ticks con energía a cero 331
con reparto: media 17976.88  CV 0.00062  ticks con energía a cero   4
```

El CV del consumo cae unas diez veces y los ticks de riesgo un 98,8 %. La media
sube un 2,3 % **no por una bonificación**: sin reparto, la reserva llena
desperdicia captura en el tope de 100; el reparto la aprovecha mejor. La prueba
de que no hay premio es la conservación exacta de la energía en
`test_compartir_no_crea_energia_ni_bonificacion` y la ausencia de saliencia,
hitos y habilidades en el tick del motor.

### El motor completo (semilla 42 y diez semillas)

Con `reparto=true`, 12 individuos, 1200 ticks y los defaults, el reparto ocurre
pocas veces y la ventaja de supervivencia es pequeña. Diez semillas (1-10)
frente al mismo mundo con `reparto=false`:

```
muertes por inanición: 8 → 7
población final:      159 → 160
energía media:        62.54 → 63.25
eventos de reparto:   1 a 9 por partida
```

La población y la energía salen de promediar las diez corridas de
`run(1200, seed, headless=True, config=SimConfig(seed=seed, individuos=12,
reparto=...))` para `seed` 1-10, no de una corrida elegida. A 1200 ticks el
efecto es pequeño; **no es universal**: en el barrido de 8000 ticks el reparto
también mueve la calma (semilla 1: 18 → 36 vivos; semilla 3: 4 → 51).

El resultado se publica tal cual: en el mundo por defecto la ecología de Tribal
no tiene la varianza de capturas independientes que el modelo del paper
supone —la suerte de un individuo depende sobre todo de dónde está y qué sabe,
no de un sorteo diario—, así que el reparto apenas se activa y su ventaja no
domina la dinámica. La reducción de varianza se demuestra en el escenario
controlado, que es el supuesto del paper, no se presenta como un efecto grande
del ecosistema.

Por eso el mecanismo viene **apagado por defecto** (`reparto=false`). Con el
reparto encendido, el barrido de la puerta F1 (`medir_barrido((1, 2, 3, 4, 5),
ticks=8000, reparto=True)`, repetible con el nuevo parámetro) cambia el
**exceso crisis − calma**: de 0 en el baseline sin reparto (1 extinción en
calma y 1 en crisis) a +3 con reparto (0 en calma y 3 en crisis). Transferir
reservas en una carestía no crea comida y acelera el agotamiento del que
todavía tenía. El paper reparte **capturas**, no despensas, y su modelo asume
una media de ingreso por encima de la subsistencia. Sin esa premisa, encenderlo
por defecto empeora el régimen de crisis; se deja como mecanismo medible y
opt-in.

## 5. Lo que no se sostiene

No se copian los parámetros de su simulación (curvas de captura, número de
participantes, umbrales del modelo z-score) ni se presenta Tribal como réplica
de sus tasas. `compartir` es una regla mínima de conducta con umbrales del
motor, no una medición de generosidad humana. Tampoco se inventa un libro de
deudas: la reciprocidad es implícita y por necesidad, como el paper describe.

## 6. Nota para futuras features

Si se quiere que la ventaja aparezca también en el ecosistema completo, el
camino es añadir la premisa que aquí falta: **capturas independientes por
forager y por tick** (un sorteo de rendimiento en `comer`), no un reparto más
agresivo. Sin esa fuente de varianza, subir la frecuencia del reparto solo
empobrece al dador. Hasta entonces, `resumen()["reparto"]` deja la comparación
medida, el mecanismo viene apagado por defecto y el resultado pequeño se
publica en vez de maquillarse.
