# reviewer · ART-CAMPO

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · ART-CAMPO — aprobado

## Criterios

1. **Tileset 4×4 por N/S/E/O, determinista** — CUMPLIDO. Verificado a máquina contra los 7 `docs/art/raw/tilesets/*.json`: para cada tile, la máscara de esquinas `upper` (`bit0=SE, bit1=SW, bit2=NE, bit3=NW`) coincide con el `N` de `wang_N` en los 7 ficheros (0 discrepancias) y `bounding_box`/16 reproduce `_TILE_WANG` **celda a celda** ("cellmap_matches=True" en 7/7). Además, la hoja real del kit `kit-16px/tilesets/agua-hierba.png` (64×64) respeta ese mismo orden: `wang_0` = 256/256 píxeles de agua, `wang_15` = 256/256 de hierba, y la fracción de hierba crece monótona con el número de esquinas `upper` (upper=1 ≈55, 2 ≈115, 3 ≈181, 4 =256). El índice no es inventado.
2. **Bosque con `acacia` determinista** — CUMPLIDO. `(x*31+y*17)%3==0` sin azar; `test_bosque_dibuja_acacia_determinista_y_cae_al_arbol` compara dos `pygame.image.tobytes` y son idénticos, y la mutación M6 (sustituir el módulo por `_azar.random()`) hace caer el test.
3. **Fallback si falta tileset o prop** — CUMPLIDO. `test_sin_kit_cae_al_procedural_sin_reventar` (KIT inexistente, cubre `_cargar`, `tile_wang` y `_tile_vecino`) y el test de bosque con `assets.prop → None`; ambos pasan sin excepción.
4. **Test de 4 máscaras → 4 celdas + fallback** — CUMPLIDO. `test_mascara_wang_elige_el_tile_por_los_vecinos`: máscaras 0/4/5/15 → `(2,1)/(2,0)/(3,2)/(0,3)`, y sobre un mundo real `_wang` da `("agua-hierba",0)`, `10` y `5`.
5. **Suite y gate verdes** — CUMPLIDO, ejecutado en esta sesión: `harness gate` → `success=true`, `pytest: 871 passed in 735.28s`. El rojo que reporta el implementer (`test_config_sync`, README 0.1.88 vs pyproject 0.1.89) **ya no existe**: el árbol tiene `version = "0.1.91"` y `# tribal 0.1.91`, y `tests/test_config_sync.py` pasa (35 passed junto a render/motor/embeddings).

## Mutaciones (cada guardia nueva por separado)

```
M1 sin try en _cargar          → CAE (1 failed)
M2 bits 0/1 de _mascara cruzados → CAE (1 failed)
M3 _wang compara == inferior    → CAE (1 failed)
M4 sin fallback de prop         → CAE (1 failed, 1 error)
M5 sin fallback de tile_wang    → CAE (1 failed)
M6 bosque con azar              → CAE (1 failed)
```

## Alcance y trampas

- `git status --short`: solo `tests/test_render.py`, `tribal/ui/assets.py`, `tribal/ui/render.py` (más los `agents/rag_*` de RAG-WINDOWS-PATHS, otro ticket). Sin `docs/art/`, sin `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni `tribu.db`.
- `TILE_PX` intacto; `modelos.py` sin tocar; `_TILE` (base del kit) sin cambios.
- `ruff check` + `mypy`: limpios (149 ficheros).

## Certeza
Certeza: 0.92
Verifiqué el orden Wang contra los JSON **y** contra los píxeles de la hoja que se carga en runtime, y las seis mutaciones caen por su propio test. Bajaría si el juicio fuera visual: el reparto de colores se midió por conteo de píxeles, no mirando un frame.

## Bloqueantes
(vacío)

## No bloqueante
- El informe del implementer declara el gate en rojo; está desfasado (el desajuste de versión se arregló en el árbol). No invalida la evidencia, pero conviene que re-reporte sobre el estado actual.
- `_wang` usa la hoja `agua-hierba` para todo lo que no es `BOSQUE`; hoy es exhaustivo porque `TipoTile` solo tiene HIERBA/AGUA/BOSQUE. Si se añade un cuarto terreno, esta rama lo pintará como hierba.
- `_dibujar_bosque` se ejecuta antes de `_tinte_estacion`, así que los árboles también reciben el tinte: intencionado o no, no rompe ningún criterio.
