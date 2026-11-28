# reviewer · PAPER-017

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-017 (ronda 2)

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

## Criterios

1. **Metadatos verificados en la copia — CUMPLIDO.** Sin cambios respecto a la
   ronda 1: L3 autores, L7 título, L9 revista, L11 `DOI: 10.18564/jasss.2857`,
   L13 `Published: 31-Jan-2016`; el manifiesto cita la línea de la copia y el PDF
   sigue en `docs/papers/pdf/ten-broeke-2016.pdf` (527 932 bytes).

2. **Cribado primero, interacciones después, enganchadas — CUMPLIDO.** Los dos
   bloqueantes de la ronda 1 están cerrados y lo comprobé mutando:

   **B1 (test vacío y fórmula al doble) cerrado.** Recalculé el modelo sintético
   `10 + 2A + 3B + 5C + 4AB − 1.5AC + 2.5BC + ABC` a mano desde las ocho celdas
   y el código da exactamente lo esperado: **AB = +8.0**, **AC = −3.0**,
   **ABC = +2.0**, y también N +4.0, movilidad +6.0, crisis +10.0, movilidad×crisis
   +5.0, más los contrastes de población (N +6.0) y muertes (movilidad +4.0).
   Mutaciones sobre `_contraste`:
   - signo invertido → `test_los_efectos_usan_medio_contraste_y_respetan_el_signo`
     **cae** (−8 ≠ 8);
   - contraste duplicado (Yates) → el mismo test **cae** (+16 ≠ 8).
   El factorial real ya no es degenerado: con 2 semillas/500 ticks las celdas
   toman ocho valores distintos y `N x movilidad = −0.5717` con
   `assert abs(...) > 0`.

   **B2 (cadena inexistente) cerrado.** `dos_etapas()` construye los factores con
   `seleccionar_factores(cribado.supervivientes)` y `factorial()` solo acepta
   `PARAMETROS_FACTORIZABLES` + `crisis`. Reproduje el caso pedido:
   `dos_etapas((1,2), ticks_f1=40, ticks_f2=40, ticks_factorial=40)` →
   supervivientes `('individuos',)` → `factores ('individuos','crisis')`,
   `no_sobrevivientes ('movilidad',)` y en el texto
   «no entra movilidad: no sobrevivio al cribado.»; el factorial corre como 2²
   (4 celdas, 8 corridas). Cero supervivientes → `factores=()`,
   `factorial=None`, motivo «sin supervivientes factorizables…» y no se corre.
   Mutaciones: selección fija que reintroduce movilidad → **cae**
   `test_dos_etapas_factoriza_solo_los_supervivientes`; aceptar ejes fuera del
   mapa → **cae** el test de rechazos; correr el factorial sin supervivientes →
   **cae** `test_sin_supervivientes_el_factorial_no_corre`. No hay factores «de
   la nada»: `factorial(..., factores=("familias",...))` lanza `ValueError`.

3. **Método y por qué, con N × crisis × movilidad × divergencia — CUMPLIDO.**
   El veredicto §3 explica el mapa (`individuos→N`, `movilidad→movilidad`,
   `crisis` fijo con motivo), qué se declara en `no_factorizados`
   (`familias`) y qué en `no_sobrevivientes`; §5 mantiene que no hay Sobol, ni
   varianza explicada, ni índices de primer/total orden.

4. **Descartar el PDF si no encaja — CUMPLIDO (no aplica).** Veredicto `encaja`
   como método; el PDF no se movió a `descartados/`.

5. **Veredicto en `vault/` y manifiesto — CUMPLIDO.** Fichero
   `vault/01_PROYECTO/veredicto-ten-broeke-2016.md` y entrada del manifiesto con
   `metadata_verificados` y `veredicto_sensibilidad` (`motivo`, `como_encaja`,
   `no_sostiene`).

6. **`pytest -q` verde y `harness gate` success=true — CUMPLIDO.**
   - Gate ejecutado por mí: `success: true`, `ready: true`, `errors: 0`,
     `warnings: 0`, `pytest: 677 passed in 532.38s`.
   - Suite completa ejecutada por mí: **1333 passed, 15 skipped in 605.93s**.
   - `ruff check` y `mypy`: limpios.

**Comprobaciones extra:**
- **Corrida publicada**: reproduje `uv run python -m tribal report cribado`
  completo. Mismas ocho celdas, supervivientes `individuos, familias, movilidad`,
  mismos siete efectos (N −4.40, N×movilidad +1.39, movilidad −0.97,
  movilidad×crisis −0.76, N×crisis +0.55, crisis +0.12, triple +0.00),
  **174 corridas** y el bloque `SELECCION FACTORIAL` nuevo. Solo cambia el reloj
  (100.4 s aquí con el gate y la suite ocupando CPU, frente a 82.0 s).
- **`reparto` 0.000**: se mantiene el resultado verificado en la ronda 1 —el
  mecanismo sí se dispara (2 eventos, 15.17 de energía) y aun así las tres
  respuestas quedan bit a bit iguales; descartarlo como eje es honesto.
- **Reutilización del veredicto**: las esquinas y los recuentos S usan
  `Barrido.s_crisis_positivo` / `s_calma_negativo` y `barrido.veredicto()`
  (l.715, 738-740), no una copia de la regla.
- **Sobol**: no hay índices ni cifras de varianza; el nombre solo aparece para
  negarlo.

## Certeza

Certeza: 0.9

Alta porque ejecuté el gate y la suite completa, reproduje la tabla publicada
entera, recalculé a mano los tres efectos sintéticos y muté cinco guardias: las
cinco caen en el test que les toca. No pongo 1.0 por dos detalles de
documentación y un default que podrían morder más adelante (abajo), ninguno
sobre el comportamiento medido.

## Bloqueantes

Ninguno.

## No bloqueante

- **`factorial()` conserva el default `factores=("individuos","movilidad","crisis")`**
  (`sensibilidad_metodo.py:674`). `dos_etapas` siempre pasa la selección, pero
  una llamada directa puede factorializar un eje que nadie cribó: es la política
  de selección duplicada en dos sitios. Sugerencia: hacer el parámetro
  obligatorio, o validar `set(factores) - {"crisis"} <= set(supervivientes)`.
- **Frase caducada en el veredicto** (§3, línea ~65): «La corrida de la tabla
  siguiente se hizo antes de este cambio de selección». La tabla publicada es la
  de después: incluye el bloque de selección y los 82.0 s de la corrida nueva.
  Conviene quitar la frase o decir que es la corrida nueva.
- **`MOTIVO_SIN_FACTORIZAR` fija «factorial 2^3»** aunque el diseño efectivo sea
  2² cuando solo sobrevive N; la selección de 40 ticks publica «2^3 acotado»
  para un factorial de dos factores. Cosmético, pero se lee raro junto a
  `FACTORIAL 2^2`.
- **`muertes` sigue fuera de `efecto`** (l.164-168): un parámetro que solo
  cambiara muertes por inanición quedaría por debajo del umbral. Está declarado
  en el docstring y en «Qué falta»; era no bloqueante en la ronda 1 y no cambia.
- Al no haber factorial, `DosEtapas.texto()` repite el mismo motivo dos veces
  (selección y línea `FACTORIAL: no se corre`). Cosmético.
- `secrets scan` sigue dando 13 hallazgos, todos fixtures preexistentes de
  `agents/tests/test_redaction.py`; ninguno en los ficheros de esta feature.
