# reviewer · PERSONA

- **Fecha:** 2026-11-20
- **Veredicto:** aprobado

## Criterios (verificados por el reviewer, no leídos del informe)

### 1. Dos individuos con distinto genoma y la misma situación reciben prompts distintos — CUMPLIDO

Ejecuté `tests/test_persona.py::test_dos_genomas_distintos_mismo_estado_dan_prompts_distintos` (PASSED) y además un caso propio fuera del repo
(`C:\Users\pedro\AppData\Local\Temp\opencode\review_persona.py`): mismo `id`, mismo mundo, mismos recursos, mismas necesidades y mismas candidatas;
solo cambia el genoma. Salida literal:

```
=== CRITERIO 1: prompts distintos, misma situación ===
prompt A == prompt B -> False
último mensaje A:
Estado: {"agua_al_alcance": true, "agua_cerca": false, "amenaza": false, "bosque": false, "comida_al_alcance": false, "energia": 40.0, "individuo": 1, "persona": {"genoma": {"divergencia": 0.1, "fuerza": 1.0, "inteligencia": 0.7}, "habilidades": [], "hitos": [], "saliencia": 0.0, "temperamento": "conformista"}, "salud": 100.0, "sed": 80.0, "tick": 0, "vecino": false}
Acciones candidatas: beber, descansar
Elige exactamente una candidata y responde con el JSON del esquema.

último mensaje B:
Estado: {"agua_al_alcance": true, "agua_cerca": false, "amenaza": false, "bosque": false, "comida_al_alcance": false, "energia": 40.0, "individuo": 1, "persona": {"genoma": {"divergencia": 0.9, "fuerza": 1.0, "inteligencia": 1.4}, "habilidades": [], "hitos": [], "saliencia": 0.0, "temperamento": "divergente"}, "salud": 100.0, "sed": 80.0, "tick": 0, "vecino": false}
Acciones candidatas: beber, descansar
Elige exactamente una candidata y responde con el JSON del esquema.
```

Todo el estado coincide salvo `persona` (mismo `id=1`, mismos flags y valores físicos). El test además comprueba explícitamente la igualdad del estado
sin `persona` antes de comparar prompts, así que no pasa por casualidad.

### 2. El prompt del decididor incluye rasgos del genoma, habilidades, saliencia e hitos propios — CUMPLIDO

Mismo script, persona completa:

```
=== CRITERIO 2: persona completa en el prompt ===
Estado: {"agua_al_alcance": true, "agua_cerca": false, "amenaza": false, "bosque": false, "comida_al_alcance": false, "energia": 40.0, "individuo": 1, "persona": {"genoma": {"divergencia": 0.7, "fuerza": 1.2, "inteligencia": 1.35}, "habilidades": ["cazar", "recolectar"], "hitos": ["combinacion"], "saliencia": 2.25, "temperamento": "divergente"}, "salud": 100.0, "sed": 80.0, "tick": 0, "vecino": false}
Acciones candidatas: beber, descansar
Elige exactamente una candidata y responde con el JSON del esquema.

estado re-parseado persona -> {"genoma": {"divergencia": 0.7, "fuerza": 1.2, "inteligencia": 1.35}, "habilidades": ["cazar", "recolectar"], "hitos": ["combinacion"], "saliencia": 2.25, "temperamento": "divergente"}
```

Los hitos son por individuo, no de la tribu: `test_los_hitos_propios_son_de_cada_individuo_y_no_se_repiten` demuestra A=`["combinacion"]` y B=`[]`
en el contexto real de `_encolar_dilema`; `test_los_hitos_propios_sobreviven_a_reanudar` cubre la persistencia y el save viejo sin la clave.

## Puerta y calidad (ejecutado en esta sesión)

- `uv run python -m agents --json run harness gate` → `"success": true`, `ENTORNO LISTO`, `508 passed in 336.70s`, 0 errores, 0 warnings.
- `uv run ruff check tribal/ tests/ agents/` → `All checks passed!`
- `uv run ruff format --check tribal/ tests/` → `94 files already formatted`
- `uv run mypy tribal/ tests/` → `Success: no issues found in 94 source files`
- `uv run python -m agents --json run doctor checkup` → `7/7 verificaciones superadas`
- `uv run python -m agents --json run secrets scan` → 13 hallazgos, **todos preexistentes** en `agents/tests/test_redaction.py` (9) y
  `agents/tests/test_secrets_agent.py` (4), fixtures del detector de secretos; ninguno en `tribal/` ni en los ficheros del diff.
- `uv run python -m agents --json run test coverage_report` → **timeout interno de 600 s** del propio agente ("superó el timeout de 600s") al correr la suite con `--cov`; no es un fallo de la feature: la puerta ya ejecutó pytest tests/ completo en verde (508 passed). No condiciona el veredicto.
- `uv run python -m agents --json run review review_package` → 49 ficheros; sin hallazgos nuevos en `tribal/llm/persona.py`; los `long_function`
  de `tribal/sim.py` son preexistentes (`__init__`, `step`, `resumen`, `_aplicar_contadores` ya superaba el umbral antes de las 3 líneas nuevas).

## Mutaciones (cada guardia nueva, por separado)

1. Quitar `("tribal/llm/persona.py", "_rasgos")` de `SITIOS_CON_DIVERGENCIA` →
   `test_el_rasgo_solo_se_lee_donde_es_conducta` falla: `tribal/llm/persona.py:43: _rasgos lee divergencia fuera de la lista blanca`.
2. Quitar `("tribal/llm/persona.py", "describir")` de `SITIOS_CON_TEMPERAMENTO` →
   `test_temperamento_solo_se_llama_donde_es_conducta` falla: `tribal/llm/persona.py:32: describir llama a temperamento() fuera de la lista blanca`.
3. Vaciar el `hitos.append(motivo)` de `Simulacion._premiar` → fallan `test_los_hitos_propios_son_de_cada_individuo_y_no_se_repiten` y
   `test_los_hitos_propios_sobreviven_a_reanudar` (`{'1': []} != {'1': ['combinacion']}`).
4. Quitar la clave `"genoma"` de `persona.describir` → fallan `test_dos_genomas_distintos_mismo_estado_dan_prompts_distintos` y
   `test_el_prompt_lleva_genoma_habilidades_saliencia_e_hitos`.

Los cuatro ficheros mutados se restauraron; hashes SHA-256 idénticos a los de partida y `git diff --stat` sin cambios respecto al estado del
implementer.

## Excepción de las listas blancas (revisada)

`persona.describir` solo construye un dict de texto que viaja en el prompt; la validación del motor (`tribal/llm/decision.py`) sigue leyendo
únicamente `amenaza`/`agua_al_alcance` y el motor determinista no lee `persona`. La entrada es de alcance mínimo: `("...persona.py", "_rasgos")`
y `("...persona.py", "describir")`, no el módulo entero, y sin ella los dos guards fallan (mutaciones 1 y 2). La puerta F1 mide conducta sin LLM;
personalizar el prompt es la decisión de producto C1, no un canal del motor. Legítima.

## Estado final coherente (dos escritores)

Sin restos del otro diseño: no existen `persona_para`, ni `Individuo.hitos`, ni cambios en `tribal/core/modelos.py`; `saliencia.subir` solo
sobrevive dentro de `Simulacion._premiar` en `tribal/sim.py` (7 llamadas convertidas). Un solo dueño de la persona (`tribal/llm/persona.py`) y
un solo punto de inyección (`candidatas.estado_para`). Sin duplicación.

## Bloqueantes

Ninguno.

## No bloqueante

1. `test_divergencia_calma` salta el chequeo de la constante `"divergencia"` para **todo** `tribal/llm/persona.py`, no solo para `_rasgos`. Hoy
   no hay hueco (la lectura por atributo está guardada por la lista blanca, mutación 1), pero un futuro `getattr(genoma, "divergencia")` en
   cualquier otra función de ese fichero se colaría. Sugerencia: saltar solo el AST dentro de `_rasgos`.
2. La auditoría C1 menciona también "rol emergente"; el ticket no lo pide y el modelo no tiene ese concepto (solo la rama cultural `roles`), así
   que no es bloqueante, pero si el líder quiere cerrar C1 al pie de la letra conviene un ticket aparte.
3. `review report` del implementer cita `1090 passed`: es `uv run pytest` sin ruta (incluye `agents/tests`, `testpaths` de `pyproject.toml`).
   La puerta ejecuta `pytest tests/` y da 508; ambos números son coherentes, no hay tests ocultos.
