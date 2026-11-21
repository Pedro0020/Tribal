# implementer · PAPER-004

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié

- `tribal/sim.py` — mide la red de contactos al final de cada tick (parejas a `DISTANCIA_SOCIAL`), acumula densidad por pareja posible, aristas distintas, contactos, población media y heterogeneidad (CV de abundancia de parches); publica `resumen()["red"]` y persiste los contadores con `.get`.
- `tests/test_red_garg.py` — metadatos de la copia, red con denominador, densidad independiente de la población, efecto de movilidad/heterogeneidad y persistencia.
- `tests/test_cli_run.py` — añade `red` al conjunto exacto de claves del JSON.
- `docs/papers/manifest.json` — metadatos verificados (DOI del preprint marcado; DOI publicado no verificable) y veredicto `encaja_parcial` con escalas del modelo de referencia.
- `vault/01_PROYECTO/veredicto-garg-2021.md` — veredicto, escalas 50/100/200 unidades familiares frente a 12 individuos, y tabla de resultados.
- `README.md` — el resumen documenta la sección `red`.

## Criterios de aceptación

1. Metadatos verificados antes de citar: `uv run pytest tests/test_red_garg.py -q`
   (`test_los_metadatos_de_la_copia_coinciden_con_la_cita`). Título L20-21, autores L23-27, año L9 y DOI del preprint L5; el DOI publicado `10.1098/rsos.211324` no está en la copia y queda marcado `doi: false`.
2. Densidad de interacciones y efecto de movilidad/heterogeneidad: `test_el_resumen_publica_la_red_con_denominador`, `test_la_densidad_cambia_con_las_posiciones_a_igual_poblacion` y `test_movilidad_y_heterogeneidad_dejan_huella_en_la_red`.
3. Escalas del modelo de referencia y por qué no se copian: `docs/papers/manifest.json` (`escalas_modelo_referencia`) y `vault/01_PROYECTO/veredicto-garg-2021.md` §4; comprobadas por el test de metadatos y veredicto.
4. El paper encaja parcialmente, así que NO se mueve a `descartados/`; el motivo y el veredicto están en `docs/papers/manifest.json`.
5. Veredicto en `vault/01_PROYECTO/veredicto-garg-2021.md` y en `docs/papers/manifest.json` (`veredicto_red`).
6. Suite y puerta: `uv run pytest -q` (1186 passed, 15 skipped) y `harness gate` (`success: true`).

## Evidencia

```
$ uv run ruff check tribal/sim.py tests/test_red_garg.py tests/test_cli_run.py
All checks passed!

$ uv run ruff format --check tribal/sim.py tests/test_red_garg.py tests/test_cli_run.py
3 files already formatted

$ uv run mypy tribal/sim.py tests/test_red_garg.py
Success: no issues found in 2 source files

$ uv run pytest tests/test_red_garg.py -q
.....                                                                    [100%]
5 passed in 7.16s

$ uv run pytest -q
........................................................................ [  6%]
........................................................................ [ 12%]
........................................................................ [ 18%]
........................................................................ [ 24%]
........................................................................ [ 30%]
........................................................................ [ 36%]
........................................................................ [ 42%]
........................................................................ [ 48%]
........................................................................ [ 54%]
........................................................................ [ 60%]
........................................................................ [ 66%]
........................................................................ [ 72%]
........................................................................ [ 78%]
........................................................................ [ 84%]
..........................................s.ssssssssssss..s............. [ 90%]
........................................................................ [ 96%]
................................................                         [100%]
1186 passed, 15 skipped in 491.20s (0:08:11)

$ uv run python -m agents --json run harness gate
{
  "success": true,
  "agent": "harness",
  "action": "gate",
  "message": "ENTORNO LISTO — se puede trabajar.",
  "data": {
    "ready": true,
    "errors": 0,
    "warnings": 0,
    "checks": [
      {"status": "ok", "check": "python", "detail": "./.venv/Scripts/python.exe 3.12"},
      {"status": "ok", "check": "uv", "detail": "uv 0.10.7"},
      {"status": "ok", "check": "venv", "detail": ".venv presente"},
      {"status": "ok", "check": "AGENTS.md", "detail": "presente"},
      {"status": "ok", "check": "featureslist.json", "detail": "presente"},
      {"status": "ok", "check": "current.md", "detail": "presente"},
      {"status": "ok", "check": "history.md", "detail": "presente"},
      {"status": "ok", "check": "subagentes", "detail": "lider, implementer, reviewer, explorer"},
      {"status": "ok", "check": "featureslist", "detail": "83 features · 18 pending · 1 in_progress · 51 done · 5 blocked · 8 discarded"},
      {"status": "ok", "check": "siguiente tarea", "detail": "PAPER-004 — Garg et al. (2021) - red de interaccion, movilidad y heterogeneidad [in_progress]"},
      {"status": "ok", "check": "paquete", "detail": "tribal/ presente (project.yml)"},
      {"status": "ok", "check": "pyproject", "detail": "presente"},
      {"status": "ok", "check": "tests", "detail": "52 ficheros de test"},
      {"status": "ok", "check": "pytest", "detail": "593 passed in 412.96s (0:06:52)"}
    ]
  },
  "warnings": [],
  "needs": []
}
```

Números de la red con semilla 42, 12 individuos, 1200 ticks:

```
calma            poblacion_final=19 migraciones=0 aristas=81 densidad=0.1839 densidad_global=0.4737 heterogeneidad=0.1969
espacial+movil   poblacion_final=20 migraciones=3 aristas=61 densidad=0.1006 densidad_global=0.2641 heterogeneidad=0.1375
espacial+quieto  poblacion_final=19 migraciones=0 aristas=48 densidad=0.0990 densidad_global=0.2286 heterogeneidad=0.1629
temporal+fijo    poblacion_final=17 migraciones=0 aristas=43 densidad=0.0826 densidad_global=0.3162 heterogeneidad=0.5182
```

## Qué falta

- Nada para esta feature. El paper queda como `encaja_parcial`: se adopta la medida de red, no el modelo central-place ni sus poblaciones.
- No he commiteado ni cerrado la feature; eso queda para el líder tras el reviewer.
