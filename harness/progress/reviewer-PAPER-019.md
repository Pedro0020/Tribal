# reviewer · PAPER-019

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-019 — ronda 2

## Criterios

### 1. Las seis mutaciones caen donde dice el implementer, y el fichero se restaura byte a byte

Mutación aplicada una a una sobre `tribal/calibracion.py`, `uv run pytest -q tests/test_paper_de_visscher_2024.py`, y restauración con `write_bytes` (sin traducción de fin de línea):

| Mutación | Resultado | Test que cae |
|---|---|---|
| M1 umbral `1.0 → 2.0` | 1 failed | `test_el_umbral_conjunto_es_uno` |
| M2 `statistics.fmean` → `max` | 2 failed | `test_la_distancia_es_la_media_no_el_maximo` + `test_el_minimo_son_tres_de_seis` |
| M3 mínimo `3 → 2` | 1 failed | `test_el_minimo_son_tres_de_seis` |
| M4 tolerancia población `0.15 → 0.50` | 1 failed | `test_el_diccionario_exacto_de_tolerancias` |
| M5 tolerancia `pct_fuera_seed 8.0 → 20.0` | 2 failed | diccionario + mínimo |
| M6 tolerancia nodos `0.20 → 0.50` | 4 failed | diccionario + media + umbral + mínimo |

SHA-256 inicial = final = `9a4fe74d377ab113e2c59515a6b41e0c6028701b767d1d198dd50972e2647a03`; respaldo idéntico al original (`restaurado_byte_a_byte=True`, 16 302 bytes, 412 líneas, LF). Coincide con el hash de la ronda 1: **el implementer no tocó `tribal/calibracion.py`**, como dice.

### 2. Los valores esperados son los del código, no están ajustados al revés

Ejecutado directamente contra `evaluar()` con `_observado()`:

```
nodos 65  → distancia 0.25,   5/6, aceptada, motivo None
nodos 130 → distancia 1.3333, 5/6, rechazada, "distancia conjunta 1.333 > 1.000"
2/6       → distancia 0.9917, 2/6, rechazada, "solo 2/6 patrones"
```

Coinciden exactamente con `pytest.approx(0.25)`, `"distancia conjunta"` y `pytest.approx(0.9917, abs=1e-4)` / `"solo 2/6 patrones"`. El test de 2/6 usa población y muertes exactas (estructurales) y `pct_fuera_seed` fuera, así que la prohibición no dispara: el rechazo es por el mínimo, no por otra guardia. `pytest -q tests/test_paper_de_visscher_2024.py` → **12 passed**.

### 3. Diccionario de tolerancias exacto y comparado entero

`test_el_diccionario_exacto_de_tolerancias` construye `{nombre: (tolerancia, relativa)}` desde `PATRONES` y lo compara con `==` contra las seis entradas completas: `poblacion_final (0.15, True)`, `muertes (1.0, False)`, `pct_fuera_seed (8.0, False)`, `pct_emergentes (8.0, False)`, `div_pct (8.0, False)`, `nodos_activos (0.20, True)`. No es un subconjunto ni una comprobación de `> 0`. Las mutaciones M4-M6 lo ponen en rojo.

### 4. Re-verificación de lo aprobado en la ronda 1

- **Gate:** `uv run python -m agents --json run harness gate` → `success=true`, **689 passed in 525.53s (0:08:45)**, 0 errors, 0 warnings. Ejecutado por mí sobre los bytes finales.
- **Corrida publicada:** `report calibracion --seeds 1-2 --candidatas 16` → tabla idéntica, **14/16 aceptadas**, **102 corridas**, rechazadas 1.102 y 1.206; 22.2 s (el tiempo es reloj de pared, excluido del JSON).
- **Determinismo:** dos ejecuciones `--json` con los mismos flags → mismo SHA-256 (`73853AEC…`).
- **Metadatos:** el test de la copia pasa; md L1-3/L5, PDF de 2 490 033 bytes con `/CreationDate D:20240109`, manifiesto con los cuatro `metadata_verificados` a `true` y fuente que declara preprint/PDF/Crossref. El DOI, título, autores, año y revista ya se contrastaron contra Crossref en la ronda 1 y los ficheros no han cambiado.
- **Honestidad:** `tribal/calibracion.py` con hash idéntico al de la ronda 1; sigue diciendo «ABC por rechazo», «NO es ABC completo», «no hay posterior» y «referencia pseudo-observada». El vault dice «No es ABC completo» y «La referencia es sintética»; el manifiesto mantiene `veredicto_abc.veredicto = "encaja"` y `no_sostiene` con lo que no se ha hecho.
- **Prohibición del criterio 3:** mutación extra M0 (desactivar la rama `if cumplidos.get(PCT_FUERA_SEED, False) and not estructural` con `False and …`) → **cae** `test_la_candidata_tramposa_se_rechaza_por_el_solo_porcentaje` (1 failed). La guardia sigue viva y cubierta.

### 5. Alcance y calidad

`git status` conserva exactamente los mismos ficheros que en la ronda 1; el único cambio es el test (8 → 12 tests). `tribal/calibracion.py` no cambió. `ruff check` y `ruff format --check` sobre el test y el módulo: limpios. No hay refactors ni reformateos ajenos.

## Certeza
Certeza: 0.87

Me hace confiar: he reproducido las seis mutaciones con sus fallos exactos, la restauración es byte a byte (hash y respaldo), los tres valores esperados salen del código y no al revés, el diccionario de tolerancias se compara entero, la prohibición del criterio 3 cae con su mutación y el gate/suite están verdes. Lo que me haría bajar: que el umbral exacto 1.0 no está fijado al borde (ver No bloqueante); no lo considero bloqueante porque la guardia de rechazo sí está cubierta y el comportamiento declarado se cumple, pero es la parte más frágil.

## Bloqueantes

_(ninguno)_

## No bloqueante

- **El umbral está acotado, no fijado en 1.0 exacto.** `test_el_umbral_conjunto_es_uno` demuestra que 1.333 se rechaza y `test_la_distancia_es_la_media_no_el_maximo` que 0.25 se acepta, pero una mutación `1.0 → 1.2` sigue dejando **12 passed**, y `1.0 → 0.5` también. No bloquea porque la guardia de distancia está cubierta y el comportamiento actual es el declarado; si se quiere clavar el borde, basta una pareja ya verificada: nodos 107 → distancia 0.95, aceptada; nodos 113 → distancia 1.05, rechazada por «distancia conjunta».
- `test_los_patrones_son_varios_y_tienen_tolerancia` sigue usando `len(PATRONES) >= 5`; la igualdad del conjunto de nombres ya obliga a 6, pero un `== 6` sería más directo.
- `secrets scan` sigue devolviendo `success=false` por fixtures preexistentes de `agents/tests/test_redaction.py` y `test_secrets_agent.py`; ninguno en los ficheros de PAPER-019.
- El tiempo de la corrida publicada (20.2 s declarados, 22.2 s medidos) es reloj de pared y está fuera del JSON; no afecta a los números.
- La lista `aceptadas` es la muestra del ABC por rechazo; no se etiqueta como «posterior» ni publica verosimilitud, así que la nota de método es honesta.
