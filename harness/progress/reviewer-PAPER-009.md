# reviewer · PAPER-009

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado

# reviewer · PAPER-009 (ronda 2)

- **Fecha:** 2026-11-23
- **Veredicto:** aprobado
- **Puerta:** `harness gate` ejecutada en esta sesión → `success=true` (630 passed, 530.58 s)

## Criterios

1. **Metadatos verificados — cumplido.**
   Siguen exactos en `docs/papers/md/page-french-2020.md`: L7 `DOI: 10.1002/evan.21869`;
   L11-12 título; L14 `Abigail E. Page1`; L18 `Jennifer C. French2`;
   L130 `Evolutionary Anthropology. 2020;29:332-345`. `manifest.json` con los
   cuatro `true`, `status = "descargado"` y `veredicto = "encaja_parcial"`.

2. **N=12 como escenario de grupo pequeño — cumplido.**
   `vault/01_PROYECTO/veredicto-page-french-2020.md` §2 («12 es un escenario de
   grupo pequeño … no una constante antropológica») y §5 («No se presenta N=12
   como constante antropológica … el veredicto depende del censo»).

3. **Sensibilidad N/movilidad/familias en las puertas — cumplido, ahora con
   tests de efecto.**
   La tabla publicada se reproduce sin cambios desde el arnés (10 semillas,
   F1 2000, F2 1000), cifra a cifra:

   ```
   N  | mov  | fam | F1 primaria | S cr/cl | sube/baja | ext cr-cl | poblacion mu+-sd | muertes mu+-sd | F2 ok
    8 | 1.00 |   0 | False       | 4/6 | 5/4 | +0 |    9.2+- 3.7 |    2.3+- 1.7 | 10/10
   12 | 1.00 |   0 | True        | 6/6 | 7/3 | +0 |   18.8+- 3.8 |    2.6+- 1.4 |  9/10
   50 | 1.00 |   0 | False       | 5/4 | 4/6 | +0 |   87.0+-10.7 |    7.8+- 2.5 | 10/10
   ```

   ```
   12 | 0.50 |   0 | False | 5/4 | 8/2 | +0 | 14.1+- 4.3 | 4.8+- 2.6 | 9/10
   12 | 2.00 |   0 | False | 7/3 | 5/5 | +0 | 22.1+- 4.2 | 2.0+- 1.3 | 9/10
   12 | 1.00 |   2 | False | 2/1 | 4/6 | +0 | 13.1+- 4.4 | 2.7+- 1.3 | 9/10
   12 | 1.00 |   4 | False | 3/3 | 2/8 | +0 | 14.1+- 3.2 | 3.1+- 2.2 | 9/10
   ```

   Los tres tests nuevos **no son tautológicos**: comparan resultados medidos.
   `Fila.a_json()` (F1) y `FilaF2.a_json()` (F2) no incluyen `movilidad` ni
   `familias`, y el test del motor compara `Simulacion.mundo.individuos`. Las
   tres mutaciones caen cada una en su propio test, ejecutado aislado:

   | Mutación | Test ejecutado | Resultado |
   |---|---|---|
   | `sim.py` sin `movilidad=self.config.movilidad` en `_aplicar_accion` (L1817) | `test_el_motor_mueve_con_la_movilidad_de_la_config` | **FAILED** en `posiciones(lenta) != posiciones(normal)` |
   | `gate_f1` sin pasar `movilidad`/`familias` a los dos `medir_brazo` | `test_la_puerta_f1_mide_con_la_movilidad_y_las_familias_pedidas` | **FAILED** en `movil.filas[0].a_json() != base.filas[0].a_json()` |
   | `gate_f2` sin pasar `movilidad`/`familias` a `medir_semilla` | `test_la_puerta_f2_mide_con_el_censo_pedido` | **FAILED** en `movil.filas[0].a_json() != base.filas[0].a_json()` |

   Cada mutación se aplicó sobre una copia temporal del árbol, se ejecutó el
   test aislado y se restauró el fichero. Hashes SHA-256 tras restaurar, iguales
   a los de partida:
   `sim.py 8178AA1A…`, `gate_f1.py 53CEA849…`, `gate_f2.py 7AAAD6CA…`.
   No se tocó el árbol principal.

   `f1_primaria = None` con menos semillas sigue cubierto
   (`test_la_sensibilidad_es_una_tabla_de_la_puerta_no_otra_simulacion`).

4. **Descartar el PDF si no encaja — no aplica, justificado.**
   `encaja_parcial`; la copia sigue en `docs/papers/pdf/`, `status = "descargado"`.

5. **Veredicto en `vault/` y manifiesto — cumplido.**
   La copia en `docs/papers/md/page-french-2020.md` confirma cada cita corregida:
   - L91-93: «balance between kin and non-kin … cooperation, parental investment,
     and information exchange».
   - L860: «possible differences in prehistoric group composition»; L985: «Given
     the possible differences in group composition».
   - L864: «should cause us to pause before applying this median».
   - L902-907: «Our null hypothesis should be that prehistoric hunter-gatherers
     were similarly, if not more, variable than current».
   - L993-1004: «inadvisable and uninformative, especially the application of the
     median group size of 25–30 individuals».
   - L1014-1015: «group sizes are influenced by multiple factors, including
     mobility, diet, and ecological settings».
   Ya no quedan referencias a L850-858, L896-900 ni L1008 para estas frases.
   `manifest.json` parsea (25 entradas) y la tabla/conclusión del veredicto son
   idénticas a la ronda 1.

6. **`pytest -q` verde y `harness gate` success=true — cumplido en esta sesión.**
   ```
   $ uv run python -m agents --json run harness gate
   success: true · message: "ENTORNO LISTO — se puede trabajar."
   pytest: 630 passed in 530.58s (0:08:50) · warnings: [] · needs: []
   ```
   ```
   $ uv run pytest tests/test_paper_page_french.py tests/test_config.py -q
   50 passed in 14.53s
   $ uv run ruff check tribal tests agents      -> All checks passed!
   $ uv run ruff format --check tribal tests    -> 112 files already formatted
   $ uv run mypy tribal                          -> Success: no issues found in 55 source files
   ```

   **Defaults intactos:** `git archive HEAD` + `tribal run --headless --json
   --ticks 400` vs árbol actual → mismo resumen tras quitar las dos claves nuevas
   de `config` («igual salvo claves nuevas: True»; únicas claves nuevas
   `familias` y `movilidad`).

## Bloqueantes

Ninguno.

## No bloqueante

- **Segundo punto de paso sin test:** `tribal/sim.py` tiene dos
  `acciones.aplicar(..., movilidad=self.config.movilidad)`: el principal
  (`_aplicar_accion`, L1817) y el fallback de `ensenar` que no prende → deambula
  (L498). Quitar solo el de L498 deja la suite en **12 passed**; el test nuevo
  cubre el principal. Es el mismo mecanismo ya probado en
  `acciones.moverse` y en `_aplicar_accion`, en una rama rara; no bloquea, pero
  si esa rama importa, conviene un test que la ejercite (o justificar que da
  igual). El docstring de `test_el_motor_mueve_con_la_movilidad_de_la_config`
  dice «la config no se usa en ningún otro sitio»; en rigor hay dos usos, no uno.
- `tribal/sensibilidad.py::tabla` (93 líneas, 7 args, 12 ramas) y
  `parsear_enteros`/`parsear_reales` (grupo duplicado por AST) siguen en
  `review_package`; son olores, no fallos.
- `parsear_reales` acepta `nan`/`inf`, que pasan el `<= 0` de `tabla`; sólo por
  CLI con texto raro.
- No volví a correr la suite completa `uv run pytest -q` (1223 con `agents/tests`);
  la puerta corre `pytest tests/ -q` (630) y los módulos tocados están cubiertos
  por los 50 tests dirigidos. El cambio de esta ronda es sólo de tests y docs.

## Reproducción de lo revisado

```bash
uv run python -m agents --json run harness gate
uv run pytest tests/test_paper_page_french.py tests/test_config.py -q
uv run ruff check tribal tests agents
uv run ruff format --check tribal tests
uv run mypy tribal
uv run python -m tribal report sensibilidad --ns 8,12,50
uv run python -m tribal report sensibilidad --ns 12 --movilidades 0.5,2
uv run python -m tribal report sensibilidad --ns 12 --familias 2,4
```
