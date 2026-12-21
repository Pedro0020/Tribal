# explorer · AUDITORIA

- **Fecha:** 2026-12-21
- **Veredicto:** ok

## Respuesta

1. **Presente.** El reviewer no tiene regla de skip/xfail; basta una fila en su tabla y una prueba con un test mutado a skip.
2. **Presente.** Hay umbrales de reloj real frágiles (render, F2, cola, paper); los robustos usan reloy inyectado o conteo de operaciones.
3. **Presente.** No existe `reopen`; `edit` solo admite `pending` y no reescribe `current.md`. Corrección mínima: permitir `edit` en `in_progress` regenerando el volcado.
4. **Presente.** `MOTOR-RENDIMIENTO-2` mezcla motor y render, igual que el UI-FRAME original. Regla: un criterio, un dueño, una unidad.

## Dónde está

- **Hueco 1.** `.opencode/agents/reviewer.md:26-36` (tabla de verificación, sin skip/xfail) y `:47-76` (veredicto); `AGENTS.md` «Evidencia, no afirmaciones» (sin mención); `agents/agents/harness_agent.py:642-663` (GATE-3/4 solo leen veredicto y certeza). Skips reales: `tests/test_arranque.py:85` (cubre UI-ARRANQUE-4, `harness/featureslist.json:1983`) y `tests/test_packaging.py:40,47` (cubre EXE-WINDOWS-6, `featureslist.json:2065`). Cambio: una fila en `reviewer.md:36` — «¿Algún criterio se apoya solo en skip/xfail? → `pytest -q -rsx -rxX`; rechazar si el criterio queda sin evidencia; exigir skip justificado por plataforma/artefacto **y** prueba alternativa». Prueba: mutar un test que cubre un criterio a `@pytest.mark.skip`, correr el reviewer y verificar que deja `Bloqueantes` no vacío.
- **Hueco 2.** Frágiles: `tests/test_render.py:636-652` (3 ms de media/200 frames) y `:734-766` (≤16,67 ms; el docstring admite 10,6 ms en esta máquina vs 6,8 ms del líder); `tests/test_f2_http.py:66-85` (bandas 8-25/25-40/40-60 ms sobre transportes falsos de 10/30/50 ms, con comentario «tolerante al jitter»); `tests/test_llm_cola.py:106` (<10 s), `:190` (<1 s), `:252` (<20 s); `tests/test_paper_geng_2025.py:317-318` (mediana <1 ms, p95 <5 ms); `tests/test_cli_run.py:141` (<16,67 ms). Robustos: reloy parcheado en `tests/test_paper_geng_2025.py:376,394`, conteo de blits en `tests/test_render.py:655-677`, y `tests/test_paper_baltes_2026.py:178` (bytes, determinista). Cambio mínimo: sustituir ms/s absolutos por reloy inyectado, comparación relativa o conteo; si se conserva el umbral, calentar + mínimo de N lotes + seed fija. Prueba: inyectar +30 % de jitter en `perf_counter` (o correr con CPU cargada) y comprobar que siguen pasando sin regresión real.
- **Hueco 3.** `agents/agents/harness_agent.py:154-168` (mapa de acciones: no hay `reopen`); `:1137-1144` (`edit` exige `pending` y dice «reábrela» aunque esa acción no existe); `:442-465` (`start` sí reescribe `current.md`); `:729-735` (`discard` rechaza `in_progress`), `:794-799` (`revive` solo `discarded`), `:816-823` (`remove` solo `pending`). Efecto: `UI-ESCENA` está `in_progress` con 4 criterios volcados en `harness/progress/current.md` y no hay forma de corregirlos sin tocar el JSON a mano. Cambio mínimo: ampliar la guarda de `edit` a `pending|in_progress|blocked` y reutilizar el volcado de `current.md` de `start` (extraer helper); `done`/`discarded` quedan inmutables. Prueba: `agents/tests/test_harness_edit.py:146-158` parametriza hoy `in_progress/done/blocked` como rechazados; añadir caso `in_progress` que afirme backlog **y** `current.md` actualizados, manteniendo el rechazo para `done`/`discarded`.
- **Hueco 4.** `harness/featureslist.json:2190` (MOTOR-RENDIMIENTO-2: «5*step + frame <= 16,67 ms», motor+render); `:2096` (UI-FRAME-4 ya lleva el parche «el presupuesto del motor a 5x vive en MOTOR-RENDIMIENTO»). Otros cruces: `:2128` (UI-CRONICA-2 mezcla 3 s y 180 ticks a 60 fps), `:1554` (PAPER-023-2 pide pruebas y latencia de Tribal dentro de una feature de paper), `:771` (F2-CONTRATO-3 asigna validación del motor a la feature del LLM). Regla: «un criterio = un dueño y una unidad; si cruza componentes, exprésalo como guarda negativa o cita el ID de la otra feature; nunca dos presupuestos en el mismo criterio». Dónde: párrafo corto en `AGENTS.md` bajo «Evidencia, no afirmaciones» + fila en `reviewer.md:36` que rechace criterios mixtos antes de cerrar. Prueba: reviewer sobre una feature temporal con criterio mixto debe rechazar; alternativa barata, grep sobre `acceptance_criteria` buscando `step`+`frame`, `ms`+`s` o dos rutas de módulo distintas.

## Riesgos y sorpresas

- `record` no valida que la feature exista (`harness_agent.py:917-934`): el informe se escribe con `--id AUDITORIA` aunque no esté en el backlog.
- `edit` tampoco reescribe `current.md` cuando sí funciona (pending): arreglar el JSON sin regenerar el volcado deja al implementer leyendo criterios viejos. Es el mismo bug del hueco 3, no una solución alternativa.
- Los skips de `test_packaging.py` son legítimos (el binario no se versiona; EXE-WINDOWS-1), pero dejan EXE-WINDOWS-6 sin evidencia. La regla del hueco 1 debe pedir prueba alternativa, no prohibir el skip.
- No escribí código: los cambios descritos son los mínimos que cierran cada hueco.

## Sin verificar

- No ejecuté la suite ni `init.sh`; la fragilidad de los umbrales se infiere del código y de sus propios comentarios, no de una corrida con CPU cargada.
- No consulté el historial de sesiones previas: doy por ciertos los 4 huecos tal como se plantearon y verifico solo su presencia en el código actual.
- No comprobé si `UI-ESCENA` ya sufrió una corrección manual de criterios; solo vi su estado en el backlog y en `harness/progress/current.md`.
