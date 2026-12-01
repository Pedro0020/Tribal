# reviewer · CONFIG-BUMP

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · CONFIG-BUMP

- **Veredicto:** aprobado
- **Fecha:** 2026-12-01

## Criterios

1. **bump_version actualiza las cuatro fuentes** — cumplido. El diff de `documentation_agent.py` añade `re.subn(r"^# tribal \S+$", …, count=1, flags=re.MULTILINE)` y escribe el README si `text != original`. Reproducido sobre copia de los ficheros reales: tras `bump_version("0.1.90")` las cinco ocurrencias (pyproject, project.yml, badge, `**Versión:**`, `# tribal X`) quedan en 0.1.90.
2. **El README del repo vuelve a coincidir** — cumplido. Medido: `pyproject.toml:3` 0.1.89, `project.yml:13` 0.1.89, `README.md:4` badge 0.1.89, `README.md:7` **Versión:** 0.1.89, `README.md:96` `# tribal 0.1.89`.
3. **Test que cae si el ejemplo se queda atrás** — cumplido. `uv run pytest tests/test_config_sync.py -q` → 4 passed. Mutación real (línea del `re.subn` del ejemplo eliminada): cae `test_bump_version_deja_las_cuatro_fuentes_iguales` en `assert "# tribal 2.0.0" in texto`; restaurada → 4 passed y el fichero vuelve byte a byte al original (verificado).
4. **Suite y gate verdes** — cumplido. `uv run python -m agents --json run harness gate`: `success=true`, `errors: 0`, `warnings: 0`, `pytest 866 passed in 729.14s`. `ruff check` All checks passed; `mypy` 149 ficheros sin issues.

## Verificación adicional

- **Idempotencia (C)** — reproducida sobre copia en `tmp` de `pyproject.toml`/`project.yml`/`README.md`: dos bumps seguidos a 0.1.90 dejan el README con bytes idénticos (`idempotente True`).
- **EOL del README (D)** — `git diff README.md` = 1 línea (`-# tribal 0.1.88` / `+# tribal 0.1.89`); el stat global del README es `2 +-`. Sin ruido de fin de línea.
- **`git status --short` (F)** — solo README, documentation_agent.py, featureslist.json, current.md, test nuevo e informe del implementer. No aparecen `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni `tribu.db`.
- Los 4 fallos preexistentes de `agents/tests/test_rag_agent.py` (encoding cp1252 en Windows) no entran en la puerta (`init.sh` corre la suite del proyecto: 866) y son ajenos: el implementer lo probó con stash y mis cambios no tocan `agents/rag*`.

## Certeza
Certeza: 0.94

Gate ejecutado en esta sesión por mí y verde; las cuatro fuentes medidas, la mutación cae por el motivo declarado y la idempotencia reproducida con los ficheros reales. Bajarla: la idempotencia la comprobé sobre copia (el test la cubre en `tmp_path`), y el diff de `featureslist.json` incluye entradas de otras features no atribuibles a este cambio.

## Bloqueantes

_(ninguno)_

## No bloqueante

- `harness/featureslist.json` (103 líneas añadidas) incorpora también UI-ARRANQUE, UI-HUD, UI-CONTROLES, ART-CAMPO, ART-ANIMACION y EXE-WINDOWS. Es recurso del agente `harness` y no afecta al bump; conviene confirmar que esas altas son intencionadas y viajan en su propio commit.
- `original`/`text = original` podría ser una sola variable, pero escribirlo así deja explícito el «solo escribo si cambió»; no justifica rechazo.
