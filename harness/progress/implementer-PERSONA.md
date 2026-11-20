# implementer · PERSONA

- **Fecha:** 2026-11-20
- **Veredicto:** ok

## Qué cambié

- `tribal/llm/persona.py` (nuevo): `describir(individuo, hitos=())` → dict compacto y serializable con `genoma` (inteligencia, divergencia, fuerza), `temperamento`, `habilidades` ordenadas, `saliencia` e `hitos` propios (últimos 4, sin duplicados).
- `tribal/llm/candidatas.py`: `estado_para(individuo, mundo, *, hitos=())` añade `estado["persona"]`; el resto del estado y `candidatas()` no cambian.
- `tribal/sim.py`: `self._hitos_individuo` (hitos propios por id), funil `_premiar()` que sube saliencia y anota el motivo una sola vez, `_encolar_dilema` pasa los hitos a `estado_para`, y `hitos_individuo` viaja en `_contadores_a_json` / `_aplicar_contadores` (`.get(..., {})` para saves viejos).
- `tribal/llm/esquema.py`: `SISTEMA` dice que el estado trae `persona` y que decida como ese individuo concreto.
- `tests/test_persona.py` (nuevo): 5 tests (prompts distintos por genoma, contenido literal de la persona en el prompt, hitos por individuo en `_encolar_dilema`, persistencia al reanudar, acotado de hitos).
- `tests/test_divergencia_calma.py`, `tests/test_puerta_f1.py`: listas blancas de lectura de `divergencia`/`temperamento` ampliadas con `persona._rasgos` / `persona.describir` (descripción para el prompt, no conducta) y excepción documentada de la etiqueta `"divergencia"` del JSON.
- `README.md`: párrafo en «Capa LLM local (Fase 2)» — el prompt de decidir lleva `persona` (genoma, temperamento, habilidades, saliencia, hitos) y sin `--llm` nada cambia porque el motor no lee esa descripción.

## Criterios de aceptación

1. Dos individuos con distinto genoma y la misma situación reciben prompts distintos.
   - `uv run pytest tests/test_persona.py::test_dos_genomas_distintos_mismo_estado_dan_prompts_distintos -v` → PASSED. Mismo `id` y mismo mundo: todo el contexto coincide salvo `persona`, y `construir_prompt` produce listas de mensajes distintas.
2. El prompt del decididor incluye rasgos del genoma, habilidades, saliencia e hitos propios.
   - `uv run pytest tests/test_persona.py::test_el_prompt_lleva_genoma_habilidades_saliencia_e_hitos -v` → PASSED. El texto del último mensaje contiene `"inteligencia": 1.35`, `"divergencia": 0.7`, `"fuerza": 1.2`, `"temperamento": "divergente"`, `"habilidades": ["cazar", "recolectar"]`, `"saliencia": 2.25` y `"hitos": ["combinacion"]`, y el estado se re-parsea como JSON.
   - Complemento de integración: `test_los_hitos_propios_son_de_cada_individuo_y_no_se_repiten` demuestra que A ve `["combinacion"]` y B `[]` en el contexto real de `_encolar_dilema`.

## Decisiones no obvias

- **Doble implementación en el mismo árbol.** Había dos implementers trabajando PERSONA a la vez en este worktree: mi primer borrador (`Individuo.hitos` + `persona_para` en `candidatas.py`) fue revertido por el otro writer, que dejó el diseño de hitos en `Simulacion` + módulo `persona.py`. Convergí con ese diseño en vez de pelearlo; el estado final es uno solo y verificado por mí.
- **Excepción en la puerta F1.** `persona._rasgos` lee `divergencia` (por atributo) y `describir` llama a `temperamento()`. Ambas listas blancas se amplían con justificación: el dato viaja como texto al prompt y ninguna regla del motor lo lee. Es una decisión de producto (C1) que el reviewer debería mirar: personalizar el prompt con el genoma es, por definición, un canal que la puerta F1 (que corre sin LLM) no mide.
- **Hitos propios deduplicados en la persona, no en la saliencia.** Dos combinaciones suman 3.0 de saliencia y dejan una sola entrada `combinacion` en el prompt.
- **Persistencia sin tocar el esquema SQLite**: los hitos propios van en los contadores serializados de la partida, no en una columna nueva.

## Evidencia

```
$ uv run pytest tests/test_persona.py -v
tests/test_persona.py::test_dos_genomas_distintos_mismo_estado_dan_prompts_distintos PASSED [ 20%]
tests/test_persona.py::test_el_prompt_lleva_genoma_habilidades_saliencia_e_hitos PASSED [ 40%]
tests/test_persona.py::test_los_hitos_propios_son_de_cada_individuo_y_no_se_repiten PASSED [ 60%]
tests/test_persona.py::test_los_hitos_propios_sobreviven_a_reanudar PASSED [ 80%]
tests/test_persona.py::test_la_persona_acota_los_hitos_a_los_ultimos_sin_duplicados PASSED [100%]
5 passed in 0.33s

$ uv run pytest -q
........................................................................ [ 19%]
........................................................................ [ 26%]
........................................................................ [ 32%]
........................................................................ [ 39%]
........................................................................ [ 45%]
........................................................................ [ 52%]
........................................................................ [ 58%]
........................................................................ [ 65%]
........................................................................ [ 71%]
........................................................................ [ 78%]
........................................................................ [ 84%]
..........................s.ssssssssssss..s............................. [ 91%]
........................................................................ [ 97%]
........................                                                 [100%]
1090 passed, 15 skipped in 412.95s (0:06:52)

$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
94 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 94 source files

$ uv run pytest tests/test_persona.py tests/test_divergencia_calma.py tests/test_puerta_f1.py -q
...................................................                      [100%]
51 passed in 10.79s
```

## Qué falta

Nada de la feature. Versión, CHANGELOG y commit los cierra el líder. Aviso: el feature quedó implementado dos veces en paralelo en el mismo worktree; si el líder ya tenía un informe de implementer para PERSONA, este lo sustituye con el estado final verificado.
