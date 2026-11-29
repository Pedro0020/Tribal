# implementer · SOCIAL-2

- **Fecha:** 2026-11-29
- **Veredicto:** ok

# implementer · SOCIAL-2 (ronda 3)

- **Fecha:** 2026-11-29
- **Veredicto:** ok

## Qué cambié

- `tribal/core/acciones.py`: extrae `elegir_practicante(observador, practicantes)`, que devuelve el de más prestigio (desempatan cercanía e `id`) y si el prestigio decidió. `_imitar` la usa; no consume azar nuevo.
- `tribal/sim.py`: `_practicar` aplica la misma elección cuando hay ≥2 practicantes visibles del nodo (`_practicantes_visibles_nodo`, mismo criterio que `transmision.portadores`): atribuye la copia al elegido y cuenta `imitaciones_con_eleccion` / `imitaciones_por_prestigio`. Con <2 visibles, el emisor sigue siendo `en_uso.autor` como hoy.
- `tests/test_social.py`: 2 tests nuevos — elige y cuenta con 2 visibles; con 1 visible no elige y el emisor es el autor.
- `README.md`: la elección cubre los dos canales de imitación.

**Antes de tocar:** `_practicar` sí es imitación de habilidad. Solo suma cuando el usuario es conformista (`genoma.temperamento`) y no es el autor del nodo; el nodo exige la habilidad de `PRACTICAS` y el evento se anota con `canal="imitacion"`. Es copia de un nodo cultural, no una práctica nueva.

## Criterios de aceptación

1. **(ronda 1, intacto)** necesidad social — sin cambios.
2. **(ronda 1, intacto)** prestigio propio y elección — la lógica de elección se movió a `elegir_practicante` sin cambiarla.
3. **Cumplido en la celda 15/1.0/0 (segunda); en la 15/1.0/3 el número sube pero el control es idéntico.** Regla pre-registrada aplicada sin cambiarla: `imitaciones_con_eleccion >= 10` y control `--no-necesidad-social` distinto/menor. Celda 15/1.0/0, seed 6, 4000 ticks, crisis, depredadores 0, 3 repeticiones idénticas:

| social | imitaciones | con_eleccion | por_prestigio | poblacion_final | media_social | prestigio_medio | pct_fuera_seed |
|--------|-------------|--------------|---------------|-----------------|--------------|-----------------|----------------|
| ON  | 152711 | **87105** | **80332** | 32 | 0.71 | 0.527 | 81.2 |
| OFF | 93253  | 44322     | 41713      | 17 | 8.96 | 0.747 | 81.2 |

   Antes (ronda 2, misma celda, mismo seed/ticks): `152711 / 1 / 1 / 32 / 0.71 / 0.527 / 81.2`. `imitaciones` no se movió: la trayectoria es la misma y lo que cambia es el contador del canal `_practicar`.
   En la celda primaria 15/1.0/3, ON 3/3 = `165090 / 130706 / 94608 / 59 / 1.78 / 0.424 / 81.8` y OFF 3/3 da **exactamente lo mismo**, porque con 59 individuos en 60×34 la carencia social está siempre saciada (media_social 1.78): el flag no cambia la conducta. Antes (ronda 2): `165090 / 1 / 1 / 59 / 1.78 / 0.424 / 81.8`.
4. **(ronda 1, intacto)** `test_divergencia -k crisis` → 11 passed, `(1,1)` intacto.

## Evidencia

- Corrida por defecto (`necesidad_social=false`, 1200/seed 1): `imitaciones=12206`, `pct_fuera_seed=81.8`, `nodos_por_origen={"arbol":18,"combinacion":0,"interaccion":4}`, `poblacion_final=15` — idénticos a HEAD. El contador nuevo da `imitaciones_con_eleccion=7304`, `por_prestigio=0` (todos los prestigios empatados a 0); no altera la simulación.
- Mutaciones (las tres **caen**): `otro.prestigio` → `otro.saliencia`; `if len(visibles) > 1` → `if False`; `if len(visibles) > 1` → `if len(visibles) > 0`.
- `uv run pytest -q`: `1457 passed, 15 skipped in 672.06s`.
- `uv run pytest -q tests/test_divergencia.py -k crisis`: `11 passed, 14 deselected in 106.93s`.
- `uv run ruff check tribal tests`: `All checks passed!` · `uv run mypy tribal`: `Success: no issues found in 65 source files`.
- `./init.sh` no es ejecutable en este shell: no hay `bash` real (el `bash.exe` es el stub de WSL, `/bin/bash` no existe) ni `make`. La corrida completa de `pytest` es la evidencia; el gate autoritativo es el del reviewer.

## Qué falta

- **Decisión del líder sobre el criterio 3:** se cumple en la celda secundaria 15/1.0/0 (número alto y control distinto/menor), pero no en la primaria 15/1.0/3, donde el control es idéntico porque la necesidad social está saturada por densidad. No toqué nada más del producto para forzarlo.
- No se cambió cuándo/frecuencia de imitación, radio de visibilidad ni defaults de `SimConfig`.
