# reviewer · INVENTOR

- **Fecha:** 2026-11-20
- **Veredicto:** aprobado

## Criterios

### Puerta y linters (ejecutados en esta sesión)
- `uv run python -m agents --json run harness gate` → `success=true`, `ready=true`, `errors=0`, "ENTORNO LISTO", `pytest: 542 passed in 438.83s`. Exit 0.
- `ruff check tribal/ tests/` → `All checks passed!` · `ruff format --check` → `99 files already formatted` · `mypy tribal/ tests/` → `Success: no issues found in 99 source files`.

### 1. Documentación honesta — **cumplido**
- `harness/progress/implementer-INVENTOR.md`: **9244 bytes, 94 líneas, termina en frase completa** («No hay commit ni cambio de versión: los hace el líder al cerrar»). Contiene criterios con sus mutaciones, la sección «La premisa de E2 no se reproduce a `HEAD`», la medida del turno y la evidencia. No está truncado.
- `README.md` §«El inventor propone aunque quede catálogo (E2): limpieza de intención» afirma explícitamente las tres cosas que exigía el encargo:
  1. «Las cifras con el backend de la puerta son **idénticas antes y después** de la feature»;
  2. «en `HEAD` ya había **19 nodos `origen="llm"` de 42 activos** (semilla 1, 3000 ticks, crisis) y el primero nacía en el **tick 101** con `caceria_dirigida` y `canto_ritual` todavía sin descubrir»;
  3. «El sesgo vivo de contenido está en `SISTEMA_PROPUESTA` («misma rama o adyacentes»), y eso pertenece a `RAMAS-EMERGENTES`».
  Además: «E2 cambia **qué ve y con qué se valida**, no la magnitud del canal» y «no multiplica los inventos». Ya no se lee como si E2 hubiera arreglado la magnitud.
- Las tres afirmaciones son ciertas y las he medido: F2 es idéntica byte a byte antes/después (ronda 1 con `HEAD` vs. hoy, `Compare-Object` sin diferencias) y la corrida de hoy da `42 activos · llm 19` con el primer `llm` en el tick 101 y `['caceria_dirigida', 'canto_ritual']` pendientes.

### 2. Test del orden — **cumplido**
- **M-orden** (bloques de `_intentar_combinacion` en el orden **real de `HEAD`**, catálogo antes y **sin** `return` anticipado, generado desde el `sim.py` actual): **1 failed** con
  `assert 'cuchillo_al_fuego' not in ['conservar_brasas', 'cuchillo_al_fuego', 'guijarro', 'lasca', 'observar_rayo']`.
  Cae por el observable correcto, no por la premisa vieja.
- **M1** (`sim.py` de `HEAD`, resto nuevo): **2 failed** — el del orden (`tests/test_inventor.py:329`, "el inventor pide antes de que el cruce curado entre en el grafo") y el e2e ("el inventor compone nodos `origen=llm` sin copiar el catálogo").
- **M2** (`propuestas.py` de `HEAD`, resto nuevo): **1 failed** con `Actual message: "catalogo: 'raedera' exige ('lasca', 'bifaz'), no ('lasca', 'no_existe')"`.
- La razón documentada coincide con lo que prueba el test: docstring del módulo y del test dicen ahora que «`HEAD` también llamaba al inventor, solo que después del catálogo» y que lo que fija el test es **qué ve el modelo** (`nodos` del prompt). Verificado en las dos direcciones con el código actual: nuevo → `nodos` sin `cuchillo_al_fuego`; orden de `HEAD` → lo incluye. La premisa falsa de la ronda 1 está retirada del test y del informe.

### 3. Re-verificación de lo ya aprobado
- **Criterio 1**: 600 ticks, semilla 1, backend que copia el catálogo solo si el prompt lo trae → **6 peticiones al inventor, 6/6 sin `catalogo`** en el estado; **5 nodos `origen=llm`** (101, 201, 301, 401, 501); al nacer el primero pendían `caceria_dirigida` y `canto_ritual`; `por_origen == {combinacion: 0, llm: 5}`.
- **Criterio 2**: `raedera` con `("lasca","no_existe")` → `prerrequisito` (nuevo) vs `catalogo` (M2); caso positivo con los padres de la plantilla → `origen="combinacion"`; experimento con `(0.0, 0.0)` → el prompt no lleva el cruce del mismo tick y tras `_drenar` conviven `llm_canto` y `cuchillo_al_fuego` con el resto del catálogo pendiente.
- **F2 idéntica**: semilla 1 → `42 · 21/2/0/19 · pct_fuera_arbol 50.0 · 30/19/11 · success=True`; semilla 3 → `46 · 23/4/0/19 · 50.0 · concentracion 0.941`. `Compare-Object` contra la ronda 1: sin diferencias. `success puerta: True`.
- **Determinismo**: `test_el_canal_del_inventor_es_determinista` en verde (1 passed aislado, 5/5 el fichero); la suite de la puerta completa también.
- **Alcance**: hashes de `tribal/culture/propuestas.py` (478cd2d67a8a) y `tribal/sim.py` (0a9cb4e6d67b) **idénticos a la ronda 2**; los únicos cambios de esta ronda son `tests/test_inventor.py` y `README.md`. Sin redistribuir el turno: `_proponer_si_toca` solo cambió de docstring y la distribución medida (6/6 reloj a 600 ticks; 28/30 reloj y 2/30 divergente a 3000) coincide con la documentada.

## Bloqueantes

_(ninguno)_

## No bloqueante

- El test del divergente ya no asserta `"catalogo" not in prompt` (lo sustituyó por la aserción de `nodos`); la cobertura del prompt sigue en el e2e, que M1 hace caer. No se pierde nada.
- El informe cita `pytest -q` (1124 passed) y la puerta ejecuta `tests/` (542 passed): son ámbitos distintos; la puerta es la que manda y está en verde.
- La línea de evidencia de F2 del informe usa un formato abreviado; los números coinciden con los medidos.
- `review_package` sigue marcando `_intentar_combinacion` y `validar` como funciones largas: preexistente, el diff no las alarga.
