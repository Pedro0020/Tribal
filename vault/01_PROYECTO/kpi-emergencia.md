# KPI de emergencia: el 50 % es procedencia, no emergencia

> Documento de medición. Nace de la feature `KPI-EMERGENCIA` y del apartado 1 de
> `investigacion-bibliografica-tribal.md`: el KPI del 50 % es defendible como
> **procedencia** y no demuestra por sí solo **emergencia cultural**. Fija qué
> mide cada cifra, qué falta para afirmar emergencia y con qué fuente. No cambia
> el motor ni el SQL: los interpreta.

## 1. Qué mide hoy el 50 %

La consulta de `objetivo.md` §3.2 cuenta nodos activos que **no estaban en el
seed inicial** de la partida y nodos activos nacidos fuera del catálogo:

\[
KPI_{procedencia} = \frac{\text{nodos activos que no estaban al empezar}}
{\text{todos los nodos activos}} \times 100
\]

```sql
SELECT
    ROUND(100.0 * SUM(CASE WHEN n.id NOT IN (
               SELECT value FROM json_each(
                   (SELECT nodos_semilla FROM mundo ORDER BY tick DESC LIMIT 1)
               )
           ) THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_fuera_seed,
    ROUND(100.0 * SUM(CASE WHEN n.origen IN ('combinacion', 'interaccion', 'llm')
           THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_emergentes
FROM nodos n
WHERE n.estado = 'activo';
```

Las dos columnas son medidas de **procedencia**:

- `pct_fuera_seed` responde *«¿cuánto de lo activo no estaba al empezar?»*.
- `pct_emergentes` responde *«¿cuánto nació, según `origen`, fuera del
  catálogo?»*. Es la fórmula anterior a `RAMAS-EMERGENTES`, conservada como
  segundo umbral.

Ninguna responde *«¿hay algo estructuralmente nuevo que se transmita y cambie
la conducta del grupo?»*. El documento de investigación da cuatro motivos
(§1): el denominador sube si los nodos del seed se apagan, `origen` etiqueta
quién generó el nodo y no su estructura, un nodo nuevo puede ser ruido aislado
y puede existir en un solo agente y desaparecer. Por eso el número se llama
**porcentaje de procedencia no prevista** y no «emergencia».

## 2. Las tres dimensiones (y la procedencia)

La procedencia no es una de las tres dimensiones: es el punto de partida. Las
tres que permiten afirmar emergencia son **novedad estructural**, **retención**
y **efecto conductual**, y se reportan por separado.

| Dimensión | Qué mide | Fuente | ¿Medible hoy? |
|---|---|---|---|
| **Procedencia** (no es dimensión de emergencia) | Nodos activos que no estaban en el seed, con conteos absolutos y supervivencia de los del seed | Documento §1; el SQL de arriba | **Sí**: `tribal/culture/kpi.py` |
| **Novedad estructural** | Patrones topológicos que no estaban: graphlets normalizados, distancia al seed y comparación con grafos nulos | Pržulj (2007), paper 13; Lehman & Stanley (2011), paper 10; Pugh, Soros & Stanley (2016), paper 11 | **Sí, medida el 2026-11-30** (antes: *propuesta*, «No»): `report emergencia` calcula graphlets 2-5 contra el seed persistido y 20 nulos; ver §10 |
| **Retención** | Qué novedades se transmiten y persisten: portadores reales en los nodos con `HABILIDAD_POR_NODO`, vida activa y usos | Lewis & Laland (2012), paper 1; Dolson et al. (2019), paper 12 —**copia no verificable**— | **Sí, medida el 2026-11-30** (antes: *propuesta*, «Parcial»): vivos y retención verificable, separada de los nodos sin habilidad (no medibles); ver §10 |
| **Efecto conductual** | Qué consecuencia observable tiene portar el nodo, sin exigir que sea ventajosa | Pugh, Soros & Stanley (2016), paper 11; documento §2 | **Asociación medida el 2026-11-30** (antes: *propuesta*, «No»): energía de portadores frente a no portadores; en la corrida base no hay nodo con efecto (`n/a` con motivo); ver §10 |

Dolson (paper 12) se cita por su propuesta conceptual de medir cambio y
complejidad, pero **no como fuente medida**: la copia del repositorio no es ese
paper (§3-§4). MODES tampoco aporta graphlets; eso es Pržulj (paper 13).

**Bedau (paper 9)** aporta el marco: la emergencia débil es un patrón
macroscópico que solo se caracteriza ejecutando la simulación; no es un KPI ni
una cifra que se pueda subir sin observar el sistema. Se usa para explicar, no
para aprobar.

**Grimm et al. (paper 14)** no mide emergencia: es el protocolo ODD de
documentación. Su papel aquí es que cualquier métrica nueva quede descrita
(propósito, variables, inicialización, submodelos) antes de convertirla en
puerta. La copia de Grimm 2006 no está en el repositorio; el mismo protocolo
está en Grimm et al. (2020), que sí está descargado.

## 3. Metadatos: qué se verificó y qué no

Criterio 1 de `KPI-EMERGENCIA`: no citar un paper sin comprobar título, DOI,
autores y año. Solo se marca «verificado» lo que aparece **en la copia del
repositorio** (`docs/papers/md/<id>.md` o el PDF). Un DOI que solo consta en el
documento de investigación se marca **no verificado en la copia**.

| # | Paper | Título / autores / año en la copia | DOI en la copia | Estado |
|---:|---|---|---|---|
| 9 | Bedau (1997) | — (sin PDF/MD; `status: no_disponible`) | — | **No verificable** |
| 10 | Lehman & Stanley (2011) | «Abandoning Objectives: Evolution Through the Search for Novelty Alone», Joel Lehman y Kenneth O. Stanley, 2011 (`md/lehman-stanley-2011.md` L12-22, L36-38) | No aparece | Título/autores/año **verificados**; DOI **no verificado en la copia** |
| 11 | Pugh, Soros & Stanley (2016) | «Quality Diversity: a new Frontier for evolutionary computation», Justin K. Pugh, Lisa B. Soros y Kenneth O. Stanley, publicado 12-07-2016 (`md/pugh-2016.md` L2-8) | `10.3389/frobt.2016.00040` (L3) | **Verificado** |
| 12 | Dolson et al. (2019) MODES | La copia **no es el paper**: «Multi-Granularity Representations of Dialog», Shikib Mehri y Maxine Eskenazi, arXiv:1908.09890 | No es el DOI de MODES | **No encaja**: fichero equivocado (§4) |
| 13 | Pržulj (2007) | «Biological Network Comparison Using Graphlet Degree Distribution», Nataša Pržulj (`md/przulj-2007.md` L8-11) | No aparece (preprint, L6) | Título/autora **verificados**; año/DOI **no verificados en la copia** |
| 14 | Grimm et al. (2006) ODD | — (sin PDF; `status: no_disponible`) | — | **No verificable**; cubierto por Grimm et al. (2020), DOI `10.18564/jasss.4259` verificado en su copia |

Lewis & Laland (2012), fuente de retención, sí está verificado en su copia:
«Transmission fidelity is the key to the build-up of cumulative culture»,
Hannah M. Lewis y Kevin N. Laland, *Phil. Trans. R. Soc. B* 367, 2171-2180
(2012), DOI `10.1098/rstb.2012.0119` (`md/lewis-laland-2012.md` L1-9).

## 4. Veredicto por paper

| # | Paper | Veredicto | Cómo encaja o por qué no |
|---:|---|---|---|
| 9 | Bedau (1997) | **Encaja como marco, no como métrica** | Da la definición de emergencia débil. No aporta umbral ni indicador; usarlo como KPI sería convertir una definición en una cifra. Sin copia para verificar. |
| 10 | Lehman & Stanley (2011) | **Encaja parcialmente** | Aporta la idea de archivo de estados y distancia conductual. Es búsqueda evolutiva, no un grafo cultural: sirve para diseñar la comparación, no como medida validada en Tribal. |
| 11 | Pugh, Soros & Stanley (2016) | **Encaja** | Justifica separar novedad y calidad: una cultura novedosa no tiene por qué ser útil, y una útil no debe puntuar por ser nueva. Es la razón para no mezclar dimensiones en una sola nota. |
| 12 | Dolson et al. (2019) | **No encaja (fichero equivocado)** | El PDF/MD descargado es otro trabajo (arXiv:1908.09890, diálogo multi-granularidad), no «The MODES Toolbox». No se puede evaluar el paper con esa copia: movida a `docs/papers/descartados/` y anotada en `docs/papers/manifest.json`. |
| 13 | Pržulj (2007) | **Encaja** | Es la fuente concreta de la novedad estructural: graphlet degree distribution. Se adapta a grafos culturales; el propio paper no valida esa adaptación. |
| 14 | Grimm et al. (2006) | **Encaja como documentación, no como métrica** | ODD exige describir el modelo antes de medirlo. Sin copia propia; se cita la actualización de 2020 ya descargada. |

## 5. Qué se mide hoy y qué falta

### Procedencia — medida

- `tribal/culture/grafo.py:210` `cuenta_kpi()` y `:224` `pct_fuera_seed()`.
- `tribal/culture/kpi.py:144` `evaluar(db)` publica los dos porcentajes y el
  veredicto; `report kpi` los imprime.
- `tests/test_kpi.py` ejecuta el SQL literal y comprueba que las dos cifras son
  distintas (`test_la_procedencia_por_origen_y_el_seed_son_medidas_distintas`).

### Novedad estructural — medida (2026-11-30)

**Medición (corrida base: semilla 42, 1200 ticks, `--llm off`, sin crisis).**
`report emergencia` compara el grafo final (28 nodos activos) con el seed
persistido —6 ids de nivel 0, reconstruidos desde `arbol.ARBOL`; sin aristas,
porque ningún nivel 0 tiene prerrequisitos— y con 20 nulos que conservan tamaño,
tipos y grados (`random.Random(42)`, ajeno al RNG de la partida). Estadístico:
L1 entre distribuciones de graphlets 2-5 normalizadas por `C(N, k)`, promediada
sobre las cuatro k. Resultado: **media 0.019345** al seed, media de los nulos
0.019033, **z 0.4391**, **45.0 % de nulos superados**. Por tamaño, la distancia
al seed es 0.066138 (k=2, z 0.5353), 0.009158 (k=3, z 0.7401), 0.001709 (k=4,
z −0.2892) y 0.000376 (k=5, z −0.7992): el grafo final tiene estructura
conexa que el seed no tenía, pero no se separa de lo que producen grafos con
los mismos grados salvo, como mucho, en los pares. La cifra no es un umbral:
el documento §6 pide publicar distribuciones, no aprobado/suspendido.

**Propuesta original (estado anterior, se conserva).** No hay graphlets ni
comparación con grafos nulos en el repositorio. Además, el seed persistido es
una **lista de ids** (`Grafo.semilla`, `tribal/culture/grafo.py:65`), no un
grafo: el grafo nace vacío (`Grafo.__init__`, `:59`), así que hoy no existe una
topología inicial contra la que comparar. Medirla exigía, como mínimo:

1. Persistir con la partida el grafo del seed (nodos **y** aristas), no solo
   los ids.
2. Calcular la distribución normalizada de graphlets de 2-5 nodos, conservando
   tipos de nodo y de relación.
3. Comparar el grafo final con el seed y con grafos nulos que preserven número
   de nodos, aristas, grados y tipos de relación (Pržulj 2007; documento §1).

La objeción 1 se resuelve reconstruyendo la topología del seed desde `ARBOL`
(no hay aristas que persistir en el arranque mínimo); las 2 y 3 ya estaban en
`graphlets.py` y ahora se publican contra el seed en §10.

### Retención — medida en los nodos con habilidad; el resto va aparte (2026-11-30)

**Medición (misma corrida).** De los 28 nodos que alguna vez existieron, **28
siguen vivos** y la **vida activa media es 1067.1 ticks**. Ese 100 % de
`pct_retenidos` es **trivial**: la corrida no descubre ningún nodo de
`HABILIDAD_POR_NODO` (`nodos_con_habilidad: 0`), y `transmision.portadores`
devuelve la población entera para los nodos sin habilidad, así que ninguno
puede quedarse sin portador ni apagarse por la vía de `sostener`. Por eso la
retención medida se publica aparte: **`portadores_verificables: 0`** y
**`pct_retenidos_verificable: n/a`** con el motivo «sin HABILIDAD_POR_NODO», y
los 28 nodos no medibles van en `sin_habilidad` con su motivo. En la corrida
con crisis el grupo verificable sí existe: 33 nodos, **5 con habilidad, 5 con
portador real → `pct_retenidos_verificable` 100.0 %** (medido sobre 5, no por
construcción) y 28 nodos sin habilidad no medibles.

**Propuesta original (estado anterior, se conserva).** La base ya guarda, por
nodo, `imitado`, `imitadores`, `ultimo_imitador` e `imitaciones_tick`
(`tribal/store/esquema.py:108-120`; lectura y escritura en
`tribal/store/repositorio.py:231-252` y `:458-467`), y `popularidad` conserva
`veces_usado`. El motor apaga un nodo tras `TICKS_SIN_PORTADOR = 120` ticks sin
portadores (`transmision.sostener`), que es un umbral **de este proyecto**, no
de los papers. `beneficios.portadores_de()` cuenta vivos que saben una
habilidad, pero solo para habilidades del catálogo. Faltaba un indicador de
portadores en el pico, transmisiones, vida activa y usos, publicados **por nodo
y sin veredicto**; `retencion` publica vivos, portador, vida media y porcentaje,
y deja los usos donde ya estaban (`popularidad`).

### Efecto conductual — asociación medida / n/a (2026-11-30)

**Medición (corrida base).** `n/a` con motivo: la corrida de semilla 42 y 1200
ticks sin crisis no termina con ningún nodo con efecto activo, así que no hay
portadores ni no portadores que comparar. No se inventa un cero.

**Medición (corrida con crisis, semilla 42, 1200 ticks, `--llm off`).** Sí es
medible y se publica como **asociación transversal**, no como causalidad: la
energía media al terminar de los vivos que saben la habilidad frente a los que
no la saben, bajo la escasez del tick final. `caceria_dirigida` +19.09 (14
portadores, 67.41 frente a 48.32), `canto_ritual` +11.58 (11, 68.13 frente a
56.55), `raedera` +11.58 (11, 68.13 frente a 56.55), `turnos_de_vigilia` +19.09
(14, 67.41 frente a 48.32) y `cuchillo_al_fuego` −8.76 (5, 57.86 frente a
66.62). El signo no es una ventaja: sin asignación aleatoria ni contrafactual,
la diferencia no se atribuye al nodo (§10). `caceria_dirigida` y
`turnos_de_vigilia` comparten habilidad (`cazar`) y por eso comparten grupo.

**Propuesta original (estado anterior, se conserva).** `beneficios.perfil_de()`
define el multiplicador de una combinación y se aplica a quien tiene el nodo
activo, modulado por escasez. Eso es un efecto **de diseño**; no hay una medida
del resultado atribuible al nodo (energía, supervivencia o éxito de quien lo
porta frente a quien no). Medirlo exigía comparar portadores y no portadores
bajo la misma escasez, con réplicas, y admitir efectos no adaptativos
(documento §2: «exige que tenga consecuencias, no que todas sean
beneficiosas»). `report emergencia` mide la asociación; el contrafactual sigue
fuera y se declara.

## 6. Umbrales

El **50 %** es una puerta de procedencia de este proyecto, no un umbral
universal. Ningún paper de los revisados da un umbral de emergencia para un
grafo cultural paleolítico, y el documento de investigación pide expresamente
no imponerlos. Cualquier umbral futuro (graphlets, portadores, duración) se
fija antes de ejecutar y se acompaña de análisis de sensibilidad; el resultado
se publica como distribución, no como aprobado/suspendido.

## 7. Coherencia con `RAMAS-EMERGENTES`

La medición es **contra el seed inicial persistido**, no contra el árbol fijo:
`mundo.nodos_semilla` guarda el arranque que la partida tuvo, y una base vieja
se migra a ese arranque (`objetivo.md` §3.2). Los escalones del catálogo que la
tribu descubre jugando cuentan como cultura ganada. `pct_emergentes` sigue
publicándose porque distingue **cómo** nació cada nodo, pero también es
procedencia por origen: no convierte el número en emergencia.

## 8. Lo que este documento no hace

- No cambia el SQL, el motor ni el veredicto de `report kpi`.
- No duplica el cálculo de §10: la medición vive en
  `tribal/culture/emergencia.py` y en `report emergencia`; este documento la
  interpreta y conserva la propuesta original marcada como tal.
- No descarta papers por opinión: solo el 12 se descarta porque la copia no es
  el paper. Los demás conservan su papel, con la parte no verificada marcada.

## 9. Fuentes

- `vault/01_PROYECTO/investigacion-bibliografica-tribal.md` §1, §2, §4 y tabla
  principal (papers 9-14).
- `vault/01_PROYECTO/objetivo.md` §3.2 — SQL y criterio doble.
- `vault/01_PROYECTO/arquitectura.md` §8 — qué hace medible la arquitectura.
- `docs/papers/manifest.json` — metadatos verificados y veredicto por paper.
- `tribal/culture/kpi.py`, `tribal/culture/grafo.py`,
  `tribal/culture/beneficios.py`, `tribal/store/esquema.py`.
- `tribal/culture/emergencia.py` y `tests/test_emergencia.py` — la medición de
  §10.

## 10. Medición del 2026-11-30 (EMERGENCIA-MEDIDA)

Comando reproducible (la corrida base del documento):

```bash
uv run python -m tribal report emergencia --seed 42 --ticks 1200 --llm off --json
```

El mismo comando repetido produce el mismo JSON byte a byte: **3152 bytes**,
SHA-256 `5D0C6041E2B0663C7BB2E76E5B367D9FDBB665FB6C2646DA55A8B5B13D04B278`
en dos corridas consecutivas; los nulos usan su propio `random.Random(42)` y no
consumen el RNG de la partida. Además el informe publica `huella`
(`FBADDB75DEBF3E41365923D64A42C856A5065734C044AA5BA679AE32C15CBDE4`), el mismo
SHA-256 calculado solo sobre el contenido estable —claves ordenadas, sin `db`
ni la propia `huella`—, así que dos copias de la misma partida en rutas
distintas dan la misma huella. Con `--crisis` cambia la corrida, no la
definición.

| Dimensión | Definición publicada | Resultado (corrida base) |
|---|---|---|
| **Novedad estructural** | L1 entre distribuciones de graphlets 2-5 (subgrafos conexos inducidos por firma tipada / `C(N, k)`) del grafo final y del seed persistido; media de las cuatro k; z y % de nulos superados frente a réplicas que conservan tamaño, tipos y grados | 28 nodos; seed de 6 nodos y 0 aristas; **media 0.019345**, media de nulos 0.019033, **z 0.4391**, **45.0 % de nulos superados** |
| **Retención** | `nodos_totales` y `vivos` cuentan todos los nodos; `pct_retenidos = 100 * vivos / nodos_totales` es trivial porque incluye los nodos sin habilidad; `nodos_con_habilidad` = nodos con `HABILIDAD_POR_NODO`; `portadores_verificables` = vivos de esos; `con_portador_verificable` = los que tienen `transmision.portadores > 0`; `pct_retenidos_verificable = 100 * con_portador_verificable / nodos_con_habilidad`; los sin habilidad van en `sin_habilidad` con el motivo `sin HABILIDAD_POR_NODO` | **28/28 vivos**, vida media 1067.1, pero `pct_retenidos` 100.0 es **trivial**; **0 nodos con habilidad**, **0 portadores verificables**, **`pct_retenidos_verificable: n/a`**; 28 nodos sin habilidad no medibles. Con crisis: 5 nodos con habilidad, **5 con portador real, 100.0 % verificable** |
| **Efecto conductual** | Energía media al terminar de los vivos que saben la habilidad del nodo frente a los que no la saben, bajo la escasez del tick final; asociación transversal, no atribución causal | **`n/a`**: la corrida base no termina con ningún nodo con efecto activo. En la corrida con crisis sí se mide: `caceria_dirigida` +19.09, `canto_ritual` +11.58, `raedera` +11.58, `turnos_de_vigilia` +19.09, `cuchillo_al_fuego` −8.76 |

Lo que la medición **no** hace: no convierte ninguna de las tres en umbral ni
las funde en una nota (§6); la novedad no se separa del nulo en los tamaños 4 y
5 de la corrida base (z negativa), y el efecto es una foto sin contrafactual.
`pct_fuera_seed` y `pct_emergentes` siguen siendo procedencia y no cambian.
