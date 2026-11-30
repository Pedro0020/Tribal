# explorer · TRANSMISION-VIVA

- **Fecha:** 2026-11-29
- **Veredicto:** ok

## Respuesta

**1. Fidelidad.** `tribal/culture/transmision.py:201` `Registro.fidelidad(canal)` =
`integro / eventos` de ese canal (`perdida` = `perdido/eventos`, :206). `Registro`
separa `ensenanza` e `imitacion` (:86-91) y agrega por evento y por rasgo
(:164-227). Se publica en `resumen()["transmision"]` (`sim.py:2322-2325`) y se
documenta en `README.md:1835-1846`. Cifra publicada: veredicto §5
(`vault/01_PROYECTO/veredicto-lewis-laland-2012.md:79-84`) dice seed 1, 900
ticks, `--crisis`: enseñanza 5 eventos, fidelidad **0.6**; hoy el test ancla
**0.375 / 8 eventos** (seed 1, 900, crisis) en
`tests/test_transmision_fidelidad.py:197-204` — el 0.6 está obsoleto. History
PAPER-001 añade seed 2: 19 eventos, 0.474 (`history.md:2210`).

**2. Enseñanza.** `core/acciones.py:296-351`, elegida solo en ocio
(`agents/instinto.py:195-198`) por `candidato_a_ensenar` (:275-293), y también
desde `hablar` (:411-428). **No hay guard `_en_crisis` en la enseñanza**: el
límite es de suministro de habilidad. Todo vivo nace solo con `recolectar`
(`core/habilidades.py:38-39`); la única vía que da otra habilidad es una
combinación de catálogo (`sim.py:1322-1323`), y las combinaciones exigen crisis
(`sim.py:1808`). Por eso sin crisis no hay `pendiente` que enseñar. Hay
`PROB_ENSENANZA = 0.5` (`acciones.py:88`), modulada por inteligencia y cercanía
(:334-337). Medido sin crisis, seed 1/2/3, 1200 ticks, `--llm off`: **0 eventos**
de enseñanza en las tres (fidelidad 0.0).

**3. Imitación.** `_imitar` (`acciones.py:511-562`) solo se llama desde `comer`
(:177-181), y solo para `recolectar`/`cazar`; dibuja `azar.random()` por cada
observador sin la habilidad dentro de `RADIO_IMITACION` (:549). `_practicar`
(`sim.py:1943-2000`) copia **nodos** para cada uso de conformista vía
`registrar_uso`, sin azar (elegir_practicante es determinista, :1983-1992).
Medido sin crisis: 12206 / 19122 / 704 eventos de imitación (seeds 1/2/3, 1200
ticks), todos `integro`, fidelidad **1.0**; 0 eventos de habilidad (no aparece
`recolectar`/`cazar` en `transmision.por_rasgo`). `copias_sociales`/`social.anotar`
(`instinto.py:286-303`, `sim.py:1698-1722`, `culture/social.py:41-58`) miden
**copias de memoria de ubicación de comida**, no enseñanza ni imitación; en
calma son 0.

**4. Telemetría existente.** En `resumen()`: `imitaciones` (:2314, suma de
`grafo.imitado`, solo copias de nodo), `imitaciones_con_eleccion` (:2317),
`imitaciones_por_prestigio` (:2318), `transmision.canales.{ensenanza,imitacion}.
{integro,degradado,perdido,eventos,fidelidad,perdida}`, `transmision.por_rasgo`,
`transmision.ultimos`, `transmision.genealogia`, y `social.{copias,utiles,
fiabilidad,tras_migracion,experiencia_media_demostrador,...}`. No existen
`ensenanzas` ni `copias` de transmisión. `report culture` (`cli.py:1282-1312`)
**no** publica ningún contador de transmisión; `report telemetry` tampoco
(`sim.py:2126-2161`).

**5. Determinismo.** Todo el azar sale de `Mundo.azar`; los tests que comparan
corridas idénticas: `tests/test_final.py:37-61` (10 semillas, 1200 ticks, dos
procesos, resumen y KPI byte a byte), `test_cli_run.py:105-110`, `test_divergencia.py:239`,
`test_transmision_fidelidad.py:187-191`, `test_motor.py:179-186`. HARD-000 dejó
la reproducibilidad config→JSON→corrida (`history.md:451-457`).

**6. PAPER-001.** `history.md:2182-2213`: fidelidad y pérdida por evento y canal;
"la imitación de habilidad casi no se activa en partidas normales y la enseñanza
solo aparece con crisis" (:2187). `implementer-PAPER-001.md:67-68` lo repite como
límite abierto; el "Pendiente" formal del cierre quedó vacío (:2188).

**7. Flags.** `SimConfig.ensenanza`/`imitacion` (`config.py:112-117`), True por
defecto, sin flag CLI (solo `--config`). `ensenanza=False` quita la acción
`ensenar` (`acciones.py:657-659`), su elección (`instinto.py:196`) y la
transmisión de `hablar` (:426). `imitacion=False` salta `_imitar` en `comer`
(:180) y el conteo de conformistas en `_practicar` (`sim.py:1962-1967`), así que
no nacen tradiciones. KPI publicado (`vault/01_PROYECTO/ablaciones.md:96-111`,
`history.md:2910-2918`): enseñanza off +0.5/0/0 (no cae) y eventos 8→0;
imitación off −10.2/−12.4 y eventos →0, `interaccion` 5→0.

**8. Barrido previo "con y sin crisis".** No existe para fidelidad. Solo hay
ablación por canal con crisis (`culture/ablacion.py`, `ablaciones.md`), que
publica `eventos_ensenanza`/`eventos_imitacion` (:270-271) pero no fidelidad.

**9. Riesgo para `test_divergencia`.** Ampliar el disparador cambia el número y
orden de `azar.random()`: uno por intento de enseñanza (`acciones.py:338`, solo
si hay `pendiente` y lenguaje) y uno por observador en `_imitar` (:549). Eso
desplaza todas las tiradas posteriores (clima, recursos, nacimientos,
migraciones) y con ello las trayectorias. Anclas que pueden moverse:
`test_divergencia.py:470` exige `(extinciones_calma, extinciones_crisis)==(1,1)`
(5 semillas, 8000 ticks) y ≥3/5 de población; `test_transmision_fidelidad.py:197-204`
ancla el bloque de enseñanza de la crisis. `test_final`/`test_cli_run` no se
rompen: comparan dos corridas del mismo binario.

## Dónde está

- Fórmula: `tribal/culture/transmision.py:201-209`, agregados `:211-227`.
- Enseñanza: `tribal/core/acciones.py:275-293`, `:296-351`, `:411-428`; elección
  `tribal/agents/instinto.py:195-198`; habilidad solo por combinación
  `tribal/sim.py:1316-1324`; crisis `tribal/sim.py:1684-1688`, `:1808`.
- Imitación: `tribal/core/acciones.py:511-562`, llamada `:177-181`;
  nodos `tribal/sim.py:1943-2000`; `registrar_uso` `tribal/culture/grafo.py:94-115`.
- Contadores: `tribal/sim.py:2233-2234`, `:2314-2325`, `:2383-2392`, `:2404-2427`.
- Flags: `tribal/config.py:112-122`; gating `tribal/sim.py:1878-1891`, `:1925-1926`.
- Determinismo: `tests/test_final.py:36-61`, `tests/test_cli_run.py:105-110`,
  `tests/test_motor.py:179-186`, `tests/test_divergencia.py:239`, `:455-470`.
- PAPER-001: `harness/progress/history.md:2182-2213`,
  `vault/01_PROYECTO/veredicto-lewis-laland-2012.md:79-84`,
  `harness/progress/implementer-PAPER-001.md:65-69`.

## Riesgos y sorpresas

- `resumen()["imitaciones"]` cuenta **solo** copias de nodo (`grafo.imitado`);
  `transmision.canales.imitacion.eventos` cuenta nodo **y** habilidad. Hoy
  coinciden (12206=12206) porque `_imitar` aporta 0; si se activa, divergen.
- En calma la fidelidad de imitación es 1.0 por saturación (todos los nodos
  copiados son situacionales, sin habilidad que los degrade): el número no
  discrimina nada, que es justo lo que dice `current.md:10`.
- `transmision.canales` mezcla canales en `por_rasgo` por nombre de nodo o de
  habilidad, sin marcar cuál es cuál.
- `test_ablacion.py:52-55` exige enseñanza >0 **solo** con `_crisis()`; no hay
  test que exija enseñanza en calma ni que la prohíba.
- El veredicto publicado (0.6) ya no coincide con el test (0.375) desde PAPER-007.

## Sin verificar

- No ejecuté `report ablacion` ni `report culture`; leí su cableado.
- Las cifras de crisis (fidelidad 0.375, imitación 0.889) son de una corrida mía
  seed 1/1200, no de la tabla publicada ni de la suite.
- No comprobé `docs/papers/manifest.json` ni la versión de `tribu.db`.
- No verifiqué si el LLM (`stub`/`http`) puede crear habilidades fuera de crisis
  que abran enseñanza; solo el camino sin LLM.
