# reviewer · PERF-TESTS

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · PERF-TESTS

## Criterios
1. **Cumplido.** `--durations` antes/después: 713.09 s → 657.65 s.
2. **Cumplido con matiz.** 94.36+84.56+49.50 = 228.42 s = **32 %** de 713, no 41 %. El informe lo dice honestamente (32 %); el 41 % del enunciado no se reproduce.
3. **Cumplido.** `git diff` de tests: solo fixtures/plumbing; **0** aserciones, semillas, ticks ni umbrales cambiados (líneas 466-469 de divergencia, margen 1.10, `(1,1)`, `(0,3)`, `run(600,42)` intactos). Identidad reproducida a 8000 ticks: seed1 calma nac=40/pt=131835, crisis nac=27/pt=103827, `Brazo` == `medir_brazo` campo a campo, balance 0.
4. **Cumplido.** README §8.1 con el motivo: barridos = aserción; `test_final`/hashseed necesitan procesos separados.
5. **Cumplido.** `harness gate` → `success:true`, `846 passed in 581.78s` (reproduce el 584.15 del informe).

## Certeza
Alta: gate ejecutado en esta sesión, identidad exacta del `Brazo` verificada por script, aserciones intactas en el diff, cache sin fuga de estado. Bajaría si hubiera que fiarse del total 657.65 s sin medirlo (no lo repetí: 11 min); la ganancia dominante (reproduccion 0 s por cache) sí está medida y el gate es consistente. Matices no bloqueantes abajo.

## Bloqueantes
Ninguno.

## No bloqueante
- **Cache y monkeypatch:** la clave no incluye `PROB_INTENTO_DIVERGENTE`/`PROB_COMPLETAR_COMBINACION`, pero ningún consumidor cacheado (`test_divergencia:463`, `test_reproduccion:120`) corre bajo parche; los tests que parchean usan 600 ticks u otra config. `Brazo`/`Fila`/`Barrido` son `frozen=True` y la `Simulación` no se retiene (solo el `Brazo`+escalares). Sin contaminación.
- **`test_export`:** comparte el `Grafo` module-scoped (mutable), pero los 4 tests solo leen `.nodos`/`.aristas`; la SQLite se copia por test. Sin fuga.
- **"1 failed" del baseline:** era `test_el_rasgo_solo_se_lee_donde_es_conducta` (test_divergencia_calma.py), que parsea `tribal/gate_f1.py` en runtime; leer el fuente a medio escribir es artefacto de la medición, no test intermitente (hoy determinista y verde).
- `secrets scan` halla claves en `agents/tests/test_secrets_agent.py` (fixtures del propio test, preexistente, fuera del diff).
- `ruff format --check .` reformatearía 96 en `agents/`; con el scope del Makefile (`tribal/ tests/ tools/`) → 147 ok, igual que el informe. `ruff check` y `mypy` limpios.
- `git status --short` sin `agents/board.py`, `tribal-board.cmd`, `opencode.json`, `tribu.db`.

VEREDICTO REVIEWER: aprobado
Certeza: 0.86
