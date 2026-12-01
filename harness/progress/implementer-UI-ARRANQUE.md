# Implementer — UI-ARRANQUE

## Qué cambié

- `arrancar.ps1`: arranque en Windows de un solo comando. Comprueba que exista
  `uv` (si no, mensaje legible con cómo instalarlo), crea `.venv` con
  `uv sync` si falta, crea `data/`, elige `--resume` cuando existe
  `data/world.db` y `--fresh` cuando no, ejecuta
  `uv run python -m tribal run <modo>` y sale con `$LASTEXITCODE`. Acepta
  argumentos extra (`--ticks`, etc.) y los pasa al comando.
- `arrancar.cmd`: envoltorio de `arrancar.ps1` con
  `-ExecutionPolicy Bypass`; le pasa `%*` y propaga el código con
  `exit /b %ERRORLEVEL%`.
- `tribal/ui/__init__.py`: añade `ErrorVentana`, el error de «no hay ventana».
- `tribal/ui/app.py`: envuelve `display.init()`/`font.init()`/`set_mode()` y
  convierte un `pygame.error` en `ErrorVentana`, cerrando SDL antes de
  propagar. El bucle normal no cambia.
- `tribal/cli.py`: captura `ErrorVentana` en `_run` y publica un mensaje
  legible (causa + qué hacer: escritorio local o `run --headless`), exit 2.
  También se importa `ErrorVentana` (paquete `tribal.ui`, sin Pygame).
- `tests/test_arranque.py`: 3 tests nuevos (scripts, humo `--ticks 5`,
  error sin ventana).

No toqué `README.md`, `harness/` ni el backlog. No hay commits ni push.

## Cómo se usa (va al README al mergear)

```
.\arrancar.cmd          # o: powershell -ExecutionPolicy Bypass -File .\arrancar.ps1
```

Crea `data/` y abre la ventana. `ESC` o la X cierran y guardan la partida.
La segunda vez reanuda `data/world.db`; si quieres empezar de cero, borra
`data/world.db` o pasa `--fresh`. Los argumentos se reenvían:
`.\arrancar.cmd --ticks 5` abre y cierra solo. Si no hay ventana posible, el
comando imprime la causa y sugiere
`uv run python -m tribal run --headless --ticks 600`.

## Criterios de aceptación

1. **Scripts con comprobación de entorno y modo** — `uv run pytest
   tests/test_arranque.py::test_scripts_existen_y_llaman_al_comando_correcto`
   (pasa) y ejecución real: `cmd /c arrancar.cmd --ticks 5` con
   `SDL_VIDEODRIVER=dummy` imprime «empezando una partida nueva» y sale 0;
   la segunda ejecución imprime «reanudando la partida guardada» y sale 0.
2. **Error legible si no hay ventana** — `uv run pytest
   tests/test_arranque.py::test_sin_ventana_da_mensaje_legible` (pasa) y
   ejecución real con `SDL_VIDEODRIVER=noexiste`: mensaje
   «error: no se pudo abrir la ventana: noexiste not available» + qué hacer,
   sin traza, exit 2.
3. **Humo `--ticks 5`** — `uv run pytest
   tests/test_arranque.py::test_humo_abre_y_cierra_con_ticks_cinco` (pasa:
   `main(["run","--fresh","--ticks","5"]) == 0` y crea `data/world.db`).
   También verificado por subprocess vía `arrancar.cmd --ticks 5` (exit 0).
4. **Test de los scripts** — mismo test del punto 1: comprueba que existen,
   que llaman a `python -m tribal run`, que contienen `--fresh`/`--resume`,
   `data`, `world.db`, la comprobación de `uv`/`.venv` y la propagación del
   exit code.
5. **Suite y gate** — ver «Evidencia»: 1532 pasan, 16 skipped; el único fallo
   es `test_config_sync` por el README de la base de este worktree, no por
   este cambio.

## Evidencia

```
> uv run pytest tests/test_arranque.py tests/test_cli_run.py -q
.........                                                                [100%]
9 passed in 6.93s

> uv run ruff check .
All checks passed!

> uv run mypy tribal
Success: no issues found in 69 source files
```

Suite completa (tras restaurar los `docs/papers` ignorados que no viajan al
worktree):

```
1 failed, 1532 passed, 16 skipped in 760.77s (0:12:40)
FAILED tests/test_config_sync.py::test_las_cuatro_fuentes_de_version_coinciden
AssertionError: ejemplo '# tribal X' del README (0.1.88) != pyproject.toml (0.1.89)
```

Gate del arnés (`uv run python -m agents --json run harness gate`):

```
"status": "fail", "check": "pytest",
"detail": "FAILED tests/test_config_sync.py::test_las_cuatro_fuentes_de_version_coinciden ..."
```

El resto de checks estructurales salen `ok` (`subagentes`, `featureslist`,
`paquete`, `pyproject`, `tests`, …). La suite de papers pasa al restaurar los
ficheros ignorados: `199 passed in 87.51s`.

Ejecución real de los scripts:

```
> cmd /c arrancar.cmd --ticks 5
empezando una partida nueva en data\world.db
ESC o cerrar la ventana para salir.
seed 42  ticks 5  poblacion 12 -> 12
exit1=0

> cmd /c arrancar.cmd --ticks 5
reanudando la partida guardada en data\world.db
seed 42  ticks 10  poblacion 12 -> 12
exit2=0

> cmd /c arrancar.cmd --individuos 1
error: --individuos debe estar entre 8 y 15 (recibido 1)
exit3=2

> SDL_VIDEODRIVER=noexiste uv run python -m tribal run --fresh --ticks 5
error: no se pudo abrir la ventana: noexiste not available
  ¿Sin pantalla? Una sesión SSH, un servidor o CI no tienen driver de
  vídeo. Ejecuta en una terminal con escritorio o usa el modo sin ventana:
  uv run python -m tribal run --headless --ticks 600
exit=2
```

## Qué falta

- **Gate rojo por un artefacto de la base del worktree, no por este cambio.**
  Este worktree está en `4467df0`; `main` ya tiene `2c0c851
  feat(CONFIG-BUMP)`, que deja el ejemplo `# tribal 0.1.89` del README
  alineado con `pyproject.toml`. Al mergear sobre ese commit,
  `test_config_sync` pasa y el gate queda verde. No toqué `README.md` por
  indicación explícita.
- `docs/papers/` está en `.gitignore` y no existe en el worktree; copié los
  ficheros desde el repo principal (contenido ignorado, no versionado) para
  poder ejecutar la suite de papers. Sin esa copia fallan 23 tests ajenos a
  esta feature.
- `make` no existe en Windows: lint/typecheck/test se ejecutaron con
  `uv run ruff`, `uv run mypy` y `uv run pytest`.
- No se usa `pythonw`/`--windowed`: se mantiene consola para que el mensaje
  del criterio 2 se vea sin tener que bucear en un log.
