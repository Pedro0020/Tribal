# reviewer · SOCIAL-2

- **Fecha:** 2026-11-29
- **Veredicto:** aprobado

# reviewer · SOCIAL-2 (ronda 2)

## Criterios

1. **Necesidad social — cumplido.** `test_la_necesidad_social_se_sacia_solo_con_un_congenere_cerca` y `test_la_carencia_social_cambia_la_conducta_hacia_el_grupo`. M6 (`if congenere_cerca`→`False`) y M7 (`buscar_grupo`→`False`) tumban cada uno el suyo.
2. **Prestigio propio y elección — cumplido.** M1 (`otro.prestigio`→`otro.saliencia` en `elegir_practicante`) tumba los tests de **los dos** canales: `_imitar` y `_practicar` llaman a la misma función, no a una copia.
3. **Elección con densidad — cumplido.** Celda 15/1.0/0 (familias 0, seed 6, 4000 t, crisis, depredadores 0): ON `152711/87105/80332`, pobl. 32; OFF `93253/44322/41713`, pobl. 17. 2/2 repeticiones idénticas. Sólo cambia `buscar_grupo` en `_elegir_base` —ni tasas, ni reparto, ni RNG—: el efecto es del flag, no de la configuración.
4. **Celda densa 15/1.0/3 — no invalida el criterio.** ON≡OFF (`165090/130706/94608`, pobl. 59, `media_social 1.78`). Con 59 individuos la carencia nunca llega a 60, el flag es inerte y la salida idéntica es lo esperable; el criterio pide densidad y ahí `130706 > 0` lo cumple. La celda 15/1.0/0 es la que además demuestra el efecto del flag.
5. **Último portador + crisis — cumplido.** `pytest -q tests/test_divergencia.py -k crisis` → 11 passed; `(extinciones_calma, extinciones_crisis) == (1, 1)` (línea 470) intacto.

## Verificación

- **Default intacto.** `--llm off --ticks 1200 --seed 1 --fresh`: `12206` imitaciones / `81.8` / `18-0-4` / pobl. 15, idéntico al HEAD `68bcb70` corrido en un worktree aparte con el mismo intérprete. Sólo cambia el `emisor` del log (ahora el practicante cercano, no el autor): es lo que la feature declara.
- **Contador no inflado.** `con_eleccion` sólo sube con ≥2 visibles (M2, M3, M5 caen). `por_prestigio` exige `len(prestigios) > 1`: los empates a 0 no cuentan. El `7304` del default con `por_prestigio=0` es honesto: `prestigio_medio=0.0` (nadie enseña ni cuida), no hay prestigio que desempate.
- **Gate/tests.** `harness gate` → `success=true`, 801 passed (665 s). `pytest -q` → 1457 passed, 15 skipped (748 s). ruff y mypy limpios. 7 mutaciones mías, 6 caen por el test que deben.

## Certeza

Certeza: 0.92

Gate verde, suite completa, mutaciones y las dos celdas reproducidas con el default comparado contra HEAD. Baja del 0,95 por el guard de empates sin test y porque `con_eleccion` mezcla copias (`_practicar`) con intentos (`_imitar`), aunque lo medí: 161 de 87 105.

## Bloqueantes

_(vacío)_

## No bloqueante

- `elegir_practicante`: el guard `len(prestigios) > 1` no lo cubre ningún test (M4: quitarlo sigue todo verde y `por_prestigio` contaría empates a 0). Añadir un caso de dos practicantes empatados con `por_prestigio == 0`.
- `_imitar` anota antes de la tirada: cuenta intentos, no copias (161 eventos frente a 87 105 en ON; no mueve la cifra, pero el nombre promete otra cosa).
- `harness/progress/current.md` perdió el bloque de cabecera al reescribirlo `harness start`; no es del implementer.
- `secrets scan` sale rojo por `AKIAIOSFODNN7EXAMPLE` en `agents/tests/test_secrets_agent.py`, preexistente y fuera del diff.
