# implementer · PAPER-009

- **Fecha:** 2026-11-23
- **Veredicto:** ok

# implementer · PAPER-009 (ronda 3)

## Qué cambié

Todo lo de las rondas 1 y 2, más el arreglo de exactitud pedido:

- **Segundo uso de `movilidad` documentado y cubierto.** `sim.py` pasa `movilidad` en dos sitios: el paso principal (`_aplicar_accion`) y el fallback «ensenar falla → deambula» (L498). El docstring de `test_el_motor_mueve_con_la_movilidad_de_la_config` decía que «la config no se usa en ningún otro sitio»: era falso. Ahora dice que hay dos usos y cuál cubre cada test.
- **Test nuevo**: `test_el_fallback_de_ensenar_fallida_tambien_usa_la_movilidad`. Fuerza la rama con `elegir` devolviendo `ensenar` (que falla: no hay lenguaje activo) y `deambular` un destino fijo, y comprueba que el desplazamiento del fallback escala con `movilidad` (`PASO` con 1.0, `2·PASO` con 2.0). Sin tocar más código.
- Resto de la ronda 2: tres tests de efecto para `sim`/`gate_f1`/`gate_f2` y las citas corregidas (L864; L902-907; L1014-1015; además L860/L985 y L91-93, que apuntaban a líneas en blanco, y el pasaje de la mediana acotado a L993-1004).

## Cobertura de mutaciones

Cada test se verificó revirtiendo sólo su cableado y restaurando el fichero después (scripts temporales en `$TEMP`, no quedan en el repo):

| Mutación | Test que cae | Resultado real |
|---|---|---|
| `sim.py` sin `movilidad` en `_aplicar_accion` (L1817) | `test_el_motor_mueve_con_la_movilidad_de_la_config` | `exit=1 -> 1 failed` |
| `sim.py` sin `movilidad` en el fallback de `ensenar` (L498) | `test_el_fallback_de_ensenar_fallida_tambien_usa_la_movilidad` | `1 failed, 1 passed` — cae sólo el del fallback; el del paso principal sigue verde |
| `gate_f1` sin pasar `movilidad`/`familias` a `medir_brazo` | `test_la_puerta_f1_mide_con_la_movilidad_y_las_familias_pedidas` | `exit=1 -> 1 failed` |
| `gate_f2` sin pasar `movilidad`/`familias` a `medir_semilla` | `test_la_puerta_f2_mide_con_el_censo_pedido` | `exit=1 -> 1 failed` |

Las dos mutaciones que ya caían en la ronda 1 siguen cubiertas por `test_la_movilidad_escala_el_paso_sin_tocar_el_genoma` y `test_las_familias_comparten_zona_y_el_default_no_cambia`. `test_las_puertas_aceptan_censo_movilidad_y_familias` se mantiene como contrato de validación y publicación.

## Criterios de aceptación

1. **Metadatos verificados** — `uv run pytest tests/test_paper_page_french.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita -q`: título L11-12, autoras L14/L18, año/revista/páginas L130, DOI L7; `metadata_verificados` con los cuatro en `true`.
2. **N=12 como escenario de grupo pequeño** — `test_el_veredicto_no_presenta_doce_como_universal`.
3. **Sensibilidad sobre N (8/12/15/25/50), movilidad y composición familiar en las puertas** — `report sensibilidad` (+ `--movilidades`, `--familias`) y los cuatro tests de efecto de la tabla de mutaciones, más `test_la_sensibilidad_barre_las_tres_axis_y_publica_estabilidad` y `test_el_cli_publica_la_tabla_de_sensibilidad_y_es_reproducible`.
4. **Si no encaja: PDF a `descartados/`** — no aplica: veredicto `encaja_parcial`, `status == "descargado"`.
5. **Veredicto en `vault/` y manifiesto** — `vault/01_PROYECTO/veredicto-page-french-2020.md` y `docs/papers/manifest.json` (`veredicto_grupo`), con las citas corregidas.
6. **`pytest -q` verde y `harness gate` success=true** — salidas abajo.

## Evidencia

```
$ uv run pytest -q
........................................................................ [ 98%]
..............                                                           [100%]
1224 passed, 15 skipped in 595.19s (0:09:55)
```

```
$ uv run pytest tests/test_paper_page_french.py -q
.............                                                            [100%]
13 passed in 6.12s
```

```
$ uv run ruff check tribal tests agents
All checks passed!

$ uv run ruff format --check tribal tests
112 files already formatted

$ uv run mypy tribal
Success: no issues found in 55 source files
```

```
$ uv run python -m agents --json run harness gate
{
  "success": true,
  "agent": "harness",
  "action": "gate",
  "message": "ENTORNO LISTO — se puede trabajar.",
  "data": {
```

```
$ uv run python $env:TEMP/mutar_fallback.py
1 failed, 1 passed in 0.62s
['FAILED tests/test_paper_page_french.py::test_el_fallback_de_ensenar_fallida_tambien_usa_la_movilidad']
```

## Qué falta

- El barrido de la sensibilidad sigue usando 2000 ticks de F1 y 1000 de F2 con 10 semillas, no el barrido oficial (10 × 8000); subirlo es un flag.
- `report gate-f1` sigue sin exponer `--reparto` en el CLI aunque `medir_barrido` lo acepta (hueco previo de PAPER-008).
- El veredicto incómodo (F1 sólo pasa con N=12 a este presupuesto) queda abierto: la nota del veredicto propone repetirlo a 8000 ticks antes de tocar umbral o motor.
- No he tocado `harness/featureslist.json` ni `harness/progress/` (los modifica el agente `harness`), ni `agents/board.py`, `tribal-board.cmd` ni `opencode.json`. No he commiteado.
