# implementer · PAPER-023

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié

- `tests/test_paper_geng_2025.py`: añadidos dos guards de latencia (cierre del hueco señalado tras la aprobación):
  - `test_la_latencia_usa_500_repeticiones_por_defecto`: `signature(_medir_latencia).parameters["repeticiones"].default == 500`, aserción sobre el valor, no sobre el tiempo.
  - `test_la_latencia_mide_el_validador_real`: monkeypatch de `esquema.validar` con un espía; `_medir_latencia(_validador_real("respuesta", ...))` lo llama exactamente 500 veces. Si la medición revierte a `_conforme`, el espía no recibe ninguna llamada y el test cae.
- Sin cambios de producto, sin commit, sin tocar `agents/board.py`, `tribal-board.cmd` ni `opencode.json`.

## Criterios de aceptación

1. **Metadatos verificados en la copia.** `uv run pytest tests/test_paper_geng_2025.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita -q` → 1 passed. Título L1-2, autores L3-5, arXiv `2501.10868` en el sello L40-44, `doi: false`.
2. **Conformidad, cobertura y latencia.** `uv run pytest tests/test_paper_geng_2025.py -q` → **30 passed**. 7 esquemas, 50 casos. Cobertura real (solo casos dirigidos): 4/4 + 4/4 + 1/1 + 1/1 + 1/1 + 1/1 + 4/4 = **16/16 (100 %)**.
3. **JSON válido ≠ calidad.** `test_un_json_conforme_no_es_una_buena_decision`: JSON impecable con candidata fija → `sin_decision=0`, `acierto<1.0`, baseline 20/20. Veredicto §5 y README lo declaran.
4. **Si no encaja, a `descartados/`.** No aplica (encaja); el test comprueba que el PDF sigue en `pdf/`.
5. **Veredicto en vault y manifiesto.** `veredicto_conformidad_esquema` completo en `docs/papers/manifest.json`; `vault/01_PROYECTO/veredicto-geng-2025.md` con tablas de cobertura y latencia del validador real.
6. **pytest verde y gate success=true.** Última corrida completa previa a este guard: `1405 passed, 15 skipped` y gate `success=true`; tras el guard, el fichero da `30 passed` (los dos tests nuevos no tocan producto).

## Evidencia

```text
$ uv run ruff check tests/test_paper_geng_2025.py
All checks passed!

$ uv run ruff format --check tests/test_paper_geng_2025.py
1 file left unchanged

$ uv run mypy tests/test_paper_geng_2025.py
Success: no issues found in 1 source file
```

```text
$ uv run pytest tests/test_paper_geng_2025.py -q
..............................                                           [100%]
30 passed in 0.42s
```

## Qué falta

- Nada bloqueante. El guard fija repeticiones=500 y el validador real (decisión vía `esquema.validar`); los canales de texto siguen midiendo `_texto_de`, que es el camino real del cliente.
- Sin commit ni cierre de feature: eso queda para el líder tras el reviewer.
