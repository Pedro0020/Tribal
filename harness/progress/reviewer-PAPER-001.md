# reviewer · PAPER-001

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

# reviewer · PAPER-001

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

## Criterios

### 1. Metadatos del paper verificados antes de citarlo — **cumplido**

Comprobado contra la copia, no contra una ficha externa. Extraído del PDF con
`pdfminer` (página 1) y del `.md` convertido:

```
$ uv run python -c "from pdfminer.high_level import extract_text; print(extract_text('docs/papers/pdf/lewis-laland-2012.pdf', maxpages=1)[:400])"
Phil. Trans. R. Soc. B (2012) 367, 2171–2180
doi:10.1098/rstb.2012.0119

Research

Transmission ﬁdelity is the key to the
build-up of cumulative culture

Hannah M. Lewis* and Kevin N. Laland
Centre for Social Learning and Cognitive Evolution, School of Biology, University of St Andrews,
```

Los cuatro campos coinciden al carácter con `docs/papers/manifest.json` →
`metadata_verificados` (los cuatro a `true`) y con la tabla de
`vault/01_PROYECTO/veredicto-lewis-laland-2012.md` §1. Nada queda como «no
verificado». Las cifras que se citan del paper también están en la copia:
`26.7 (p, 0.001, r2 = 0.75)` L515, `4.3 (… r2 = 0.3)` L511, `20.17 (not
significant, p = 0.6)` L509, umbral `0.5` L619/L684.

### 2. Fidelidad y pérdida por evento en `tribal/culture`, separando enseñanza de imitación — **cumplido**

`Registro` (transmision.py) anota un `Evento` por intento con
`canal`/`rasgo`/`emisor`/`receptor`/`resultado`, y agrega por canal y por rasgo
con `fidelidad` y `perdida`. No es un contador decorativo: lo demuestran las
mutaciones.

| Mutación (una cada vez, restaurada y verificada por SHA256) | Test que cae |
|---|---|
| `core.acciones._anotar` deja de anotar | `test_la_perdida_y_la_supervivencia_estan_ancladas_a_la_semilla` (`{'integro': 0, 'eventos': 0} != {… 3 … 5}`) |
| la tirada fallida de `ensenar` se anota como `integro` (acciones.py:308) | el mismo test (`{'fidelidad': 1.0} != {'fidelidad': 0.6}`, `{'perdido': 0} != {'perdido': 2}`) |
| todos los eventos caen en el canal `ensenanza` | ese test + `test_el_registro_separa_canales_y_mide_la_perdida` |
| `Grafo.genealogia` devuelve `padres: []` | 3 tests |
| `clase_creativa` devuelve siempre `invencion` | 4 tests |

Y la pérdida tiene causa real, no un contador que nunca sube. Instrumentando el
registro en la partida anclada (`seed=1`, `crisis=True`, 900 ticks) los cinco
eventos de enseñanza son:

```
(503, 'ensenanza', 'fabricar', 'integro', 'ensenar@311')
(671, 'ensenanza', 'fabricar', 'perdido', 'ensenar@308')   <- tirada de transmisión fallida
(672, 'ensenanza', 'fabricar', 'perdido', 'ensenar@308')   <- tirada de transmisión fallida
(673, 'ensenanza', 'fabricar', 'integro', 'ensenar@311')
(674, 'ensenanza', 'fabricar', 'integro', 'ensenar@311')
```

**Separación de canales:** `canales.ensenanza` y `canales.imitacion` son
diccionarios independientes; mezclarlos hace caer dos tests (tabla anterior).
El desglose por rasgo también es por evento (`por_rasgo["fabricar"] ==
{integro: 3, degradado: 0, perdido: 2}`).

### 3. Invención / modificación / combinación con genealogía — **cumplido**

`arbol.clase_creativa` deriva la clase de `len(nodo.requisitos)`: 0 → invención,
1 → modificación, ≥2 → combinación. No hay campo ni tabla paralela: es la forma
del nacimiento, y `COMBINACIONES` valida al importar que cada cruce tiene
exactamente dos requisitos existentes (`combinaciones.py:86-88`).

`Grafo.genealogia()` publica, por cada combinación activa, `id`, `padres`,
`origen` y `tick`. Los padres son reales: el test comprueba
`filas["raedera"]["padres"] == ["lasca", "bifaz"]` y, en partida, el resumen de
`seed=1` da 6 combinaciones y `seed=2` da 8, todas con `len(padres) >= 2`.

Supervivencia a guardar/reanudar: `test_la_genealogia_de_una_combinacion_sobrevive_a_reanudar`
hace 600 ticks + `resume=True` 300 y comprueba que `grafo.nodos[id].requisitos`
sigue siendo el mismo linaje y que hay supervivientes con los mismos padres.

### 4. Pérdida y supervivencia medibles y ancladas a una semilla — **cumplido**

El test fija números concretos, no «hay algo»:

```
$ uv run pytest tests/test_transmision_fidelidad.py -q
......                                                                   [100%]
6 passed in 7.28s
```

- `canales["ensenanza"] == {integro: 3, degradado: 0, perdido: 2, eventos: 5, fidelidad: 0.6, perdida: 0.4}`
- `por_rasgo["fabricar"] == {integro: 3, degradado: 0, perdido: 2}`
- `primera["transmision"] == segunda["transmision"]` con la misma semilla.
- Comprobado por mi cuenta que la semilla distinta **puede** cambiar:
  `seed=1` → 5 eventos de enseñanza (fidelidad 0.6); `seed=2` → 19 eventos
  (fidelidad 0.474). Es decir, las cifras dependen de la semilla, no del reloj.

### 5. Si no encaja: PDF a `docs/papers/descartados/` y motivo en el manifiesto — **no aplica**

El veredicto es «encaja», así que el PDF sigue en `docs/papers/pdf/` y el
manifiesto lleva el motivo igualmente (`veredicto_fidelidad_transmision.motivo`).
No hay PDF movido ni entrada en `descartados/`, que es lo correcto.

### 6. Veredicto en `vault/01_PROYECTO/` y en el manifiesto — **cumplido**

- `vault/01_PROYECTO/veredicto-lewis-laland-2012.md` (87 líneas, UTF-8 sin BOM,
  sin `U+FFFD`): metadatos, veredicto, cómo encaja, qué no sostiene y qué se
  puede afirmar.
- `docs/papers/manifest.json` → `lewis-laland-2012.veredicto_fidelidad_transmision`
  con `veredicto`, `motivo`, `como_encaja` y `no_sostiene`. El fichero sigue
  siendo JSON válido (`json.loads` con UTF-8, 25 entradas).

### 7. `pytest -q` verde y `harness gate` `success=true` — **cumplido**

```
$ uv run python -m agents --json run harness gate
success true
pytest: 574 passed in 352.20s (0:05:52)
errors 0 · warnings 0 · ready true
```

```
$ uv run pytest -q
1167 passed, 15 skipped in 427.79s (0:07:07)
```

```
$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
104 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 104 source files
```

## Bloqueantes

(vacío)

## No bloqueante

1. **Dos ramos nuevos sin test que los ancle.** Ni el «enseñar sin lenguaje ⇒
   `perdido`» (`acciones.py:300-302`) ni el `perdido` de `_imitar`
   (`acciones.py:449-452`) los cubre ningún test: mutar el primero a `integro`
   o borrarlo deja los 6 tests en verde, y en la partida anclada
   `imitacion.perdido` es 0 de 10 267 eventos. El comportamiento *sí* funciona
   —lo verifiqué con una llamada directa: `ensenar(..., lenguaje=False,
   anotar=registro)` deja `{'perdido': 1}` y el aprendiz no aprende— pero está
   sostenido solo por lectura de código. Sugerencia: un test de tres líneas con
   un `Mundo` mínimo, como el que usé, para ese ramo. El otro ya lo avisa el
   implementer en su informe.

2. **El canal de imitación pesa muchísimo más que el de enseñanza** (10 267
   eventos de imitación frente a 5 de enseñanza en 900 ticks) porque cada uso
   de un nodo por un conformista cuenta como transmisión. No invalida la
   medida por evento, pero si algún día se cita una «fidelidad global» hay que
   decir que está dominada por esa definición tan laxa.

3. **`Protocol AnotadorTransmision` con una sola implementación** (`Registro`).
   No lo cuento como abstracción anticipada: existe para que `core` no dependa
   en runtime de `culture` (import solo bajo `TYPE_CHECKING`), y el comentario
   lo explica.

4. **`Registro.desde_contadores` con `"ultimos": null`** lanzaría
   `TypeError` (hace `[]` sobre `None`). `.get` cubre la clave ausente —el caso
   real de una partida vieja— pero no un `null` escrito a mano. Sin impacto en
   partidas generadas por el motor.

5. **Metodología de esta revisión (para que conste).** La primera pasada de
   `harness gate` de esta sesión dio `success=false` en
   `test_final.py::test_la_partida_completa_se_reproduce_entre_procesos[2][3]`.
   No es un fallo del código: ese test compara dos subprocesos de la CLI
   lanzados en momentos distintos, y mis mutaciones de revisión estaban en
   vuelo entre uno y otro. Con el árbol restaurado (hashes idénticos) y la
   puerta repetida sin tocar nada, `success=true` con 574 passed. Conviene
   saberlo: ese test es sensible a que alguien edite fuente mientras corre.

6. **Alcance del diff:** solo los ficheros que anuncia el informe, más
   `harness/featureslist.json` y `harness/progress/current.md` (los mueve
   `harness`, con `started` y `review_rounds`, no a mano). No hay reformateos ni
   refactors ajenos. `secrets scan` solo señala fixtures de
   `agents/tests/test_secrets_agent.py`, preexistentes y fuera de este diff.
