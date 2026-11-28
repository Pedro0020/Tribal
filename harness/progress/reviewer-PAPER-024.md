# reviewer · PAPER-024

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-024 (ronda 2)

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado
- **Ronda:** 2

## Criterios

1. **Fila `http` reproducida — cumplido.** Corrí los 20 casos con
   `ClienteLLM(timeout=120)` contra Ollama y los contadores coinciden con la
   tabla publicada:

   ```
   disponible: True
   eleccion:      {'ok': 20, 'total': 20, 'tasa': 1.0}
   acierto:       {'ok': 12, 'total': 20, 'tasa': 0.6}
   cumplimiento:  {'ok': 20, 'total': 20, 'tasa': 1.0}
   justificacion: {'ok': 18, 'total': 20, 'tasa': 0.9}
   abstenciones:  0
   latencia:      {'mediana': 822.875, 'p95': 959.106, 'muestras': 20}
   ```

   La mediana/p95 publicadas son 840,7/979,4 ms; la diferencia es la variación
   normal de una corrida (mis 20 decisiones: primera a 3876 ms, el resto entre
   0,68 y 0,98 s). Los fallos de justificación vuelven a ser `agotado-4` y
   `calma-1`. La fila no es un artefacto del informe.

2. **Mutación de B2 — cumplido.** Revertí `medir` a regenerar los 20 casos
   desde `eval.escenarios()` (ignorando `RUTA_CASOS`) y el test cae:

   ```
   >       assert "Acciones candidatas: beber, tallar" in prompt
   E       assert 'Acciones candidatas: beber, tallar' in
              '...Acciones candidatas: beber, comer\n...'
   1 failed in 0.47s
   ```

   Con el código restaurado el test pasa. El fichero temporal con
   `beber, tallar` y el transporte espía son una guardia real, no un
   monkeypatch a un símbolo que `benchmark.py` no usa.

3. **`acierto` y negación muerden — cumplido.** Muté
   `acierto = decision is not None and accion == caso.esperada` por
   `acierto = eligio` y `test_acierto_no_es_eleccion` cae (`assert 5 == 4`).
   Quité la normalización de «no,» y volví a la ventana de dos tokens en
   `_negado`; `test_justificacion_no_acepta_una_evidencia_negada` cae en
   `justifica("no, el agua está al alcance", ...)`. El backend fijo
   `descansar` da elección 5/20 y acierto 4/20, como declara el informe.

4. **«Servicio caído» — cumplido, con matiz literal.** La entrada
   `patil-2025` del manifiesto no contiene «servicio caído», «sin Ollama» ni
   «no disponible»; el vault ya no lo afirma y el README, en el bloque del
   benchmark, dice que con Ollama se mide. La cadena literal sigue en dos
   pasajes preexistentes del README sobre degradación genérica del LLM
   (líneas 550 y 722, ajenos a PAPER-024) y en la frase meta del informe
   («eliminado “servicio caído”»); ninguna es una afirmación de que Ollama esté
   caído.

5. **Gate y suite — cumplido.** En esta sesión:
   `harness gate` → `success=true`, `ready=true`, 0 errores, 0 avisos,
   **769 passed in 546.17s**. `uv run pytest -q` completo (incluye
   `agents/tests`) → **1425 passed, 15 skipped in 627.56s**.
   `tests/test_paper_patil_2025.py` → **18 passed**. `ruff check`,
   `ruff format --check` y `mypy` pasan. `review review_package` ya no marca
   `medir` como función larga.

Los seis criterios originales siguen en pie: metadatos verificados contra
`docs/papers/md/patil-2025.md` (título L1-2, autores L4-5, PMLR 267/2025
L85-90; DOI solo en bibliografía), PDF en `docs/papers/pdf/` porque el encaje
es parcial, veredicto en `vault/01_PROYECTO/veredicto-patil-2025.md` y en el
manifiesto, y casos congelados con la misma entrada (mensajes, esquema y
`seed=42`).

## Certeza

Certeza: 0.9

Me da confianza haber reproducido la fila `http` con los contadores exactos
(20/20, 12/20, 20/20, 18/20), haber visto caer los tres tests al mutar sus
guardias y haber ejecutado el gate y la suite completa yo mismo. Baja la
certeza el matiz del timeout de 3 s: en caliente mi corrida dio 19/20
decisiones, no 20/20 abstenciones, así que el texto publicado debería decir
«en frío»; y quedan dos «cuatro medidas» obsoletos tras añadir `acierto`.

## Bloqueantes

Ninguno. B1 (fila `http` falsamente no medida) y B2 (test de casos congelados
que no mordía) están cerrados con evidencia reproducible.

## No bloqueante

- **El timeout de 3 s no siempre da 20/20 abstenciones.** Con el modelo
  cargado, `ClienteLLM()` (timeout 3,0 s) dio elección 19/20, acierto 11/20,
  cumplimiento 19/20, justificación 17/19, 1 abstención, mediana 837 ms / p95
  969 ms. La frase «con el timeout por defecto de 3 s no llega ninguna
  decisión» del vault, del README y del manifiesto es cierta en frío (la
  primera petición paga 4,9–6,9 s), pero no en caliente; conviene añadir «en
  frío» y, si se quiere, publicar también la corrida en caliente.
- **Quedan dos «cuatro medidas».** El docstring de cabecera de
  `benchmark.py` (L9) dice «cuatro medidas separadas» y luego lista cinco
  (elección, acierto, cumplimiento, justificación, latencia); el `motivo` del
  manifiesto dice «cuatro medidas —eleccion, cumplimiento, justificacion y
  latencia—» y omite `acierto`. El vault dice «Las cinco medidas»; conviene
  alinear el docstring y el manifiesto.
- **Docstring de `justifica` desfasado.** Dice «sin negación delante (hasta
  dos palabras)», pero `_negado` ahora mira todos los tokens anteriores de la
  cláusula (que es lo que describe el vault: «sin negación en esa misma
  cláusula»). El comportamiento es el publicado; el docstring del código no.
- **`featureslist.json` añade tres features fuera del informe del
  implementer** (`F2-HTTP`, `LLM-REAL`, `LLM-COLD-START`). Son seguimientos
  razonables de esta revisión, pero no están en «Qué cambié»; si no forman
  parte de PAPER-024, mejor en un cambio aparte.
- **`current.md` sigue con los criterios sin marcar** y «Responsable:
  implementer». Es del arnés/líder, no del implementer.
- **`secrets scan`:** 13 hallazgos, todos en fixtures preexistentes
  (`agents/tests/test_redaction.py`, `agents/tests/test_secrets_agent.py`);
  ninguno en los ficheros nuevos de PAPER-024.
