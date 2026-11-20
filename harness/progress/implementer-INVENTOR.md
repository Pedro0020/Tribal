# implementer · INVENTOR

- **Fecha:** 2026-11-20
- **Veredicto:** ok

## Qué cambié (ronda 3: un test y el relato de la documentación; el producto no cambia)
- `tests/test_inventor.py`, `test_el_divergente_pregunta_al_inventor_aunque_el_catalogo_tenga_candidatos`: retirada la razón falsa de la ronda anterior (`HEAD` no devolvía `True` anticipado: también llamaba al inventor, solo que después del catálogo; por eso el número de peticiones no distingue los dos órdenes). El test fija ahora el observable real del reordenamiento: con azar `(0.0, 0.0)` el mismo experimento completa `cuchillo_al_fuego`, y el prompt que recibe el inventor **no** lo incluye en `nodos` (`assert "cuchillo_al_fuego" not in _estado_del_prompt(prompt)["nodos"]`), porque el código nuevo pide antes de que el cruce curado entre en el grafo; con el orden de `HEAD` pedía después y el prompt ya lo llevaba. El módulo del test se corrige en el mismo sentido.
- `README.md`, subsección E2: pasa a titularse «El inventor propone aunque quede catálogo (E2): limpieza de intención» y abre con el dato honesto: las cifras con el backend de la puerta son **idénticas antes y después**; en `HEAD` ya había 19 `origen="llm"` de 42 activos (semilla 1, 3000 ticks, crisis) y el primero nacía en el tick 101 con `caceria_dirigida` y `canto_ritual` pendientes. E2 no multiplica inventos: cambia qué ve el modelo y con qué se valida. El sesgo vivo de contenido está en `SISTEMA_PROPUESTA` («misma rama o adyacentes») y pertenece a `RAMAS-EMERGENTES`.
- Sin cambios de comportamiento en `tribal/sim.py` ni en `tribal/culture/propuestas.py` en esta ronda (el docstring de `_proponer_si_toca` con la medida del turno ya estaba).

## Criterios de aceptación
1. Con backend falso aparecen nodos `origen=llm` sin que el catálogo se agote.
   - `test_con_backend_falso_aparecen_nodos_llm_sin_agotar_el_catalogo`: 600 ticks, semilla 1, 12 individuos, crisis, backend falso que copia el catálogo **solo si el prompt se lo da** (`_modelo_que_lee` / `_propuesta_del_prompt`). Resultado: **6 de 6** peticiones al inventor sin `catalogo` en el estado y **5 nodos `origen="llm"`**, el primero con catálogo todavía sin descubrir (`set(COMBINACIONES) - ids nacidos` no vacío); `propuestas_llm["por_origen"]["llm"] == len(inventados)`.
   - Mutación M1 (`git show HEAD:tribal/sim.py`, resto nuevo): el test **cae** con `AssertionError: el inventor compone nodos 'origen=llm' sin copiar el catálogo` (con el catálogo en el prompt el falso propone curados y no nace ningún `llm`).
2. El catálogo pasa a ser un caso particular de validación, no la primera opción.
   - Validación: `test_el_catalogo_es_un_caso_mas_de_la_validacion_de_padres` asserta el **motivo**. `raedera` con `("lasca", "no_existe")` y `lasca` activa → nuevo: `prerrequisito: 'no_existe' no está activo`; M2 (`propuestas.py` de `HEAD`): **cae** con `Actual message: "catalogo: 'raedera' exige ('lasca', 'bifaz'), no ('lasca', 'no_existe')"`. Caso positivo cubierto: padres de la plantilla → `origen="combinacion"`.
   - Experimento: `test_el_divergente_pregunta_al_inventor_aunque_el_catalogo_tenga_candidatos`, azar `(0.0, 0.0)`, `cuchillo_al_fuego` disponible. Nuevo: `propuestas_solicitadas == 1`, el prompt del inventor no lleva `cuchillo_al_fuego` en `nodos`, y tras `_drenar` conviven `llm_canto` (`origen="llm"`) y el cruce curado, con el resto del catálogo pendiente. Mutación M-orden (bloques de `_intentar_combinacion` en el orden de `HEAD`: catálogo antes, sin `return` anticipado): **cae** en `assert 'cuchillo_al_fuego' not in ['conservar_brasas', 'cuchillo_al_fuego', 'guijarro', 'lasca', 'observar_rayo']`.

## La premisa de E2 no se reproduce a `HEAD`: lo que de verdad cambia
Medido con el backend de la puerta (`backend_guionizado`, semilla 1, 3000 ticks, crisis) antes y después de la feature:
```
activos 42 · origenes {'arbol': 21, 'combinacion': 2, 'interaccion': 0, 'llm': 19} · pct_fuera_arbol 50.0 · propuestas 30/19/11 · ok True
```
Es la misma salida que en `HEAD`: **19 nodos `origen="llm"` de 42 activos** y el primero en el **tick 101** con `caceria_dirigida` y `canto_ritual` todavía sin descubrir (`_proponer_si_toca` ya existía). Por lo tanto `origen=llm` no era residual por el catálogo en el prompt: INVENTOR es **limpieza de intención** —el inventor propone sobre lo que la tribu tiene y el catálogo pasa a validación—, no un arreglo de magnitud. El sesgo vivo de contenido está en `SISTEMA_PROPUESTA` («misma rama o adyacentes») y pertenece a `RAMAS-EMERGENTES`; no se toca aquí. F2 queda idéntica (misma tabla, mismas saliencias); el canal `relato` no se roza (`relato.NODOS == ("ritual", "mito")`, un `llm_*` nunca pasa por ahí: el contenido del inventado lo compone `validar` anclado a los dos padres).

## Turno del inventor: medido
Semilla 1, crisis, backend guionizado, instrumentando `_solicitar_propuesta_llm` y sus dos llamantes:
```
600 ticks:  {'reloj': 6}                 (intentos divergentes: 6)
3000 ticks: {'reloj': 28, 'divergente': 2} (intentos divergentes: 8)
```
A 600 ticks el experimento no llega a pedir (0/6); a 3000 sí (2/30). El reloj pide en el primer tick de cada ventana de 100 y corre después del bucle, así que el divergente solo abre el turno si cae en ese mismo tick. Documentado en `_proponer_si_toca` y en el README; no se redistribuye el turno (es cadencia del inventor, fuera del alcance de E2).

## Evidencia
```
$ uv run pytest -q tests/test_inventor.py
.....                                                                    [100%]
5 passed in 2.70s

$ uv run pytest -q
........................................................................ [  6%]
........................................................................ [ 12%]
........................................................................ [ 18%]
........................................................................ [ 25%]
........................................................................ [ 31%]
........................................................................ [ 37%]
........................................................................ [ 44%]
........................................................................ [ 50%]
........................................................................ [ 56%]
........................................................................ [ 63%]
........................................................................ [ 69%]
........................................................................ [ 75%]
........................................................................ [ 82%]
............................................................s.ssssssssss [ 88%]
ss..s................................................................... [ 94%]
..........................................................               [100%]
1124 passed, 15 skipped in 459.15s (0:07:39)

$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
99 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 99 source files

# M1: git show HEAD:tribal/sim.py > tribal/sim.py  (propuestas.py nuevo)
E       AssertionError: el inventor pide antes de que el cruce curado entre en el grafo
E       assert 'cuchillo_al_fuego' not in ['conservar_brasas', 'cuchillo_al_fuego', 'guijarro', 'lasca', 'observar_rayo']
E       AssertionError: el inventor compone nodos `origen=llm` sin copiar el catálogo
FAILED tests/test_inventor.py::test_el_divergente_pregunta_al_inventor_aunque_el_catalogo_tenga_candidatos
FAILED tests/test_inventor.py::test_con_backend_falso_aparecen_nodos_llm_sin_agotar_el_catalogo
2 failed, 3 passed in 2.84s

# M2: git show HEAD:tribal/culture/propuestas.py > tribal/culture/propuestas.py  (sim.py nuevo)
E         Actual message: "catalogo: 'raedera' exige ('lasca', 'bifaz'), no ('lasca', 'no_existe')"
FAILED tests/test_inventor.py::test_el_catalogo_es_un_caso_mas_de_la_validacion_de_padres
1 failed, 4 passed in 2.93s

# M-orden: catálogo antes que el inventor (orden real de HEAD, sin `return` anticipado)
E       assert 'cuchillo_al_fuego' not in ['conservar_brasas', 'cuchillo_al_fuego', 'guijarro', 'lasca', 'observar_rayo']
FAILED tests/test_inventor.py::test_el_divergente_pregunta_al_inventor_aunque_el_catalogo_tenga_candidatos
1 failed, 4 passed in 2.81s

# F2 sin cambios (semilla 1, 3000 ticks, script síncrono)
activos 42 origenes {'arbol': 21, 'combinacion': 2, 'interaccion': 0, 'llm': 19} pct 50.0 propuestas 30 19 11 ok True
```

## Qué falta
- No se ejecutó `./init.sh` ni `make` (bash del PATH es WSL roto, según la indicación): la verificación es la suite completa más los tres linters.
- El sesgo de magnitud de `origen=llm` (prompt con «misma rama o adyacentes») queda para `RAMAS-EMERGENTES`; INVENTOR no lo cambia y el README ya no sugiere lo contrario.
- El turno por reloj monopoliza la ventana a 600 ticks (0/6 desde el divergente; 2/30 a 3000). Documentado, no redistribuido.
- No hay commit ni cambio de versión: los hace el líder al cerrar.
