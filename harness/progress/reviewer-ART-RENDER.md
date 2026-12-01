# reviewer · ART-RENDER

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · ART-RENDER (ronda 2)

## Criterios
1. **Genoma en el mapeo — cumplido.** `personaje_para` ordena edad→anciano, `temperamento(genoma)=="divergente"`→chamán, `sabe("ensenar")`→chamán, sexo. Snippet propio: divergente 0.9 → `chaman`, neutro → `recolectora`, anciano divergente → `anciano`. Test `test_render.py:184` cubre mismo sexo/edad.
2. **Mutación — cumplido.** Quité la rama del genoma: `FAILED ... tests/test_render.py:184` (`recolectora` vs `chaman`); restaurada → 5 passed.
3. **`docs/art/README.md` — cumplido.** Fila «Ventana actual» 16 px/960×558 con nota fechada 2026-12-01; `git status docs/art/` solo ese README, ningún PNG/JSON tocado.
4. **Captura — cumplido.** `docs/img/fase0-puerta.png` = 960×558 (leído de la cabecera IHDR).
5. **Puerta — cumplido.** `harness gate` full: pytest `862 passed in 674.22s`; `--quick`: `success=true`, `ready=true`, `errors=0`. `tests/` del entorno verdes; `agents/tests` cp1252 siguen fuera del gate.
6. **Árbol — cumplido.** `git status --short` sin `agents/board.py`, `tribal-board.cmd`, `opencode.json`, `tribu.db`. ruff check limpio.

## Certeza
Certeza: 0.93
Sube: muté la guardia nueva yo mismo, medí la precedencia edad>genoma, leí las dimensiones del PNG y corrí el gate completo. Baja: el resto del README de arte sigue siendo log del 2026-11-19 y §6.1 aún dice «El juego hoy usa TILE_PX = 8» pese a la nota.

## Bloqueantes
Ninguno.

## No bloqueante
- `docs/art/README.md:112` conserva «El juego hoy usa `TILE_PX = 8`»; la nota fechada lo cubre pero el texto literal sigue ahí.
- Sigue abierto de la ronda anterior: hierba plana, sin Wang y `_sprite_cria` procedural.
