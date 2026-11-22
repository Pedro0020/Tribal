# implementer · PAPER-005

- **Fecha:** 2026-11-23
- **Veredicto:** ok

## Qué cambié (ronda 3: cerrado el bloqueante de prosa)

El control `--llm off` existe, es informativo y da **30.3 %** frente al **50.0 %** del `script` (seed 1, 3000 ticks). Se corrigen las tres frases que decían lo contrario y las dos del README que repetían la misma falsedad:

- `README.md`, «Puerta F2→F3» — dice que el control **sí existe** (33 activos `{arbol: 23, combinacion: 5, interaccion: 5, llm: 0}`, 30.3 % y `success=false`, frente a 50.0 % del `script`); lo que falta es la ablación con el modelo real y la métrica conductual.
- `README.md` §7 y §11 — misma corrección: no hay una corrida sobre `tribu.db` a igual configuración ni con `--llm http`, pero no se afirma que el canal no se apague.
- `vault/01_PROYECTO/afirmaciones-llm-cultura.json` — A1 `ablacion`: «no con esta afirmación: el control `--llm off` sí existe (30.3 % vs 50.0 %), pero no sobre `tribu.db` a igual configuración ni con el modelo real; el canal `relato` tampoco se ha apagado». A10 `ablacion`: «no con esta afirmación: `--llm off` sí existe (30.3 % vs 50.0 %), pero no con el modelo real ni con métrica conductual». Baseline y `falta` de A1/A10 alineados.
- `vault/01_PROYECTO/afirmaciones-llm-cultura.json` — A11 publica el contraste 30.3 % vs 50.0 % en `baseline` y `ablacion`, no solo la mención del control.
- `vault/01_PROYECTO/afirmaciones-llm-cultura.json` — `fecha` actualizada a **2026-11-22**.
- `vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md` — filas A1, A10 y A11 de la tabla alineadas con las frases corregidas.

No se toca nada más: ni código, ni tests (los recuentos siguen 11 / 8 cultura / 3 con ablación / 8 sin / 0 mecanismo), ni los números publicados (14.8 %, 50 %).

## Criterios de aceptación

1. **Metadatos del paper verificados.** Cumplido: `tests/test_validacion_llm_larooij.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita` (título L4-5, autores L7, DOI L2, año/volumen L1 y L9).
2. **Baselines, réplicas y ablaciones documentados.** Cumplido: 11 afirmaciones, 8 sobre cultura, 3 con ablación (A6, A7, A11) y 8 sin; A1 y A10 ya no niegan el control `--llm off`, sino que acotan qué falta.
3. **Realismo separado del mecanismo.** Cumplido y sin cambios: §3 del veredicto y `test_el_veredicto_separa_realismo_de_mecanismo_social`.
4. **Descartar si no encaja.** No aplica: `encaja_como_marco`, copia correcta.
5. **Veredicto en vault y manifiesto.** Cumplido y sin cambios.
6. **pytest y gate.** Cumplido: `1193 passed, 15 skipped in 487.23s`; `harness gate` → `success: true` (`600 passed in 411.74s`).

## Evidencia

```
$ uv run python -m tribal report gate-f2 --seeds 1 --ticks 3000 --crisis --llm off --json
off {'arbol': 23, 'combinacion': 5, 'interaccion': 5, 'llm': 0} 33 30.3 False

$ uv run python -m tribal report gate-f2 --seeds 1 --ticks 3000 --crisis --llm script --json
script {'arbol': 21, 'combinacion': 2, 'interaccion': 0, 'llm': 19} 42 50.0 True
```

```
$ uv run ruff check tribal tests
All checks passed!
```

```
$ uv run ruff format --check tribal tests
108 files already formatted
```

```
$ uv run mypy tribal/ tests/
Success: no issues found in 108 source files
```

```
$ uv run pytest tests/test_validacion_llm_larooij.py tests/test_llm_eval.py -q
............                                                             [100%]
12 passed in 0.40s
```

```
$ uv run pytest -q
........................................................................ [  5%]
........................................................................ [ 11%]
........................................................................ [ 17%]
........................................................................ [ 23%]
........................................................................ [ 29%]
........................................................................ [ 35%]
........................................................................ [ 41%]
........................................................................ [ 47%]
........................................................................ [ 53%]
........................................................................ [ 59%]
........................................................................ [ 65%]
........................................................................ [ 71%]
........................................................................ [ 77%]
........................................................................ [ 83%]
.................................................s.ssssssssssss..s...... [ 89%]
........................................................................ [ 95%]
.......................................................                  [100%]
1193 passed, 15 skipped in 487.23s (0:08:07)
```

```
$ uv run python -m agents --json run harness gate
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
      {"status": "ok", "check": "featureslist", "detail": "90 features · 24 pending · 1 in_progress · 52 done · 5 blocked · 8 discarded"},
      {"status": "ok", "check": "siguiente tarea", "detail": "PAPER-005 — Larooij y Tornberg (2025) - validacion de ABM con LLM [in_progress]"},
      {"status": "ok", "check": "paquete", "detail": "tribal/ presente (project.yml)"},
      {"status": "ok", "check": "pyproject", "detail": "presente"},
      {"status": "ok", "check": "tests", "detail": "53 ficheros de test"},
      {"status": "ok", "check": "pytest", "detail": "600 passed in 411.74s (0:06:51)"}
    ]
  },
  "warnings": [],
  "needs": []
}
```

## Frases finales

**1. README «Puerta F2→F3»:**

> **Ese `SUCCESS` es del backend guionizado, no de `tribal-llm`.** El guion propone, el motor valida y la tabla mide procedencia y reparto de frases; el `llm_ok` no dice nada de la calidad del modelo real hasta que la puerta se corra con `--llm http`. El control del canal **sí existe**: con `--llm off` y la misma semilla (seed 1, 3000 ticks) quedan 33 activos `{arbol: 23, combinacion: 5, interaccion: 5, llm: 0}`, `pct_emergentes` **30.3 %** y `success=false`, frente al **50.0 %** del `script`. Lo que falta es la ablación con el modelo real y la métrica conductual; se lee como prueba del mecanismo del motor, no como validez del modelo.

**2. A1 `ablacion`:**

> no con esta afirmación: el control `--llm off` sí existe (seed 1, 3000 ticks → 33 activos, `pct_emergentes` 30.3 % frente a 50.0 % con `script`), pero no se ha corrido sobre `tribu.db` a igual configuración ni con el modelo real; el canal `relato` tampoco se ha apagado

**3. A10 `ablacion`:**

> no con esta afirmación: el control `--llm off` sí existe (seed 1, 3000 ticks → `pct_emergentes` 30.3 % frente a 50.0 % con `script`), pero no se ha corrido con el modelo real ni con una métrica conductual

## Qué falta

- Nada bloqueante: las tres frases ya no niegan el control. Recuento sin cambios: 11 afirmaciones / 8 sobre cultura / 3 con ablación / 8 sin / 0 sostenidas como mecanismo.
- Sigue faltando la ablación de A1/A10 con el modelo real (`--llm http`) y sobre `tribu.db` a igual configuración, el canal `relato` apagado y una métrica conductual de retención/transmisión.
- No he commiteado ni cerrado la feature; eso queda para el líder.
