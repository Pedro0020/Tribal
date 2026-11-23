# reviewer · PAPER-008

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado

## Criterios

1. **Metadatos verificados** — cumplido. `pytest -q tests/test_paper_winterhalder.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita` pasa. Comprobado a mano en `docs/papers/md/winterhalder-1986.md`: L5 título «Diet choice, risk, and food sharing in a stochastic environment», L11 «Journal of Anthropological Archaeology, 5(4)», L17 «Winterhalder, Bruce», L20 «1986-12-01», L23 DOI `10.1016/0278-4165(86)90017-6`, L39 «5, 369-392». El DOI coincide con el que se me dio. El manifiesto marca `metadata_verificados` con título/autor/año/DOI a `true` y `fuente` cita esas líneas. El PDF `docs/papers/pdf/winterhalder-1986.pdf` existe.

2. **Reparto como reducción de varianza en `tribal/core`** — cumplido. `compartir` y `candidato_a_recibir` viven en `tribal/core/acciones.py`; la transferencia es de energía real (ración 10, dador >75, receptor ≤30, ≤2 tiles) y `resumen()["reparto"]` publica `activo`, `eventos`, `energia_transferida`, `consumo_medio`, `consumo_varianza`, `consumo_cv`, `energia_varianza`, `energia_cv` y `muertes_inanicion`. Reproducido el escenario controlado con `_banda(1)`:
   ```
   reparto=False: media 17569.38  CV 0.00648  ticks energía a cero 331
   reparto=True:  media 17976.88  CV 0.00062  ticks energía a cero   4
   ```
   Coincide al dígito con el informe y con el veredicto.

3. **El reparto no da bonificación directa al que comparte** — cumplido y probado por mutación, no solo por lectura.
   - Conservación: en `test_compartir_no_crea_energia_ni_bonificacion` la suma de energías del dador y el receptor no cambia (90+20 → 80+30); en el motor el único gasto es el metabolismo (110 → 109,7). Sin saliencia, sin habilidades, sin hitos (`resumen()["saliencia"]["top"] == []`, `_hitos_individuo` vacío).
   - Mutación A (premiar al dador): añadir `dador.saliencia += 1.0` en `compartir` → fallan `test_compartir_no_crea_energia_ni_bonificacion` y `test_el_motor_reparte_sin_premiar_al_que_comparte` (`1.0 == 0.0`).
   - Mutación B (crear energía): `dador.necesidades.energia -= 0.0` → fallan los mismos dos tests (conservación rota).
   - Mutación C (ignorar la config): `if self.config.reparto:` → `if True:` en `_elegir` → falla `test_sin_reparto_la_ablacion_no_transfiere` (`eventos == 1` con reparto apagado).
   - El código de `sim.py` no llama a `_premiar` ni a `_hito` para `compartir`, y la rama de reparto solo existe en el tramo ocioso de la política.

4. **La ventaja emerge del riesgo compartido** — cumplido. Con la misma matriz de capturas independientes (semilla 1, 8 foragers, 1200 ticks), el CV cae de 0,00648 a 0,00062 y los ticks con energía a cero de 331 a 4; la media se mantiene dentro del 5 % (2,3 % arriba, explicado por el desperdicio en el tope de 100 sin reparto, no por un premio al dador). Reproducido sin diferencias.

5. **Descartar el PDF si no encaja** — no aplica: veredicto `encaja`. No se movió ningún PDF y el manifiesto conserva `path: docs\papers\pdf\winterhalder-1986.pdf` (`status: descargado`).

6. **Veredicto en `vault/` y manifiesto** — cumplido. `vault/01_PROYECTO/veredicto-winterhalder-1986.md` existe, cita «Winterhalder (1986)», contiene «varianza», los metadatos verificados, el encaje por concepto y la sección de límites. `docs/papers/manifest.json` es JSON válido y la entrada `winterhalder-1986` trae `metadata_verificados` y `veredicto_reparto.veredicto == "encaja"` con motivo, cómo encaja y qué no sostiene.

7. **`pytest -q` verde y `harness gate` `success=true`** — cumplido. Ejecutado en esta sesión:
   - `uv run pytest -q` → `1206 passed, 15 skipped in 507.65s`.
   - `uv run python -m agents --json run harness gate` → `"success": true`, `errors: 0`, `warnings: 0`, check `pytest` `613 passed in 448.57s`.
   - `uv run ruff check tribal/ tests/ agents/` → `All checks passed!`
   - `uv run ruff format --check tribal/ tests/` → `110 files already formatted`.
   - `uv run mypy tribal/ tests/` → `Success: no issues found in 110 source files`.
   - `uv run python -m agents --json run secrets scan`: sin hallazgos en `tribal/`, `tests/test_paper_winterhalder.py`, `docs/papers/` ni en el veredicto; los hallazgos son claves falsas preexistentes en `agents/tests/`.

   Comprobaciones adicionales:
   - **Apagado por defecto:** `SimConfig.reparto` es `False` (test de defaults incluido); mutar `_elegir` para repartir siempre rompe la ablación. Los invariantes de `test_divergencia` siguen corriendo con `reparto=false`.
   - **Persistencia con `.get`:** aplicar contadores de un guardado antiguo (sin las claves nuevas) no rompe; `_contadores_a_json()` → `_aplicar_contadores()` reproduce exactamente `repartos`, `energia_repartida`, `muertes_inanicion`, `_consumo` y `_ticks_vivo`.
   - **Compatibilidad:** `resumen()` conserva sus claves y añade `reparto`; `tests/test_cli_run.py` y `tests/test_config.py` pasan con la clave nueva.

   **Límite de F1 reproducido:** con `reparto=true`, 5 semillas × 8000 ticks dan `ext_calma=0`, `ext_crisis=3`; con `reparto=false`, `ext_calma=1`, `ext_crisis=1` (semilla 4 se extingue en ambos brazos). Es decir, el exceso de extinciones en crisis pasa de 0 a 3, que es lo que declara el veredicto. Está escrito como límite (vault §4, README, `veredicto_reparto.como_encaja`), no escondido ni presentado como mejora.

## Bloqueantes

Ninguno.

## No bloqueante

- **Cifra de población en el vault:** dice `población final: 157 → 160`; mi reproducción (10 semillas, 1200 ticks, 12 individuos) da `159 → 160` y `energia media 62.54 → 63.25` frente a `62.50 → 63.25` publicados. Las cifras del criterio (muertes por inanición 8 → 7, eventos 1-9 por partida, CV 0.00648 → 0.00062, ticks 331 → 4) sí coinciden exactamente. Conviene corregir las dos cifras secundarias o anotar con qué revisión se midieron.
- **Redacción del límite F1:** «pasa de 0 a 3 extinciones en crisis frente a 0 en calma» se lee como si el baseline tuviera 0 extinciones absolutas; el baseline real es 1/1 (semilla 4) y lo que pasa de 0 a 3 es el **exceso** de crisis sobre calma (0 → 3). Sugiero decirlo así para que nadie tenga que reproducirlo para desambiguar.
- **El límite no es reproducible con la herramienta F1:** `tribal/gate_f1.medir_barrido` no acepta `reparto`, así que la comprobación exige un script propio (lo hice fuera del repo). Añadir un parámetro `reparto` (o documentar el comando exacto) haría el límite re-ejecutable sin reescribir el barrido.
- **README:** dice que el dador tiene «excedente (≥75 de energía)», pero el código exige **>75** (`energia <= 75` devuelve `None`). Cambiar a «>75» o «excedente sobre 75» como en el vault.
- **Efecto a 8000 ticks:** la afirmación «apenas se activa y su ventaja no domina la dinámica» está medida a 1200 ticks. A 8000 ticks con reparto la calma cambia mucho (semilla 1: 18 → 36 vivos; semilla 3: 4 → 51), no solo la crisis. No contradice el criterio (el motor completo del criterio es a 1200 ticks), pero si el mecanismo va a poder encenderse en partidas largas conviene publicar también ese régimen.
- **Fuera de alcance en el árbol de trabajo:** `harness/featureslist.json` trae además un cambio de descripción de `CONFORMIDAD` que no es de PAPER-008 (el informe del implementer no lo reclama y el histórico de PAPER-007 lo explica como deuda del líder). Verificar que entra en el commit a propósito o separarlo; `harness/progress/current.md` sigue con las casillas sin marcar y la bitácora «(pendiente)», que actualiza `harness`/el líder al cerrar.
- `review review_package` señala `elegir` y `elegir_con_reparto` como par de estructura AST idéntica; son dos envoltorios finos sobre `_elegir_base` y es un falso positivo, no duplicación a corregir.
- `mypy agents/` falla con errores preexistentes (`agents/tests/*` sin anotaciones, `agents/cli.py`, `agents/board.py`); no proceden de este cambio y el alcance declarado (`tribal/ tests/`) pasa limpio.
