# reviewer · ABLACION-001

- **Fecha:** 2026-11-29
- **Veredicto:** aprobado

# reviewer · ABLACION-001 (ronda 3)

## Criterios

1. **Cada canal con ablación medida, semillas fijas** — cumplido. `ablaciones.md`
   tiene tabla propia para los 7 canales (`llm` stub/script/http, `ensenanza`,
   `imitacion`, `combinacion`, `interaccion`, `persona`, `relato`), todas con
   semillas 1-3 × 1200 ticks; el JSON publica `canal`/`semillas`/`ticks` en las
   11 afirmaciones y `ablacion_http` en A1/A2/A6/A10/A11.
2. **KPI antes/después publicado, caída o su ausencia escrita** — cumplido.
   Deltas por semilla en el vault y en el JSON; los ceros se publican (`relato`
   0.0 en las tres semillas) y A1/A6/A11 dicen que `http` no mueve el KPI.
3. **Sin ablación ⇒ no sostenida en README y vault** — cumplido. README:
   «A4, A5 y A9 siguen sin ablación; 0 se sostienen como mecanismo»;
   `afirmaciones-llm-cultura.json` trae `sostenida: false` en las 11 y
   `tests/test_validacion_llm_larooij.py` lo asserta.
4. **Un test cae si se elimina la ablación** — cumplido, mutado por mí:
   `config_despues = base` en `tribal/culture/ablacion.py` → 5 failed
   (ensenanza/imitacion/combinacion/interaccion/relato). Restaurado byte a byte.

### Huecos de la ronda 2

- **CLI cableado** — cumplido y mutado por mí. `fps=args.fps` → `0.0`:
  `test_la_cli_cablea_fps_y_timeout_a_correr_ablacion` y el de `--fps -1` en
  rojo (2 failed). `timeout=args.timeout` → `None`: 1 failed. El test de
  `--fps -1` envenena `_correr_lado` y sale con 2 sin medir. `tribal/cli.py`
  restaurado byte a byte (hash idéntico al backup).
- **JSON sin media suelta** — cumplido: los cinco `ablacion_http` tienen
  `corridas` A/B con sus 3 semillas, `repetible: false`, `lectura`, y **cero**
  `delta`/`kpi_antes`/`kpi_despues`/`por_semilla` en primer nivel.

### JSON restaurado (riesgo declarado) — auditado, pierde nada

- JSON válido, UTF-8 sin BOM, 742 líneas LF, 0 `\ufffd`, sin mojibake
  (`Ã`/`Â`), **11 afirmaciones** con los mismos IDs que HEAD y todos los campos
  de HEAD presentes en cada una (`set(HEAD) - set(nuevo)` vacío); `afirmacion`,
  `donde` y `tipo` idénticos a HEAD — no es una versión vieja.
- Cada afirmación conserva su `ablacion` con `canal`, `semillas`, `ticks`,
  `kpi_antes`, `kpi_despues`, `delta`, `por_semilla` y un `falta` no vacío
  (81-212 chars); A4/A5/A9 con `canal: null` + nota del motivo.
- `git diff`: 603 insertadas / **22 borradas**, todas sustituciones puntuales de
  `"ablacion": "..."` y `"falta": "..."` (strings) por el objeto/ttexto nuevo,
  dentro de la misma afirmación. Aditivo y coherente.
- Números coincidentes en los tres sitios: `llm` stub 17.9→30.3 / 28.1→30.3 /
  20.7→28.1 (media 22.2→29.6, Δ+7.3 = veredicto.md); `script` 45.5/41.7/37.8 →
  30.3/30.3/28.1 (Δ-12.1, A6 seed 2 **41.7→30.3**, A11 37.8-45.5, 7 nodos);
  A7 seed 2 concentración **0.400 < 0.5**; http A = 2.2/0.0/2.3 (media 1.5),
  B = 2.2/-2.1/0.0 (media 0.0), 0 nodos, 18/0/18 en A seed 1 — exactamente lo
  que publican README y `ablaciones.md`.

### Puerta (autoritativa, ejecutada por mí)

```
uv run pytest -q                      -> 1471 passed, 15 skipped in 693.61s
harness gate                          -> success=true, todos los checks ok
                                         (pytest 815 passed in 608.60s)
ruff check / format --check / mypy     -> All checks passed / 141 ya formateados
                                         / Success: no issues in 141 files
git status --short                    -> sin board.py, tribal-board.cmd,
                                         opencode.json, tribu.db, *.orig/*.rej
```

`secrets scan` devuelve `success=false` solo por fixtures de
`agents/tests/test_secrets_agent.py` (fichero **sin modificar** contra HEAD) y
por falta de `detect-secrets`: preexistente, no de esta feature.

## Certeza

Certeza: 0.87

Alta porque la puerta, la suite completa, ruff/mypy y cinco mutaciones propias
pasan/caen donde deben, y el JSON coincide cifra a cifra con el vault y el
README además de conservar todos los campos de HEAD. Baja de 1.0 porque el
contenido no commiteado de la ronda 2 se restauró desde un snapshot y no hay
byte de referencia con el que comparar el texto de `falta`/notas (solo su
coherencia y campos); y porque el barrido de secretos sigue en rojo por
fixtures preexistentes.

## Bloqueantes

_(ninguno)_

## No bloqueante

- Quedan en el árbol `agents/board.py`, `tribal-board.cmd`, `opencode.json`
  (19-20 nov) y `tribu.db` (artefacto de tests): existen pero están en
  `.git/info/exclude`/`.gitignore` y no aparecen en `git status`. Limpiarlos es
  tarea aparte.
- `secrets scan` en rojo por fixtures de test preexistentes; conviene un
  baseline de `detect-secrets` para que la señal deje de ser ruido.
- La fila `http` sigue sin ser determinista (Δ 1.5 vs 0.0) y el JSON ya lo
  publica como dos corridas con `repetible: false`: correcto, pero ninguna
  afirmación sobre `tribal-llm` podrá sostenerse hasta medir con
  `sincrona=True` y ventana suficiente.
