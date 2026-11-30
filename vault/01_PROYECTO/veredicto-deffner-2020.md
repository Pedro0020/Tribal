# Deffner, Kleinow & McElreath (2020): crisis espacial y crisis temporal

> Documento de veredicto. Nace de `PAPER-003` y del apartado 3 de
> `investigacion-bibliografica-tribal.md`: no toda crisis es igual. El paper
> separa el cambio **temporal** del entorno —lo que conviene cambia en el
> sitio— del **espacial** —lo que conviene está en otro lugar y hay que
> migrar— y mide cuándo se recurre a información social. Fija qué parte de esa
> lectura entra en el motor, qué se mide con ella y qué **no** se puede afirmar.
> El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/deffner-2020.md`, la conversión de la
copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Dynamic social learning in temporally and spatially variable environments* | L32-34 |
| Autores | Dominik Deffner, Vivien Kleinow y Richard McElreath (Max Planck Institute for Evolutionary Anthropology) | L36 |
| Año y revista | *R. Soc. Open Sci.* 7: 200734 (2020); recibido 28-04-2020, aceptado 09-11-2020 | L5-8, L11-12 |
| DOI | `10.1098/rsos.200734` | L9 |

PDF: `docs/papers/pdf/deffner-2020.pdf`. Se cita con esos cuatro campos; no se
ha usado ninguna cifra del paper que no esté también en la copia.

## 2. Veredicto: encaja

El paper distingue dos formas de cambio ambiental y mide la conducta social en
cada una:

- en el cambio **espacial** (migración), los participantes recurren
  inicialmente con fuerza a la información social de los residentes y la
  conformidad es alta al principio de la transición;
- en el cambio **temporal**, lo aprendido puede quedar desfasado: la
  información social no es automáticamente mejor que experimentar.

Para Tribal la lectura es doble: **hay que separar las dos crisis en el motor**
y **medir la calidad de la copia**, no suponerla. La regla «crisis = más
divergencia» no se sostiene con este paper y aquí no se impone.

## 3. Cómo encaja en el motor

| Concepto del paper | Dónde vive en Tribal |
|---|---|
| Crisis temporal: el sitio cambia | `SimConfig.crisis_temporal` (capacidad y regeneración) |
| Crisis espacial: los recursos se mueven | `SimConfig.crisis_espacial` + `recursos.migrar` |
| Medida separada de cada eje | `resumen()["crisis"]`: `ticks_temporal`, `ticks_espacial`, `migraciones` |
| Experiencia local del demostrador | `Individuo.experiencia_local` (ticks con el parche a la vista o usado) |
| Fiabilidad de la información social | `Individuo.copias_sociales` / `copias_utiles`; `resumen()["social"]["fiabilidad"]` (`null` si no hubo copias) |
| Uso social después de migrar | `resumen()["social"]["tasa_tras_migracion"]` frente a `tasa_fuera_migracion` (`null` sin ticks en ese régimen) |

Con `crisis=True` los dos ejes están activos (comportamiento anterior); los
tests los encienden por separado con `crisis_temporal` y `crisis_espacial`.
`migracion=false` sigue apagando la reubicación en todos los casos.

La copia social no se anota por decreto: `instinto._copiar_memoria` suma una
copia y la cuenta como útil solo si el parche del demostrador no había migrado
y todavía tenía comida. `_recordar` acumula la experiencia local del sitio —un
tick con el parche a la vista o usado— y la reinicia al cambiar de parche.
Copiar no es haber visitado: el receptor empieza con experiencia local 0 y
conserva la del demostrador como dato.

Sin copias no hay denominador: `resumen()["social"]["fiabilidad"]` y
`experiencia_media_demostrador` salen `null` (no disponible), no `0.0`. Lo mismo
para `tasa_tras_migracion` cuando la partida no tiene ticks tras una migración.

## 4. Lo que el paper no sostiene en Tribal

- **No se copian sus parámetros ni sus niveles de conformidad.** Son de su
  experimento y sus modelos; aquí la fiabilidad es la del motor, no una
  observación de los participantes.
- **No se traslada la regla «crisis = más divergentes».** La proporción se mide
  y se publica; el test no exige que suba.
- **La experiencia local cuenta ticks, no llegadas.** `experiencia_local` sube
  cada tick que el parche recordado está a la vista o se usa, no una vez por
  visita. Un demostrador con muchos ticks puede estar equivocado si el parche
  migró después de su última vez.
- **No se mide la conformidad como sesgo de frecuencia.** Tribal cuenta copias
  de memoria ajena, no «copiar a la mayoría»; la conformidad inicial del paper
  se aproxima con esa tasa, no se replica su diseño experimental.
  *Actualizado 2026-11-30 (CONFORMIDAD):* desde esta fecha **sí** se mide la
  fuerza de la mayoría en el momento de copiar
  (`resumen()["conformidad"]["fuerza_mayoria"]`), pero sigue sin replicarse el
  diseño experimental del paper: es la traza del mecanismo, no una medición de
  participantes humanos.

## 5. Qué se puede afirmar con la medida

Con semilla 42, 12 individuos y 1200 ticks (`ticks_migracion=600`), la misma
partida en los cuatro regímenes deja:

| Régimen | Migraciones | Copias | Fiabilidad | Experiencia media | Divergentes | S |
|---|---|---|---|---|---|---|
| Calma | 0 | 0 | — | — | 3/19 | +0.0158 |
| Temporal | 0 | 0 | — | — | 3/17 | +0.0003 |
| Espacial | 3 | 4 | 0.750 | 208.00 | 5/20 | +0.0142 |
| Ambas | 6 | 135 | 0.104 | 37.23 | 5/18 | +0.0213 |

`—` es `null` en el JSON: no hay copias ni ticks tras migración, así que no hay
denominador. No es un cero medido.

Lectura honesta: **la copia social aparece con el movimiento de recursos, no
con el cambio en el sitio** (0 copias en calma y en crisis temporal frente a 4
en espacial). La fiabilidad depende de cuánta memoria vieja haya en la
población: con las dos crisis a la vez cae a 0.104 porque casi todos los
demostradores recuerdan parches que ya migraron. La proporción de divergentes
**no sube por decreto**: en esta semilla la espacial queda en 5/20 y la
temporal en 3/17; el motor publica el número y no lo empuja.

Lo que **no** se puede afirmar: que Tribal reproduzca el experimento de
Deffner et al., ni que estos números sean una medición de conformidad humana.
Son la traza del mecanismo en el motor, reproducible con la semilla.

Tests: `tests/test_crisis_espacial_temporal.py`.

## 6. Fuerza de la conformidad antes y después de migrar (2026-11-30)

`PAPER-003` pedía medir la conformidad inicial tras migrar. `CONFORMIDAD` añade
la **fuerza** de la copia: el margen del grupo mayoritario (tamaño del grupo
mayoritario menos el segundo) en el momento de copiar, más el reparto entre
copias con mayoría estricta y copias en empate. No cambia la decisión ni consume
azar: el margen ya se calculaba para elegir y antes se descartaba.

Corridas con `--llm off`, 12 individuos, 1200 ticks, `ticks_migracion=600`,
`crisis=true`, `crisis_espacial=true`, `crisis_temporal=false`, y el control de
la misma semilla con `migracion=false`:

| Semilla | Brazo | Copias | Fuera migr. | Tras migr. | Estrictas | Empates | % estricta | Margen medio | Ticks tras |
|---|---|---|---|---|---|---|---|---|---|
| 42 | migra | 4 | 0.0 | 0.0164 | 4 | 0 | 1.000 | 3.250 | 244 |
| 42 | control | 0 | 0.0 | — | 0 | 0 | — | — | 0 |
| 1 | migra | 29 | 0.0 | 0.1422 | 29 | 0 | 1.000 | 3.276 | 204 |
| 1 | control | 0 | 0.0 | — | 0 | 0 | — | — | 0 |
| 2 | migra | 13 | 0.0 | 0.0148 | 11 | 2 | 0.846 | 3.000 | 881 |
| 2 | control | 0 | 0.0 | — | 0 | 0 | — | — | 0 |

`—` es `null` (sin eventos no hay denominador; no es un cero medido).

Lectura honesta: **antes de migrar no hay copias en ninguna semilla**, porque la
memoria solo queda obsoleta cuando el parche se mueve; la fuerza «antes» es
«no disponible», no 0.0. Tras migrar, las tres semillas copian con mayoría
estricta (0.846–1.000), con un margen medio de 3.0–3.276 vecinos. El control no
permite atribuir **ni descartar** el efecto del sitio: sin migración no hay
copias, pero el flujo RNG diverge (sin `shuffle`) y no es un contrafactual
apareado. La fuerza «antes» no existe (0 copias en 600 ticks): se publica `null`.
No se puede separar el efecto del sitio del de la trayectoria distinta, y se
declara.

Tests: `tests/test_conformidad_fuerza.py` (fija semilla 42 y su control, y cae
si el contador de márgenes se desconecta).
