# reviewer · PAPER-011

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado

# reviewer · PAPER-011

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado
- **Alcance revisado:** `tribal/culture/novedad.py` (nuevo), `tribal/sim.py`, `tribal/cli.py`,
  `tests/test_paper_lehman_stanley.py` (nuevo), `tests/test_cli_run.py`,
  `docs/papers/manifest.json`, `vault/01_PROYECTO/veredicto-lehman-stanley-2011.md`, `README.md`.

## Criterios

### 1. Metadatos verificados — CUMPLIDO

Leídos en la copia con `Path(...).splitlines()` (ojo: `Get-Content` de PowerShell numera
distinto porque no parte por `\f`; con `splitlines()` de Python las líneas coinciden con lo citado):

```
L10 '1-1-2011'
L12-15 'Abandoning Objectives: Evolution Through the Search for Novelty' / 'Alone'
L18 'Joel Lehman'   L21 'Kenneth O. Stanley'
L37 '(2011). Faculty Bibliography 2010s. 1530.'
L96 'Evolutionary Computation 19(2): 189–223'
DOI: '10.1162' NO aparece en la copia (grep vacío)
```

`docs/papers/manifest.json` → `lehman-stanley-2011.metadata_verificados` =
`titulo/autores/anio: true`, `doi: false`, con `fuente` y `nota` correctas. La nota
«el DOI solo consta en el documento de investigación» se comprueba:
`vault/01_PROYECTO/investigacion-bibliografica-tribal.md:36` sí enlaza
`10.1162/EVCO_a_00025`. PDF presente en `docs/papers/pdf/lehman-stanley-2011.pdf`.

Evidencia: `uv run pytest -q tests/test_paper_lehman_stanley.py -k metadatos` → 1 passed
(incluido en el run de abajo, 12 passed).

### 2. Descriptor de estado cultural + archivo, consultable — CUMPLIDO

`tribal/culture/novedad.py` con `descriptor()` (`rama:<etiqueta>` + `arista:A->B` solo entre
clústeres distintos), `distancia()` Jaccard y `ArchivoNovedad` (`TOPE_ARCHIVO=200`, FIFO,
deduplicado). `Simulacion._medir_novedad()` se ejecuta al final de cada `step()` (líneas
560-561, después de descubrimientos, propuestas, tradiciones y `_drenar()`), y
`resumen()["novedad"]` publica `distancia_min` / `aporta_estructura` / `archivo` /
`estructura`; `report culture` lo incluye.

Persistencia real, no solo de los métodos privados: partida con `--db`, luego `--resume`:

```
$ uv run python -m tribal.cli run --headless --ticks 300 --seed 42 --individuos 12 --crisis --db p011.db --fresh --json
tras 300  -> archivo 7  distancia_min 0.0
$ ... run --headless --ticks 50 --resume --db p011.db --json
tras +50  -> archivo 7  distancia_min 0.0        (si el archivo se reiniciara, distancia_min sería None)
sqlite contadores.datos -> novedad_archivo presente: True | formas: 7 | novedad_ultima: 0.0
```

Sin archivo la medida es `None` y no `0.0` (mutación 3 de abajo lo prueban: el test cae).

### 3. La métrica distingue estructura nueva de adición de nodos — CUMPLIDO

Test `test_anadir_un_nodo_redundante_no_sube_la_novedad` (`lasca` en lítica y `bifaz_extra`
colgando de `lasca`: huella idéntica, `novedad == 0.0`, `registrar is False`) y
`test_estructura_nueva_si_sube_la_novedad` (`rama:simbolico_nuevo` y `arista:fuego->litica`
dan `> 0`). Ambas direcciones comprobadas mutando **cada guardia por separado**:

| # | Mutación | Test que cae |
|---|----------|--------------|
| 1 | `descriptor` añade `nodo:<id>` (contador disfrazado) | `-k redundant` → 1 failed |
| 2 | `descriptor` incluye también aristas internas | `-k redundant` → 1 failed |
| 3 | sin archivo, `novedad()` devuelve `0.0` en vez de `None` | `-k "archivo_esta_acotado or resumen_publica"` → 2 failed |
| 4 | `registrar()` no deduplica | `-k "redundant or archivo_esta_acotado or resumen_publica"` → 2 failed |
| 5 | archivo sin tope FIFO | `-k archivo_esta_acotado` → 1 failed |
| 6 | `step()` deja de llamar a `_medir_novedad()` | `-k determinista` → 1 failed |
| 7 | mide **después** de archivar el estado actual | `-k resumen_publica` → 1 failed |
| 8 | no persiste `novedad_archivo` en los contadores | `-k resumen_publica` → 1 failed |

8/8 mutaciones matadas; el script restaura los ficheros y la restauración se verificó por
sha256 contra la copia previa (`novedad.py restaurado`, `sim.py restaurado`).

### 4. Descartar el PDF si no encaja — CUMPLIDO (no aplica el descarte)

El veredicto es `encaja_parcial` y está justificado: se adopta la idea (archivo + distancia) y
se implementa/protege con tests; no se copia el algoritmo genético. No mover el PDF es
coherente con el criterio («**si** no encaja») y con el precedente del propio manifiesto
(`veredicto_kpi_emergencia` ya era `encaja_parcial` con el PDF en `pdf/`). El motivo de qué
no se sostiene está escrito en los dos sitios (`veredicto_novedad.no_sostiene` y §5 del vault).

### 5. Veredicto en `vault/` y manifiesto — CUMPLIDO

`vault/01_PROYECTO/veredicto-lehman-stanley-2011.md` (metadatos con tabla y líneas, veredicto,
mapeo concepto→módulo, números medidos, límites) y `manifest.json` con
`veredicto_novedad: {veredicto, motivo, como_encaja, no_sostiene}`. El JSON parsea
(`json.loads` en el test) y `path` apunta a un fichero existente.

### 6. `pytest -q` verde y `harness gate` success=true — CUMPLIDO

```
$ uv run python -m agents --json run harness gate            # inicio de la revisión
success=true, ready=true, errors=0, warnings=0, pytest 638 passed in 521.17s
$ uv run pytest -q -p no:cacheprovider                       # suite completa, árbol restaurado
1231 passed, 15 skipped in 595.47s (0:09:55)
$ uv run python -m agents --json run harness gate            # árbol final, post-mutaciones
success=true, ready=true, errors=0, warnings=0, pytest 638 passed in 520.87s
$ uv run ruff check tribal/ tests/ agents/                   -> All checks passed!
$ uv run ruff format --check tribal/ tests/                  -> 114 files already formatted
$ uv run mypy tribal/ tests/                                 -> Success: no issues found in 114 source files
$ uv run pytest -q tests/test_paper_lehman_stanley.py tests/test_cli_run.py  -> 12 passed in 2.04s
$ uv run pytest -q tests/ -k divergencia                     -> 46 passed, 592 deselected in 108.80s
```

### Verificaciones extra pedidas

**Honestidad de la medición (33 nodos / 7 formas).** Reproducida dos veces en procesos
distintos con `run --headless --ticks 1200 --seed 42 --individuos 12 --crisis --json`:

```
nodos 33 | aristas 35 | features de la huella 9 | formas archivadas 7
distancia_min 0.0 | aporta_estructura false
novedad/nodos/aristas idénticos entre las dos ejecuciones  -> True/True/True
```

Coincide con README, vault y manifiesto. Determinismo por semilla: además,
`test_la_novedad_es_determinista_entre_corridas` (120 ticks) y la comparación entre procesos.

**Coste.** La huella son 9 características para 33 nodos y 35 aristas (5 ramas + 4 aristas
entre ramas): crece con el número de clústeres y de pares de clústeres, no con los nodos ni
con todas las aristas. El archivo está acotado a 200 y con FIFO (test dedicado, mutación 5).
El presupuesto de frame no se rompe: `test_benchmark_cabe_en_el_presupuesto_de_frame`
(600 ticks < 16.67 ms/tick) → 1 passed.

**Arquitectura y alcance.** El módulo vive en `tribal/culture/`, junto a `ramas`, `grafo` y
`transmision`; `sim` mide, `cli` solo publica. Un dueño por recurso: `novedad.py` es el único
que define la huella; no se duplica la lógica de clústeres (reutiliza `Nodo.rama`). El diff es
quirúrgico (+88/−17, de los cuales el backlog y `current.md` los escribe `harness`): sin
reformateos, sin refactors colaterales, sin abstracción de una sola implementación
(`ArchivoNovedad` y `a_json` tienen un uso real y siguen el patrón de `transmision`/`social`).
Sin rutas absolutas ni secretos en los ficheros nuevos.

## Bloqueantes

Ninguno.

## No bloqueante

- **Parámetros incompletos en README.** «Con semilla 42 y 1200 ticks … 33 nodos pero solo 7
  formas» omite «12 individuos, crisis». El vault y el manifiesto sí lo dicen. Conviene
  igualarlo, pero no invalida la cifra (es la que reproduje).
- **`apagado` sin test directo.** `descriptor()` documenta que solo cuentan los nodos activos;
  ninguna prueba apaga un nodo y comprueba que sale de la huella. La guardia está, la
  cobertura de esa línea de comportamiento no.
- **Archivo por partida, no entre partidas.** Lo comparado son formas de la propia ejecución
  (ventana de 200), no «grafos de partidas anteriores» en sentido literal ni un comparador
  nulo; una forma expulsada puede volver a contar. Está declarado en vault §4/§5 y en
  `no_sostiene`, así que es límite conocido, no omisión silenciosa. `kpi-emergencia.md` sigue
  marcando la fila «Novedad estructural» como incompleta (correcto: faltan grafo del seed y
  comparador nulo), pero no enlaza la medida nueva desde ahí.
- **`current.md` con «Bitácora (pendiente)».** El fichero lo escribe `harness` (el diff es la
  plantilla de `harness start`), así que no hay pasos registrados en él; el detalle está en
  `implementer-PAPER-011.md`. Cosmético.
- **`secrets scan` sale `success=false`** por 13 hallazgos en `agents/tests/test_redaction.py`
  y `agents/tests/test_secrets_agent.py` (fixtures AKIA/PEM/JWT de los propios tests). Son
  preexistentes y ajenos a este diff; no hay credenciales reales ni en el código nuevo.
- **`review review_package`** marca funciones largas en `sim.py`/`cli.py` preexistentes
  (`step`, `_contadores_a_json`, `_aplicar_contadores`, `resumen`); `novedad.py` no aparece en
  ningún hallazgo. `_contadores_a_json` ya era larga antes de añadir tres claves.
