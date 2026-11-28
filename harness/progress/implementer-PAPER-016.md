# implementer · PAPER-016

- **Fecha:** 2026-11-28
- **Veredicto:** ok

# PAPER-016 — Grimm et al. (2020), ODD segunda actualización

## Qué cambié

- `vault/01_PROYECTO/odd-tribal.md` (nuevo): descripción ODD del modelo con los siete elementos de Grimm et al. (2020) más una sección de Observación. Incluye las decisiones específicas de Tribal: paso continuo, gestión de eventos, hilo asíncrono del LLM, caducidad de respuestas, reglas de transmisión y criterio SQL.
- `vault/01_PROYECTO/veredicto-grimm-2020.md` (nuevo): metadatos verificados en la copia, veredicto «encaja como documentación, no como validación» y mapa de los elementos ODD al repositorio.
- `docs/papers/manifest.json`: añadidos `metadata_verificados` y `veredicto_odd` a la entrada `grimm-2020`. No se movió el PDF: el paper encaja, así que no va a `descartados/`.
- `README.md`: una fila en la tabla de Documentación que enlaza `odd-tribal.md`.

No se tocó código de motor, tests, `agents/board.py`, `tribal-board.cmd` ni `opencode.json`.

## Criterios de aceptación

1. **Metadatos verificados en la copia.** `docs/papers/md/grimm-2020.md` L1-4 (título), L5-10 (19 autores), L41-48 (JASSS 23(2) 7, 2020; recibido/aceptado/publicado) y L42/L66 (DOI `10.18564/jasss.4259`). Queda en `veredicto-grimm-2020.md` §1 y en `manifest.json`.
2. **El ODD incluye paso continuo, gestión de eventos, hilo asíncrono, caducidad, transmisión y criterio SQL.** Secciones `odd-tribal.md` §3.1 (paso continuo), §3.3 (gestión de eventos), §3.4 (hilo `tribal-llm`), §3.5 (caducidad), §7.4 (transmisión) y §8.2 (SQL).
3. **El ODD no sustituye la validación.** `odd-tribal.md` §8.3 lo dice explícitamente: la validación son `pytest`, la consulta SQL sobre la partida guardada y el gate; el ODD solo describe y, si discrepa del código, manda el código.
4. **Si no encaja: PDF a `descartados/` + motivo.** No aplica: el veredicto es «encaja». El PDF sigue en `docs/papers/pdf/grimm-2020.pdf` y el motivo del veredicto está en `manifest.json`.
5. **Veredicto en `vault/` y manifiesto.** `veredicto-grimm-2020.md` §2 y `manifest.json` → `veredicto_odd` con `veredicto`, `motivo`, `como_encaja` y `no_sostiene`.
6. **`pytest -q` verde y `harness gate` success=true.** Evidencia abajo.

## Evidencia

`make` no existe en este PowerShell. Se ejecutaron los comandos que invoca el Makefile y `init.sh` con el bash de Git:

```text
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/ tools/
123 files already formatted

$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 123 source files
```

```text
$ uv run pytest -q
........................................................................ [  5%]
........................................................................ [ 10%]
........................................................................ [ 16%]
........................................................................ [ 21%]
........................................................................ [ 26%]
........................................................................ [ 32%]
........................................................................ [ 37%]
........................................................................ [ 43%]
........................................................................ [ 48%]
........................................................................ [ 53%]
........................................................................ [ 59%]
........................................................................ [ 64%]
........................................................................ [ 70%]
........................................................................ [ 75%]
........................................................................ [ 80%]
........................................................................ [ 86%]
.............................s.ssssssssssss..s.......................... [ 91%]
........................................................................ [ 96%]
.........................................                                [100%]
1323 passed, 15 skipped in 586.62s (0:09:46)
```

```text
$ "C:\Program Files\Git\bin\bash.exe" ./init.sh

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
  ✔ featureslist           92 features · 17 pending · 1 in_progress · 61 done · 5 blocked · 8 discarded
  ✔ siguiente tarea        PAPER-016 — Grimm et al. (2020) - ODD segunda actualizacion [in_progress]

Proyecto
  ✔ paquete                tribal/ presente (project.yml)
  ✔ pyproject              presente
  ✔ tests                  60 ficheros de test

Verificación
  ✔ pytest                 667 passed in 509.55s (0:08:29)

━━ ENTORNO LISTO ━━  0 aviso(s)
```

(El `667` de `init.sh` es su selección `tests/`; `uv run pytest -q` incluye además `agents/tests`, de ahí `1323`.)

```text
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
      {"status": "ok", "check": "uv", "detail": "uv 0.10.7 (08ab1a344 2026-02-27)"},
      {"status": "ok", "check": "venv", "detail": ".venv presente"},
      {"status": "ok", "check": "AGENTS.md", "detail": "presente"},
      {"status": "ok", "check": "featureslist.json", "detail": "presente"},
      {"status": "ok", "check": "current.md", "detail": "presente"},
      {"status": "ok", "check": "history.md", "detail": "presente"},
      {"status": "ok", "check": "subagentes", "detail": "lider, implementer, reviewer, explorer"},
      {"status": "ok", "check": "featureslist", "detail": "92 features · 17 pending · 1 in_progress · 61 done · 5 blocked · 8 discarded"},
      {"status": "ok", "check": "siguiente tarea", "detail": "PAPER-016 — Grimm et al. (2020) - ODD segunda actualizacion [in_progress]"},
      {"status": "ok", "check": "paquete", "detail": "tribal/ presente (project.yml)"},
      {"status": "ok", "check": "pyproject", "detail": "presente"},
      {"status": "ok", "check": "tests", "detail": "60 ficheros de test"},
      {"status": "ok", "check": "pytest", "detail": "667 passed in 504.35s (0:08:24)"}
    ]
  },
  "warnings": [],
  "needs": []
}
```

## Discrepancias encontradas (anotadas en `odd-tribal.md` §10, sin arreglar código)

1. `tribal/culture/transmision.py` declara el resultado `degradado`, pero `core.acciones.ensenar` y `_imitar` solo emiten `integro` o `perdido`: hoy no hay camino que produzca `degradado`.
2. `vault/01_PROYECTO/arquitectura.md` §2.3 llama «hilo de cliente» a `cliente.py`; el hilo lo crea y lo consume `tribal/llm/cola.py::ColaLLM._arrancar`/`_bucle`.
3. `arquitectura.md` §2.3 lista `seleccion.py` y `aplicar.py`, que no existen en el árbol actual: la selección está en `Simulacion._encolar_dilema`, las candidatas en `tribal/llm/candidatas.py` y la aplicación en `Simulacion._intencion_llm`/`_drenar`.
4. `concepto.md` §12 dice que las consultas «se atienden en paralelo»; `ColaLLM._bucle` es un único hilo y resuelve una inferencia a la vez. Hay concurrencia entre simulación y modelo, no entre inferencias.
5. `VENTANA_POR_DEFECTO = 180` se comenta como «3 s a 60 fps»; en headless no hay limitador de 60 fps, así que la ventana sigue siendo 180 ticks pero el tiempo de pared puede ser menor.
6. Borde de la ventana de decisión: `drenar` acepta `tick_actual == respuesta.tick + ventana`, pero `_intencion_llm` la rechaza al tick siguiente; la ventana efectiva de aplicación es 179 ticks y esa respuesta no se cuenta como `descartada`.
7. `drenar_propuestas` descarta propuestas caducadas sin incrementar el contador `descartadas`; solo las decisiones y los cierres se contabilizan.

## Referencias del ODD

- 41 ficheros/rutas distintas citadas.
- 63 símbolos cualificados (`Clase.método`, `módulo.función`) y 8 llamadas explícitas, además de constantes y parámetros.
- Números medidos/citados: ventana de caducidad 180 ticks, 4 en vuelo, `max_pensando=4`, timeout 3,0 s, 60×34 tiles, 12 individuos, seed de 6 nodos, `TICKS_SIN_PORTADOR=120`, `TICKS_SIN_IMITACION=1200`, guardado cada 300 ticks y telemetría cada 60.

## Qué falta

- El reviewer debe ejecutar su propia suite/gate y aprobar; el líder cierra la feature. No he cerrado ni commiteado nada.
- Las discrepancias de §10 quedan documentadas, no corregidas: esta feature era de documentación y el enunciado pide no arreglar código aquí.
- No se actualizó `docs/papers/README.md` con una línea nueva porque el estado de la copia no cambia (sigue `descargado`); el veredicto y la ruta sí están en `manifest.json`.
