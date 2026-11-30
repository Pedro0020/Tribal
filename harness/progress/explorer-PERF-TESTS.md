# explorer · PERF-TESTS

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# Explorer — PERF-TESTS (2026-11-30)

## Respuesta

**1. Los tres barridos son 26 corridas de 8000 ticks; no hay `--durations` guardado en el repo.**

| Test | Trabajo | Qué afirma | Tiempo |
|---|---|---|---|
| `tests/test_divergencia.py:455` `test_la_crisis_no_es_el_regimen_favorable` | `medir_barrido((1..5), ticks=8000)` = 5 semillas × 2 brazos = **10 corridas** de 8000 ticks, `reparto=False` | crisis ≤ calma en ≥3/5; `extinciones_crisis <= extinciones_calma`; baseline exacto `(1,1)` | 76.8 s (inferido) |
| `tests/test_puerta_f1.py:616` `test_el_barrido_reproduce_el_limite_del_reparto` | mismas 5 semillas × 2 brazos × 8000, `reparto=True` = **10 corridas** | `(extinciones_calma, extinciones_crisis) == (0,3)` y que el flag llega a `a_json()` | 92.7 s (inferido) |
| `tests/test_reproduccion.py:138` `test_la_crisis_no_es_mas_fertil_que_la_calma` | 3 semillas × 2 regímenes × 8000 = **6 corridas** con `_SimulacionAuditada` (recuenta energía total en cada nacimiento, `:114-135`) | balance 0 en cada nacimiento; tasa crisis ≤ calma × 1.10 | 46.1 s |

Coste real de **una** corrida de 8000 ticks (semilla 1, medido ahora, árbol sucio por DIFUSION):
calma 9.75 s (pop 18), crisis 11.71 s (pop 5), calma+reparto 14.35 s (pop 36), crisis+reparto 9.07 s (pop 1).
→ 7.5–14 s según población final; el barrido con reparto es el más caro porque en calma infla la población (36 vs 18).
Eso hace plausible 92.7 s = puerta_f1 y 76.8 s = divergencia, pero **no está verificado**.

**Reducible sin tocar aserciones ni semillas:**
- Las 6 corridas de `test_reproduccion` (semillas 1-3, 12 individuos, sin reparto, 8000 ticks) son **la misma configuración** que los brazos de `test_divergencia` para semillas 1-3: `medir_brazo` (`tribal/gate_f1.py:307-330`) construye `SimConfig(seed, individuos=12)` con `crisis` y defaults. Compartir esa corrida ahorra 6 de 26 (~45 s). Obstáculo: el test necesita `_SimulacionAuditada`, no `Simulacion`; hay que auditar dentro del camino compartido.
- Los dos barridos de 5 semillas **no** son compartibles entre sí: difieren solo en `reparto`.
- `test_divergencia:456-470` documenta el baseline de 8000 ticks: bajar ticks o semillas cambia la aserción, no es una optimización.
- Paralelizar semillas es seguro para estas aserciones (cada `run()` crea su propio Mundo/RNG; los agregados son conteos enteros), pero **no hay pytest-xdist** en las dev-deps (`pyproject.toml`): exigiría dependencia nueva o multiprocessing dentro de `medir_barrido`.

**2. `test_final` entre procesos.** `_tribal` (`tests/test_final.py:25-33`) lanza `[sys.executable, "-m", "tribal", ...]` con `subprocess.run`. Por semilla **4 procesos**: `run --fresh` (1200 ticks), `report kpi`, `run --fresh` otra vez, `report kpi` → 10 semillas = **40 procesos**, 20 de ellos simulando 1200 ticks. Compara `primera == segunda` y `kpi_primera == kpi_segunda` byte a byte (`:60-61`). Los procesos separados son el objeto: prueba que el binario publicado reproduce su JSON y su SQLite con otro intérprete (hashseed, orden de dict, serialización). Coste: ~0.5-0.7 s de arranque por proceso + ~1.6 s por `run` de 1200 ticks.
Reducible sin perder el objeto: las dos llamadas `report kpi` **no simulan** (leen el SQLite); la igualdad del KPI se comprueba 10 veces pero solo aporta por semilla, así que bajarla a 1-2 semillas ahorra ~7 s. No se puede bajar `TICKS` sin romper `assert set(kpi["hitos"]) == {4 hitos}` (`:70`) y `pct_fuera_seed > 0` (`:75`).

**3. Coste por test.** No existe artefacto: `--durations` no se guarda y ningún informe de `harness/progress/` lo trae (solo totales: 524 s, 546 s, 769 passed). Comando exacto que lo daría:
`uv run pytest -q --durations=20 tests/ agents/tests/` (~9 min) o acotado `uv run pytest -q --durations=0 tests/test_divergencia.py::test_la_crisis_no_es_el_regimen_favorable tests/test_puerta_f1.py::test_el_barrido_reproduce_el_limite_del_reparto tests/test_reproduccion.py::test_la_crisis_no_es_mas_fertil_que_la_calma tests/test_final.py`.
No lo ejecuté: el árbol tiene `tribal/sim.py` modificado por DIFUSION y las cifras saldrían de otro código.

**4. Fixtures caros.** No hay **ningún** fixture `scope="session"` (solo `tests/conftest.py:11` autouse de red). Seis `scope="module"`: `test_kpi.py:58` (3000 ticks + db + LLM guionizado), `test_telemetria.py:44` (6000 ticks), `test_paper_wu_2025.py:48` (2000 ticks), `test_save.py:27` (4×300 ticks), `test_store.py:23` (600 ticks), `test_paper_baltes_2026.py:52`. Los caros ya están memorizados.
Fixture de función que simula: `test_export.py:58` corre `run(600, 42)` y lo consumen 4 tests (`:81`, `:157`, `:174`, `:196`) → 4 corridas idénticas (~2 s); module-scope exige pasar de `tmp_path` a `tmp_path_factory`.
`run(600, 42)` con config por defecto también en `test_diario.py:177`, `test_consulta.py:156`, `test_store.py:27` (y `test_diario.py:384` con cola stub, que no es la misma).

**5. Tests con `subprocess` (15 ficheros).** Por número de procesos: `test_final.py:26` (40), `test_semillas.py:33` (20, 2 por semilla × 10), `test_endurecimiento.py:58` (20, 2 por semilla × 10), `test_ambiente.py:599` (3), `test_tradiciones.py:199` (2×1200 ticks), `test_puerta_f0.py:220` (2×1200), `test_divergencia.py:239` (2×600), `test_practicas.py:207` (2×600), `test_puerta_f1.py:648` (2, `report gate-f1 --seeds 1 --ticks 400` = 2 brazos), `test_saliencia.py:398` (2), `test_llm_cola.py:267` (2), `test_config.py:271` (2×60), `test_embeddings.py:70` (2, `PYTHONHASHSEED`), `test_motor.py:189` (1, import sin pygame).
Duplicado exacto: `run --headless --json --llm stub --llm-sincrono --ticks 300` con semilla por defecto 42 (`tribal/config.py:60`) en `test_llm_cola.py:267`, `test_saliencia.py:398` y `test_endurecimiento.py:59` (semilla 42) → **3 pares de procesos idénticos**. El byte-compare de `test_semillas` ya está cubierto por `test_final` (dos CLI) y la igualdad in-process por `test_motor.py:186`.

**6. Riesgo.** Ver abajo; lo importante: memoizar el objeto `Simulacion` no es seguro (los tests lo mutan: `test_export.py:63-66` añade y apaga nodos del grafo devuelto) y un fixture de sesión que calcule un barrido ordena mal con `monkeypatch` de constantes de módulo.

**7. No acelerable.** (a) El baseline de 8000 ticks de divergencia/puerta_f1 es la aserción (conteos de extinción fijos); (b) la tasa de `test_reproduccion` sobre 3 semillas × 8000 ticks y su margen 1.10 definen el test; (c) las comparaciones **entre procesos** (`test_final`, `test_semillas`, `test_embeddings` hashseed, `test_motor` import): el intérprete separado es el sujeto; (d) los tests que duermen o miden reloj (`test_f2_http.py:107-117`, `test_llm_cola.py:88-103`).

## Dónde está

- `tests/test_divergencia.py:455-470` — barrido 5×2×8000, baseline `(1,1)`.
- `tests/test_puerta_f1.py:616-629` — barrido 5×2×8000 con `reparto=True`, `(0,3)`.
- `tests/test_reproduccion.py:114-155` — `_SimulacionAuditada`, `_partida`, 3×2×8000.
- `tribal/gate_f1.py:307-360` `medir_brazo` (un `run` por brazo); `:363-419` `medir_barrido` (bucle de semillas, dos brazos por semilla); `:52` `TICKS_PUERTA = 8000`.
- `tests/test_final.py:20-33` (10 semillas, 1200 ticks, 4 subprocess/semilla), `:36-83` aserciones.
- `tests/test_semillas.py:13-41` (10 semillas × 2 subprocess + 1 run in-process), `tests/test_endurecimiento.py:29-67`, `tests/test_saliencia.py:398-426`, `tests/test_llm_cola.py:267-293`.
- `tests/test_export.py:58-78` — fixture de función con `run(600,42)`, usado en `:81`, `:157`, `:174`, `:196`.
- Fixtures module: `tests/test_kpi.py:58`, `tests/test_telemetria.py:44`, `tests/test_paper_wu_2025.py:48`, `tests/test_save.py:27`, `tests/test_store.py:23`, `tests/test_paper_baltes_2026.py:52`.
- `tribal/config.py:60-61` — `seed=42`, `individuos=12` por defecto (por eso los `run --ticks 300` sin `--seed` coinciden).

## Riesgos y sorpresas

- **Baselines exactos que cualquier cambio de RNG o de conducta mueve**: `test_divergencia.py:470` `(1,1)`, `test_puerta_f1.py:626` `(0,3)`, y el comentario `test_reproduccion.py:24-27` (simulación caótica, margen 1.10).
- **`monkeypatch` de constantes globales del módulo** (`tribal.sim.PROB_INTENTO_DIVERGENTE`, `PROB_COMPLETAR_COMBINACION`) en `test_divergencia.py:447-448`, `test_puerta_f1.py:208-209` y `:285-286`, `test_saliencia.py:132-133`. Un fixture de sesión que cachee un barrido ejecutado bajo ese parche devuelve resultados contaminados; el orden de tests pasa a importar.
- **Objetos mutables compartidos**: `test_export.py:63-66` muta el grafo de la simulación del fixture; memoizar `run()` devolviendo la misma instancia rompería a quien la mute (también `test_puerta_f1.py` y `test_saliencia.py` construyen y mutan mundos). Compartir debe ser `resumen()`/datos inmutables.
- **Tiempos reales**: `test_f2_http.py:107-117` (`con_pausa >= 0.04` y `sin_pausa < con_pausa`), `test_llm_cola.py:88-103` (`transcurrido < 10.0`, `ms_tick_medio < MS_FRAME`), `test_contenido.py:271-275`, `test_habla.py:152-156,304-308,364-367`, `test_llm_cola.py:56-60,73`. Cualquier paralelización de la suite los puede volver flaky.
- **Arranque de intérprete**: 40 procesos en `test_final` son ~20-25 s solo de startup; ninguna reducción de ticks lo quita.
- `test_final` escribe en `tmp_path` con `--fresh` sobre la misma ruta: dos corridas independientes, no reanudación.

## Sin verificar

- El mapeo 92.7 s ↔ `test_puerta_f1` y 76.8 s ↔ `test_divergencia`: inferido del coste medido (reparto infla la población en calma) y del orden del enunciado; no hay `--durations` en el repo y no ejecuté los tests.
- Las cifras de una corrida (9.75/11.71/14.35/9.07 s) son de la semilla 1 con el árbol **sucio** (DIFUSION en curso, `tribal/sim.py` modificado); sirven de orden de magnitud, no como baseline.
- No comprobé si `_SimulacionAuditada` (solo añade bookkeeping de energía) produce exactamente el mismo flujo RNG que `Simulacion` para las mismas semillas; lo asumí por el comentario y por no tocar `step`/`_nacer` más allá de leer.
- No comprobé cuántos de los 40 procesos de `test_final` son realmente el cuello (no hay perfilado de subprocess).
- No verifiqué que `test_export` pueda pasar a module-scope sin fugas: los tests de export escriben en `tmp_path` propio y podrían colisionar.
