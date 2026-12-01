# implementer · UI-ARRANQUE

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# Implementer — UI-ARRANQUE (ronda 2: `--fresh` explícito con base existente)

## Qué cambié

- `arrancar.ps1`: si los argumentos ya traen `--fresh` o `--resume`, no se añade
  ningún modo (`$modo = @()`); si no, se mantiene la regla anterior (`--resume`
  con `data/world.db`, `--fresh` sin él). Los mensajes "reanudando/empezando"
  solo salen cuando el modo lo elige el script; con modo explícito imprime
  "modo elegido en los argumentos".
- `arrancar.cmd`: sin cambio de lógica (reenvía `%*` tal cual, ya no sintetiza
  flags); el comentario de cabecera ahora lo dice explícitamente para que nadie
  añada un modo en el envoltorio.
- `tests/test_arranque.py`: `_args_que_recibe_arrancar()` copia el ps1 a
  `tmp_path`, le pone un `uv.cmd` de mentira en el PATH que anota los argumentos
  de `tribal run` y ejecuta el script real con `powershell -File`; el test nuevo
  `test_arrancar_no_mezcla_fresh_y_resume` cubre los tres casos. Se salta si no
  hay `powershell` (CI es ubuntu).

No toqué `cli.py`, `README.md`, `harness/` ni el resto de la feature. Sin
commits ni push.

## Criterios de aceptación

1. **Sin args y sin db → `--fresh`** —
   `uv run pytest tests/test_arranque.py::test_arrancar_no_mezcla_fresh_y_resume`
   (primera mitad: `--fresh` presente, `--resume` ausente).
2. **Sin args y con db → `--resume`** — mismo test, segunda mitad
   (`data/world.db` creado antes de la llamada).
3. **`--fresh` explícito con db → no añade `--resume`** — mismo test, tercera
   mitad: `explicitos.count("--fresh") == 1`, `"--resume" not in explicitos`,
   `--ticks 5` llega intacto.
4. **A mano: `arrancar.cmd --fresh --ticks 5` con db existente → exit 0** —
   ver Evidencia (y `arrancar.cmd --ticks 5` con db sigue reanudando, exit 0).
   La base de `data/` se copió a `%TEMP%\tribal-db-backup` antes y se restauró
   después de ambas corridas.
5. **Suite + ruff + mypy** — ver Evidencia.

## Evidencia

```
$ uv run pytest tests/test_arranque.py -q
....                                                                     [100%]
4 passed in 2.01s

$ uv run pytest tests/test_arranque.py tests/test_cli_run.py -q
.............                                                            [100%]
13 passed in 3.76s

$ uv run pytest -q          # suite completa
1559 passed, 1 skipped in 740.37s (0:12:20)
PYTEST_EXIT=0

$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
150 files already formatted

$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 150 source files

$ & "C:\Program Files\Git\bin\bash.exe" init.sh
━━ init.sh · arnés de Tribal ━━

Entorno
  ✔ python                 ./.venv/Scripts/python.exe 3.12
  ✔ uv                     uv 0.10.7 (08ab1a344 2026-02-27)
  ✔ venv                   .venv presente

Arnés
  ✔ AGENTS.md              presente
  ✔ featureslist.json      presente
  ✔ current.md             presente
  ✔ history.md             presente
  ✔ subagentes             lider, implementer, reviewer, explorer

Backlog
  ✔ featureslist           110 features · 5 pending · 0 in_progress · 92 done · 5 blocked · 8 discarded
  ✔ siguiente tarea        UI-ARRANQUE — Un solo comando para arrancar y cerrar [pending]

Proyecto
  ✔ paquete                tribal/ presente (project.yml)
  ✔ pyproject              presente
  ✔ tests                  77 ficheros de test

Verificación
  ✔ pytest                 875 passed in 633.03s (0:10:33)

━━ ENTORNO LISTO ━━  0 aviso(s)
INIT_EXIT=0
```

Verificación manual (db existente, copia restaurada al terminar):

```
$ cmd /c arrancar.cmd --fresh --ticks 5
modo elegido en los argumentos
ESC o cerrar la ventana para salir.
pygame-ce 2.5.8 (SDL 2.32.10, Python 3.12.12)
seed 42  ticks 5  poblacion 12 -> 12
muertes 0  nacimientos 0  individuos movidos 8
depredadores 1  ataques 0  agrupamiento max 0  huidas 0
media energia 89.42  media sed 11.7
estacion sin estacion  parches 19  migraciones 0
diario entradas 1  narradas 0  dialogos 0
      2  primer_fuego       (sin narracion)
EXIT=0

$ cmd /c arrancar.cmd --ticks 5
reanudando la partida guardada en data\world.db
ESC o cerrar la ventana para salir.
pygame-ce 2.5.8 (SDL 2.32.10, Python 3.12.12)
seed 1  ticks 10  poblacion 12 -> 12
muertes 0  nacimientos 0  individuos movidos 9
depredadores 1  ataques 0  agrupamiento max 2  huidas 0
media energia 86.15  media sed 8.74
estacion sin estacion  parches 21  migraciones 0
diario entradas 2  narradas 0  dialogos 0
      3  primer_fuego       (sin narracion)
      4  primer_rito        (sin narracion)
EXIT=0
```

## Qué falta

- El caso «argumentos con `--headless` y sin `--db`» sigue igual que antes: el
  script añade un modo y la CLI puede pedir `--db`. Es de la feature original,
  no de este arreglo; no lo toco.
- Nada más. El test de los scripts se salta en ubuntu (CI) porque `arrancar.ps1`
  es Windows-only; aquí corre.
