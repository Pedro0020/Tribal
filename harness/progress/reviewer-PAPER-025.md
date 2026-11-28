# reviewer · PAPER-025

- **Fecha:** 2026-11-29
- **Veredicto:** aprobado

# reviewer · PAPER-025 (ronda 2)

- **Fecha:** 2026-11-29
- **Veredicto:** aprobado

## Criterios

1. **Metadatos verificados antes de citar — cumplido.**
   `docs/papers/md/baltes-2026.md`: DOI en L4
   (`10.1007/s10664-026-10922-3`), título en L6-7, 22 autores en L9-15 y
   «Accepted: 29 June 2026 / © The Author(s) 2026» en L17-18. El manifiesto
   publica `metadata_verificados` con título, autores, año y DOI en `true`, y
   `anio_copia` declara el matiz del volumen 2027. El test de metadatos pasa.

2. **Paquete de reproducción por experimento — cumplido.**
   En un paquete recién grabado (300 ticks, semilla 42) comprobé uno a uno los
   12 campos de las 20 decisiones: `n`, `canal`, `modelo`, `motor`,
   `hash_prompt`, `prompt`, `candidatas`, `estado`, `esquema`, `traza`,
   `respuesta_cruda` y `respuesta_validada`, con
   `hash_prompt == replay.hash_prompt(prompt)`. `meta.json` lleva modelo,
   backend, motor, semilla, ticks, `SimConfig` completa, decisiones, entradas,
   `tamano_tape_bytes`, `bytes_por_100_decisiones`, `truncado` y
   `hash_resumen`. Tamaños reales: 94.297 B / 20 decisiones / 471.485 por 100
   (300 ticks stub); 2.801.489 B / 668 / 419.385 (demo de 600); 106.915 B / 20
   / 534.575 (demo HTTP). Techo de 1000 decisiones; con `maximo_decisiones=2`
   el paquete queda `truncado=true`, con 2 decisiones y `TapeIncompleta` al
   intentar reproducirlo.

3. **Reproducir sin volver a consultar al LLM, con errores tipados — cumplido.**
   Reproduje el paquete de 300 ticks con un transporte que **lanza** si se le
   llama: 0 llamadas, 28/28 entradas consumidas y el mismo `hash_resumen`
   (`2ae358df…`). Los demos de 600 y HTTP también reproducen enteros sin tocar
   al modelo (`315bf299…` y `da3643b4…`). Las seis mutaciones por la API
   pública `reproducir()` dan el resultado que dice el implementer:
   - `hash_prompt` alterado → `TapeDesalineada` (no divergencia genérica);
   - última línea del tape cortada → `TapeAgotada`;
   - paquete truncado al grabar → `TapeIncompleta`;
   - `hash_resumen` manipulado → `ReproduccionDivergente`;
   - entrada sobrante → `ReproduccionDivergente` con «sobran»;
   - `meta.motor` distinto → reproduce con `coincide=true`, `motor_original`
     y `advertencias`; la CLI imprime el `warning:` por stderr y sale con 0.

4. **¿Encaja? PDF — cumplido.**
   Encaja como contrato de reporte: el PDF sigue en
   `docs/papers/pdf/baltes-2026.pdf`, no existe
   `docs/papers/descartados/baltes-2026.pdf`, y el manifiesto y el vault
   declaran el veredicto.

5. **Veredicto en `vault/` y manifiesto — cumplido.**
   `vault/01_PROYECTO/veredicto-baltes-2026.md` y
   `docs/papers/manifest.json` traen veredicto, motivo, cómo encaja y qué no
   sostiene. Ambos describen ya el canal lateral (`Tape.error`), el relanzado
   tipado y el aviso de versión; las afirmaciones sobre `TapeDesalineada` y
   `TapeAgotada` ahora son ciertas a través de `reproducir()`.

6. **Gate y suite — cumplido.**
   `uv run python -m agents --json run harness gate` en esta sesión →
   `"success": true`, `"check": "pytest", "detail": "783 passed in 549.65s"`.
   `uv run pytest tests/test_paper_baltes_2026.py -q` → `14 passed`.
   `ruff check`, `ruff format --check` y `mypy` sobre los ficheros tocados:
   sin errores. No repetí la corrida completa de 1439 tests (incluye
   `agents/tests`); el gate del producto (`tests/`) está en verde y el
   implementer reporta 1439 passed.

## Certeza

Certeza: 0.9

Alta: reproduje las seis mutaciones por `reproducir()`, no sólo por el
transporte; el canal lateral relanza el tipo real y no enmascara un error ajeno
del fallback (lo probé con un `RuntimeError` propio); la reproducción normal
sigue con 0 llamadas al LLM y el mismo hash; las guardias nuevas caen una a una
al mutarlas (la ronda anterior el `if tape.restantes` no tenía test y ahora sí).
Baja un poco porque no repetí los 1439 tests y porque el error del tape se
relanza al final de la partida (la simulación sigue degradada hasta ahí, sin
afectar al resultado). La corrida HTTP sigue siendo una sola muestra.

## Bloqueantes

_(ninguno)_

## No bloqueante

- El canal lateral anota el primer error pero no aborta la simulación: un tape
  desalineado en una corrida de 600 ticks sigue corriendo con respuestas
  degradadas hasta el final y sólo entonces relanza. Es correcto y está
  probado; abortar antes sería más barato, no más seguro.
- Si el llamador pasa un `transporte_llm` real, un tape cortado puede rellenarse
  desde el modelo; es una opt-in explícita. El camino por defecto
  (`transporte_que_lanza`) no consulta al LLM.
- `Tape._anotar` se queda con el primer error y descarta los siguientes; en la
  práctica son la misma causa repetida. Está documentado en el dataclass.
- `uv run python -m agents run secrets scan` sigue devolviendo los 13 hallazgos
  preexistentes de `agents/tests/test_redaction.py` y
  `agents/tests/test_secrets_agent.py`, fuera del diff. No hay secretos en los
  ficheros nuevos.
- Los `README.md` generados de los paquetes demo se escribieron antes de añadir
  el aviso de versión; son artefactos ignorados por git y se regeneran con
  `replay grabar`.
- Las casillas de `harness/progress/current.md` siguen sin marcar; es estado del
  arnés, no del implementer.
