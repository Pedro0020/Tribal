# Reviewer — WORLD-RESUME

## Criterios
1. CUMPLIDO: con `data/world.db` de 60 ticks, `main(["run"])` (ventana) devuelve 0 y `app.bucle` se invoca con `(tick 60, 0)`; seed 42 sale de la DB. Verificado a mano, no solo por exit code.
2. CUMPLIDO: `test_run_fresh_en_la_ruta_por_defecto_empieza_de_cero` → `ticks==0`; `--fresh` sigue borrando base + `save_meta.json`.
3. CUMPLIDO: `--resume` → 180 ticks; headless sin `--db` → exit 2 «--resume necesita --db» (test_save:221).
4. CUMPLIDO: `error()` duplica a stdout **solo** si `not headless`. Headless real (`run --headless ... --resume` con base inexistente): stdout 0 bytes, mensaje en stderr, exit 2.
5. CUMPLIDO: 3 tests nuevos + test_save/test_telemetria actualizados (no relajados: 120/180 y `[60,120,180,240]` miden suma y conservación de histórico).
6. CUMPLIDO: `harness gate` propio → `success=true`, 862 passed, 0 warnings; ruff/format/mypy limpios (147 ficheros).

## Mutaciones (una por guardia)
- Anular `args.resume = True` en el guard de existencia → caen `test_run_sin_flags_reanuda`, `test_cli_reanuda_si_la_base_existe_y_suma_ticks` y el de telemetría (sin guard, la base se pisaría con tick 0).
- Quitar el `print` a stdout del helper → cae `test_error_sin_consola_tambien_sale_por_stdout`. Revertido; `git diff --stat` idéntico.

## Certeza
Certeza: 0.9
Confianza: gate verde en mi sesión, reanudación real comprobada extremo a extremo (tick/seed/bucle), mutaciones matan los tests correctos. Bajaría si el guard se aplicara a un `run --db` con base corrupta sin probarlo (cubierto en test_telemetria: 100 filas intactas).

## Bloqueantes
Ninguno.

## No bloqueante
- Ventana + `--seed/--config` sobre base existente: ahora el error es «al reanudar… no se pueden cambiar», que ya no sugiere `--fresh` (mismo exit 2, sin pérdida).
- En ventana, `error()` escribe texto plano en stdout; con `--json` la salida deja de ser JSON. Se distinguen por exit 2.
- El test de reanudación no afirma que `bucle` se llamó; lo comprobé a mano. `F`: `git status --short` sin `board.py`, `tribal-board.cmd`, `tribu.db` (`opencode.json` ya estaba trackeado).

VEREDICTO REVIEWER: aprobado
Certeza: 0.9
