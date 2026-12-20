# reviewer · UI-FRAME

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

# reviewer · UI-FRAME

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

## Evidencia de puerta y suite (corridas propias)

- `uv run pytest -q`: `1581 passed, 1 skipped in 749.38s (0:12:29)` (corrido sobre el árbol sin mutar).
- `uv run python -m agents --json run harness gate`: `success=true`, `"ENTORNO LISTO — se puede trabajar."`, check `pytest: 897 passed in 653.58s`.
- `secrets scan`: 13 hallazgos, todos en `agents/tests/test_redaction.py` y `agents/tests/test_secrets_agent.py` (fixtures preexistentes); ninguno en `tribal/ui/render.py`, `tests/test_render.py` ni `README.md`.
- `review_package`: ningún hallazgo en `tribal/ui/render.py` (funciones nuevas por debajo del umbral); el resto son preexistentes del repo.
- Sin `xfail` en `tests/test_render.py` (grep vacío): el `xfail(strict=True)` de la ronda anterior ya no está.

## Criterios

1. **dibujar_frame <= 3 ms con 73 individuos, medido con time.perf_counter sobre 200 frames — CUMPLIDO.**
   Test `tests/test_render.py::test_dibujar_frame_cabe_en_el_presupuesto_de_60fps`. Medido por mí (script propio, SDL dummy, `crear(seed=7, individuos=73)`, calentar y 200 frames `dibujar_frame`): **1,529 ms** y **1,564 ms** de media en dos ejecuciones (tope 3,0). `cache_info` tras los 200 frames: `hits=200, misses=1, currsize=1`.

2. **la capa estática (tiles, bosque, tinte, parches) se dibuja una vez por mundo y se reutiliza entre frames — CUMPLIDO.**
   Medido: 200 frames = 200 hits / 1 miss. Dos mundos de semillas 1 y 2 tienen capas con bytes distintos; un gemelo (misma seed, otro objeto `Mundo`) no incrementa `misses` (hit por contenido). Estación `None → otono → invierno` cambia la capa; agotar un parche la cambia; volver a `invierno` reutiliza exactamente la capa anterior. `_clave_capa` = `(ancho, alto, tuple(tuple(fila)), estacion, _parches_visibles)`; tipos `['int','int','tuple','NoneType','tuple']`, sin `Mundo` ni `Individuo`.
   Mutaciones hechas por mí (cada una restaurada al original): quitar `mundo.estacion` de la clave → cae `test_la_capa_estatica_se_repinta_si_cambia_la_estacion_o_un_parche`; quitar `_parches_visibles` de la clave → cae el mismo test; bypass de `_capa_estatica` en `dibujar_frame` → cae `test_la_capa_estatica_no_redibuja_los_tiles_por_frame`.

3. **un test espía los blits de tiles y comprueba que no crecen con el número de frames — CUMPLIDO.**
   `test_la_capa_estatica_no_redibuja_los_tiles_por_frame`: 5 frames → `pasadas == [2040]` (no `[2040]*5`). Con el bypass de la cache falla. (Debilidad de la mutación "tiles fuera de la clave" en No bloqueante.)

4. **a 1x con 73 vivos: step + frame <= 16,67 ms por frame — CUMPLIDO.**
   Test `test_un_step_mas_un_frame_caben_en_el_presupuesto_de_60fps` (mínimo de 3 lotes de 100). Medido por mí: lotes `[11,49, 13,11, 11,43]` → mín **11,43 ms**; media simple de 200 iteraciones seguidas **11,62–11,84 ms**; `step()` aislado **9,03–9,32 ms**; `dibujar_frame` ~1,5 ms. Todo por debajo de 16,67 ms.
   Sobre la corrección del líder: **no la leo como encubrimiento**. El criterio anterior (`5*step + frame <= 16,67`) pedía rendimiento del motor en una feature cuyo alcance era cachear el render y que tenía prohibido tocar el motor; era inalcanzable aquí (a 5x hoy: 5×~9,2 + 1,5 ≈ 47 ms). El presupuesto sigue vivo, con umbrales explícitos, en la feature `MOTOR-RENDIMIENTO` (pending) de `harness/featureslist.json`: se movió a quien lo puede cumplir, no se borró ni relajó. Queda dicho: **a 5x NO se cumple hoy**.

## Certeza
Certeza: 0.85

Me hace confiar: suite completa verde en mi corrida (1581 passed, 1 skipped), gate `success=true`, los 4 criterios reproducidos con medición propia y no con las cifras del informe, y las guardias de la cache (estación, parches, reutilización de capa) caen al mutarlas por separado. Comprobado además: la cache **no retiene el `Mundo`** (la clave son ints/tuples/enums; el nº de objetos `Mundo` vivos en `gc` baja tras borrar el mundo con la capa cacheada), **no usa `id(mundo)`**, `dibujar_frame` **sigue siendo pura** (estado del mundo idéntico antes/después, Surface nueva en cada llamada, dos frames seguidos byte a byte iguales) y la cache está **acotada** (`maxsize=4`, `currsize=4` tras 9 mundos distintos).

Me haría bajar: el test del criterio 4 se queda con el mínimo de 3 lotes (estadístico optimista y expuesto a flakiness si la máquina va cargada; aquí la media también cabe: 11,6–11,8 ms), y el test de "por contenido" no aísla los tiles (ver No bloqueante). Ninguno de los dos esconde un incumplimiento medido hoy.

## Bloqueantes
_(ninguno)_

## No bloqueante
- **Cambio de z-order (335 px de 535.680):** comparado byte a byte contra `HEAD:tribal/ui/render.py` (seed 7, 10 individuos, estación None/otoño/invierno y parche agotado), el frame nuevo coincide salvo 335 px: son los marcadores de recursos (`(150,112,62)` caza, `(196,48,52)` bayas) ahora pintados **encima** del prop del parche coincidente; antes el prop los tapaba porque los parches iban después de los marcadores. Es consecuencia inevitable de meter los parches en la capa cacheada, no un fallo de la cache. Ni README ni tests fijan el orden anterior, pero convendría mencionarlo.
- `_wang(mundo, ...)` queda sin uso en producción: sólo lo llama `tests/test_render.py:208-210`. Recomendación: que ese test use `_wang_en` y borrar `_wang` (hoy es un wrapper muerto que dejó este cambio).
- `test_la_capa_estatica_es_por_contenido_no_por_identidad` no aísla los tiles: `frame_primero != frame_segundo` compara frames completos (incluye marcadores de recursos, que ya difieren por seed) y `misses` sube por los parches aunque faltara el tiles. La mutación "tiles constante en la clave" pasa ese test (sólo falla el espía, y por `IndexError` al recibir `tiles=()`). El código real sí pinta los tiles (verificado frente a HEAD), así que es debilidad de test, no del producto; un test que compare la propia capa de dos mundos con iguales parches y distinto mapa cerraría el hueco.
- README: dice "~14,7 ms a ~2 ms"; mi medición da 1,53 ms ahora y el informe del implementer 15,07 ms antes. Cifras razonables pero no idénticas; unificar.
- El test del criterio 4 usa `min` de 3 lotes de 100: más permisivo que una media. Hoy la media también cumple (11,6–11,8 ms), pero con `min` el test podría seguir pasando en una máquina donde la media superara 16,67 ms.
