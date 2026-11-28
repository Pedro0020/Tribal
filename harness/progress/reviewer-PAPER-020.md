# reviewer · PAPER-020

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-020

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

## Criterios

1. **Metadatos verificados — CUMPLIDO.**
   `tests/test_paper_gao_2025.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita` pasa.
   Leí `docs/papers/md/gao-2025.md`: título en L43-44, cuatro autores en L46-73, año en
   L75/L103. `Select-String -Pattern "PNAS|10.1073"` sobre la copia → 0 coincidencias.
   El manifiesto marca `metadata_verificados.doi=false`, `doi_copia=null` y guarda
   `doi_publicado=10.1073/pnas.2501660122` con `arxiv=2410.19599`; el `doi` de nivel
   superior sigue siendo el publicado, igual que en el resto del manifiesto.

2. **Selector heurístico acotado, no simulador humano — CUMPLIDO.**
   `test_los_prompts_presentan_un_selector_acotado` y
   `test_los_informes_presentan_el_modelo_como_selector` pasan. `SISTEMA` dice
   «selector heurístico acotado», «No eres un homínido ni un sustituto de una persona»,
   «no simulas» y «el motor valida la elección»: no niega lo que el modelo sí hace
   (elegir entre candidatas con estado y esquema). Los seis prompts de `esquema.py`
   dejan de empezar por «Eres un homínido/cronista» y pasan a «Redactas…».
   Barrido de «homínido simulado» en README/vault/prompts: solo aparece en
   `veredicto-gao-2025.md` para negarlo y en `current.md` como enunciado de la tarea;
   ningún resto que se contradiga.
   El encuadre no se pasa de frenada: README dice «elige entre 2–4 candidatas que
   filtran las reglas; no simula a la persona ni decide por ella» y el veredicto
   mantiene que «el motor filtra candidatas, el modelo elige y el motor valida».

3. **Elecciones validadas por separado de la narración — CUMPLIDO.**
   9 tests del fichero nuevo en verde (17 con `test_llm_eval.py`). Probé la mordida
   con dos mutaciones sobre `tribal/llm/eval.py`, restaurado después (hash
   F598A228…554E6D idéntico al original):
   - **Narrador que altera la elección:** `if "huir" in frase.texto: elegida = "huir"`
     → cae `test_la_narracion_no_altera_la_eleccion` (`acierto 0.2 != 1.0`).
   - **Narración sumada al acierto:** `(aciertos + narradas) / corridas`
     → cae `test_llm_eval_publica_eleccion_y_narracion_por_separado`
     (`acierto 2.0 != 1.0`).
   Contador real, no decorativo: con un transporte que devuelve elección inválida y
   narración válida, `evaluar` hace **20 peticiones de elección y 20 de narración**,
   publica `acierto 1.0` (las 20 corregidas por reglas) y
   `narracion {corridas: 20, ok: 20, fallos: 0}`; con texto vacío,
   `{20, 0, 20}` y el acierto sigue en 1.0. La narración responde a su propio canal y
   no entra en `acierto`, `corregidas` ni `sin_decision`.

4. **Descartar el PDF si no encaja — CUMPLIDO.**
   `test_si_encaja_el_pdf_sigue_en_pdf_y_no_en_descartados` pasa: el paper encaja,
   `path` no contiene `descartados`, el PDF está en `docs/papers/pdf/gao-2025.pdf` y
   no hay copia en `descartados/`.

5. **Veredicto en `vault/` y manifiesto — CUMPLIDO.**
   `test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault` pasa.
   `docs/papers/manifest.json` trae `veredicto_encuadre` con veredicto, motivo,
   cómo encaja y qué no sostiene; `vault/01_PROYECTO/veredicto-gao-2025.md` está
   completo (metadatos, veredicto, encaje, demostración y límites).

6. **`pytest -q` verde y `harness gate` success=true — CUMPLIDO.**
   `uv run python -m agents --json run harness gate` en esta sesión:
   `success=true`, `ready=true`, `699 passed in 548.82s (0:09:08)`.
   `uv run pytest -q agents/tests`: `656 passed, 15 skipped in 85.81s`.
   `pytest -q tests/test_paper_gao_2025.py tests/test_llm_eval.py`: `17 passed`.
   699 + 656 = 1355, que coincide con la suite completa del informe.

7. **Afirmaciones marcadas — CUMPLIDO.**
   «20/20» y «no distingue calidad» están en README («El `acierto` de `llm eval` no
   mide calidad»), en `auditoria-llm.md` §2.9, en `manifest.json` (`no_sostiene`) y en
   el veredicto §5. El 9.6 % se remedió y se explica: reproduje
   `run --headless --json --llm stub --llm-sincrono --ticks 1200 --seed 42` →
   `{"llm": 1407, "instinto": 13210, "total": 14617, "pct_llm": 9.6}`, y
   `report diary --llm stub --llm-sincrono` devuelve exactamente las 5 líneas del
   README. `auditoria-llm.md` §1 dice que la cifra cambió porque el `SISTEMA` nuevo
   cambió el hash del stub, y A5 de `afirmaciones-llm-cultura.json` ya lleva 9.6 %.

8. **Alcance — CUMPLIDO.**
   El diff toca prompts (`esquema.py`), el contador y el backend simulado del eval
   (`eval.py`), el texto de `llm eval` (`cli.py`), tests, README, vault y manifiesto.
   `tribal/sim.py` y la lógica del motor están intactos; no hay refactors ni
   reformateos ajenos. `harness/featureslist.json` y `current.md` los movió el
   arnés al iniciar la feature. Sin commit (`HEAD` sigue en PAPER-019).

## Certeza
Certeza: 0.86

La puerta la corrí yo en esta sesión y está en verde; las cifras del informe
(9.6 %, diario, eval 20/20) se reproducen byte a byte; las dos mutaciones que
rompen la separación hacen caer su test, y no al revés. Baja de 0.9 por el `hito`
que se pasa al cronista con `esperada` en vez de `elegida` y por dos frases de la
auditoría que se quedan cortas o viejas (detalle abajo). Nada de eso invalida los
criterios.

## Bloqueantes
_(ninguno)_

## No bloqueante
- `tribal/llm/eval.py`: el cronista recibe
  `hito = f"el individuo eligió {caso.esperada}…"`, no `elegida`. Con una elección
  errónea la frase narra un hecho que no ocurrió, y contradice el docstring («el hito
  es lo que el motor ya eligió») y el README («recibe un hecho ya decidido»). Es un
  cambio de una línea (`elegida`, con fallback si es `None`), no afecta a los
  contadores ni a ningún criterio, pero conviene hacerlo.
- `narracion.corridas` se deriva de `corridas` (escenarios × réplicas) y no se
  incrementa al confirmar la petición de narración: si algún día se saltara la
  llamada, se reportaría como «fallo» en vez de 0 intentos. Hoy hay siempre una
  narración por corrida (verificado: 20 peticiones / 20), así que el número es fiel.
- `auditoria-llm.md` §2.4: «Diálogo, relato y era … también declaran que no simulan
  la mente del hablante» — solo `SISTEMA_DIALOGO` lo dice literalmente; relato y era
  solo usan «Redactas». Ajustar la frase a lo que hay.
- `auditoria-llm.md` §2.4 conserva la observación previa «el genoma … no llegan al
  prompt salvo un estado plano de números», que contradice el README nuevo y
  `persona.describir`. Es texto preexistente, pero está en la sección que se tocó.
- `llm eval --backend http` ahora emite 20 peticiones de narración además de las 20
  de elección; sin servicio cada una puede costar el timeout. No rompe y está
  documentado el campo, pero merece una línea en la ayuda sobre el coste.
- `secrets scan` sale con `success=false` por 13 hallazgos en
  `agents/tests/test_redaction.py` y `agents/tests/test_secrets_agent.py`
  (fixtures de tests, preexistentes, fuera del diff). `review_package` sale
  `success=true` con avisos de duplicación/complejidad preexistentes.
