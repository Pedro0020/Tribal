# implementer · ART-RENDER

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# Implementer — ART-RENDER (ronda 2)

## Qué cambié

- `tribal/ui/render.py`: `personaje_para()` usa el genoma. Precedencia documentada en el docstring: **edad → anciano**; **`temperamento` divergente → chamán**; **sabe `ensenar` → chamán**; **sexo → recolectora/cazador**. Importa `temperamento` de `tribal.core.genoma`.
- `tests/test_render.py`: el helper `uno()` acepta `divergencia`; el test de mapeo comprueba que, con el mismo sexo y edad, el divergente es `chaman` y el no divergente no, y que la edad manda sobre el genoma. Docstring actualizado (antes decía «el genoma no»).
- `tests/test_puerta_f1.py`: alta de `("tribal/ui/render.py", "personaje_para")` en `SITIOS_CON_TEMPERAMENTO`, con el mismo motivo que las entradas de telemetría/persistencia/prompt: lee el temperamento para elegir un sprite y no escribe nada del individuo ni del mundo. Sin esto, la puerta F1 lo cazaba como canal nuevo (era el 5.º fallo de la suite).
- `docs/art/README.md`: la fila «Ventana actual» pasa de 8 px / 480×286 a **16 px / 960×558**; nota fechada al principio avisando de que el resto del documento es el log del 2026-11-19 y que `kit-8px/` es histórico; §5.2 y §6.1 dejan de decir «hoy» sobre los 8 px.
- `README.md`: la Fase 0 pasa de 480×272 a **960×544 px** de mapa; el mapeo del kit nombra el genoma; la captura/documentación deja de contradecir la ventana real.
- `docs/img/fase0-puerta.png`: captura regenerada a **960×558** (seed 41, 18 individuos, tick 1142, mismos parámetros que la vieja). La anterior era de 480×286.

No toqué `tribal/ui/assets.py`, `tribal/core/modelos.py`, los PNG/JSON de `docs/art/`, el loader, el fallback ni `TILE_PX`.

## Criterios de aceptación

1. **Mapeo determinista por sexo/edad/genoma** — `uv run pytest tests/test_render.py -q` → `5 passed`; incluye divergente vs no divergente con mismo sexo/edad y anciano divergente → `anciano`.
2. **Quitar el uso del genoma tira el test** — mutación aplicada (`if temperamento(...)` fuera), `pytest tests/test_render.py` → `FAILED ... assert 'recolectora' == 'chaman'`; rama restaurada.
3. **La puerta F1 sigue verde con el nuevo sitio de lectura** — `pytest tests/test_puerta_f1.py` → pasa (36 passed junto a test_render).
4. **Docs alineadas con 16 px** — `Select-String` sobre ambos README y `struct.unpack` del PNG: ver evidencia.
5. **Suite y gate verdes** — `uv run pytest -q` y `./init.sh`.

## Evidencia

```
> $env:PYTHONUTF8='1'; uv run pytest -q
1542 passed, 1 skipped in 704.03s (0:11:44)

> uv run pytest tests/test_render.py tests/test_motor.py tests/test_embeddings.py \
    tests/test_divergencia.py tests/test_final.py -q
64 passed in 206.82s (0:03:26)

> uv run pytest tests/test_render.py tests/test_puerta_f1.py -q
36 passed in 95.14s (0:01:35)

> mutación: sin la rama del genoma
FAILED tests/test_render.py::test_mapeo_de_personaje_es_determinista - Assert...
E       assert 'recolectora' == 'chaman'
tests\test_render.py:184: AssertionError
1 failed, 4 passed in 0.74s  (restaurado: 5 passed)

> uv run ruff check tribal/ tests/ agents/ tools/ --quiet
> uv run ruff format --check tribal/ tests/ tools/ --quiet
> uv run mypy tribal/ tests/ tools/ --no-error-summary
exit=0

> bash ./init.sh
  ✔ pytest                 862 passed in 618.88s (0:10:18)
━━ ENTORNO LISTO ━━  0 aviso(s)

> python -c "import struct; ... unpack('>II', png[16:24])"
(960, 558)
```

Nota: `uv run pytest` sin `PYTHONUTF8=1` deja 5 fallos preexistentes (`agents/tests/test_rag_agent.py`, `write_text` en cp1252 y lectura UTF-8) más el de la puerta F1, que ya está arreglado. `init.sh` exporta `PYTHONUTF8=1` y solo corre `tests/`, por eso su puerta da 862.

## Qué falta

Nada de esta ronda. Sigue abierto (no bloqueante, ya reportado por el reviewer): la hierba del kit es un color plano, no hay transiciones Wang y `_sprite_cria` sigue siendo procedural. La captura nueva se generó con un snippet de 10 líneas, no hay script versionado que la regenere.
