# reviewer · DOC-DISCREPANCIAS

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

## Criterios
1. Cumplido: `arquitectura.md` sin `seleccion.py`/`aplicar.py` (solo quedan menciones históricas «Resuelto» en ODD §10 y README); `cliente.py` es «cliente HTTP, sin hilo propio» y el hilo `tribal-llm` se atribuye a `cola.py::ColaLLM._arrancar/_bucle`.
2. Cumplido: `concepto.md` sin «en paralelo»; §4/§12 dicen segundo plano, una inferencia a la vez. Grep de `vault/`+README solo devuelve el encabezado del ODD §10 que cita el error para explicarlo.
3. Cumplido: `git diff --stat` no toca `tribal/sim.py` ni `tribal/culture/transmision.py`; ODD §3.5 y §10 corrigen la afirmación; `test_transmision_fidelidad` intacto y verde.
4. Cumplido: `drenar_propuestas` incrementa `_descartadas` con el mismo `>` y `self.ventana`. Mutación verificada: quitado `self._descartadas += 1` → `assert 0 == 1`; restaurado (diff idéntico).
5. Cumplido: 179 decisiones / 180 propuestas documentado en `arquitectura.md` §3 y `odd-tribal.md` §3.5/§10; `VENTANA_POR_DEFECTO == 180` y borde `>` sin cambios en `cola.py:35,308,396`.
6. Cumplido: `odd-tribal.md` §10 abre con «El ODD se usa como validación de lo implementado»; README nota fechada con 6 resueltos y 1 falso.
7. Cumplido: cada punto en su sitio; el único cambio de código (`cola.py`) lleva test que cae al revertirlo. `test_el_arbol_...` cae al reinsertar `seleccion.py` y no lee menciones históricas.
Gate ejecutado por mí: `success=true`, 848 passed en 579s. Mutaciones: árbol (falla con «arquitectura cita seleccion.py y no existe») y contador. `doctor` 7/7 y `git status` sin `agents/board.py`, `tribal-board.cmd`, `opencode.json`, `tribu.db`.

## Certeza
Certeza: 0.9
Confío en gate verde + mutaciones reproducidas + greps de los tres docs. Bajaría si apareciera otra mención viva de módulos fantasma fuera de `tribal/llm/` o si el guardrail del árbol dependiera de prosa cambiante.

## Bloqueantes
(vacío)

## No bloqueante
- `drenar_propuestas` evalúa `tick_actual`/`ventana` fuera del cerrojo y solo el incremento va dentro; inofensivo si `ventana` es inmutable, pero difiere de `drenar`.
- Doble línea en blanco en `arquitectura.md` §2.3 tras retirar las entradas.
- El test de árbol solo cubre la línea `llm/` y asume el encabezado `### 4.1 ...`; renombrarlo da IndexError (falla ruidosa, aceptable). No cubre `agents/` (prexistente, fuera de alcance).
- `secrets scan` reporta 13 fixtures en `agents/tests/`, sin cambios en esta feature.

VEREDICTO REVIEWER: aprobado
Certeza: 0.9
