# implementer · TRANSMISION-VIVA

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# implementer — TRANSMISION-VIVA (ronda 2)
- **Fecha:** 2026-11-30 · **Veredicto:** ok
## Qué cambié
- `tribal/config.py`: `transmision_viva: bool = False` + validación. `tribal/cli.py`: `--transmision-viva/--no-transmision-viva` en `run` (CLI > config > default).
- `tribal/sim.py`: las dos piezas de `_practicar` tras `viva = config.transmision_viva and not self._en_crisis()`.
- `tribal/culture/transmision.py`: `a_json` publica `null` (n/a) con `eventos == 0`; `fidelidad()`/`perdida()` intactos. `tribal/core/acciones.py`: docstring de `_imitar`.
- `tests/test_transmision_viva.py` (6 tests): default inerte, 106/0.368, canal 22/15/6, guard 8/0.375 con flag on, determinismo, n/a. `tests/test_config.py`: clave, default y validación.
- `README.md` + `vault/01_PROYECTO/veredicto-lewis-laland-2012.md`: flag, tabla (2026-11-30), n/a, F1 a `(0,3)`.
## Criterios y restauración
1. **Inerte por defecto.** Flag off: `test_paper_wu_2025 + test_habilidades + test_puerta_f1` → **62 passed**. `report memoria --seed 42 --ticks 2000` → **106/106**, `tradicion_roles_1` apagado en tick **1711**. `git diff` de los tres tests vacío; F1 `(0,3)`, exceso `+3`.
2. **n/a.** Flag off seed 1: `enseñanza {"eventos":0,"fidelidad":null,"perdida":null}`; el test lo ancla con `is None`. Sin `0.0` sobre 0 eventos en README, vault, JSON ni test.
3. **Lectura.** Enseñanza (fidelidad): n/a → **106/105/48** con **0.368/0.267/0.354**. Imitación de habilidad: 0 → **22/15/6**; eso es **que aparece el canal**, no que la fidelidad cambie (el canal completo sigue ~0.999).
## Medición (flag on, calma, `--llm off`, 1200 ticks, `--fresh`, 2026-11-30)
| seed | enseñanza ev/fid | imitación ev/fid | skill | `imitaciones` |
|------|------------------|------------------|-------|---------------|
| 1 | 106 / 0.368 | 16027 / 0.999 | 22 | 16005 |
| 2 | 105 / 0.267 | 17638 / 0.999 | 15 | 17623 |
| 3 |  48 / 0.354 |  8693 / 1.000 |  6 |  8687 |
Canales completos (CLI/JSON, íntegro/degradado/perdido): 1 `ens 39/0/67, imi 16009/0/18`; 2 `ens 28/0/77, imi 17628/0/10`; 3 `ens 17/0/31, imi 8689/0/4`. Crisis con flag on (seed 1, 900 ticks): **8 / 0.375** (3/0/5), igual que con flag off.
## Mutaciones
- Quitar `aprender` → **4 failed**. Quitar `_imitar` → **4 failed**. Quitar el guard → **118 / 0.22** frente a **8 / 0.375** (1 failed; `test_transmision_fidelidad` con flag off: 14 passed). Flag ignorado (`viva = not self._en_crisis()`) → **los 3 restaurados fallan** (paper_wu sin apagado, habilidades `1 != 4`, F1 `(1,3)`).
## Evidencia
```
$ uv run pytest -q → 1479 passed, 15 skipped in 710.23s (0:11:50)
$ uv run pytest -q <divergencia final cli_run kpi transmision_fidelidad transmision_viva paper_wu habilidades puerta_f1> → 128 passed in 309.02s
$ bash init.sh → pytest 823 passed in 621.50s · ENTORNO LISTO · 0 aviso(s)
$ ruff check → All checks passed! · ruff format --check → 142 files already formatted · mypy → Success (142 files)
```
## Qué falta
- El flag solo está en `run`; `report memoria` sigue apagado por defecto (lo que restaura B), sin flag propio. El subcanal de habilidad (4 íntegras / 18 perdidas en seed 1) no se publica como tasa aparte: se agrega con las copias de nodo (0.999).
