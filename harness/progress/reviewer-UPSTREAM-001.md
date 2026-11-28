# reviewer · UPSTREAM-001

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · UPSTREAM-001 — ronda 2

Verificado sobre el árbol de trabajo (sin commit). **Veredicto: aprobado.**
Los dos bloqueantes de la ronda 1 están cerrados y los cuatro huecos, también.
Todo lo que sigue se comprobó ejecutando, y las guardias nuevas se mutaron una a
una para ver que sus tests muerden.

## Criterios

1. **Parser sin filas fantasma — cumplido.**
   - Real: `run mutation run_mutation_testing --target tribal/culture/kpi.py
     --tests tests/test_kpi.py --max_mutants 2` → `total: 2`, `detail` con
     exactamente `[{GtE, killed}, {Gt, survived}]`. Ya no aparece `✘).`.
   - El round-trip real está en `test_imprime_el_informe_que_parsea_el_agente`:
     imprime con `main()`, pasa `capsys` a `_parse_report` y exige una sola
     fila con un superviviente y el aviso final presente.
   - Mutación: revertido el parser a «contiene ✔/✘» caen 6 tests, entre ellos
     `test_el_aviso_final_del_mutador_no_es_un_sitio`.
2. **Tope 20 atado — cumplido.**
   - `DEFAULT_MAX_MUTANTS = 20` y `MAX_MUTANTS = 20`; el test
     `test_el_tope_por_defecto_es_20_y_lo_comparte_el_agente` los ata.
   - Mutación: poner cualquiera de los dos a 21 hace caer ese test (probado por
     separado).
3. **GATE-3 mira el veredicto — cumplido.**
   - Sandbox con `HarnessAgent` real, `record` real (escribe la cabecera) e
     `init.sh` que devuelve `ready:true`:
     - sin informe → rechaza, sigue `in_progress`;
     - informe sin línea → rechaza;
     - `aprobado` + 0.4 → rechaza por GATE-4, sigue `in_progress`;
     - `aprobado` + 0.6 → acepta, `done`;
     - `rechazado` + 0.8 → rechaza por GATE-3, sigue `in_progress`;
     - `aprobado` + 0.8 → acepta, `done`.
   - Mutación: `if False:` en la guardia de rechazo hace caer
     `test_finish_rechaza_un_veredicto_de_rechazo_aunque_la_certeza_sea_alta`.
   - `discard`, `edit` y `remove` sobre features `pending` siguen en
     `True/True/True`; `test_harness_edit.py` (27), `test_harness_discard.py` y
     `test_harness_agent.py` en verde.
4. **`tools/` dentro de lint/format/mypy — cumplido.**
   - `ruff check tribal/ tests/ agents/ tools/` → All checks passed.
   - `ruff format --check tribal/ tests/ tools/` → 119 files already formatted.
   - `mypy tribal/ tests/ tools/` → Success: no issues in 119 source files.
   - `python tools/guardrail.py` → `OK guardrails - sin patrones prohibidos`.
5. **Error/timeout no se disfrazan de superviviente — cumplido.**
   - `MARKS` imprime `✔ killed` / `✘ survived` / `~ timeout` / `! error`, y el
     resumen añade `· error N`.
   - El `finally` solo restaura si algún mutante llegó a escribirse; un fallo de
     escritura produce `status: error` y no corre la suite. El BOM se lee con
     `utf-8-sig`.
   - Tests: `test_un_mutante_que_no_se_puede_escribir...`,
     `test_si_no_se_escribio_ningun_mutante_no_intenta_restaurar`,
     `test_un_bom_no_deja_el_modulo_en_cero_sitios`,
     `test_la_salida_distingue_error_de_superviviente`. Mutar el parser a
     `✘ survived` para los errores hace caer este último.
6. **Sin denominador no hay score — cumplido.**
   - Real con `tribal/__init__.py` (0 sitios): `score: null`, mensaje
     «Score de mutación n/a (0 evaluados) ... Sin mutantes evaluados no hay
     veredicto.» y warning propio.
   - Mutación: traducir `n/a` a `0.0` hace caer 3 tests.
7. **`success` exige un mutante evaluado — cumplido.**
   - `success = survivors == 0 and evaluados > 0`. El caso 0 sitios y el caso
     todo `error` devuelven `success: false` con el motivo en el mensaje.
   - Mutación: quitar `evaluados > 0` hace caer los dos tests de 0 evaluados.
   - Caso normal intacto: `era.py` → `success: true`, `score 100.0%`.
8. **Sin regresiones — cumplido.**
   - `harness gate` → `success=true, ready=true, 0 errors, 0 warnings`,
     `pytest 645 passed in 496.75s`.
   - Suite completa → `1301 passed, 15 skipped in 573.34s`.
   - Los ficheros mutados por la verificación (kpi, era) quedaron con el mismo
     SHA-256 y `git status` limpio para ellos.
9. **Lo no aplicado sigue documentado — cumplido.**
   - GATE-5/R-7 como referencia (sin Brier/CLV; el criterio de Tribal es el KPI
     de `vault/01_PROYECTO/objetivo.md`) y `--packet` fuera de alcance porque
     `record` no lo tiene. No hay métricas de trading fingidas.

## Certeza
Certeza: 0.9
(alta: los cinco criterios se verificaron ejecutando, los dos bloqueantes de la
ronda 1 tienen test que los cubre y las guardias nuevas se mutaron una a una.
Bajaría si el líder considera que «compartido» exige importar la constante en
vez de atarlas por test, o si apareciera un caso real de informe sin cabecera
`Veredicto` que se cierre con certeza alta.)

## Bloqueantes
_(ninguno)_

## No bloqueante
- `MAX_MUTANTS` sigue siendo un literal en el agente; el test lo ata a
  `DEFAULT_MAX_MUTANTS`, pero no se importa. Suficiente contra la regresión,
  no es una sola fuente.
- `mutation` no declara `owns` para `tools/` y `contracts.py` no lista ese
  recurso entre los que no tienen dueño.
- `crap_report` aplica la cobertura total del proyecto a cada función
  (documentado como proxy): orienta, no es cobertura del módulo.
- `mutate.main()` devuelve 0 cuando todos los mutantes son `error` (no hay
  supervivientes). El agente lo convierte en `success:false`, pero un usuario
  de shell ve un 0; un tercer código de salida sería más honesto.
- `_informe_reviewer` lee UTF-8 estricto: un informe escrito a mano en otra
  codificación revienta en vez de rechazarse. `record` ya lo impide.
- Un informe sin cabecera `Veredicto` (no escrito por `record`) se cierra con
  certeza alta; el código lo declara deliberado («si no hay ninguno, no hay
  rechazo que bloquear»).
- `harness/featureslist.json` sigue incluyendo `PERF-TESTS`, que no aparece en
  el informe del implementer; confirma que es intencionado (dato del dueño
  `harness`).
- `secrets scan` solo marca fixtures preexistentes en
  `agents/tests/test_secrets_agent.py`; no hay secretos nuevos.
