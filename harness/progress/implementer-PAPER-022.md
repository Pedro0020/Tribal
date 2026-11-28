# implementer · PAPER-022

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié

- `tribal/llm/cliente.py` — `ClienteLLM.decidir()` ahora envía `esquema_para(candidatas)` en `format` (antes mandaba `ESQUEMA_RESPUESTA`, el enum del vocabulario completo); el docstring dice que es guía del decodificador, no garantía.
- `tests/test_llm_cliente.py` — la petición de `decidir` se comprueba contra `esquema_para(CANDIDATAS)` en vez del esquema global.
- `tests/test_paper_willard_louf_2023.py` — nuevo: metadatos/manifiesto/vault, enum en la petición, tres respuestas malas rechazadas sin romper la cola, respuesta de esquema válido pero inviable corregida por el motor y 400 ticks con JSON roto sin romper la partida.
- `docs/papers/manifest.json` — `willard-louf-2023` gana `metadata_verificados` y `veredicto_generacion_guiada` (encaja).
- `vault/01_PROYECTO/veredicto-willard-louf-2023.md` — veredicto completo: metadatos, cómo encaja, qué valida el motor, demostración y límites; declara en una frase que **no se midió contra Ollama real** y que `format` es guía, no garantía.
- `vault/01_PROYECTO/arquitectura.md` — L136-143 al día: `format` lleva `esquema_para(candidatas)` con el enum de ese tick, no `ESQUEMA_RESPUESTA` con el vocabulario completo.
- `README.md` — aclara que `format` es una guía del decodificador, no una garantía, y que el cliente revalida el enum.
- No se movió el PDF: el paper encaja, así que sigue en `docs/papers/pdf/`.

## Criterios de aceptación

1. **Metadatos verificados en la copia** — `docs/papers/md/willard-louf-2023.md` L1-2 (título), L3 (autores), L6 (`2023-07-14`) y sello lateral L31-35 (arXiv 2307.09702v4). La copia no imprime DOI: `metadata_verificados.doi=false`, `arxiv=2307.09702`, `status=descargado`, PDF de 375946 bytes (coincide con `motivo`). Lo fija `test_los_metadatos_de_la_copia_coinciden_con_la_cita`.
2. **Forzar JSON válido con el enum de candidatas en `tribal/llm`** — `esquema_para()` restringe `accion` a las candidatas con `required` de los cuatro campos y `additionalProperties=false`; lo envían tanto `decision.decidir_con_candidatas` como ahora `ClienteLLM.decidir`. La semántica sigue en `esquema.validar` (esqueleto/enum) y `decision._violacion` (`huir` sin amenaza, `beber` sin agua, `comer` sin comida), sin cambios. Lo demuestran `test_la_peticion_exige_el_enum_de_las_candidatas`, `test_json_valido_pero_inviable_lo_corrige_el_motor` y la salida del comando de abajo.
3. **JSON malformado o acción fuera de candidatas se rechaza sin romper el bucle** — `test_respuesta_rechazada_no_rompe_el_bucle` (3 casos parametrizados: JSON roto, `volar`, `comer` fuera de candidatas) comprueba corrección a `beber`, `corregidas=1`, cola vacía y sin excepción; `test_un_backend_que_solo_devuelve_json_roto_no_rompe_la_partida` corre 400 ticks y llega a `tick=400` con `fallos=0`. Evidencia literal: `8 passed`.
4. **Si no encaja, mover a `descartados/` + motivo** — no aplica: el paper encaja. `test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault` comprueba que `path` no apunta a `descartados`, que el PDF sigue en `pdf/` y que no hay copia en `descartados/`.
5. **Veredicto en `vault/` y manifiesto** — `veredicto_generacion_guiada` con `veredicto/motivo/como_encaja/no_sostiene` en el manifiesto y `vault/01_PROYECTO/veredicto-willard-louf-2023.md`. Lo fija el mismo test; el veredicto declara además que el efecto real de `format` no está medido en esta máquina.
6. **`pytest -q` verde y `harness gate success=true`** — salidas literales en la sección de evidencia.

## Evidencia

En este shell de Windows no hay binario `make`; ejecuté el comando exacto de cada target del Makefile.

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!
$ uv run ruff format --check tribal/ tests/ tools/
131 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 131 source files
```

```
$ uv run pytest tests/test_paper_willard_louf_2023.py -q
........                                                                 [100%]
8 passed in 0.98s
```

```
$ uv run pytest -q
1377 passed, 15 skipped in 626.06s (0:10:26)
```

`./init.sh` se ejecutó a través de `harness gate` (`bash init.sh --json`, `agents/agents/harness_agent.py` L481); su check `pytest` sobre `tests/` fue:

```
{"status": "ok", "check": "pytest", "detail": "719 passed in 554.46s (0:09:14)"}
```

y el registro de auditoría del gate:

```
{"timestamp": "2026-11-28T16:35:14+00:00", "agent": "harness", "action": "gate", "success": true, "duration_ms": 556038.9, "message": "ENTORNO LISTO - se puede trabajar.", "warnings": 0, "kwarg_names": []}
```

Después del gate solo cambiaron textos de manifiesto/vault (y se añadieron dos tests de documentación); el código de producto (`cliente.py`) es idéntico al que pasó el gate. Tras las dos correcciones de documentación pedidas se repitieron ruff, format, mypy y el test del fichero: todo verde. El manifiesto se validó como JSON (`manifest ok`) y `harness gate --quick true` volvió a pasar la estructura con el aviso esperado de pytest omitido.

No hay Ollama en esta máquina, así que el backend real no se pudo medir:

```
$ uv run python -m tribal llm selfcheck --json
{"disponible": false, "endpoint": "http://127.0.0.1:11434", "modelo": "tribal-llm", "modelo_presente": null, "latencia_ms": null, "error": "servicio caído: <urlopen error [WinError 10061] No se puede establecer una conexión ya que el equipo de destino denegó expresamente dicha conexión>", "embeddings": {"backend": "hashing", "usa_gpu": false, "dim": 256}}
```

## Qué falta

- Medir contra Ollama real que respeta el `format` con enum (aquí no hay servicio). El test demuestra el contrato del cliente y del motor con backends falsos, no el comportamiento del decodificador real; queda declarado también en el veredicto.
- El `format` de Ollama es caja negra: no se replica el autómata/índice del paper ni se mide sobrecarga frente a generación libre; queda declarado en el veredicto.
- El reviewer debe correr su suite/gate autoritativos; el gate completo de arriba se hizo antes de los dos tests de documentación y de estas dos correcciones de texto (mismo código de producto, suite posterior 1377 verde).
