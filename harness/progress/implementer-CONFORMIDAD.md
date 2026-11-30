# implementer · CONFORMIDAD

- **Fecha:** 2026-11-30
- **Veredicto:** ok

## Qué cambié (solo lo que pedía el reviewer)

- `README.md` — § conformidad: la frase causal pasa a «El control no permite atribuir **ni descartar** el efecto del sitio: sin migración no hay copias, pero el flujo RNG diverge (sin `shuffle`) y no es un contrafactual apareado.» Una sola dirección: «no separable».
- `vault/01_PROYECTO/veredicto-deffner-2020.md` — §6 con la misma frase y `null` para la fuerza «antes».
- `tests/test_conformidad_fuerza.py` — reescrito en UTF-8 limpio (0 secuencias `Ã`); `test_la_fuerza_se_publica_con_semilla_y_sube_solo_al_migrar` → `test_la_fuerza_solo_aparece_tras_migrar`. Comportamiento, dicts y números intactos.

Métrica, contador, `resumen()` y tests de comportamiento sin tocar.

## Criterios de aceptación

1. Fuerza antes/después con semilla fija — `uv run pytest tests/test_conformidad_fuerza.py -q` (3 passed); tabla 4/29/13 copias, `1.000/1.000/0.846`.
2. Se publica tal cual — mismo test fija 1.0 y 0.846; `null` real sin eventos.
3. No artefacto del sitio — **no separable**: el control no atribuye ni descarta; RNG diverge. Declarado en README, vault e informe con una sola dirección.
4. Test con semilla — `test_la_fuerza_solo_aparece_tras_migrar` fija `4/0/3.25/1.0`, `copias=4`, `ticks_tras_migracion=244` y el control `0/0/None/None`.

## Evidencia

```
$ uv run pytest -q
1482 passed, 15 skipped in 741.57s (0:12:21)

$ uv run pytest tests/test_conformidad_fuerza.py tests/test_conformidad_morgan.py tests/test_crisis_espacial_temporal.py -q
19 passed in 23.59s

$ uv run pytest tests/test_divergencia.py tests/test_final.py -q
35 passed in 213.05s (0:03:33)

$ uv run ruff check tribal tests
All checks passed!
$ uv run ruff format --check tribal tests
140 files already formatted
$ uv run mypy tribal
Success: no issues found in 66 source files
```

UTF-8 del test: `python -c` leyó bytes → `utf8 ok: True`, `mojibake count: 0`.

## Qué falta

- El control no es apareado: el efecto del sitio no se separa de la trayectoria. Se declara como «no separable»; no se simula un contrafactual imposible con un RNG divergente.
- La fuerza «antes» es `null` (0 copias en 600 ticks), no un cero medido.
- Nada más: sin cambios en defaults, decisión, RNG ni cifras.
