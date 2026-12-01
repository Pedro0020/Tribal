# reviewer · UI-CONTROLES

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · UI-CONTROLES (ronda 2)

## Criterios
1. Test espía — ✔. `test_el_bucle_pasa_el_frame_por_para_pantalla` (tests/test_render.py:476) fija `pygame.display.Info` a 800×600, envuelve `app.para_pantalla` y exige `llamadas` no vacía, `divisor == escala_que_cabe(...) == 2`, `zoom == 1`, entrada 960×558 y salida 480×279. 1 passed.
2. Mutación — ✔. `pantalla.blit(para_pantalla(frame, zoom, divisor), ...)` → `pantalla.blit(frame, ...)`: `1 failed, 16 passed`, y el que cae es exactamente ese test ("el bucle pintó sin pasar el frame por para_pantalla"). Restaurado, hash idéntico al backup.
3. `app.py` sin lógica nueva — ✔ (no demostrable byte a byte): el diff completo de app.py es la lógica de la ronda 1; no hay ganchos de test ni código de ronda 2. La igualdad con la ronda 1 no se puede probar porque esa ronda no se commiteó (ver no bloqueante).
4. Suite + gate — ✔. `harness gate`: los 10 checks ok, pytest `885 passed in 649.85s`, warnings [], ready (errors==0). ruff `All checks passed!`; mypy 147 ficheros sin issues.
5. `git status --short` — ✔. Solo featureslist, current.md, test_render.py, app.py, render.py y los dos informes. Sin `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni `tribu.db`.

## Certeza
Certeza: 0.90

El hueco que motivó el 0.82 está tapado: el test espía la llamada real en `bucle`, no solo la unidad, y la mutación cae solo ese test. Bajaría a 0.8 si se exigiera prueba de que app.py no cambió: sin snapshot de la ronda 1 no hay hash previo.

## Bloqueantes
(vacío)

## No bloqueante
- `app.py` tiene mtime 17:42, posterior a test_render.py (17:41) y al informe de la ronda 1: consistente con mutar/revertir, pero no con una prueba de igualdad de contenido. No hay snapshot de la ronda 1 contra el que comparar.
- `secrets scan`: 13 hallazgos, todos fixtures preexistentes en `agents/tests/` (test_redaction, test_secrets_agent); ninguno en el diff.
