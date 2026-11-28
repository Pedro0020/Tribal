# implementer · PAPER-020

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié

- `tribal/llm/esquema.py` — el `SISTEMA` del decididor pasa a «selector heurístico acotado» y niega la simulación humana; los prompts de narración, diálogo, relato, era y propuesta dicen «redactas» en vez de «eres un homínido/cronista/inventor». Docstring del módulo alineado.
- `tribal/llm/eval.py` — `evaluar()` publica `narracion {corridas, ok, fallos}` en su propio contador, después de la elección y sobre un hecho ya decidido; el hito del cronista usa **la acción elegida** (`elegida`, con fallback «nada (sin decisión)» si no hubo), no la esperada; `backend_competente` responde al canal de texto en vez de devolver 500.
- `tests/test_paper_gao_2025.py` (nuevo, 10 tests) — metadatos de la copia, veredicto en manifiesto+vault, PDF en `pdf/`, framing de prompts e informes, separación elección/narración en las tres direcciones y el hito con `elegida`.
- `tests/test_llm_eval.py` — el JSON del eval fija `narracion`.
- `docs/papers/manifest.json` — `gao-2025` gana `metadata_verificados` (DOI `false`: no está en la copia) y `veredicto_encuadre` (encaja).
- `vault/01_PROYECTO/veredicto-gao-2025.md` (nuevo) — metadatos, veredicto, encaje, demostración de la separación y lo que no se sostiene.
- `vault/01_PROYECTO/auditoria-llm.md` — §2.4 y §2.9 describen el selector y los dos contadores; §1 actualiza el porcentaje del stub (9,5 % → 9,6 %). **Tras la revisión:** §2.4 ya no dice que relato y era «declaran que no simulan la mente» (solo `SISTEMA_DIALOGO` lo dice) y la observación del genoma se corrige: la `persona` sí viaja en el `estado` (auditoría C1).
- `vault/01_PROYECTO/afirmaciones-llm-cultura.json` — A5 con la cifra remedida (9.6 %).
- `README.md` — intro, párrafo de `persona`, nueva sección «El modelo es un selector acotado, no un sustituto de una persona», sección de `llm eval` con `narracion`, y las salidas medidas que cambió el prompt (stub 9,6 % (1407/14617); ejemplo de `report diary`).

## Correcciones tras la aprobación del reviewer

1. **Hito con la acción elegida, no la esperada.** `tribal/llm/eval.py` construía
   `hito = f"el individuo eligió {caso.esperada}…"`, así que con una elección
   errónea el cronista narraba un hecho que no ocurrió. Ahora usa `elegida`
   (fallback «nada (sin decisión)» cuando no hay decisión).
   Test nuevo: `test_el_cronista_narra_la_accion_elegida_no_la_esperada` elige un
   escenario donde `elegida != esperada` (hambre-4: esperada `comer`, elegida
   `descansar`) y exige que el `Hito:` del prompt de narración nombre
   `descansar` y no `comer`. Comprobé la mordida: con `caso.esperada` el test
   falla (`assert 'eligió descansar en hambre-4' in 'Hito: … eligió comer en
   hambre-4…'`); con `elegida` pasa.
2. **Dos frases de `auditoria-llm.md` §2.4.** (a) «Diálogo, relato y era …
   también declaran que no simulan la mente» → solo `SISTEMA_DIALOGO` lo dice
   literalmente; relato y era solo dicen «Redactas». (b) «el genoma … no llegan
   al prompt salvo un estado plano de números» → el system prompt sigue siendo
   único, pero la `persona` (genoma, temperamento, habilidades, saliencia e
   hitos) viaja en el `estado` desde la auditoría C1.

No se ha vuelto a correr la puerta completa tras estos dos cambios (el líder
pidió la verificación acotada): el cambio es un dato del hito y dos frases de
documentación, sin tocar contadores ni lógica del motor.

## Criterios de aceptación

1. **Metadatos verificados en la copia.**
   `uv run pytest -q tests/test_paper_gao_2025.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita -v`
   El test lee `docs/papers/md/gao-2025.md`: título (L43-44), cuatro autores (L46-73), año (L75/L103) y comprueba que el DOI de PNAS **no** aparece en la copia. El manifiesto marca `doi: false`, `doi_copia: null` y guarda `doi_publicado: 10.1073/pnas.2501660122` con la fuente del preprint.

2. **El LLM se presenta como selector heurístico acotado, no como simulador humano.**
   `uv run pytest -q tests/test_paper_gao_2025.py::test_los_prompts_presentan_un_selector_acotado tests/test_paper_gao_2025.py::test_los_informes_presentan_el_modelo_como_selector -v`
   Fija que `SISTEMA` contiene «selector heurístico acotado» y «no simulas», que ningún prompt empieza con «Eres un homínido», y que README dice «no un sustituto de una persona» y «no distingue calidad». Reescritos 6 prompts de `esquema.py`, 4 pasajes de README y 2 de `auditoria-llm.md`.

3. **Las elecciones se validan por separado de la narración.**
   `uv run pytest -q tests/test_paper_gao_2025.py tests/test_llm_eval.py -v` → 18 passed.
   - `test_llm_eval_publica_eleccion_y_narracion_por_separado`: `acierto` y `narracion` son contadores distintos.
   - `test_la_narracion_no_altera_la_eleccion`: un cronista que dice «la tribu debió huir y no beber» deja `acierto`, `aciertos`, `corregidas` y `sin_decision` idénticos (20/20, 0 correcciones) y el test comprueba que cada corrida emite una petición de elección (con `enum`) y otra de narración (solo `texto`).
   - `test_una_narracion_rota_no_convierte_una_eleccion_valida_en_fallo`: `narracion` 0/20 y `acierto` 1.0.
   - `test_una_eleccion_invalida_no_se_arregla_con_la_narracion`: `{"accion": "volar", "razon": "el narrador dice que beba", "dialogo": "bebe"}` se corrige por reglas a `comer`, `razon` empieza por «corrección del motor» y `dialogo`/`objetivo` quedan vacíos.
   - `test_el_cronista_narra_la_accion_elegida_no_la_esperada`: el `Hito:` del cronista nombra `elegida`, no `esperada`.

4. **Si no encaja: PDF a `descartados/` + motivo.**
   Encaja, así que no se mueve. `uv run pytest -q tests/test_paper_gao_2025.py::test_si_encaja_el_pdf_sigue_en_pdf_y_no_en_descartados -v` comprueba que `path` no contiene `descartados`, que el PDF está en `pdf/` y que no hay copia en `descartados/`.

5. **Veredicto en `vault/` y manifiesto.**
   `uv run pytest -q tests/test_paper_gao_2025.py::test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault -v` exige `veredicto == "encaja"` con motivo, cómo encaja y qué no sostiene; `vault/01_PROYECTO/veredicto-gao-2025.md` existe y cita el manifiesto.

6. **`pytest -q` verde y `harness gate` success=true.**
   En la ronda anterior: `uv run pytest -q` → 1355 passed, 15 skipped; `harness gate` → `success=True`, `ready=True`, `699 passed in 543.09s`. En esta ronda la verificación acotada pedida por el líder: 18 passed en los dos ficheros, ruff y mypy limpios.

## Evidencia

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
128 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 128 source files
```

```
$ uv run pytest -q tests/test_paper_gao_2025.py tests/test_llm_eval.py
..................                                                       [100%]
18 passed in 0.45s
```

```
$ uv run pytest -q tests/test_paper_gao_2025.py -v   (ronda de la aprobación)
tests/test_paper_gao_2025.py .........                                   [100%]
9 passed in 0.35s
```

```
$ # mordida del test nuevo: volviendo a caso.esperada
$ uv run pytest -q tests/test_paper_gao_2025.py::test_el_cronista_narra_la_accion_elegida_no_la_esperada
>       assert f"eligió {elegida} en {caso.nombre}" in hitos[0]
E       assert 'eligió descansar en hambre-4' in 'Hito: el individuo eligió comer en hambre-4\n…'
1 failed in 0.37s
$ # con elegida
18 passed
```

```
$ uv run python -m tribal llm eval --json   (campos resumidos)
{'escenarios': 20, 'corridas': 20, 'aciertos': 20, 'acierto': 1.0,
 'corregidas': 0, 'sin_decision': 0,
 'narracion': {'corridas': 20, 'ok': 20, 'fallos': 0}}
detalle[0]= {'escenario': 'sed-1', 'replica': 1, 'esperada': 'beber',
             'elegida': 'beber', 'acierto': True, 'corregida': False}
```

```
$ uv run python -m tribal run --headless --json --llm stub --llm-sincrono --ticks 1200 --seed 42
{'llm': 1407, 'instinto': 13210, 'total': 14617, 'pct_llm': 9.6}
```

```
$ uv run python -m tribal report diary --llm stub --llm-sincrono
seed 42  ticks 600  llm stub  entradas 5  narradas 5  dialogos 0
      2  primer_fuego       ind 3   la presa cayó entre varios y la carne alcanzó para todos
      6  primer_rito        ind 3   el grupo reconoció en sí mismo lo que antes solo hacía
      7  primera_tradicion  ind 9   el humo subió y nadie volvió a mirar atrás
     13  primera_caza_grupo ind 3   el gesto se repitió sin que nadie lo mandara
     86  primera_palabra    ind 11  el viejo se fue y su memoria se quedó en los suyos
```

```
$ uv run python -m agents --json run harness gate   (ronda de la aprobación)
success= True
message= ENTORNO LISTO — se puede trabajar.
pytest: 699 passed in 543.09s (0:09:03)
ready= True
```

Nota de entorno: esta máquina Windows no tiene `make` ni bash utilizable desde
PowerShell, así que ejecuté los comandos de los targets (`ruff`, `ruff format`,
`mypy`, `pytest`) directamente, y `./init.sh` a través del agente `harness`, que
es quien lo invoca con Git Bash y devuelve el JSON.

## Qué falta

- **La calidad del selector no se mide.** Con `acierto` saturado (20/20 del
  instinto y 20/20 del backend competente) no hay número que distinga al 3B; se
  declara no medida en README, vault y manifiesto. Una métrica de calidad
  exigiría otra batería con acciones no triviales y el modelo real, fuera de
  este alcance.
- **El prompt nuevo no se ha corrido contra Ollama**: el repo no tiene servicio
  aquí, así que el efecto del encuadre en la conducta del 3B no está medido; lo
  que sí está fijado es el contrato (enum, validación, separación de canales).
- **El porcentaje del stub cambió** de 9,5 % a 9,6 % porque el hash del prompt
  cambió; deja de ser comparable con las cifras históricas de `history.md`, y
  así se anota.
- No he tocado `agents/board.py`, `tribal-board.cmd` ni `opencode.json`, ni he
  commiteado.
