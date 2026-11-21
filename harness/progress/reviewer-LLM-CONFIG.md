# reviewer · LLM-CONFIG

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

# reviewer · LLM-CONFIG

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

## Puerta y estáticos (ejecutados en esta sesión)

```
$ uv run python -m agents --json run harness gate
  success=true · ENTORNO LISTO · 0 errores · 0 warnings
  pytest: 568 passed in 358.43s      (re-ejecutada tras restaurar cliente.py; ver notas)

$ uv run ruff check tribal tests            → All checks passed!
$ uv run ruff format --check tribal/llm/cliente.py tribal/llm/decision.py tests/test_llm_cliente.py
                                            → 3 files already formatted
$ uv run ruff format --check (repo)          → 92 files would be reformatted, 335 formatted
$ uv run mypy tribal/ tests/                 → Success: no issues found in 103 source files
$ uv run python -m agents --json run doctor checkup → 7/7 verificaciones superadas
```

## Criterios

### 1. `options.temperature` sobreescribe el 0.7 del Modelfile — CUMPLIDO

No me fié del informe: repetí el experimento contra `tribal-llm` (Ollama 0.40.16,
`/api/show` devuelve `num_ctx 8192 / repeat_penalty 1.1 / temperature 0.7 / top_p 0.9`),
con `num_predict 64` y un prompt fijo.

```
A. options.temperature=0, 5 repeticiones     → 1 sha256 distinto (7ff514ee9de9)
B. options.temperature=0, semillas 1,2,3,4   → 1 sha256 distinto (7ff514ee9de9)
C. SIN options.temperature (manda el alias)  → 5 sha256 distintos
D. options.temperature=0.7 explícito, x5     → 5 sha256 distintos
E. options.temperature=0.3 (el del cliente)  → 5 sha256 distintos
```

C es el control que faltaba en el informe y es el que cierra el criterio: si el 0.7
del alias mandara aunque no se envíe `options.temperature`, C saldría idéntico.
Sale variado, y A/B —pidiendo 0— salen idénticos. `options` gana.

(El `seed=1` del informe salió distinto solo porque usó `num_predict: 30` y ese
primer tiro acabó en `done_reason: length`; con 64 tokens el bloque A es
determinista 5/5. No es un fallo de la conclusión, sí ruido del método.)

### 2. «Si no, quitar el temperature del Modelfile» — NO APLICA (correcto)

La condición no se da. `PARAMETER temperature 0.7` se conserva como default de
quien no mande `options`, y el comentario del Modelfile lo documenta. El diff de
`tribal.Modelfile` son 4 líneas de comentario: `FROM`/`PARAMETER` intactos, y el
alias que medí es el mismo que había (`/api/show` sin reconstruir).

### 3. `MAX_TOKENS` reconciliado con stack §8 — CUMPLIDO (stack actualizado a la cifra real)

Repetí la medición con los prompts reales de `esquema.py` (few-shot + JSON schema),
`temperature 0.3`, seeds 7–10, contextos con `persona` y `memoria` completas:

```
num_predict=32  decision  done=length  json_ok=false  (corta a media cadena)
                narracion done=length  json_ok=false
                relato    done=length  json_ok=false
                propuesta done=length  json_ok=false
                dialogo   stop  ok      era  stop  ok
num_predict=64  decision  eval 41/51/44  done=stop  json_ok=true
                narracion eval 35/36/35  done=stop  json_ok=true
                dialogo   eval 10–19     done=stop  json_ok=true
num_predict=128 relato    eval 69–77     done=stop  json_ok=true
                era       eval 10        done=stop  json_ok=true
                propuesta eval 81–105    done=stop  json_ok=true
```

32 trunca de verdad (`done_reason: length`, JSON roto) en decisión, narración,
relato y propuesta. Con 64/128 las seis salidas son JSON válido, y el camino real
—`ClienteLLM()` sin transporte falso, timeout 3 s— devuelve `estado='ok'` en los
seis roles:

```
decision:   Eleccion(decision=Decision(accion='beber', ...), corregida=False)
narracion:  ok · dialogo: ok · relato: ok · era: ok · propuesta: ok
```

Coherencia documental: `stack §8` (fila `num_predict` 64 / 128, latencia ~0,6 s,
ciclo ~15 %), `auditoria-llm.md` §2.1 y §7 (tachado + resuelto), `README.md`,
`harness/memory.md` y `cliente.py` dicen lo mismo. No queda ningún `≤ 32` vivo.

El test nuevo fija algo real: lo muté dos veces, por separado.
- `MAX_TOKENS = 64 → 32` → `assert 32 == 64` (1 failed).
- `MAX_TOKENS * 2 → MAX_TOKENS` en relato/era/propuesta → `[64,64,64,64,64,64] !=
  [64,64,64,128,128,128]` (1 failed).
Ambas mutaciones detectadas. Restaurado byte a byte (ver notas).

## Bloqueantes

Ninguno.

## No bloqueante

1. **«35–38 tokens por decisión» es una muestra, no una cota.** Con `persona` y
   `memoria` completas medí decisiones de 41, 44, 47 y 51 tokens (15 tiradas, todas
   `stop`). Sigue por debajo de 64, así que no trunca, pero stack §8 vende un rango
   más estrecho de lo que el propio prompt de producción produce. Sugerencia: «35–51
   observados; 64 deja ≥13 de margen». Con relato pasa igual: el doc fija 112 y yo
   vi 69–77; 128 aguanta, pero conviene decir que 112 es el máximo observado, no la
   media. No reabre el criterio —32 sigue roto y 64/128 siguen válidos—, pero la
   cifra del documento no debe leerse como techo.
2. **`auditoria-llm.md:332` conserva `~32 tokens`** («elección corta (temp 0.3, ~32
   tokens)», propuesta B1). Es justo el número que esta feature entierra; conviene
   pasarlo a 64 para no resucitar la contradicción en la siguiente lectura.
3. **El test es un pin de constantes, no una prueba del truncamiento.** Cae si
   alguien baja el límite (verificado), que es lo que pedía el criterio, pero la
   evidencia de que 32 trunca vive solo en prosa. Un comentario con fecha/modelo en
   el docstring del test bastaría para que el próximo lector no lo tome por un test
   de comportamiento.
4. **Árbol de trabajo con cambios ajenos a la feature:** `.gitignore`, `pyproject.toml`
   (extra `convert`), `uv.lock` (+968), `vault/.obsidian/*`, `.playwright-mcp/` y en
   `harness/featureslist.json` los cambios SOCIAL→discarded / SOCIAL-2. No son de
   `LLM-CONFIG` y no los toqué; `git commit_feature` no debe barrerlos.
5. **`harness/progress/current.md`** sigue con los tres criterios sin marcar y la
   bitácora en «(pendiente)». Es del `harness` al cerrar, no del implementer.

## Notas de método (transparencia)

Para la prueba de mutación edité `tribal/llm/cliente.py` desde PowerShell y el
`Get-Content`/`Set-Content` me lo reescribió en CP1252 + BOM (mojibake). Lo restauré
reconstruyéndolo desde `git show HEAD:tribal/llm/cliente.py` + el hunk de 3 líneas
del implementer, en bytes UTF-8 sin BOM: `git hash-object` da `875b818`, exactamente
el blob del diff original, `git diff` vuelve a `3 insertions(+)`, y las mutaciones
posteriores las hice desde Python. `harness gate` está re-ejecutado sobre ese estado
final (568 passed). Ningún otro fichero se tocó.
