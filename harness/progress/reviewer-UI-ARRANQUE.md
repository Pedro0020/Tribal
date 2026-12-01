# reviewer · UI-ARRANQUE

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · UI-ARRANQUE (ronda 2)

## Criterios
1. `arrancar.ps1`: CUMPLIDO — `$modo=@()` si `$args` trae `--fresh`/`--resume`; si no, `--resume` con db y `--fresh` sin db (líneas 26-37).
2. Cuatro casos: CUMPLIDO — 4/4 verde; mutaciones: `@()`→`@("--resume")` cae en `test_arranque.py:99`, `--resume`→`--fresh` en :94, `if ($false)` en :99; `--ticks 5` llega intacto como últimos dos args.
3. A mano: CUMPLIDO — `arrancar.cmd --fresh --ticks 5` con db → "modo elegido en los argumentos", exit 0; sin args con db → "reanudando la partida guardada", exit 0; `--resume` explícito exit 0; `data/` restaurado desde copia.
4. Puerta: CUMPLIDO — `harness gate` en esta sesión `success=true`, "875 passed in 629.34s" (874 + el test nuevo); `ruff check` limpio; `mypy tribal/` sin issues.
5. `git status --short`: CUMPLIDO — sin `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni `tribu.db`; `cli.py` en `M ` con índice resuelto (`git ls-files -u` vacío) y sin marcadores de conflicto.

## Certeza
Certeza: 0.9 — puerta y suite corridas aquí, tres mutaciones aisladas matan el caso correcto y ambas ramas se ejecutaron de verdad; bajaría si el test del script (saltado en ubuntu) dejara de correr.

## Bloqueantes
Ninguno: el choque `--fresh`/`--resume` está arreglado y probado.

## No bloqueante
CI salta el test (ubuntu); `--fresh` explícito sin db y `--resume` explícito no tienen test; `--headless` sin `--db` sigue heredado; 13 hallazgos de `secrets scan` preexistentes en fixtures, ninguno en el diff.
