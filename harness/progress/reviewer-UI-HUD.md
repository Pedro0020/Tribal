# reviewer · UI-HUD

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

## Criterios

1. **HUD con tick, pob, energia, sed, est, nodos y era — CUMPLIDO.** Ejecutado:
   `texto_hud(m, nodos=3, era="la tribu aprendio el fuego")` devuelve
   `tick 7  pob 4  energia 90  sed 9  est otono  nodos 3  era la tribu aprendio el fuego`.
2. **Ayuda `ESC salir` abajo — CUMPLIDO.** `AYUDA_TECLAS == "ESC salir"`; frame
   renderizado (558 px de alto) con 252 px no-fondo en la franja inferior: la
   línea se pinta sobre el mapa.
3. **Sin era ni individuos — CUMPLIDO.** `texto_hud` con 0 individuos y sin era:
   `energia n/a  sed n/a  nodos —  era —`, sin `None`; `dibujar_frame` no revienta.
4. **No cambia la simulación — CUMPLIDO.** `json.dumps(resumen(), sort_keys=True)`
   idéntico antes/después de `dibujar_frame` sobre una `Simulacion` con 30 ticks;
   `era_texto` es propiedad sin setter (`AttributeError` al asignar); `render.py`
   no tiene ninguna asignación a `mundo.*`; `grafo.contar()` cuenta sin mutar.
   No es un "no-op por construcción": se mide el resumen real alrededor del render.
5. **Tests de texto, vacíos y resumen — CUMPLIDO.** Tres tests nuevos; mutaciones
   comprobadas una a una y todas hacen caer su test: guardia `era or '—'` (cae
   el vacío), `if mundo.estacion` (cae el vacío), `if vivos` (cae el vacío),
   quitada la pintura de la ayuda (cae el de nodos/ayuda). `render.py` restaurado
   byte a byte tras mutar.
6. **Suite y gate verdes — CUMPLIDO.** `harness gate`: exit 0, `warnings: []`,
   `needs: []`, pytest `878 passed in 571.10s`. Suite completa
   (`uv run pytest -q`, agents/tests incluidos): `1562 passed, 1 skipped in
   666.80s`. `test_render.py` + `test_motor.py`: 21 passed; importar
   `tribal.sim`/`tribal.core` deja `pygame` fuera de `sys.modules`. ruff
   `All checks passed!`, format `147 files already formatted`, mypy `Success`.
   `git status --short` solo toca los 4 ficheros del cambio (+ informe del
   implementer); sin `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni
   `tribu.db`.

## Certeza
Certeza: 0.9

Ejecuté el gate y la suite en esta sesión, verifiqué A–D con un script propio y
muté cada guardia nueva por separado. Lo único que me haría bajarla: que la
suite completa (agents/tests incluidos) fallara por algo ajeno, o que `nodos=0`
se pintara como `—` en el futuro (hoy sale `nodos 0`, verificado a mano).

## Bloqueantes
Ninguno.

## No bloqueante

- No hay test para `nodos=0`: la guardia `nodos if nodos is not None else '—'`
  es correcta (verificado: `nodos 0`), pero una regresión a `nodos or '—'` no
  la cazaría ningún test. Añadir una línea al test del vacío lo cierra.
- La estación se omite cuando es `None` (criterio pedía "estación"); no imprime
  `None` y el test sin estación lo cubre.
- La era puede llegar a 240 caracteres y no se trunca: pygame recorta lo que
  sale de la ventana; `nodos` va antes y no se pierde.
- `secrets scan` sale con exit 1 por fixtures de `agents/tests/` (claves de
  mentira en tests del propio agente), preexistentes y fuera de este diff.
