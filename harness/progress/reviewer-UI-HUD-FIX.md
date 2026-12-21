# reviewer · UI-HUD-FIX

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

# reviewer · UI-HUD-FIX

- **Fecha:** 2026-12-21
- **Veredicto:** aprobado

## Criterios

1. **sin LLM el campo era no se muestra (ni el guion)** — CUMPLIDO.
   `render.texto_hud(mundo, nodos=3, era='')` → `tick 0  pob 12  energia 91  sed 6  nodos 3`
   (sin `era` ni `—`); ídem con `era=None`. `Simulacion.era_texto` devuelve `""` sin LLM.
   Tests: `test_hud_omite_era_vacia_y_muestra_la_llena` y
   `test_hud_sin_era_ni_individuos_no_muestra_none` (`assert "era" not in texto`).
2. **la barra de ayuda no tapa ningun pixel de la ultima fila del mapa** — CUMPLIDO.
   `banda_ayuda(mundo)` = `Rect(0, 558, 960, 14)`; el mapa ocupa y 14..558; sin
   intersección y dentro del lienzo (960×572). `test_banda_de_ayuda_queda_fuera_del_mapa`
   comprueba además que ningún píxel de la última fila del mapa (y 542..558) es
   `COLOR_HUD`. Captura propia (seed 7, 960×572,
   `C:\Users\pedro\AppData\Local\Temp\reviewer-ui-hud-fix.png`): última fila completa,
   barra de ayuda en su banda oscura inferior, HUD superior sin `era` ni `est`.
   Los sprites/props de la última fila se anclan dentro del tile (suelo en y=558
   exclusive), no los recorta la banda.
3. **la estacion solo aparece cuando esta activa** — CUMPLIDO.
   `test_hud_muestra_estacion_solo_cuando_esta_activa`: con `estacion=None` no sale
   `est `; con `"otono"` sale `est otono`. Rama `if mundo.estacion:` intacta.
4. **test: con era vacia el texto del HUD no contiene 'era' y la barra inferior queda fuera del area del mapa** —
   CUMPLIDO. `test_hud_omite_era_vacia_y_muestra_la_llena` (era vacía/None → sin `era`)
   y `test_banda_de_ayuda_queda_fuera_del_mapa` (banda fuera del mapa + píxeles).
   `uv run pytest tests/test_render.py -q` → `41 passed in 5.78s`.

## Corridas autoritativas

- `uv run pytest -q` → `1598 passed, 1 skipped in 676.49s (0:11:16)` (tests/ + agents/tests/).
- `uv run python -m agents --json run harness gate` → `success=true`,
  `"ENTORNO LISTO — se puede trabajar."`, check `pytest`: `914 passed in 582.89s`
  (init.sh ejecuta `pytest tests/`), 0 errores, 0 warnings.
- `uv run ruff check tribal/ui/render.py tests/test_render.py` → All checks passed!
- `uv run mypy tribal` → Success: no issues found in 69 source files.
- `uv run python -m agents --json run secrets scan` → hallazgos solo en fixtures
  preexistentes `agents/tests/test_secrets_agent.py`; nada en los ficheros del diff.

## Mutaciones (cada guardia por separado)

- Barra dentro del mapa (`_dibujar_hud` sobre la última fila, y 556..572):
  **muere** `test_banda_de_ayuda_queda_fuera_del_mapa` (píxel `COLOR_HUD` en la última
  fila). 1 failed, 40 passed.
- Volver a `era or '—'`: **mueren** `test_hud_omite_era_vacia_y_muestra_la_llena` y
  `test_hud_sin_era_ni_individuos_no_muestra_none`. 2 failed, 39 passed.
- Estación siempre visible (`est {mundo.estacion or '—'}`): **muere**
  `test_hud_muestra_estacion_solo_cuando_esta_activa` (`assert 'est ' not in ...`).
  1 failed, 40 passed.
- `render.py` restaurado byte a byte tras las mutaciones (hash verificado).

## Alcance y arquitectura

Diff acotado a `tribal/ui/render.py` (+24/−14 aprox.), `tests/test_render.py` y
`README.md`; `harness/` solo lo tocó el agente `harness`. Sin refactors ni
reformateos ajenos. `escala_que_cabe` intacto y coherente: `app.bucle` usa
`tamano_ventana` (960×572) y `test_el_bucle_pasa_el_frame_por_para_pantalla`
verifica divisor 2 contra el alto nuevo. Los tests de features anteriores
(`test_hud_cuenta_nodos_era_y_pinta_la_ayuda`, los de arte/legibilidad) siguen
intactos salvo la expectativa de tamaño 558→572 y el cambio de `era —` a
`era` ausente, ambos exigidos por los criterios nuevos.

## Certeza

Certeza: 0.92

Confío porque la suite completa y el gate están en verde en esta sesión, las tres
mutaciones pedidas tumban test, la captura propia confirma que la última fila no
se tapa y que el HUD no tiene campos muertos. Bajaría si se exigiera cobertura
del nuevo `banda_ayuda` en `coverage_report` (no lo ejecuté, ~21 min) o si el
proyecto usara alturas de mapa distintas a 60×34 (no hay test paramétrico para
otras dimensiones de `Mundo`).

## Bloqueantes

Ninguno.

## No bloqueante

- `test_la_ventana_no_excede_la_pantalla` sigue usando literales `(960, 558)` en
  `escala_que_cabe`; la coherencia con el alto nuevo la cubre
  `test_el_bucle_pasa_el_frame_por_para_pantalla`. Actualizar el literal a 572
  evitaría confusión, pero no invalida la feature.
- Docstring de `dibujar_frame` (líneas 318-319) aún dice «sin ellos el HUD
  muestra `—`»; para `era` ya no es cierto. Cosmético.
