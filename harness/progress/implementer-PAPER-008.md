# implementer · PAPER-008

- **Fecha:** 2026-11-23
- **Veredicto:** ok

## Qué cambié

- `tribal/core/acciones.py` — `compartir` y `candidato_a_recibir`: transferencia de una ración (10) desde quien tiene **más de 75** de energía hasta un vecino con hambre (≤30) a ≤2 tiles; no crea energía ni toca saliencia, habilidades ni genoma. Añade `"compartir"` al vocabulario y al despacho de `aplicar`.
- `tribal/agents/instinto.py` — `elegir` (sin reparto, la política de siempre) y `elegir_con_reparto`; el tramo ocioso, después de enseñar y cuidar, comparte si hay candidato. No cambia la firma de `elegir` para no romper los `monkeypatch` de los tests.
- `tribal/config.py` — `SimConfig.reparto` (bool, **apagado por defecto**) y su validación.
- `tribal/sim.py` — `_elegir` según la config; `_aplicar_accion` mide consumo neto y transferencias; `_enterrar` cuenta muertes por inanición; `_reparto_json` publica eventos, energía movida, media/varianza/CV del consumo, varianza/CV de la energía y muertes por inanición; persistencia con `.get`.
- `tribal/gate_f1.py` — **corrección 3**: `medir_brazo(..., reparto=False)` y `medir_barrido(..., reparto=False)` llevan el mecanismo a los dos brazos; `Barrido.reparto` y `a_json()["reparto"]` publican con qué se midió.
- `tests/test_paper_winterhalder.py` — 7 tests del paper: metadatos, conservación sin bonificación, uso en el motor sin saliencia, ablación, ventaja en varianza/riesgo con capturas independientes, determinismo y denominador ausente, forma del resumen.
- `tests/test_puerta_f1.py` — **corrección 3**: `test_el_barrido_reproduce_el_limite_del_reparto` usa `medir_barrido((1, 2, 3, 4, 5), ticks=8000, reparto=True)` y fija el exceso `+3` (0 en calma, 3 en crisis) sin script ad hoc.
- `tests/test_divergencia.py` — fija el baseline exacto del barrido sin reparto: 1 extinción en calma y 1 en crisis.
- `tests/test_config.py` / `tests/test_cli_run.py` — nueva clave `reparto` (default `false` en config; presente en el JSON de `run`).
- `docs/papers/manifest.json` — `metadata_verificados` y `veredicto_reparto` corregidos: `>75`, población `159 -> 160`, exceso crisis−calma de extinciones de 0 (1/1) a +3 (0/3), calma 18→36 y 4→51 a 8000 ticks.
- `vault/01_PROYECTO/veredicto-winterhalder-1986.md` — cifras corregidas y método de medición; mismo encaje.
- `README.md` — «≥75» → «>75» y límite del reparto reescrito como exceso crisis−calma con baseline 1/1, más la nota de 8000 ticks.

## Criterios de aceptación

1. **Metadatos verificados antes de citar** — `uv run pytest -q tests/test_paper_winterhalder.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita`. Lee `docs/papers/md/winterhalder-1986.md`: título L5, revista L11, autor L17, fecha L20, DOI L23, páginas L39; el manifiesto marca `titulo/autores/anio/doi = true`.
2. **Reparto como reducción de varianza en `tribal/core`** — `uv run pytest -q tests/test_paper_winterhalder.py::test_el_resumen_publica_el_reparto_con_sus_medidas`. `acciones.compartir` vive en `tribal/core`; `resumen()["reparto"]` publica `eventos`, `energia_transferida`, `consumo_medio`, `consumo_varianza`, `consumo_cv`, `energia_varianza`, `energia_cv` y `muertes_inanicion`.
3. **El reparto no da bonificación directa al que comparte** — `uv run pytest -q tests/test_paper_winterhalder.py::test_compartir_no_crea_energia_ni_bonificacion tests/test_paper_winterhalder.py::test_el_motor_reparte_sin_premiar_al_que_comparte`. La suma de energías se conserva exactamente; saliencia 0, `saliencia.top == []`, sin hitos propios y sin habilidades nuevas. En el motor, el tick gasta solo el metabolismo y mueve 10 sin crear nada.
4. **La ventaja emerge del riesgo compartido** — `uv run pytest -q tests/test_paper_winterhalder.py::test_la_ventaja_es_menos_varianza_y_menos_riesgo`. Misma matriz de capturas (semilla 1, 8 foragers, 1200 ticks, capturas 0/40): sin reparto CV 0.00648 y 331 ticks con energía a cero; con reparto CV 0.00062 y 4 ticks. La media sube un 2,3 % solo por el tope de 100, no por un premio al dador.
5. **Si no encaja, PDF a `descartados/` y motivo en el manifiesto** — no aplica: veredicto `encaja`; el PDF sigue en `docs/papers/pdf/winterhalder-1986.pdf`.
6. **Veredicto en `vault/01_PROYECTO` y en el manifiesto** — `uv run pytest -q tests/test_paper_winterhalder.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita`. Comprueba `veredicto_reparto.veredicto == "encaja"` y que el documento del vault existe y contiene «Winterhalder (1986)» y «varianza».
7. **`pytest -q` verde y `harness gate` success=true** — evidencia abajo: `1207 passed, 15 skipped` y el gate con `"success": true`.

## Correcciones de la revisión

1. **Cifra de población corregida.** El vault decía `157 → 160`; lo medido es **`159 → 160`**. Se obtuvo promediando las diez corridas de `run(1200, seed, headless=True, config=SimConfig(seed=seed, individuos=12, reparto=...))` para `seed` 1-10. La energía media reproducible en este árbol es **`62.54` sin reparto y `63.25` con reparto** (misma media de `media_energia` de las diez corridas); el `62.54` coincide con la reproducción de la revisión. Salida literal de la medición:

   ```
   TOTAL inan 8 7 E 62.54 63.25 pob 159 160
   ```

2. **Extinciones como exceso, no como absoluto.** Reescrito en vault, manifiesto y README: el **exceso crisis − calma** pasa de **0** en el baseline (1 extinción en calma y 1 en crisis) a **+3** con reparto (0 en calma y 3 en crisis). Salida literal:

   ```
   reparto False ext calma 1 ext crisis 1 exceso 0
   reparto True  ext calma 0 ext crisis 3 exceso 3
   ```

   Además, a 8000 ticks el reparto no solo mueve la crisis: también mueve la calma (semilla 1: 18 → 36 vivos; semilla 3: 4 → 51), así que el «efecto pequeño» queda anclado a 1200 ticks.

3. **Reproducibilidad del barrido.** `medir_barrido(..., reparto=True)` enciende el mecanismo en los dos brazos y lo publica en `Barrido.reparto` / `a_json()["reparto"]`. El test `test_el_barrido_reproduce_el_limite_del_reparto` reproduce el exceso `+3` con las cinco semillas de 8000 ticks, sin script aparte; `test_la_crisis_no_es_el_regimen_favorable` fija el baseline 1/1.

4. **README alineado al código.** Dice «más de 75 de energía», que es la condición real (`dador.necesidades.energia > UMBRAL_REPARTO_DA`). El receptor sigue siendo `≤30` (`> 30` se rechaza). Se añadió la nota de 8000 ticks y el exceso crisis−calma.

## Evidencia

`uv run pytest -q`:

```
........................................................................ [  5%]
........................................................................ [ 11%]
........................................................................ [ 17%]
........................................................................ [ 23%]
........................................................................ [ 29%]
........................................................................ [ 35%]
........................................................................ [ 41%]
........................................................................ [ 47%]
........................................................................ [ 53%]
........................................................................ [ 58%]
........................................................................ [ 64%]
........................................................................ [ 70%]
........................................................................ [ 76%]
........................................................................ [ 82%]
...............................................................s.sssssss [ 88%]
sssss..s................................................................ [ 94%]
.....................................................................    [100%]
1207 passed, 15 skipped in 574.80s (0:09:34)
```

`uv run ruff check tribal/ tests/ agents/`:

```
All checks passed!
```

`uv run ruff format --check tribal/ tests/`:

```
110 files already formatted
```

`uv run mypy tribal/ tests/`:

```
Success: no issues found in 110 source files
```

`uv run python -m agents --json run harness gate`:

```json
{
  "success": true,
  "agent": "harness",
  "action": "gate",
  "message": "ENTORNO LISTO — se puede trabajar.",
  "data": {
    "ready": true,
    "errors": 0,
    "warnings": 0,
    "checks": [
      {"status": "ok", "check": "python", "detail": "./.venv/Scripts/python.exe 3.12"},
      {"status": "ok", "check": "uv", "detail": "uv 0.10.7 (08ab1a344 2026-02-27)"},
      {"status": "ok", "check": "venv", "detail": ".venv presente"},
      {"status": "ok", "check": "AGENTS.md", "detail": "presente"},
      {"status": "ok", "check": "featureslist.json", "detail": "presente"},
      {"status": "ok", "check": "current.md", "detail": "presente"},
      {"status": "ok", "check": "history.md", "detail": "presente"},
      {"status": "ok", "check": "subagentes", "detail": "lider, implementer, reviewer, explorer"},
      {"status": "ok", "check": "featureslist", "detail": "90 features · 22 pending · 1 in_progress · 54 done · 5 blocked · 8 discarded"},
      {"status": "ok", "check": "siguiente tarea", "detail": "PAPER-008 — Winterhalder (1986) - reparto como reduccion de varianza [in_progress]"},
      {"status": "ok", "check": "paquete", "detail": "tribal/ presente (project.yml)"},
      {"status": "ok", "check": "pyproject", "detail": "presente"},
      {"status": "ok", "check": "tests", "detail": "55 ficheros de test"},
      {"status": "ok", "check": "pytest", "detail": "614 passed in 496.96s (0:08:16)"}
    ]
  },
  "warnings": [],
  "needs": []
}
```

Medición del escenario controlado (semilla 1), repetible con
`_banda(1, reparto=False)` / `_banda(1, reparto=True)` de
`tests/test_paper_winterhalder.py`:

```
sin reparto: media 17569.38  CV 0.00648  ticks con energía a cero 331
con reparto: media 17976.88  CV 0.00062  ticks con energía a cero   4
```

## Qué falta

- El reparto sigue **apagado por defecto** (`reparto=false`): a 1200 ticks el efecto es pequeño y con reparto el exceso de extinciones en crisis sube a +3 a 8000 ticks. Para que la ventaja aparezca también en el ecosistema completo falta la premisa del paper: **capturas independientes por forager y tick** en `comer`. Queda anotado en el veredicto y en el manifiesto, no maquillado.
- No se ha tocado `agents/board.py`, `tribal-board.cmd` ni `opencode.json`; no hay commit ni bump de versión (es del líder).
