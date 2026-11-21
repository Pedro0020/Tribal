# implementer · KPI-EMERGENCIA

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié (ronda 3)

Barrido completo de `emergencia`/`emergente`/`emergentes` en `tribal/`, `agents/`, `tests/`, `vault/`, `docs/`, `README.md` y `AGENTS.md`, con el inventario abajo. Sin tocar lógica ni SQL: solo texto, docstrings, comentarios y nombres de test.

**Bloqueantes**

1. `vault/01_PROYECTO/arquitectura.md:174` — «nivel de emergencia» → «nivel de **procedencia**».
2. `tribal/cli.py` — `:396` «nodos de procedencia por origen», `:442` «el de procedencia por origen», `:854` «la lista es de procedencia por `origen`», `:1115` «procedencia por origen».
3. `vault/01_PROYECTO/objetivo.md:92` — ahora dice: «Hoy solo está medida la **procedencia** (las dos cifras de arriba); las tres dimensiones de emergencia todavía no se calculan». Ya no llama «primera» a la procedencia.
4. `vault/01_PROYECTO/kpi-emergencia.md` §2 — tabla con **tres filas de dimensión** separadas (novedad estructural / retención / efecto conductual) y una fila aparte para la procedencia, marcada «no es dimensión de emergencia».

**No bloqueantes**

- `kpi-emergencia.md` §5: `grafo.py:209→210`, `:223→224`, `:60→59`.
- `concepto.md:151`: título de §8b → «Qué cuenta como procedencia (y qué hace falta para emergencia)».
- `arquitectura.md:980`: índice → «§8b procedencia y emergencia».
- `tests/test_kpi.py:42`: comentario del SQL → «procedencia por origen»; además el test se llama `test_la_procedencia_por_origen_y_el_seed_son_medidas_distintas`.
- `concepto.md` §15: aclara que el denominador del 50 % son **todos los nodos activos**, no solo los cuatro hitos, y por qué.
- Barrido de `README.md` (14 puntos): KPI de §3.2, niveles de `origen`, señal de `fuera_arbol`, gate-f2, brecha del modelo real y tablas dejan de llamar «emergencia» a la procedencia. Se conservan `pct_emergentes`, `RAMAS-EMERGENTES` y las frases de emergencia real.
- `kpi.py:66`, `grafo.py:210-217`, `gate_f2.py:58-61` y `:406`, `arquitectura.md:580`: comentarios/docstrings alineados con procedencia.

## Inventario del barrido

Método: regex `emergencia|emergente|emergentes` (case-insensitive) sobre `tribal/**`, `agents/**`, `tests/**`, `vault/**`, `docs/**`, `README.md` y `AGENTS.md`; excluye `__pycache__`, `.venv` y artefactos generados.

- **219 ocurrencias** en **27 ficheros** de código/documentación.
- **2 artefactos generados** quedan fuera del inventario: `vault/.obsidian/workspace.json` y `agents/workspace/test/coverage.json` (1 cada uno).
- `agents/` y `AGENTS.md`: **0 ocurrencias**.
- El diff de la feature sustituye **46 ocurrencias** y añade **47** (las nuevas son emergencia real o remisiones explícitas). En esta ronda se corrigieron **33 puntos**.

Desglose por naturaleza:

| Naturaleza | Ocurr. | Qué se hizo |
|---|---:|---|
| Nombres de API/constantes/campos | 103 | Se dejan: `pct_emergentes` (56), `RAMAS-EMERGENTES` (31), `ORIGENES_EMERGENTES` (6), `veredicto_kpi_emergencia` (6), `NIVEL_ORIGEN` (4). Renombrarlos rompe JSON, SQL o tests; el texto alrededor ya dice procedencia. |
| Prosa histórica o fuente externa | 23 | Se deja: `auditoria-llm.md` (14) e `investigacion-bibliografica-tribal.md` (9). Son documentos fechados o la fuente que ya distingue procedencia/emergencia. |
| Emergencia real o remisión correcta | 93 | Se deja: fenómeno (comportamiento/roles/protagonismo emergente), emergencia débil de Bedau, y frases que dicen «procedencia, no emergencia». |

| Fichero | Ocurr. | Estado |
|---|---:|---|
| `vault/01_PROYECTO/objetivo.md` | 25 | Corregidos título §3.2, niveles y frase «solo se mide la primera»; resto emergencia real. |
| `README.md` | 23 | 14 puntos corregidos; resto nombres, `RAMAS-EMERGENTES` y emergencia real. |
| `tribal/culture/kpi.py` | 22 | 1 comentario corregido; resto nombres/API y prosa correcta. |
| `vault/01_PROYECTO/arquitectura.md` | 20 | 4 corregidos (nivel, reetiquetado, índice); resto emergencia real o histórica. |
| `vault/01_PROYECTO/kpi-emergencia.md` | 19 | Documento nuevo; todo correcto. |
| `vault/01_PROYECTO/concepto.md` | 14 | Título/tabla/métrica de §8b, §15 y §16 corregidos; resto emergencia real. |
| `vault/01_PROYECTO/auditoria-llm.md` | 14 | Histórico fechado; se deja. |
| `tests/test_kpi.py` | 13 | Comentario y nombre de test corregidos; resto nombres. |
| `tribal/culture/grafo.py` | 10 | Docstring de `cuenta_kpi` corregido; resto nombres/API. |
| `vault/01_PROYECTO/investigacion-bibliografica-tribal.md` | 9 | Fuente externa; se deja. |
| `tribal/gate_f2.py` | 9 | 2 comentarios corregidos; resto nombres/API. |
| `docs/papers/manifest.json` | 8 | Clave `veredicto_kpi_emergencia` y motivos conceptuales; se deja. |
| `tribal/sim.py` | 7 | `RAMAS-EMERGENTES` y «protagonismo emergente»; se deja. |
| `tribal/culture/arbol.py` | 5 | 3 corregidos en ronda 2; resto nombre de constante. |
| `vault/01_PROYECTO/stack-tecnologico.md` | 4 | Emergencia real (cultura vs documentos); se deja. |
| `tests/test_puerta_f2.py` | 3 | Nombres/histórico; se deja. |
| `vault/01_PROYECTO/emergencia-seleccion.md` | 2 | Utilidad/frecuencia emergente; se deja. |
| `tribal/culture/propuestas.py` | 2 | `RAMAS-EMERGENTES`; se deja. |
| `tests/test_final.py` | 2 | `pct_emergentes`; se deja. |
| `tribal/store/repositorio.py` | 1 | `RAMAS-EMERGENTES`; se deja. |
| `tribal/store/esquema.py` | 1 | `RAMAS-EMERGENTES`; se deja. |
| `tribal/culture/tradiciones.py` | 1 | `RAMAS-EMERGENTES`; se deja. |
| `tribal/culture/beneficios.py` | 1 | `RAMAS-EMERGENTES`; se deja. |
| `tribal/cli.py` | 1 | Solo queda `pct_emergentes` (nombre). |
| `tests/test_ramas.py` | 1 | `RAMAS-EMERGENTES`; se deja. |
| `tests/test_era.py` | 1 | `RAMAS-EMERGENTES`; se deja. |
| `docs/art/README.md` | 1 | «Roles emergentes» (arte); se deja. |

**Dejadas con motivo explícito:** 103 nombres de API (no se renombran), 23 ocurrencias históricas/fuente (no se reescribe el pasado), y 93 de emergencia real o remisión (son correctas). No queda ninguna frase vigente que llame «emergencia» al porcentaje o al `origen`; `grep` de `nivel de emergencia|KPI de emergencia|emergentes por origen|emergencia por origen|mide la emergencia` en la documentación vigente solo devuelve el título de `kpi-emergencia.md`, que precisamente dice «el 50 % es procedencia, no emergencia». La auditoría fechada (`auditoria-llm.md`) conserva su «KPI de emergencia» como histórico.

## Criterios de aceptación

1. Metadatos verificados: sin cambios.
2. `objetivo.md` §3 y `arquitectura.md` distinguen procedencia de emergencia: sin contradicciones tras el barrido.
3. SQL documentado como procedencia: sin cambios en el SQL.
4. Coherente con RAMAS-EMERGENTES: se mide contra `mundo.nodos_semilla`.
5. Tres dimensiones en `vault/`: ahora son tres filas separadas, con fuente y sin umbrales universales.
6. Paper descartado y anotado: sin cambios.
7. Veredicto en `vault/` y manifiesto: sin cambios.
8. Verde: `1161 passed, 15 skipped`; ruff, format y mypy en verde; `harness gate success=True, ready=True`.

## Evidencia

```
$ uv run ruff check tribal/ tests/ agents/
All checks passed!
RUFF=0

$ uv run ruff format --check tribal/ tests/
103 files already formatted
FMT=0

$ uv run mypy tribal/ tests/
Success: no issues found in 103 source files
MYPY=0

$ uv run pytest -q
........................................................................ [  6%]
........................................................................ [ 12%]
........................................................................ [ 18%]
........................................................................ [ 24%]
........................................................................ [ 30%]
........................................................................ [ 36%]
........................................................................ [ 42%]
........................................................................ [ 49%]
........................................................................ [ 55%]
........................................................................ [ 61%]
........................................................................ [ 67%]
........................................................................ [ 73%]
........................................................................ [ 79%]
........................................................................ [ 85%]
.................s.ssssssssssss..s...................................... [ 91%]
........................................................................ [ 98%]
.......................                                                  [100%]
1161 passed, 15 skipped in 429.84s (0:07:09)
PYTEST=0

$ uv run python -m agents --json run harness gate
success=True ready=True message=ENTORNO LISTO — se puede trabajar.
  python            ok     ./.venv/Scripts/python.exe 3.12
  uv                ok     uv 0.10.7 (08ab1a344 2026-02-27)
  venv              ok     .venv presente
  AGENTS.md         ok     presente
  featureslist.json ok     presente
  current.md        ok     presente
  history.md        ok     presente
  subagentes        ok     lider, implementer, reviewer, explorer
  featureslist      ok     83 features · 21 pending · 1 in_progress · 48 done · 5 blocked · 8 discarded
  siguiente tarea   ok     KPI-EMERGENCIA — Metrica de emergencia: el 50% es procedencia, no emergencia [in_progress]
  paquete           ok     tribal/ presente (project.yml)
  pyproject         ok     presente
  tests             ok     49 ficheros de test
  pytest            ok     568 passed in 347.48s (0:05:47)
warnings=
```

Bloqueantes:

```
$ Select-String -Path vault/01_PROYECTO/arquitectura.md -Pattern "nivel de procedencia"
174: `origen.py` asigna el nivel de **procedencia** de concepto §8b

$ Select-String -Path tribal/cli.py -Pattern "procedencia"
396: "el porcentaje de nodos de procedencia por origen (`pct_emergentes`) "
442: "tick, el porcentaje fuera del seed y el de procedencia por origen, la era "
854: #: lista es de procedencia por `origen`; el KPI `pct_fuera_seed` mide otra
1115: hitos, los dos porcentajes de §3.2 (fuera del seed y procedencia por origen)

$ Get-Content vault/01_PROYECTO/objetivo.md | Select-Object -Skip 90 -First 4
conductual** (consecuencias observables, no necesariamente ventajosas). Hoy
solo está medida la **procedencia** (las dos cifras de arriba); las tres
dimensiones de emergencia todavía no se calculan. El detalle, las fuentes y lo
que falta están en `kpi-emergencia.md`.

$ Get-Content vault/01_PROYECTO/kpi-emergencia.md | Select-Object -Skip 45 -First 12
## 2. Las tres dimensiones (y la procedencia)
La procedencia no es una de las tres dimensiones: es el punto de partida. Las
tres que permiten afirmar emergencia son **novedad estructural**, **retención**
y **efecto conductual**, y se reportan por separado.
| **Procedencia** (no es dimensión de emergencia) | ... |
| **Novedad estructural** | ... |
| **Retención** | ... |
| **Efecto conductual** | ... |
```

Inventario (recuento actual):

```
$ python <regex emergencia|emergente|emergentes sobre tribal/agents/tests/vault/docs+README+AGENTS>
TOTAL 219 en 27 ficheros de código/documentación
 103  nombres de API/constantes/campos (pct_emergentes 56, RAMAS-EMERGENTES 31,
      ORIGENES_EMERGENTES 6, veredicto_kpi_emergencia 6, NIVEL_ORIGEN 4)
  23  prosa histórica/fuente (auditoria-llm 14, investigacion 9)
  93  emergencia real o remisión correcta
   +2 artefactos generados excluidos (vault/.obsidian, agents/workspace/test)
```

```
$ Select-String -Path tribal/*.py,tribal/culture/*.py,tribal/store/*.py,tests/*.py,README.md,vault/01_PROYECTO/objetivo.md,vault/01_PROYECTO/arquitectura.md,vault/01_PROYECTO/concepto.md,vault/01_PROYECTO/kpi-emergencia.md -Pattern "nivel de emergencia|niveles de emergencia|KPI de emergencia|emergentes por origen|emergencia por origen|mide la emergencia"
vault/01_PROYECTO/kpi-emergencia.md:1 # KPI de emergencia: el 50 % es procedencia, no emergencia
```

## Qué falta

- **`harness/progress/current.md` sigue con «(pendiente)»**: `harness` no expone acción de bitácora (`record` solo escribe `<agente>-<ID>.md`) y editar el progreso a mano está prohibido; lo dejo dicho para el líder.
- **`docs/papers/` no está versionado** (`.git/info/exclude`): el manifiesto y su README cambiaron solo en disco; el líder tendrá que `git add -f` o corregir la exclusión.
- **Sin test de redacción**: no hay comportamiento nuevo que testear. Un guard sobre `objetivo.md`/`concepto.md`/`kpi.py` cazaría futuras frases que llamen «emergencia» a la procedencia, pero no se añadió para no inventar alcance.
- **Novedad estructural, retención y efecto conductual** siguen sin medirse en código; la propuesta está en `kpi-emergencia.md` §5.
- No se ejecutó `test coverage_report` ni se commiteó.
