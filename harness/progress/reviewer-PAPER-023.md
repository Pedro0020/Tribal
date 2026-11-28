# reviewer · PAPER-023

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-023 (ronda 2)

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado
- **Alcance revisado:** `tests/test_paper_geng_2025.py`, `docs/papers/manifest.json`, `vault/01_PROYECTO/veredicto-geng-2025.md`, `README.md`, `harness/featureslist.json`, `harness/progress/current.md`.

## Criterios

1. **Metadatos verificados — CUMPLIDO.**
   `docs/papers/md/geng-2025.md` L1-2 («JSONSchemaBench: A Rigorous Benchmark / of Structured Outputs for Language Models»), L3-5 (Saibo Geng, Hudson Cooper, Michal Moskal, Samuel Jenkins, Julian Berman, Nathan Ranchin, Robert West, Eric Horvitz, Harsha Nori), L39 «Preprint. Underreview.» y sello lateral L40-44 que invertido da `arXiv:2501.10868v3 [cs.CL] 27 Feb 2025`. PDF de 3 800 079 B, que coincide con `motivo`. El manifiesto declara `doi: null` y `metadata_verificados.doi: false`, coherente con que la copia no imprime DOI. `test_los_metadatos_de_la_copia_coinciden_con_la_cita` pasa.

2. **Conformidad, cobertura y latencia del esquema real — CUMPLIDO (B1 y B2 cerrados).**
   - **Conformidad:** 7 esquemas, **50 casos** (11+11+4+4+4+4+12), generados desde los esquemas reales. Comprobé a mano `respuesta` y `propuesta` en la ronda 1 y siguen igual: válido acepta; faltante, tipo, enum, minItems, maxItems y propiedad extra rechazan.
   - **Cobertura (B1):** `_campos_cubiertos` ya no cuenta el caso `valido`; solo faltante/tipo/enum/longitud por campo. Con los esquemas reales da **16/16** (4+4+1+1+1+1+4). Reproduje la mutación ejecutando **el test real** con `ESQUEMAS["narracion"]` sustituido por una copia con `nuevo_campo: {"type": "string"}`:
     ```text
     test_la_tabla_cubre_todos_los_campos_del_esquema("narracion")
       -> AssertionError   (antes pasaba)
     _campos_cubiertos(mutado) = {'texto'} != {'texto', 'nuevo_campo'}
     casos con nuevo_campo: []
     test_un_campo_nuevo_sin_caso_rompe_la_cobertura: PASA
     ```
     La cobertura ya es un guard real, no un contador decorativo.
   - **Latencia (B2):** `_medir_latencia` usa **500 repeticiones** por defecto y `_validador_real` llama a `esquema.validar` para `respuesta`/`candidatas` y a `_texto_de`/`_mensaje_json` (sobre de `/api/chat` ya serializado) para texto y propuesta, que es lo que hace `ClienteLLM` tras el transporte. Lo probé sustituyendo `_conforme` por una función que lanza: las 7 mediciones completan sin tocarla. Mediana en reposo (3 corridas): `respuesta` 1,8 µs, `candidatas` 1,8 µs, `narracion`/`dialogo`/`relato`/`era` 5,4 µs, `propuesta` 6,1 µs. La decisión coincide con lo publicado (≈1,8); texto y propuesta quedan ~18-20 % por encima de ≈4,5/≈5,1, mismo orden y mismo patrón (ver no bloqueante). Sin red, sin LLM y sin construir prompt.

3. **No usar la corrección del JSON como proxy de calidad — CUMPLIDO.**
   Reproduje `evaluar()` con el backend del test: `acierto = 0.95` (19/20), `sin_decision = 0`, `corregidas = 0`, `baseline = 1.0` (20/20). JSON impecable, cero rechazos de esquema y aun así una elección fija pierde un escenario que el instinto acierta. Separación escrita en el docstring del módulo, en el del test, en §5 del veredicto y en el README; el contador es conformidad, nunca calidad.

4. **Descartar el PDF si no encaja — CUMPLIDO (no aplica).**
   El veredicto es «encaja» y está justificado. `docs/papers/descartados/geng-2025.pdf` no existe; el PDF sigue en `docs/papers/pdf/`. Lo fija `test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault`.

5. **Veredicto en `vault/` y manifiesto — CUMPLIDO.**
   `docs/papers/manifest.json` (25 entradas, parsea) trae `metadata_verificados` y `veredicto_conformidad_esquema` con `veredicto`, `motivo`, `como_encaja` y `no_sostiene`; `como_encaja` menciona la cobertura dirigida, la mutación y el validador real a 500 reps. `vault/01_PROYECTO/veredicto-geng-2025.md` §4 y §7 corregidos: el 100 % se declara «solo con casos dirigidos», el techo se describe como regresión catastrófica y ya no aparece «orden de magnitud» en README, vault ni manifiesto (grep vacío). El README no repite el 16/16.

6. **`pytest -q` verde y `harness gate` — CUMPLIDO.**
   `uv run python -m agents --json run harness gate` → `success: true`, `ready: true`, 0 errores, 0 warnings, `pytest: 749 passed in 544.98s`. `uv run pytest -q` (corrida del reviewer, autoritativa) → `1405 passed, 15 skipped in 629.02s (0:10:29)`. `uv run pytest tests/test_paper_geng_2025.py -q` → `28 passed in 0.34s`.

## Certeza

Certeza: 0.9

Confío porque ejecuté el gate y la suite en esta sesión, reproduje la mutación de B1 ejecutando el test real contra un esquema mutado (cae), comprobé que la latencia no toca `_conforme` (lo sustituí por una bomba y las 7 mediciones completaron), medí tres veces en reposo tras terminar el gate y replique el criterio 3 con sus números. Me haría bajar la certeza que la tabla de texto/propuesta esté ~20 % por encima de lo publicado en esta máquina (mismo orden y patrón, y declarada como corrida local) o que no haya un test que fije las 500 repeticiones; ninguna de las dos cosas cambia lo que la feature demuestra.

## Bloqueantes

_(ninguno: B1 y B2 cerrados con evidencia ejecutada)_

## No bloqueante

- **Cifras de latencia de texto/propuesta.** En esta máquina, en reposo y con tres corridas, `narracion`/`dialogo`/`relato`/`era` dan 5,4 µs y `propuesta` 6,1 µs, frente a ≈4,5 y ≈5,1 publicados (~18-20 %). La tabla usa «≈» y declara «valores de una corrida local»; el orden de magnitud, el patrón (texto paga dos `json.loads`, la decisión no) y el techo del test no cambian. Si se quiere precisión, actualizar la tabla a lo medido aquí.
- **Ningún test fija las 500 repeticiones ni que la latencia use el validador real.** Si alguien vuelve a `_conforme` o a 200 reps, la suite sigue verde. Un guard pequeño (por ejemplo, sustituir `_conforme` por algo que lance dentro de `test_latencia_de_validacion`) lo cerraría.
- **p95 con picos de 9-11 µs** por GC en algunas corridas de texto; irrelevante frente al techo de 5 ms.
- **`harness/progress/current.md`** sigue con la bitácora «(pendiente)»; es competencia de `harness`, no un defecto del código.
- **`secrets scan`** devuelve 13 hallazgos preexistentes en `agents/tests/test_redaction.py` y `agents/tests/test_secrets_agent.py`; ninguno en los ficheros de esta feature.
- **Sin cambios en código de producto ni refactors fuera de alcance.** `ruff`, `ruff format --check` y `mypy` pasan sobre el fichero nuevo.
- **Matiz de la tabla de latencia:** la decisión mide `esquema.validar` sobre el objeto ya parseado y los canales de texto incluyen el `json.loads` del sobre; el veredicto §4 lo dice expresamente, así que la comparación entre canales se lee con esa salvedad.
