# reviewer · PAPER-005

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado

# reviewer · PAPER-005 (ronda 3)

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado
- **Puerta ejecutada en esta sesión:** `uv run python -m agents --json run harness gate` → `success=true`, `pytest: 600 passed in 414.74s`; `ruff check` y `ruff format --check` en verde (108 ficheros); `mypy tribal/ tests/` sin errores (108 ficheros).

## Criterios

1. **Los tres sitios ya no niegan el control — CUMPLIDO.** Comprobado leyendo el texto y
   reproduciendo los números:
   - `README.md:1886-1894` («Puerta F2→F3») dice ahora que el control **sí existe** y da las
     condiciones: `--llm off`, seed 1, 3000 ticks → 33 activos
     `{arbol: 23, combinacion: 5, interaccion: 5, llm: 0}`, `pct_emergentes` **30.3 %** y
     `success=false`, frente al **50.0 %** del `script`; lo que falta se acota a la ablación con el
     modelo real y la métrica conductual.
   - `vault/01_PROYECTO/afirmaciones-llm-cultura.json`, A1 `ablacion`: «no con esta afirmación: el
     control `--llm off` sí existe (30.3 % vs 50.0 %), pero no sobre `tribu.db` a igual
     configuración ni con el modelo real». A10, en el mismo sentido: el control existe, falta el
     modelo real y la conducta.
   - A11 publica el contraste completo en `baseline` y `ablacion` (33 activos, 30.3 % vs 50.0 %,
     `success=false`), no solo la mención del control.
   Ejecutado por mí en esta sesión:
   `report gate-f2 --seeds 1 --ticks 3000 --crisis --llm off` → `success=false`, 33 activos,
   `{arbol: 23, combinacion: 5, interaccion: 5, llm: 0}`, 30.3 %; con `--llm script` → `success=true`,
   42 activos, 19 `llm`, 50.0 %. Los números y las condiciones del README y del inventario coinciden.
2. **Barrido: no queda ninguna frase vigente que diga que el canal no se apaga — CUMPLIDO.**
   Barrido sobre `README.md`, `vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md`,
   `docs/papers/manifest.json` y el inventario: las únicas apariciones de «no hay corrida con el
   inventor apagado» / «no se apaga el canal» están en mi informe de la ronda 2, que es histórico.
   El README §7 (L213-217) y §11 (L1268-1271) ahora dicen «el control existe… pero no se ha corrido
   sobre `tribu.db` a igual configuración ni con el modelo real», que es exacto.
3. **Recuento y test — CUMPLIDO.** El JSON da 11 afirmaciones, 8 con `afirma_cultura`, 3 con
   `ablacion` que empieza por «sí» (A6, A7, A11) y 8 con «no»; 0 sostenidas como mecanismo y A3 como
   único realismo. El test sigue fijando eso en `tests/test_validacion_llm_larooij.py:133-136`. Lo
   muté otra vez: A6 a «no: …» → falla `assert ['A7','A11'] == ['A6','A7','A11']`; restauré el JSON
   (SHA-256 `14ee66f78b141d5f`) y `tests/test_validacion_llm_larooij.py` +
   `tests/test_llm_eval.py` → 12 passed.
4. **Números publicados intactos y veredicto sin suavizar — CUMPLIDO.** `report kpi --db tribu.db`
   sigue dando 77.8 % (21/27), 14.8 % (4/27) y `veredicto False`; la tabla de README §11 conserva
   50.0 / 50.0 / 50.0 / 53.1 / 55.8 %; el veredicto mantiene «11 afirmaciones, 8 sobre cultura, 3 con
   ablación y 8 sin; 0 sostenidas como mecanismo social», y aclara que las tres ablaciones no son la
   que la regla pide. La corrección añade el contraste 30.3 % vs 50.0 %; no borra ni rebaja nada.
5. **Gate y suite — CUMPLIDO.** `harness gate` en verde en esta sesión (arriba), 600 tests; `ruff`,
   formato y `mypy` limpios. Coherencia manifiesto/vault/inventario/test: los cuatro dicen 11 / 8 /
   3 / 8 y el manifiesto y el veredicto apuntan a `vault/01_PROYECTO/afirmaciones-llm-cultura.json`;
   ambos JSON parsean (manifiesto 25 entradas, inventario 11 filas).

## Bloqueantes

Ninguno. El bloqueante de prosa de la ronda 2 está cerrado en los tres sitios y en las dos frases
adicionales del README; los números que las acompañan son los que produce el código.

## No bloqueante

- **A1, matiz de redacción:** «el canal `relato` tampoco se ha apagado» se lee mejor como «no se ha
  aislado el canal `relato`»: con `--llm off` se apaga todo el LLM, incluido el relato; lo que falta
  es una corrida con el relato apagado y el resto encendido. No cambia el «no» de la fila.
- **Comentario del test:** dice «Estado real del 2026-11-21» mientras el inventario tiene `fecha:
  2026-11-22`. Cosmético.
- **`ABLACION-001` en el backlog:** ya está actualizada a 11 / 8 / 3 / 8, pero tiene una errata,
  «cansar el control `--llm off`» por «correr». Es del dueño del backlog (`harness`).
- **Secretos:** `secrets scan` da 13 hallazgos, todos en `agents/tests/test_redaction.py` y
  `agents/tests/test_secrets_agent.py` (fixtures preexistentes); ninguno en `tribal/` ni en los
  ficheros de esta feature.
- No he commiteado ni cerrado la feature: queda para el líder con este veredicto.
