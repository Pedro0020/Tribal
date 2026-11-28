# reviewer · PAPER-022

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-022

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado
- **Puerta ejecutada por el reviewer en esta sesión:** sí (`harness gate` → `success=true`)

## Criterios

1. **Metadatos verificados antes de citar — cumplido.** Leídos en la copia
   `docs/papers/md/willard-louf-2023.md`: título en L1-2 (`Efficient Guided
   Generation for Large Language` / `Models`), autores en L3 (la copia imprime
   literalmente `R´emi` con U+00B4, artefacto de la extracción; el veredicto lo
   dice), fecha L6 `2023-07-14` y sello lateral L31-35, que leído al derecho es
   `arXiv:2307.09702v4 [cs.LG] 19 Aug 2023`. El PDF pesa 375 946 bytes, que
   coincide con `motivo`. La copia **no** imprime DOI: el manifiesto lo declara
   (`doi: null`, `metadata_verificados.doi: false`) y usa el arXiv como
   identificador, en vez de inventar un DOI. `metadata_verificados.fuente` cita
   las líneas concretas.

2. **Enum de candidatas en `tribal/llm` con la semántica en el motor —
   cumplido, con un matiz.** `tribal/llm/cliente.py:190` manda ahora
   `esquema_para(candidatas)` (antes `ESQUEMA_RESPUESTA`, el vocabulario
   entero); el camino del bucle (`decision.decidir_con_candidatas`) ya lo hacía
   desde F2-CONTRATO. `esquema.validar` y `decision._violacion` están intactos:
   `git diff` de `tribal/llm/esquema.py` y `tribal/llm/decision.py` contra HEAD
   sale vacío. Capturé la petición real del bucle con hilo y backend roto:
   `format.properties.accion.enum == ["huir", "moverse"]` (exactamente las
   candidatas de esa petición), `required == ["accion","objetivo","razon",
   "dialogo"]`, `additionalProperties: false`. El esquema no decide viabilidad:
   `esquema_para` solo copia el esqueleto y sustituye el enum.
   *Matiz:* `ClienteLLM.decidir` no tiene llamante en producción (solo tests),
   así que el delta funcional del producto es una línea de consistencia; el
   camino que corre en la partida ya cumplía el criterio antes de esta feature.

3. **JSON malformado o acción fuera de candidatas rechazado sin romper el
   bucle — cumplido.** `tests/test_paper_willard_louf_2023.py`: 8 tests, `8
   passed`. Los tres casos parametrizados (JSON roto, `volar`, `comer` fuera de
   candidatas) se corrigen a `beber` con `corregidas=1`, la cola queda vacía y
   no hay excepción. Además reproduje yo el caso duro **con hilo real**
   (`sincrona=False`), 400 ticks y un transporte que solo devuelve
   `{no es json`: `tick=400`, `enviadas=56`, `corregidas=56`, `fallos=0`,
   `descartadas=0`, `en_vuelo=0`, `max_en_vuelo=4`, `cerrar()=True`, ningún
   hilo `tribal-llm` vivo, sin excepción y sin respuestas residuales. Los
   contadores son coherentes: `aplicadas=17` de 56 es lo esperado porque una
   intención puede consumirse sin aplicarse o perderse si el individuo muere
   (`sim.py:478-491`), y eso no se cuenta como fallo.

4. **Descartar el PDF si no encaja — cumplido (no aplica).** El paper encaja,
   así que el PDF sigue en `docs/papers/pdf/` (375 946 bytes), no hay copia en
   `docs/papers/descartados/` y el `path` del manifiesto no apunta ahí. El test
   lo fija.

5. **Veredicto en `vault/` y manifiesto — cumplido.**
   `vault/01_PROYECTO/veredicto-willard-louf-2023.md` (115 líneas) dice qué
   verifica, por qué encaja, dónde vive cada pieza, qué sigue validando el motor
   y qué no se sostiene. `docs/papers/manifest.json` gana
   `veredicto_generacion_guiada` con `veredicto/motivo/como_encaja/no_sostiene`;
   el JSON es UTF-8 válido y conserva las 25 entradas. El test lo fija.

6. **`pytest -q` verde y `harness gate success=true` — cumplido.** Ejecutados
   por mí en esta sesión: `harness gate` → `success=true`, `721 passed in
   548.33s (0:09:08)` (check `pytest` de `init.sh`, que corre `tests/`);
   `uv run pytest -q` → `1377 passed, 15 skipped in 626.79s`. `ruff check`,
   `ruff format --check` y `mypy` sobre los ficheros tocados: limpios.

## Mutaciones (comprobado, no leído)

| Mutación | Qué cae |
|---|---|
| `ClienteLLM.decidir` vuelve a `ESQUEMA_RESPUESTA` | `test_decidir_manda_modelo_formato_y_timeout` y `test_la_peticion_exige_el_enum_de_las_candidatas` |
| `_violacion`: anular `huir` sin amenaza | `test_json_valido_pero_inviable_lo_corrige_el_motor` y `test_huir_sin_amenaza_viola_una_restriccion_dura` |
| `validar`: quitar el guard de vocabulario | solo `test_validar_rechaza_accion_fuera_del_vocabulario`; el caso `volar` del test nuevo sigue pasando porque `_violacion` lo rechaza como fuera de candidatas |
| `decidir_con_candidatas` vuelve a `ESQUEMA_RESPUESTA` | `test_el_payload_limita_el_enum_a_las_candidatas` (test previo), no el nuevo |

Tras las mutaciones, el árbol quedó idéntico al del implementer (`git diff` de
`esquema.py` y `decision.py` vacío; `cliente.py` con la única línea
`esquema_para(candidatas)`).

## Certeza

Certeza: 0.85

Sube porque la puerta y la suite las corrí yo en esta sesión, porque cada
guardia nueva la muté por separado y cae el test que dice cubrirla, porque los
metadatos los leí en la copia y no en el informe, y porque el caso de 400 ticks
lo reproduje fuera de la suite, en el camino con hilo real, que es el que la
partida usa.

Bajaría si el valor de la feature dependiera de que `ClienteLLM.decidir`
estuviera vivo (no tiene llamante de producción) o si se presentara el `format`
como garantía (no se hace) o si el veredicto se apoyara en una medición contra
Ollama que no existe (no se apoya: se declara que no hay servicio).

## Bloqueantes

(vacío)

## No bloqueante

- `vault/01_PROYECTO/arquitectura.md` L136-140 sigue diciendo que `format`
  lleva `ESQUEMA_RESPUESTA` con el enum del vocabulario completo y menciona
  `ClienteLLM.decidir()` justo en la línea siguiente; con este cambio esa frase
  es falsa para ese método (ya lo era para `decision.py` desde F2-CONTRATO).
  Conviene corregirla al tocar el vault; no bloquea porque el criterio pedía el
  veredicto, y está.
- `test_un_backend_que_solo_devuelve_json_roto_no_rompe_la_partida` usa
  `sincrona=True`, donde `en_vuelo` nunca sube: su
  `resumen()["llm"]["en_vuelo"] == 0` es decorativo. El comportamiento real sí
  se sostiene (lo medí con hilo: `en_vuelo=0` y `cerrar()=True`), pero si se
  quiere que el test lo pruebe, debe correr sin `sincrona`.
- El caso `volar` del test parametrizado no distingue el motivo: se rechaza por
  «fuera de candidatas», no por «fuera del vocabulario». El guard de `validar`
  lo fija `tests/test_llm_esquema.py`. Añadir la aserción del motivo lo haría
  autoexplicativo.
- `ClienteLLM.decidir` duplica la construcción de la petición de
  `decision.decidir_con_candidatas` y no tiene llamante en producción. Este
  cambio las alinea, que es lo correcto, pero queda pendiente decidir si ese
  método sigue vivo o se converge en uno.
- El veredicto llama al decodificador de Ollama «caja negra», pero no declara
  en una frase explícita «no se probó contra el servicio real en esta máquina»;
  el informe del implementer sí lo dice (`llm selfcheck` con el servicio caído)
  y la sección 6 lo implica.
- `secrets scan`: 13 hallazgos, todos fixtures preexistentes de
  `agents/tests/test_redaction.py` y `agents/tests/test_secrets_agent.py`;
  ninguno en el diff de esta feature.
- `_siempre()` en el test nuevo es un envoltorio de una línea usado una sola
  vez; cosmético.

## Alcance

El diff es quirúrgico: una línea de producto más su docstring, una aserción de
test, el fichero de test nuevo, la entrada del manifiesto, el veredicto y una
frase del README. Sin reformateos ni refactors colaterales. No hay secretos ni
rutas absolutas en lo añadido.
