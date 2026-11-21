# reviewer · KPI-EMERGENCIA

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

# reviewer · KPI-EMERGENCIA — ronda 3 (final)

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado
- **Resumen:** los cuatro bloqueantes de la ronda 2 están corregidos, el inventario de 219 ocurrencias es reproducible y el muestreo de las tres categorías no deja ninguna frase vigente que llame «emergencia» al porcentaje o al `origen`. Sin cambios de lógica ni de SQL; el KPI medido sobre `tribu.db` sigue dando lo mismo.

## Ejecutado en esta sesión (no leído del informe)

- `uv run python -m agents --json run harness gate` → `success: true`, `ready: true`, 14 checks ok, `pytest: 568 passed in 353.13s`.
- `uv run pytest -q` → `1161 passed, 15 skipped in 443.40s (0:07:23)`.
- `uv run ruff check tribal/ tests/` → `All checks passed!`; `ruff format --check` → `103 files already formatted`; `mypy` → `Success: no issues found in 103 source files`.
- `uv run python -m tribal report kpi --db tribu.db --json` → `pct_fuera_seed 77.8` (21/27), `pct_emergentes 14.8` (4/27), 4/4 hitos, `umbral 50.0`, `veredicto false`. Es el mismo artefacto y el mismo resultado que publican `README.md` §7 y `arquitectura.md` §9.5; el diff de esta ronda no toca esa ruta.
- `git diff -- tribal/ tests/`: solo docstrings, comentarios, cadenas de ayuda y el nombre de un test (`test_la_emergencia…` → `test_la_procedencia…`). Ni el SQL, ni `UMBRAL_PCT`, ni `ORIGENES_EMERGENTES`, ni `pct_emergentes`, ni el veredicto cambian.
- Manifiesto: 25 entradas, 0 duplicados, 0 rutas inexistentes, `dolson-2019` descartado y su fuente en `docs/papers/descartados/`.
- Inventario reproducible: con la regex y exclusiones declaradas salen exactamente **219 ocurrencias en 27 ficheros** (sin `docs/papers/md` ni artefactos).

## Criterios

1. **Los cuatro bloqueantes de la ronda 2 — CUMPLIDO.**
   - `arquitectura.md:174`: «`origen.py` asigna el nivel de **procedencia** de concepto §8b». `grep "nivel de emergencia"` no deja coincidencias en documentación vigente.
   - `tribal/cli.py:396/442/854/1115`: las cuatro cadenas dicen «procedencia por origen»; `cli.py` solo conserva `pct_emergentes` como identificador.
   - `objetivo.md:92`: «Hoy solo está medida la **procedencia** … las tres dimensiones de emergencia todavía no se calculan». Ya no llama «primera» a la procedencia.
   - `kpi-emergencia.md` §2: cuatro filas, con **Procedencia** marcada «no es dimensión de emergencia» y **Novedad estructural**, **Retención** y **Efecto conductual** separadas. §5 tiene las tres subsecciones correspondientes.
2. **Inventario comprobado por muestreo — CUMPLIDO.**
   - **API/constantes (12 de 103):** `kpi.py:29` (SQL `AS pct_emergentes`), `:99` (campo), `:136` (salida); `grafo.py:221` (`emergentes = sum(... ORIGENES_EMERGENTES)`); `arbol.py:37` (`ORIGENES_EMERGENTES`); `gate_f2.py:62` (`ORIGENES_FUERA = ORIGENES_EMERGENTES`); `sim.py:131` y `repositorio.py:26` (`RAMAS-EMERGENTES`, nombre de feature); `test_final.py:76` (`kpi["pct_emergentes"]`); `test_kpi.py:52` (SQL literal); `README.md:136` (salida); `manifest.json:110` (`veredicto_kpi_emergencia`). Todos son nombres; el texto que los rodea ya dice procedencia.
   - **Prosa histórica (10 de 23):** `auditoria-llm.md:13, 268, 376, 387, 490, 523` — cabecera «**CERRADO el 2026-11-19**. Documento de análisis, no de implementación»; incluye el diagnóstico «el KPI presupone un árbol fijo» y la propuesta del seed. `investigacion-bibliografica-tribal.md:7, 77, 115, 436` — fuente externa que dice explícitamente que el 50 % es procedencia y no medida total de emergencia. Clasificación correcta; no son documentación viva del KPI.
   - **Emergencia real o remisión (12 de 93):** `arquitectura.md:588` («Procedencia no es emergencia»), `:592` (las tres dimensiones); `objetivo.md:84` («Las dos cifras miden procedencia, no emergencia»), `:52` (fenómeno); `concepto.md:184` (relaciones emergentes), `:330` (comportamiento emergente), `:336` (procedencia, no prueba de emergencia); `kpi-emergencia.md:63` (emergencia débil de Bedau), `:68` (Grimm no mide emergencia); `stack-tecnologico.md:120` (la cultura es lo emergente); `README.md:1843`; `docs/art/README.md:23`. Todas son fenómeno real o remisión correcta.
   - **Sin frase vigente que confunda:** la búsqueda de `nivel de emergencia|niveles de emergencia|mide la emergencia|cuentan como emergencia|emergencia por origen|emergentes por origen|Emergencia débil/real|no está emergiendo|medida total de emergencia` solo devuelve el título de `kpi-emergencia.md` (que dice justo «el 50 % es procedencia, no emergencia») y la auditoría cerrada. `emergiendo/emergido/emergen` solo aparece en «haya emergido cultura» (correcto), en la auditoría histórica y en la fuente de Bedau.
3. **Sin cambios de lógica ni SQL — CUMPLIDO.** El diff de `tribal/` es texto; el de `tests/` es un comentario y el nombre de un test. El SQL de `objetivo.md`/`kpi.py`/`test_kpi.py` es idéntico y `report kpi` sobre `tribu.db` reproduce 77.8 / 14.8 / `veredicto false`.
4. **Coherencia de las tres dimensiones — CUMPLIDO.** `kpi-emergencia.md` §2 (procedencia aparte + novedad/retención/efecto), §5 (tres subsecciones), `objetivo.md` §3.2 (tres dimensiones + procedencia medida) y `arquitectura.md` §8.1 (tres filas) dicen lo mismo. Las referencias `grafo.py:210/224/59` y `kpi.py:144` están al día.
5. **Verde — CUMPLIDO.** Gate `success=true/ready=true`; suite completa `1161 passed, 15 skipped`; ruff check, ruff format --check y mypy en verde.

## Bloqueantes

_(ninguno)_

## No bloqueante

- **Aritmética del inventario:** el total 219/27 sí es reproducible, pero la columna «API = 103» incluye 4 menciones de `NIVEL_ORIGEN` que no contienen `emergencia/emergente`; el desglose exacto de las tres categorías no cuadra al 100 %. La nota por fichero de `propuestas.py` dice «RAMAS-EMERGENTES» pero `:10` es «nodo emergente». Cosmético, no afecta a ninguna frase vigente.
- **`propuestas.py:10` y `test_puerta_f2.py:97`** usan «nodo emergente» para un nodo generado (no para el KPI). `gate_f2.py:407` ya pasó a «nuevos»; por consistencia se podrían cambiar, pero no llaman emergencia al porcentaje ni al `origen`.
- **`cli.py:396`** dice «porcentaje de nodos de procedencia por origen»; se lee algo forzado, mejor «porcentaje de procedencia por origen». Cosmético.
- **`docs/papers/` sigue en `.git/info/exclude`** (`git ls-files docs/papers` vacío): manifiesto y README solo están en disco. El líder debe `git add -f` o corregir la exclusión para que el veredicto de los criterios 6-7 viaje con el repo.
- **`harness/progress/current.md`** sigue con la bitácora en «(pendiente)»; el agente `harness` no expone acción para escribirla.
- **`concepto.md` §15** cambió el referente de «esos nodos» (los cuatro hitos) a todos los nodos activos; coincide con `objetivo.md` §3.2, pero es un cambio semántico que conviene que el líder confirme.
- **Sin test que fije la redacción:** no hay comportamiento nuevo que testear y la suite cubre el KPI, pero un guard sobre `objetivo.md`/`concepto.md`/`kpi.py` cazaría futuras frases que vuelvan a llamar emergencia a la procedencia. Opcional.
- **Secretos:** esta ronda solo toca documentación y comentarios; no hay superficie nueva que escanear.
