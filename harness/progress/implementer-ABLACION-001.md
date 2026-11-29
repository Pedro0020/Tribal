# implementer · ABLACION-001

- **Fecha:** 2026-11-29
- **Veredicto:** ok

# implementer · ABLACION-001 (ronda 3)

- **Fecha:** 2026-11-29
- **Veredicto:** ok — los dos huecos que dejó el reviewer cerrados: la CLI tiene
  test que cae si `--fps`/`--timeout` no llegan, y el JSON ya no publica una
  media sin etiqueta de corrida.

## Qué cambié

- `tests/test_ablacion.py` — `test_la_cli_cablea_fps_y_timeout_a_correr_ablacion`
  (monkeypatch de `tribal.cli.correr_ablacion`, captura kwargs: `--fps 60` →
  `fps=60.0`, `--timeout 120` → `120.0`, `--fps 0` → `0.0` y `None`) y
  `test_la_cli_rechaza_fps_negativo_sin_medir` (`--fps -1` → exit 2 con
  `_correr_lado` envenenado, así que ninguna simulación puede colarse). Mismo
  patrón que `tests/test_f2_http.py::test_la_cli_cablea_fps_y_timeout_a_medir_puerta`.
- `vault/01_PROYECTO/afirmaciones-llm-cultura.json` — los cinco `ablacion_http`
  (A1, A2, A6, A10, A11) sustituyen `kpi_antes`/`kpi_despues`/`delta`/`por_semilla`
  por `corridas` A y B separadas (`delta_medio` 1.5 y 0.0, con sus `por_semilla`,
  contadores `llm` y segundos de cada una), más `"repetible": false` y
  `"lectura": "mide una carrera, no una propiedad del modelo"`. Fuera
  `delta_repeticion`/`nota_repeticion`. El resto de cada afirmación (incluido su
  `ablacion` con stub y su `nota`) intacto.

Nada de producto: `tribal/cli.py`, `tribal/culture/ablacion.py` y los defaults
quedan como estaban; no hay commit ni push.

## Criterios de aceptación

1. **Mutación del cableado CLI en rojo.** `fps=args.fps` → `0.0` y
   `timeout=args.timeout` → `None`: 1 failed cada una (salida literal abajo).
   `uv run pytest -q tests/test_ablacion.py -k "cablea_fps or fps_negativo"` →
   3 passed.
2. **`--fps -1` no mide.** `test_la_cli_rechaza_fps_negativo_sin_medir` envenena
   `tribal.culture.ablacion._correr_lado`; `main([...])` devuelve 2 sin tocarlo.
3. **El JSON no publica una media suelta.** Validado al escribir: cada bloque
   tiene `repetible: false`, `lectura`, `corridas` con `id` A/B,
   `delta_medio` [1.5, 0.0] y sin `delta`/`kpi_despues` de primer nivel.
   `uv run pytest -q tests/test_ablacion.py tests/test_validacion_llm_larooij.py`
   → 18 passed (el inventario sigue leyendo bien el fichero).

## Evidencia

### Mutaciones nuevas (salida literal)

```
M3  fps=args.fps -> fps=0.0
F                                                                        [100%]
================================== FAILURES ===================================
E   assert 0.0 == 60.0
---------------------------- Captured stdout call -----------------------------
{}
C:\Users\pedro\Documents\OpenCodeTester\Tribal\tests\test_ablacion.py:207: assert 0.0 == 60.0
=========================== short test summary info ===========================
FAILED tests/test_ablacion.py::test_la_cli_cablea_fps_y_timeout_a_correr_ablacion
1 failed, 13 deselected in 0.43s
M4  timeout=args.timeout -> timeout=None
F                                                                        [100%]
================================== FAILURES ===================================
E   assert None == 120.0
---------------------------- Captured stdout call -----------------------------
{}
C:\Users\pedro\Documents\OpenCodeTester\Tribal\tests\test_ablacion.py:208: assert None == 120.0
=========================== short test summary info ===========================
FAILED tests/test_ablacion.py::test_la_cli_cablea_fps_y_timeout_a_correr_ablacion
1 failed, 13 deselected in 0.40s
revertido: True
1 passed, 13 deselected in 0.40s
```

### Suite completa, invariantes, lint y tipos

```
uv run pytest -q
1471 passed, 15 skipped in 694.61s (0:11:34)

uv run pytest -q tests/test_divergencia.py tests/test_final.py tests/test_cli_run.py tests/test_kpi.py
51 passed in 190.67s (0:03:10)

uv run ruff check tribal/ tests/ tools/            -> All checks passed!
uv run ruff format --check tribal/ tests/ tools/   -> 141 files already formatted
uv run mypy tribal/ tests/ tools/                  -> Success: no issues found in 141 source files
```

## Qué falta

- **Incidente de recuperación:** al restaurar el JSON tras una escritura
  inválida mía ejecuté `git checkout --` sobre
  `vault/01_PROYECTO/afirmaciones-llm-cultura.json`, que estaba modificado y sin
  commitear desde la ronda 2. Recuperé el blob exacto desde el snapshot de
  opencode (`0a4072aec17f8e013745e439aed547d380e681ae`, 26 311 bytes, LF) y
  verifiqué que trae los cinco `ablacion_http` y el `falta` corregido antes de
  aplicar el cambio de esta ronda; el diff contra HEAD sigue con las 543 líneas
  de la ronda 2. Queda dicho para que el reviewer lo mire con lupa.
- La fila `http` sigue sin ser determinista (delta +1.5 en A y 0.0 en B): por
  eso el JSON ahora la publica como dos corridas y `repetible: false`, no como
  efecto.
- Sin cambios en el resto de huecos de la ronda 2 (métrica conductual, A7 con
  `--llm http`, corrida larga con `sincrona=True`).
