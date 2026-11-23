# reviewer · PAPER-007

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado

## Criterios

1. **El test nuevo muerde de verdad — cumplido.** Mutación reproducida: se sustituyó la rama
   ```python
   None if not self.social.copias and not experimentos else copias_obsoletas <= experimentos
   ```
   por `copias_obsoletas <= experimentos`. Resultado:
   ```
   tests/test_conformidad_morgan.py:183: AssertionError
   E       assert True is None
   FAILED tests/test_conformidad_morgan.py::test_sin_copias_ni_experimentos_la_comparacion_no_se_inventa
   ```
   Restaurado `tribal/sim.py` (SHA256 idéntico al original) y el fichero vuelve a 6/6 en verde. La mutación cae exactamente en la línea que debe.

2. **El test no es trivial — cumplido.** Los tres estados quedan cubiertos y anclados:
   - `(eventos 0, total 0)` → `None`: `run(40, 42, headless=True)`, test nuevo.
   - `(eventos 0, total 16)` → `True` booleano: `test_el_resumen_publica_copia_social_experimentacion_y_cambio_ambiental` (`is True`).
   - `(eventos 4, total 1)` → `False` booleano: `test_bajo_cambio_temporal_la_copia_obsoleta_puede_superar_a_la_experimentacion` (`is False`).
   El test nuevo además exige `eventos == 0` y `total == 0` antes del `is None`, así que no puede pasar por casualidad en una corrida con denominador. Con `total > 0` y `eventos = 0` el valor es booleano; con ambos cero, `None`.

3. **Mecanismo y números intactos — cumplido.** `tribal/sim.py` es byte a byte idéntico al de la ronda 1 que aprobé en lo demás (mismo SHA256); `tribal/agents/instinto.py` solo cambia docstrings/comentario respecto de la ronda 1 (`git diff --no-index` → 12 inserciones / 7 borrados, todas en texto; ninguna línea de lógica). Los números siguen fijados por los tests: 4 obsoletas vs 1 exploración en el escenario controlado y 0 vs 16 en la partida temporal normal. `git diff --stat` no añade ficheros ni toca nada más allá de README, manifiesto, tests y los dos módulos declarados.

4. **Lo aprobado antes sigue igual — cumplido**, verificado con mutaciones nuevas:
   - Conformidad por frecuencia: criterio viejo (más energía) → cae `test_la_copia_sigue_a_la_mayoria_y_no_al_vecino_mas_energetico` (`(30.0, 20.0) != (4.0, 4.0)`).
   - Empate determinista: quitar el desempate por energía (dejarlo por id) → cae `test_un_empate_de_mayoria_lo_decide_la_energia_y_es_determinista` (`2 != 4`).
   - Escenario controlado mutable: `exploraciones += 7` → cae en la línea 294 (`total 7 != 1`).
   - Tres contadores separados: `sim.py` sin cambios desde la ronda 1; siguen siendo `social.copias/utiles`, `intentos_divergentes + exploraciones` y los flags de crisis/migraciones, sin contador compartido.
   Mutaciones restauradas; hashes de `sim.py`, `instinto.py` y `test_conformidad_morgan.py` idénticos a los de partida (sin restos `MUTACION REVIEWER` en el árbol).

5. **Gate y suite — cumplido.** `uv run python -m agents --json run harness gate` → `success: true`, `606 passed in 413.60s`, 0 errores, 0 warnings. `uv run pytest -q` → `1199 passed, 15 skipped in 485.78s (0:08:05)`. Dirigido (`test_conformidad_morgan.py`, `test_cli_run.py`, `test_save.py`) → 20 passed. `uv run ruff check tribal tests` → All checks passed. `uv run ruff format --check tribal tests` → 109 files already formatted. `uv run mypy tribal` → Success: no issues found in 54 source files.

## Bloqueantes

Ninguno. El bloqueante de la ronda 1 (falta de test para `obsoletas_no_superan_experimentacion is None` sin denominador) está cerrado con un test que muerde ante la regresión exacta.

## No bloqueante

- **El escenario 4-vs-1 no aísla la regla de mayoría.** Con el criterio viejo (más energía) el escenario controlado sigue dando 4 copias, porque los conformistas se copian en cadena con energías iguales. La regla de frecuencia la fija `test_la_copia_sigue_a_la_mayoria_y_no_al_vecino_mas_energetico`, que sí cae. Conviene que quede claro al leer el informe: son dos pruebas distintas y ambas están.
- **Texto del criterio 3 del backlog.** `harness/featureslist.json` dice «la información social obsoleta no se copia más que la experimentación», mientras que el resultado publicado es 4 vs 1 (la copia obsoleta sí supera). El líder pidió publicar 4 vs 1 sin invertir; pero el criterio debería reformularse con `harness edit` para que el siguiente reviewer no lo lea al revés.
- **`tests/test_transmision_fidelidad.py`** actualiza cifras ancladas de `ensenanza`/`fabricar` (5→8 eventos, 0.6→0.375 de fidelidad). Es un test de invariante previo y el cambio es legítimo si el motor cambia a quién enseña, pero conviene dejarlo escrito en el commit de cierre.
- `vecinos = min(mayoritarios, key=...)` sigue siendo una asignación muerta cuando hay empate (se sobrescribe justo después). Inofensiva.
- En `README.md` se corrige además el doble punto de `veredicto-deffner-2020.md`)..` → `).`; es una errata del mismo párrafo, no un cambio de alcance.
