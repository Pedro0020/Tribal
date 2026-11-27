# reviewer · PAPER-012

- **Fecha:** 2026-11-27
- **Veredicto:** aprobado

## Criterios

1. **Metadatos verificados — cumplido.** `docs/papers/md/pugh-2016.md` L2 `published: 12 July 2016`, L3 `doi: 10.3389/frobt.2016.00040`, L5-6 título, L8 autores. `manifest.json`: `titulo/autores/anio/doi = true`, `status = "descargado"`, PDF 1 425 379 B, `veredicto_qd` presente. `vault/01_PROYECTO/veredicto-pugh-2016.md` existe y está citado por el test.

2. **Novedad estructural y efecto conductual separados, sin puntuación única — cumplido.** `resumen()` sigue publicando claves hermanas `novedad` {`distancia_min`, `aporta_estructura`, `archivo`, `estructura`} y `efecto` {`por_nodo`, `atribucion`}. grep de `score|puntuacion|puntuación|indice|índice|calidad_total|combinad|ponderad` en `tribal/culture/efecto.py` y `tests/test_paper_pugh_2016.py`: solo prosa que los niega; en `tribal/sim.py` y `tribal/cli.py` solo apariciones preexistentes ajenas (`IndiceRecuerdos`, variable local `indice`). `report culture` imprime `novedad …` y `efecto …` en líneas separadas y `--json` publica los dos objetos. `efecto.py` no cambió desde la ronda 1 (sha256 `31bc6e02…`), así que la evidencia numérica sigue válida: `utilidad_media` 1.0007–1.1197 en partida frente a `EFECTOS['raedera'].bayas = 1.25`; `utilidad` pura 1.0 / 1.2273 / 1.1042 / 1.2841 según escasez, portadores y estación. `atribucion` declara asociación sin contrafactual.

3. **Tests de incentivos muerden — cumplido (bloqueante de la ronda 1 resuelto).** `test_lo_util_no_sube_la_saliencia` ahora avanza 200 ticks y afirma `portador.saliencia == ajeno.saliencia == 0.0` (sin `top == []`).
   - Con la mutación `if efecto.bayas > 1.0: individuo.saliencia += 1.0` en el bucle de beneficios de `Simulacion.step`: **1 failed, 6 passed**, `AssertionError: assert 123.7168801030719 == 0.0` en `tests/test_paper_pugh_2016.py:178`. Solo cae el test de utilidad; los otros seis siguen verdes.
   - Revertida la mutación: **7 passed**. `tribal/sim.py` con sha256 `d86e3f16…`, idéntico al de antes de mutar, y `git diff` de solo 6 líneas (import + bloque `"efecto"`), sin residuos.

4. **Descartar el PDF si no encaja — no aplica.** Veredicto `encaja`; `docs/papers/pdf/pugh-2016.pdf` sigue en su sitio con `status: descargado`.

5. **Veredicto en `vault/` y manifiesto — cumplido.** `vault/01_PROYECTO/veredicto-pugh-2016.md` (encaja, cómo, números, límites) y `docs/papers/manifest.json::veredicto_qd` (`veredicto`, `motivo`, `como_encaja`, `no_sostiene`). Cubierto por el test de metadatos.

6. **`pytest` y `harness gate` — cumplido.** `uv run python -m agents --json run harness gate` ejecutado en esta sesión, sin redirección: `success: true`, `ready: true`, `errors: 0`, check `pytest` → **645 passed in 770.68s (0:12:50)**. Además: `pytest tests/test_paper_pugh_2016.py -q` → 7 passed; `tests/test_paper_lehman_stanley.py tests/test_cli_run.py -q` → 12 passed (novedad de PAPER-011 intacta); `ruff check` → All checks passed; `ruff format --check` → 116 files already formatted; `mypy tribal/ tests/` → Success, 116 files. Determinismo: dos `report culture --json --ticks 300 --seed 7` → hash `26576147…` idéntico. `None`: sin archivo `distancia_min: None`; sin portadores `energia_media_portadores: None`; sin medida `utilidad_media: None`. (La corrida completa de 1238 tests es la que reporta el implementer; no la repetí: la puerta verde de 645 es la autoridad del arnés en esta revisión.)

## Bloqueantes

_(ninguno)_

## No bloqueante

- Con `portadores == 0`, `utilidad_media` sigue siendo un número (1.0001 medido con raedera activa y nadie que la sepa) aunque nadie reciba el efecto; el docstring dice «realmente aplicada». Sugerencia para otra feature: `None` sin portadores o reformular a «utilidad de la técnica en la partida».
- `energia_media_portadores` es por habilidad, no por nodo: `caceria_dirigida` y `turnos_de_vigilia` comparten `cazar` y repiten 67.41 con 14 portadores cada uno. `atribucion` ya avisa; conviene que el veredicto lo remarque.
- `utilidad_media` se publica dos veces en `resumen()` (clave top-level preexistente y dentro de `efecto["por_nodo"][id]`), con el mismo valor. No es un compuesto, pero duplica payload.
- `test_el_reporte_publica_los_dos_ejes_sin_indice` solo veta `puntuacion`, `indice`, `score` y `calidad_total`; `puntuacion_total`, `indice_qd`, `combinad` o `ponderad` pasarían. Ampliarlo a subcadenas.
- `docs/papers/manifest.json` guarda `path` con `\` (solo Windows), como las entradas previas: consistente con lo existente, no es de esta feature.
