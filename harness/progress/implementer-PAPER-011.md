# implementer · PAPER-011

- **Fecha:** 2026-11-23
- **Veredicto:** ok

## Qué cambié

- `tribal/culture/novedad.py` (nuevo): descriptor de estado cultural (huella de clústeres activos y aristas entre clústeres), distancia Jaccard y `ArchivoNovedad` acotado (200 formas, FIFO, deduplicado).
- `tribal/sim.py`: mide la novedad al final de cada tick contra el archivo previo, publica `resumen()["novedad"]` y persiste archivo/última medida en los contadores de la partida.
- `tribal/cli.py`: `report culture` incluye la sección `novedad`.
- `tests/test_paper_lehman_stanley.py` (nuevo): metadatos, descriptor, las dos direcciones del criterio 3, tope/persistencia, resumen determinista y `report culture`.
- `tests/test_cli_run.py`: añade la clave `novedad` al contrato del JSON de `run --headless`.
- `docs/papers/manifest.json`: metadatos verificados con líneas de la copia y `veredicto_novedad` (encaja_parcial, cómo encaja y qué no sostiene).
- `vault/01_PROYECTO/veredicto-lehman-stanley-2011.md` (nuevo): veredicto completo con tabla de metadatos, mapeo al motor, números medidos y límites.
- `README.md`: párrafo de novedad estructural (descriptor, archivo, `resumen()["novedad"]` y 33 nodos / 7 formas con semilla 42, 12 individuos y crisis a 1200 ticks).

## Criterios de aceptación

1. **Metadatos verificados**: título (L12-15), autores (L18, L21), año (L10, L37) y revista/páginas (L96) leídos en `docs/papers/md/lehman-stanley-2011.md`; el DOI no está en la copia y queda `doi: false`.
   - `uv run pytest -q tests/test_paper_lehman_stanley.py -k metadatos` -> 1 passed.
2. **Descriptor + archivo de grafos anteriores**: `tribal/culture/novedad.py` + medición por tick en `Simulacion` + `resumen()["novedad"]` + `report culture`.
   - `uv run pytest -q tests/test_paper_lehman_stanley.py` -> 7 passed (incluye resumen, persistencia y `report culture`).
3. **Distingue estructura nueva de adición de nodos** (ambas direcciones):
   - `test_anadir_un_nodo_redundante_no_sube_la_novedad`: `lasca` y un nodo extra de lítica dejan la huella igual, novedad 0.0.
   - `test_estructura_nueva_si_sube_la_novedad`: clúster nuevo y arista `fuego->litica` dan novedad > 0.
   - `uv run pytest -q tests/test_paper_lehman_stanley.py -k "redundante or estructura_nueva"` -> 2 passed.
4. **Si no encaja, PDF a descartados/**: no aplica; el veredicto es `encaja_parcial` (se adopta la medida, no el algoritmo), así que `lehman-stanley-2011.pdf` sigue en `docs/papers/pdf/`.
5. **Veredicto en vault y manifiesto**: `vault/01_PROYECTO/veredicto-lehman-stanley-2011.md` y `docs/papers/manifest.json` (`veredicto_novedad`).
   - Cubierto por `test_los_metadatos_de_la_copia_coinciden_con_la_cita`.
6. **pytest -q verde y harness gate success=true**: ver evidencia.

## Evidencia

```text
$ uv run pytest -q
........................................................................ [  5%]
........................................................................ [ 11%]
........................................................................ [ 17%]
........................................................................ [ 23%]
........................................................................ [ 28%]
........................................................................ [ 34%]
........................................................................ [ 40%]
........................................................................ [ 46%]
........................................................................ [ 52%]
........................................................................ [ 57%]
........................................................................ [ 63%]
........................................................................ [ 69%]
........................................................................ [ 75%]
........................................................................ [ 80%]
........................................................................ [ 86%]
...............s.ssssssssssss..s........................................ [ 92%]
........................................................................ [ 98%]
.....................                                                    [100%]
1231 passed, 15 skipped in 600.28s (0:10:00)
```

```text
$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
114 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 114 source files
```

(Nota: `ruff format --check .` en la raíz marca ficheros preexistentes de `agents/`, `docs/` y `harness/progress/` que ya estaban sin formatear; el Makefile del proyecto comprueba `tribal/` y `tests/`, y esos pasan.)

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
      {"status": "ok", "check": "featureslist", "detail": "90 features · 20 pending · 1 in_progress · 56 done · 5 blocked · 8 discarded"},
      {"status": "ok", "check": "siguiente tarea", "detail": "PAPER-011 — Lehman y Stanley (2011) - novelty search [in_progress]"},
      {"status": "ok", "check": "paquete", "detail": "tribal/ presente (project.yml)"},
      {"status": "ok", "check": "pyproject", "detail": "presente"},
      {"status": "ok", "check": "tests", "detail": "57 ficheros de test"},
      {"status": "ok", "check": "pytest", "detail": "638 passed in 518.59s (0:08:38)"}
    ]
  },
  "warnings": [],
  "needs": []
}
```

Medición publicada (semilla 42, 12 individuos, crisis, 1200 ticks):

```text
nodos en el grafo: 33
formas distintas archivadas: 7
distancia_min del último tick: 0.0
aporta_estructura: False
```

## Qué falta

- El descriptor mide forma del grafo (clústeres y aristas entre clústeres), no comportamiento ni retención; no se presenta como métrica validada de emergencia cultural.
- No hay comparador nulo ni grafo del seed persistido como referencia; el archivo es de formas de la propia partida, con ventana de 200 (una forma expulsada puede volver a contar como nueva).
- No se cierra la feature ni se commitea: eso queda para el líder y el reviewer.
