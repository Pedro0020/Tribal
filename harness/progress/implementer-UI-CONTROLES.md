# implementer · UI-CONTROLES

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# UI-CONTROLES · ronda 2 — cerrar el hueco de `para_pantalla`

## Qué cambié

- `tests/test_render.py`: un test nuevo,
  `test_el_bucle_pasa_el_frame_por_para_pantalla`. Fija
  `pygame.display.Info()` a 800×600, espía `app.para_pantalla` y exige que
  `bucle` pase por ella: frame de entrada = `tamano_ventana`, `divisor == 2`
  (el divisor entero mínimo para 960×558 en una pantalla menor) y salida de
  960//2 × 558//2. Sin `para_pantalla` en el `blit`, la lista de llamadas queda
  vacía y el test cae.

Nada más. `tribal/ui/app.py`, `tribal/ui/render.py` y la lógica de controles y
zoom quedan byte a byte como estaban (el mutante se aplicó y se revirtió: el
`git diff` de `app.py` no muestra diferencia respecto a la ronda 1).

## Criterios de aceptación

1. `bucle` usa `para_pantalla` para pintar — `uv run pytest tests/test_render.py::test_el_bucle_pasa_el_frame_por_para_pantalla` → 1 passed.
2. Con pantalla menor que 960×558 el divisor es el entero mínimo (2) y el
   tamaño final es 960//2 × 558//2 — el mismo test, asserts
   `divisor == app.escala_que_cabe((960, 558), (800, 600)) == 2` y
   `pintado == (480, 279)`.
3. Mutación: `pantalla.blit(frame, (0, 0))` en vez de
   `pantalla.blit(para_pantalla(frame, zoom, divisor), (0, 0))` → el test
   cae (salida abajo). Restaurado después.
4. Suite completa, `test_render`, `test_motor`, ruff y mypy — evidencia abajo.

## Evidencia

### El test nuevo, en verde

```
uv run pytest tests/test_render.py::test_el_bucle_pasa_el_frame_por_para_pantalla -q
1 passed in 0.36s
```

### El test nuevo pasado por el mutante (desconectar `para_pantalla` de `bucle`)

```
uv run pytest tests/test_render.py -q
        monkeypatch.setattr(app, "para_pantalla", espia)
        _guion(monkeypatch, [])

        simulacion = _nueva()
        app.bucle(simulacion, ticks_max=2)

>       assert llamadas, "el bucle pintó sin pasar el frame por para_pantalla"
E       AssertionError: el bucle pintó sin pasar el frame por para_pantalla
E       assert []

tests\test_render.py:504: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_render.py::test_el_bucle_pasa_el_frame_por_para_pantalla - ...
1 failed, 16 passed in 1.44s
```

Los otros 16 siguen verdes: es exactamente el hueco que faltaba, y ahora solo
ese test lo tapa.

### Con el código restaurado

```
uv run ruff check tribal tests
All checks passed!

uv run mypy tribal tests
Success: no issues found in 147 source files

uv run pytest tests/test_render.py tests/test_motor.py -q
28 passed in 4.01s
```

### Suite completa

```
uv run pytest -q
1569 passed, 1 skipped in 742.05s (0:12:22)
```

(1568 antes del test nuevo → 1569.)

### Puerta

```
& 'C:\Program Files\Git\bin\bash.exe' ./init.sh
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
  ✔ featureslist           110 features · 2 pending · 1 in_progress · 94 done · 5 blocked · 8 discarded
  ✔ siguiente tarea        UI-CONTROLES — Pausa, velocidad, zoom, guardar y salir desde la ventana [in_progress]

Proyecto
  ✔ paquete                tribal/ presente (project.yml)
  ✔ pyproject              presente
  ✔ tests                  77 ficheros de test

Verificación
  ✔ pytest                 885 passed in 649.67s (0:10:49)

━━ ENTORNO LISTO ━━  0 aviso(s)
```

## Qué falta

- El cierre de la feature, el README y el bump de versión siguen siendo del
  líder (`git commit_feature`). No he tocado `harness/` ni he commiteado.
- `make lint` / `make typecheck` no existen en esta máquina (no hay `make`);
  se ejecutaron los comandos equivalentes (`uv run ruff check`, `uv run mypy`).
