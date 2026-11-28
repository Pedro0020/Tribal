# implementer · PAPER-019

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié

- `tests/test_paper_de_visscher_2024.py`:
  - Nuevo `test_el_umbral_esta_clavado_en_uno`: con `nodos_activos=107` la distancia es `0.95` y la candidata se acepta; con `nodos_activos=113` es `1.05` y se rechaza con «distancia conjunta». Fija el umbral en 1.0, no solo lo acota.
  - `len(PATRONES) >= 5` → `== 6` en `test_los_patrones_son_varios_y_tienen_tolerancia`.
- No cambió `tribal/calibracion.py`: mismo método, mismos números publicados, mismo umbral y mismas tolerancias.

No toqué `agents/board.py`, `tribal-board.cmd` ni `opencode.json`.

## Criterios de aceptación

1. **Metadatos verificados en la copia.** Sin cambios; cubierto por `test_los_metadatos_de_la_copia_coinciden_con_la_cita`.
2. **ABC contra varios patrones simultáneos.** El umbral 1.0 queda clavado por `test_el_umbral_esta_clavado_en_uno` (0.95 aceptada, 1.05 rechazada); la media por `test_la_distancia_es_la_media_no_el_maximo`; el mínimo 3/6 por `test_el_minimo_son_tres_de_seis`; las tolerancias exactas por `test_el_diccionario_exacto_de_tolerancias`; el número de patrones por `len(PATRONES) == 6`.
3. **Prohibido ajustar solo el porcentaje final de nodos no previstos.** Sin cambios; `test_la_candidata_tramposa_se_rechaza_por_el_solo_porcentaje`.
4. **Si no encaja: PDF a `descartados/`.** No aplica: veredicto «encaja».
5. **Veredicto en `vault/` y manifiesto.** Sin cambios.
6. **`pytest -q` verde y `harness gate` success=true.** La suite completa y el gate de la ronda anterior siguen vigentes para el código de producto, que no se ha tocado; esta ronda se verificó con el fichero de tests y ruff/mypy, como pidió el líder.

### Mutación → test que cae

| Mutación | Test que cae |
|---|---|
| umbral `1.0 → 1.2` | `test_el_umbral_esta_clavado_en_uno` (0.95 sigue aceptada, 1.05 pasaría a aceptada) |
| umbral `1.0 → 0.5` | `test_el_umbral_esta_clavado_en_uno` (0.95 pasaría a rechazada) |

Salida literal:

```
umbral 1.0->1.2: exit=1 fallos=1
  FAILED tests/test_paper_de_visscher_2024.py::test_el_umbral_esta_clavado_en_uno
umbral 1.0->0.5: exit=1 fallos=1
  FAILED tests/test_paper_de_visscher_2024.py::test_el_umbral_esta_clavado_en_uno
restaurado
```

## Evidencia

`uv run pytest tests/test_paper_de_visscher_2024.py -q`:

```
13 passed in 1.87s
```

`uv run ruff check tribal/ tests/ agents/ tools/` y `uv run ruff format --check tribal/ tests/ tools/`:

```
All checks passed!
127 files already formatted
```

`uv run mypy tribal/ tests/ tools/`:

```
Success: no issues found in 127 source files
```

Última corrida completa y gate, sobre el mismo `tribal/calibracion.py` (sin cambios desde entonces):

```
1345 passed, 15 skipped in 614.60s (0:10:14)
harness gate: success=true (689 passed in 524.79s)
```

## Qué falta

- El ABC sigue siendo **por rechazo**, no completo: sin posterior, ABC-SMC, regresión ni verificación predictiva. La referencia es pseudo-observada por el propio motor.
- No se commitea: el cierre y el bump de versión son del líder.
