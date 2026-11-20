# implementer · CONTENIDO

- **Fecha:** 2026-11-20
- **Veredicto:** ok

## Qué cambié
- `tribal/culture/relato.py` (nuevo): validación del contenido simbólico. `NODOS = (ritual, mito)`, `MAX_TEXTO = 240`, `pendiente()` y `validar()`: solo nodos simbólicos activos que aún llevan la descripción del árbol; el texto se normaliza y se recorta. `RelatoInvalido` si no pasa.
- `tribal/culture/grafo.py`: `Grafo.anotar_contenido()` sustituye solo `contenido` con `replace`; `origen`, `autor` y `tick` quedan intactos. Docstring del módulo al día.
- `tribal/llm/esquema.py`: `SISTEMA_RELATO`, `ESQUEMA_RELATO` (`{texto}`) y `construir_prompt_relato(contexto)`.
- `tribal/llm/cliente.py`: `ResultadoRelato` y `ClienteLLM.relatar()` con la misma envoltura y degradación que `narrar`.
- `tribal/llm/cola.py`: canal `PeticionRelato` / `TextoRelato` con `solicitar_relato()`, `drenar_relatos()`, `_resolver_relato`, `_guardar_relato`, `_descartar_relatos`, rama del worker y descarte al cerrar. No caduca (no actúa sobre el mundo) y comparte el presupuesto en vuelo.
- `tribal/sim.py`: `_solicitar_relato()` al nacer un nodo simbólico en `_practicar` (contexto plano: nodo, hitos vistos, población, tick, estación, seed), `_aplicar_relato()` en `_drenar` (valida, escribe el nodo e indexa `relato_<nodo>` como memoria tribal), contadores `relatos_solicitados/aplicados/rechazados`, `relatos_llm` y su serialización para reanudar.
- `tests/test_contenido.py` (nuevo, 10 tests).
- `tests/test_diario.py`: el backend falso distingue ahora el encargo del relato del de la narración (el rito pide un quinto texto, pero no es una narración); sigue exigiendo 4 narraciones.
- `README.md`: sección «Contenido simbólico: el mito lo cuenta el modelo (E3)».

## Corrección de la revisión (solo README, sin tocar código ni tests)
El último párrafo de la sección afirmaba que dos partidas con historia distinta «piden prompts distintos y acaban con relatos distintos» también con `--llm stub`. Era falso: `cliente.FRASES_STUB` es un banco fijo de seis frases elegidas por hash del prompt, así que dos semillas con historia distinta pueden coincidir (el reviewer lo midió con las semillas 1 y 3). Queda escrito lo que de verdad ocurre: el stub es reproducible pero puede repetir texto entre semillas, y la diferencia por historia se prueba con backend guionizado en `test_dos_partidas_con_historia_distinta_escriben_relatos_distintos`. Se revisó el resto de la sección contra el código (contexto del prompt, validación, `MAX_TEXTO`, columnas de SQLite, export, `relatos_llm`) y no hay más afirmaciones que no se sostengan.

## Criterios de aceptación
1. Un mito o rito con texto del LLM queda en el grafo con su contenido y es recuperable.
   - `test_el_mito_queda_en_el_grafo_con_el_texto_del_modelo`: el `Nodo` `mito` queda con el texto del modelo, `origen/autor/tick/requisitos` intactos.
   - `test_el_rito_tambien_se_cuenta_con_texto_del_modelo`: igual para `ritual`, con `relatos_llm = {solicitados: 1, aplicados: 1, rechazados: 0}`.
   - `test_el_mito_del_modelo_es_recuperable_en_la_memoria_y_en_sqlite`: se recupera de `IndiceRecuerdos` como memoria tribal (`relato_mito`, `tipo=relato`, `individuo_id=None`) y del volcado SQLite (`estado.grafo.nodos[mito].contenido`), sin cambiar el esquema.
   - Demostrado con `uv run pytest -q tests/test_contenido.py` (10 passed).
2. El contenido no es una plantilla fija: dos partidas con distinta historia producen contenido distinto.
   - `test_dos_partidas_con_historia_distinta_escriben_relatos_distintos`: con un backend guionizado que responde a lo que lee del prompt, los dos prompts (`Estado:` con hitos y población) y los dos relatos son distintos, y cada relato contiene la historia de su partida. No es un test del stub: el stub tiene seis frases fijas y puede repetir texto (documentado en el README tras la revisión).
   - El motor nunca escribe texto propio: `test_un_texto_vacio_no_toca_el_nodo`, `test_el_relato_no_se_escribe_dos_veces`, `test_solo_los_nodos_simbolicos_admiten_relato` y `test_el_relato_se_recorta_al_tope_y_respeta_el_texto_del_modelo` fijan la validación del lado del motor.

## Evidencia
La corrección posterior fue solo de `README.md`: no cambió código ni tests, así que la evidencia del árbol actual sigue siendo esta.

```
$ uv run pytest -q
1119 passed, 15 skipped in 403.24s (0:06:43)

$ uv run pytest -q tests/test_contenido.py
..........                                                               [100%]
10 passed in 0.44s

$ uv run ruff check tribal/ tests/ agents/
All checks passed!

$ uv run ruff format --check tribal/ tests/
98 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 98 source files
```

## Qué falta
- No se ejecutó `./init.sh` ni `make` (bash del PATH es WSL roto, según la indicación): la verificación es la suite completa más los tres linters pedidos.
- Los «tabúes» de la auditoría no existen en el árbol; el canal cubre los dos nodos simbólicos que sí hay (`ritual`, `mito`).
- `grafo.a_json()` sigue publicando solo metadatos del nodo: el contenido se recupera del `Nodo`, de SQLite (`nodos.contenido`), del export markdown y de la memoria.
- Con un modelo HTTP real el texto no es reproducible entre partidas (muestreo); con `--llm stub` la corrida es reproducible pero el banco fijo de seis frases puede repetir relato entre semillas.
- No hay commit ni cambio de versión: los hace el líder al cerrar.
