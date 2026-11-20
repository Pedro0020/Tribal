# reviewer · CONTENIDO

- **Fecha:** 2026-11-20
- **Veredicto:** aprobado

# reviewer · CONTENIDO

- **Fecha:** 2026-11-20
- **Veredicto:** aprobado
- **Puerta:** `harness gate` → `success=true`, `ENTORNO LISTO` (0 errores, 0
  warnings), `pytest`: 537 passed in 327.28s. Ruff check / format --check y
  mypy sobre `tribal/ tests/` en verde (98 ficheros).

## Criterios

### 1. Un mito o rito con texto del LLM queda en el grafo con su contenido y es recuperable — CUMPLIDO

Ejecutado de punta a punta con `run(1500, seed, headless=True, cola=ColaLLM(sincrona=True))`
y un transporte falso que responde solo a las peticiones cuyo mensaje de sistema
es `SISTEMA_RELATO` (el resto, al `backend_stub`):

```
seed 42 · tick 1500
  ritual: activo, contenido = 'Relato de ritual en la estacion None: hitos
     primer_fuego,primer_rito; 12 vivos en el tick 6.'
     != ARBOL = True
     recuperable = [('relato_ritual', 'relato', None, 'Relato de ritual …')]
     contenido == recuerdo = True
  mito:   activo, contenido = 'Relato de mito … hitos …, 12 vivos en el tick 87.'
     != ARBOL = True
     recuperable = [('relato_mito', 'relato', None, 'Relato de mito …')]
     contenido == recuerdo = True
  relatos_llm = {solicitados: 2, aplicados: 2, rechazados: 0}
```

`individuo_id=None` y `tipo="relato"`: memoria tribal, recuperable por
`indice.recuperar`. El contenido del nodo es **exactamente** la cadena devuelta
por el modelo (comprobado carácter a carácter en el caso F: `texto exacto del
modelo: True`), no la descripción del árbol ni texto del motor.

Persistencia verificada: `guardar → Simulacion.reanudar` conserva el texto y los
contadores (`contenido igual: True`, `{solicitados:1, aplicados:1, rechazados:0}`),
`exportar_obsidian` no se rompe y el texto del modelo aparece en `nodos/mito.md`.
Una base guardada **antes** de la feature (sin las claves `relatos_*` en
`contadores`) se reanuda sin error y arranca a cero.

### 2. El contenido no es una plantilla fija: dos partidas con distinta historia producen contenido distinto — CUMPLIDO

El prompt se construye en el tick del nacimiento con estado real de la partida.
Lo que llega al transporte, capturado en la corrida anterior:

```
seed 42, rito  (tick 6):  {"estacion": null, "hitos": ["primer_fuego","primer_rito"],
                           "nodo": {...}, "poblacion": 12, "seed": 42, "tick": 6}
seed 42, mito  (tick 87): {"hitos": ["primer_fuego","primer_rito","primera_caza_grupo",
                           "primera_palabra","primera_tradicion"], … "tick": 87}
seed 7,  rito  (tick 4):  {"hitos": ["primer_fuego","primer_rito"], … "seed": 7, "tick": 4}
```

- Historia distinta (`seed 42` vs `seed 7`, poblaciones e hitos distintos):
  `prompts distintos: True` y `textos distintos: True`.
- Misma semilla dos veces: `prompts iguales: True` y `contenidos iguales: True`.
- **No es un test autocomplaciente:** mutando `_solicitar_relato` para que envíe
  un contexto constante (sin hitos/población/tick) el test del criterio cae:
  `assert 'Estado: {"nodo": {"id": "mito"}}…' != 'Estado: {"nodo": {"id": "mito"}}…`
  (1 failed). El test detecta que el prompt deja de llevar la historia.
- El motor no sustituye el texto: `Grafo.anotar_contenido` hace `replace(nodo,
  contenido=texto)` y `relato.validar` solo normaliza espacios y recorta. El
  prompt no incluye la descripción del árbol, así que el modelo no puede
  copiarla.

## Mutation testing de las guardias nuevas (cada una por separado)

| Mutación | Tests que caen |
|----------|----------------|
| `relato.NODOS = ()` (no exigir nodo simbólico) | 6 failed, entre ellos criterio 1 y 2 |
| `pendiente()` → siempre `True` (permite reescribir / nodo no activo) | `test_el_relato_no_se_escribe_dos_veces` |
| quitar la guardia de texto vacío | `test_un_texto_vacio_no_toca_el_nodo` |
| quitar el recorte a `MAX_TEXTO` | `test_el_relato_se_recorta_al_tope…` |
| `_solicitar_relato` → no-op | 5 failed en `test_contenido` + `tests/test_diario.py::test_con_backend_falso…` (`len(relatos) == 0`) |
| contexto constante en `_solicitar_relato` | `test_dos_partidas_con_historia_distinta…` |

Ninguna guardia queda cubierta «por rebote» de otra.

## Casos de fallo: el nodo nunca queda a medias

Todos con el nodo `mito` a un paso del descubrimiento:

| Caso | Resultado |
|------|-----------|
| transporte lanza `TimeoutError` | nodo == descripción del árbol; `{solicitados:1, aplicados:0, rechazados:1}` |
| HTTP 500 | igual |
| respuesta sin `texto` (esquema inválido) | igual |
| `{"texto": "   \n\t "}` | igual |
| `TextoRelato` para `guijarro` y para `inventado` | `relatos_rechazados=2`, guijarro intacto, `inventado` no existe |
| segundo relato tardío sobre un mito ya escrito | no sobrescribe: el texto legítimo sigue |
| cola llena (`max_en_vuelo=1`) al nacer el mito | no se pide (`solicitados:0`), nodo con su descripción, sin excepción |

## Determinismo y presupuesto de cola

- `max_en_vuelo=2`, 5 peticiones con transporte de 150 ms: `[True, True, False,
  False, False]`, `en_vuelo` 2 durante y 0 al final; `drenar_relatos` devuelve
  exactamente las aceptadas. No caducan.
- Cierre con 3 relatos en vuelo: `cerrar() = True`, `descartadas: 3`,
  `en_vuelo: 0`, sin cuelgues.
- Motor síncrono reproducible por semilla (arriba).

## test_diario.py: el ajuste no debilita el test

- Las 4 narraciones se siguen exigiendo (`len(narraciones) == 4`) y el resto de
  aserciones originales (tipos de hito, `narrada`, `individuo_id`, diálogo) son
  las mismas.
- La discriminación por prompt es correcta: `Hito: …` vs `Cuenta el relato …`;
  el de narración **no** contiene la cadena (comprobado imprimiendo ambos
  `construir_prompt_*`).
- La aserción nueva es viva: con `_solicitar_relato` desactivado el test cae en
  `assert 0 == 1` (`len(relatos)`). Sin el ajuste, el rito contaría como una
  quinta narración y el test fallaría: el cambio era necesario, no un relajado.

## Alcance

Diff revisado: `tribal/culture/relato.py` (nuevo), `grafo.py`, `llm/cliente.py`,
`llm/cola.py`, `llm/esquema.py`, `sim.py`, `tests/test_contenido.py` (nuevo),
`tests/test_diario.py`, `README.md`. Sin reformateos ni refactors ajenos; el
esquema de SQLite no cambia. `secrets scan` solo señala fixtures preexistentes de
`agents/tests/` (no tocadas por el diff).

## Bloqueantes

_(ninguno)_

## No bloqueante

- **README sobrestima el stub.** «Dos partidas con historia distinta … acaban con
  relatos distintos» es cierto con un modelo real, pero `--llm stub` responde a
  cualquier esquema `{texto}` con una de sus 6 `FRASES_STUB`: los seeds 1 y 3
  producen *el mismo* relato («la primera palabra quedó dicha…»). Convendría
  precisar que la distinción depende del modelo, no del stub.
- `Simulacion.relatos_llm` no se publica en `resumen()` (solo la propiedad y el
  JSON de contadores). Igual que `propuestas_llm`, pero si se quiere telemetría
  del canal en el informe hay que añadirlo.
- `identidad_grupo` es de rama `simbolico` y también tiene contenido narrativo,
  pero queda fuera de `relato.NODOS`. Los criterios hablan solo de mito/rito, así
  que no bloquea; la auditoría (E3) menciona «tabúes», que no existen en el árbol.
- Un relato **en vuelo** se pierde al guardar y reanudar (la cola no se persiste
  y no hay reintento): el nodo se queda con la descripción del árbol para
  siempre. Es la degradación documentada, pero es el único camino que deja el
  mito sin relato de forma permanente.
- `RelatoInvalido` de un nodo inexistente dice «duplicado: ya tiene relato o no
  está activo», que despista al depurar.
