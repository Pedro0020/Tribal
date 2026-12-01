# implementer · DOC-DISCREPANCIAS

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# implementer — DOC-DISCREPANCIAS

- **Fecha:** 2026-12-01
- **Veredicto:** ok
- **Decisión punto 7:** el ODD se usa como **validación** de lo implementado. Cuando discrepa, gana el código y se corrige el documento; no se reescribe código para que diga lo que decía la prosa.

## Qué cambié

- `tribal/llm/cola.py` — `drenar_propuestas` incrementa `_descartadas` cuando una propuesta caduca por ventana, igual que `drenar` (1 bloque, sin cambiar el borde ni `VENTANA_POR_DEFECTO`).
- `tests/test_llm_cola.py` — test `test_propuesta_caducada_cuenta_como_descartada` (falla si no se incrementa) + `test_el_arbol_llm_de_arquitectura_cita_modulos_que_existen` (cubre el punto 1).
- `vault/01_PROYECTO/arquitectura.md` — §2.3: `cliente.py` es cliente HTTP sin hilo propio y el hilo `tribal-llm` se atribuye a `cola.py::ColaLLM._arrancar/_bucle`; retirados `seleccion.py`/`aplicar.py` (selección en `Simulacion._encolar_dilema`, aplicación en `_intencion_llm`/`_drenar`); árbol §4.1 sin módulos fantasma; §3 ventana efectiva 179/180; §5.5 «hilo de inferencia».
- `vault/01_PROYECTO/concepto.md` — §4 y §12: «en paralelo» → segundo plano, concurrencia simulación↔modelo con una inferencia a la vez.
- `vault/01_PROYECTO/stack-tecnologico.md` — «hilo de cliente dedicado» → «hilo de inferencia dedicado (lo crea `tribal/llm/cola.py::ColaLLM`)».
- `vault/01_PROYECTO/odd-tribal.md` — `degradado` se emite (`sim.py`, anclado por `test_transmision_fidelidad`); propuestas caducadas ya cuentan; §3.5 documenta 179 decisiones / 180 propuestas; §10 reescrito: 6 resueltos, 1 era falso, decisión de uso como validación.
- `README.md` — nota fechada 2026-12-01 con 6 resueltos, 1 falso y la decisión del punto 7.

## Criterios de aceptación

1. **`seleccion.py`/`aplicar.py` no se citan como existentes.**
   `uv run pytest tests/test_llm_cola.py::test_el_arbol_llm_de_arquitectura_cita_modulos_que_existen -q` → `1 passed` (y falla si se reinserta `seleccion.py`, ver mutaciones).
2. **`concepto.md` ya no dice «en paralelo».**
   `grep -n "en paralelo" vault/01_PROYECTO/concepto.md` → sin coincidencias; el texto dice «una inferencia a la vez».
3. **El hilo se atribuye a `ColaLLM`.**
   `grep -n "hilo de cliente" vault/01_PROYECTO/arquitectura.md vault/01_PROYECTO/stack-tecnologico.md` → sin coincidencias; §2.3 y stack citan `cola.py::ColaLLM`.
4. **`degradado`: se corrige la doc, no el código.**
   No se tocó `tribal/culture/transmision.py` ni `sim.py`; `uv run pytest tests/test_transmision_fidelidad.py -q` sigue en verde dentro de la suite completa.
5. **Propuestas caducadas cuentan.**
   `uv run pytest tests/test_llm_cola.py::test_propuesta_caducada_cuenta_como_descartada -q` → `1 passed`; con el `+= 1` eliminado falla (`assert 0 == 1`).
6. **Asimetría 179/180 documentada sin cambiar el borde.**
   `grep -n "179" vault/01_PROYECTO/arquitectura.md vault/01_PROYECTO/odd-tribal.md`; `VENTANA_POR_DEFECTO` sigue `180` en `cola.py:35`.
7. **Decisión sobre el ODD documentada.** `odd-tribal.md` §10, párrafo de apertura: «El ODD se usa como validación de lo implementado».
8. **Cada punto en su sitio, con test si toca código.** Ver «Qué cambié».
9. **`pytest` y gate en verde.** Salidas abajo.

## Evidencia

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/ tools/
147 files already formatted

$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 147 source files

$ uv run pytest tests/test_llm_cola.py -q
................                                                         [100%]
16 passed in 9.52s

$ uv run pytest tests/test_llm_cola.py tests/test_final.py tests/test_cli_run.py tests/test_divergencia.py -q
........................................................                 [100%]
56 passed in 189.14s (0:03:09)

$ uv run pytest -q
........................................................................ [ 18%]
...
........................................................................ [100%]
1504 passed, 15 skipped in 661.62s (0:11:01)

$ "C:\Program Files\Git\bin\bash.exe" init.sh
...
  ✔ pytest                 848 passed in 574.69s (0:09:34)
━━ ENTORNO LISTO ━━  0 aviso(s)
```

## Mutaciones

1. **Contador del punto 5.** Eliminado `self._descartadas += 1` de `drenar_propuestas` → `test_propuesta_caducada_cuenta_como_descartada` falla con `assert 0 == 1`. Restaurado.
2. **Test de doc del punto 1.** Reinsertado `seleccion.py` en la línea `llm/` del árbol §4.1 → `test_el_arbol_llm_de_arquitectura_cita_modulos_que_existen` falla con `arquitectura cita seleccion.py y no existe`. Restaurado.

## Qué falta

- No se amplió el test de doc a **todo** el árbol §4.1 porque tiene otras entradas preexistentes que no existen (`agents/individuo.py`, `culture/origen.py`, `ui/panel.py`): forzar eso saldría del alcance de esta feature. El test cubre la línea `llm/`, que es donde estaban los módulos fantasma del criterio 1.
- El `+ 1.0` de más en el plazo de `cerrar` (`cola.py:653` vs ODD `en_vuelo * (timeout + 1)`) lo anotó el reviewer de PAPER-016 y no forma parte de los 7 puntos; queda pendiente.
- `harness finish`, version bump y commit son del líder.
