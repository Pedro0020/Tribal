# implementer · LLM-REAL

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Qué cambié
- `tribal/llm/esquema.py`: `esquema_para(..., enum=True)`; con `False`, `accion` queda `{"type":"string"}` y el resto del contrato (required, additionalProperties) no cambia.
- `tribal/llm/cliente.py`: `ClienteLLM(enum=True)` y `decidir` lo usa en `format`; sigue revalidando contra las candidatas (el motor no depende del decodificador).
- `tribal/llm/benchmark.py`: `_peticion` usa `cliente.enum`; `_resumen` publica `primera` y calcula mediana/p95 sin la primera.
- `tribal/cli.py`: `llm benchmark --backend stub|http --enum/--no-enum --endpoint --modelo --timeout --json`, con una línea por caso.
- Tests: `tests/test_llm_cliente.py` (schema sin enum, revalidación, CLI pasa el flag y publica por caso) y `tests/test_paper_patil_2025.py` (efecto del enum y `primera` aparte).
- Docs: `README.md` y `vault/01_PROYECTO/veredicto-patil-2025.md` con la tabla nueva al lado de la de 2026-11-28.

## Medición real (Ollama, 2026-12-01, GPU)
Comando por brazo: `uv run python -m tribal llm benchmark --backend http --enum|--no-enum --timeout 120 --json`.
Servicio: `llm selfcheck` → disponible true, modelo presente. GPU: tras la primera inferencia `/api/ps` → `size_vram=3674336132`, `size=3674336132` (modelo entero en VRAM), etiqueta **GPU**.
Calentamiento descartado (primera 10578,0 ms; mediana 773,6; p95 901,7) y corrida en orden inverso para descartar el orden.
n=20, semilla=42, fecha 2026-12-01.

| Brazo | n | Elección | Fuera candidatas | Acierto | Cumplimiento | Justificación | Primera | Mediana | p95 (sin 1ª) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `--enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 1109,4 ms | 791,2 ms | 921,3 ms |
| `--no-enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 836,5 ms | 808,4 ms | 930,7 ms |
| orden inverso `--no-enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 1728,5 ms | 805,1 ms | 941,4 ms |
| orden inverso `--enum` | 20 | 20/20 | 0/20 | 12/20 | 20/20 | 18/20 | 856,4 ms | 818,8 ms | 958,7 ms |

Lectura: el enum no mueve ninguna medida; sin lista en `format` el modelo igual elige una candidata (0/20 fuera) y acierta/justifica lo mismo, con las mismas acciones caso a caso. La conformidad (`cumplimiento` 20/20) se satura en ambas ramas y **no** se usa como calidad; las métricas son acierto y fuera-de-candidatas.

## Criterios de aceptación
1. Efecto del enum, selector y latencia: tabla + comando de arriba. ✔
2. Tabla con n, semilla y fecha: n=20, semilla=42, 2026-12-01. ✔
3. Sin servicio se declara: hoy el servicio respondió (selfcheck disponible). ✔
4. La conformidad del JSON no es calidad: cumplimiento publicado aparte y no usado. ✔

## Evidencia
- `uv run ruff check tribal/ tests/ agents/ tools/` → `All checks passed!`; `ruff format --check` → `147 files already formatted`.
- `uv run mypy tribal/ tests/ tools/` → `Success: no issues found in 147 source files`.
- `uv run pytest tests/ -q --no-header` → `854 passed in 579.50s (0:09:39)` (incluye agents/tests: `1510 passed, 15 skipped in 656.45s` en la corrida completa).
- `uv run python -m agents --json run harness gate` → `"ENTORNO LISTO"` (auditoría 2026-12-01T02:37:47, `success: true`), `pytest: 854 passed in 576.28s`.
- Mutación A (quitar el `if enum` y emitir siempre el enum): fallan `test_sin_enum_el_format_no_restriñe_la_accion`, `test_el_cli_benchmark_pasa_no_enum_y_publica_por_caso` y `test_sin_enum_el_decodificador_puede_salir_de_las_candidatas`.
- Mutación B (agregar latencia incluyendo la primera): falla `test_la_latencia_publica_la_primera_aparte`.

## Qué falta
- n=20, una réplica por brazo y un 3B local: no descarta que el enum ayude con candidatas más ambiguas. La cifra nueva de latencia no es comparable con la de 2026-11-28 porque aquella incluía la primera y no tenía etiqueta CPU/GPU.
