# explorer · ART-RENDER

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# explorer · ART-RENDER — mapa del render y del kit (solo lectura)

## Respuesta

`tribal/ui/render.py` dibuja **todo por código**: no hay un solo `pygame.image.load` en `tribal/` ni en `tests/`. Los únicos productores de píxeles son funciones `@cache` (`_tile`, `_sprite`, `_sprite_cria`, `_sprite_depredador`, `_marcador_*`): ahí se inyecta el kit sin tocar la firma pública `dibujar_frame(mundo)` / `tamano_ventana(mundo)`, que es lo que usan `app.py` y los tests. El mapeo individuo→personaje **no tiene campo de rol**: solo `sexo`, `edad`/`madurez`, `genoma` (8 floats) e `id`; los roles solo existen como `Nodo` culturales en `culture/arbol.py:192-222`. El criterio «escala 16 a 32 px» choca con `TILE_PX = 8`, que es a la vez tamaño de tile y factor mundo→pantalla: o se usa `kit-8px/` o se sube `TILE_PX` (ventana 480×286 → 960×558).

## Dónde está

- `render.py:56-57` `tamano_ventana` = (ancho·TILE_PX, alto·TILE_PX+14); `:60-97` `dibujar_frame`: tiles L65-68 (`variante=(x*13+y*7+(x*y)%5)%3`), tinte L70, marcadores L72-80, individuos L82-87 (`cria = edad < madurez`), depredadores L89-93, parches L95, hud L96.
- `render.py:111-120` `_dibujar_parches`: rect 2×2, gris si ningún recurso de `parche.fuentes` tiene `cantidad>0`. `:123-134` `_dibujar_hud`: no filtra `vivo`.
- Cachés: `functools.cache` con clave = argumentos (`_tile` L137 clave `(tipo,variante)`; `_sprite` L160 / `_sprite_cria` L174 clave `(sexo)`; `_sprite_depredador` L186; `_fuente` `lru_cache(1)` L217). Arte por rol exige función nueva cacheada con el rol en la clave, no reutilizar `_sprite`.
- `app.py:16` `FPS=60`; `bucle` L19-45: `set_mode(tamano_ventana(...))` L23 sin zoom ni RESIZABLE, `step()` L36, `blit(dibujar_frame(...))` L41, `tick(60)` L43. Invocado desde `sim.py:2682-2684` (import perezoso de `tribal.ui`).
- `core/modelos.py:24-26` 60×34, `TILE_PX=8`; `:33-36` `TipoTile` HIERBA=0, AGUA=1, BOSQUE=2; `:39-42` `TipoRecurso` AGUA=0, BAYAS=1, CAZA=2; `:161-179` `Mundo.tiles: list[list[TipoTile]]`; `:127-145` `Parche` (id, tipo, x/y float, radio, `fuentes: list[int]`, migraciones); `:74-124` `Individuo` (id, `sexo: "m"|"f"`, genoma, x/y float en tiles, `vivo`, `edad`, `madurez=300`, habilidades). No hay campo `cria` ni rol.
- `core/genoma.py:57-67` `Genoma` frozen: velocidad, metabolismo, longevidad, fuerza, resistencia, inteligencia, salud, divergencia. `core/habilidades.py:19-39` ramas y `CATALOGO` (cazar, recolectar, fabricar, fuego, ensenar).
- Assets `docs/art/kit-16px/`: 4 personajes `384×48` = 8 celdas de 48×48 en orden `south, SE, E, NE, N, NW, W, SW`; **solo rotaciones idle, sin frames de animación** (`raw/chars/*/*.json`, 8 direcciones). Props: acacia/rocas/cueva/tipi 48×48, bayas/campfire/silex 32×32. Tilesets 4×`64×64` = rejilla 4×4 de 16 Wang tiles de 16 px. `kit-8px/` es lo mismo a mitad (personajes 192×24, tilesets 32×32).
- Tileset↔origen `docs/art/make_sheets.py:48-53,169-174`: `agua-hierba` ← `raw/.../agua-hierba-v2.json`, `hierba-bosque` ← `hierba-bosque.json`, `tierra-hierba` ← `tierra-hierba-verde.json`, `agua-hierba-seca` ← `agua-hierba-seca.json`. El PNG del kit no lleva JSON: esquinas solo en `raw/`, celda por `bounding_box` (x,y), **no** por `original_position`. Tiles puros: `uuuu`=(0,3) upper, `llll`=(2,1) lower.
- Tests `tests/test_render.py:19-43` (Surface, tamaño == `tamano_ventana`, ≥4 colores cada 3 px, guarda PNG) y `:46-72` (monkeypatch de `dibujar_frame`). **Ninguno compara píxeles ni colores exactos.**

## Riesgos y sorpresas

- `convert_alpha()` **falla** sin display (`cannot convert without pygame.display initialized`, probado con pygame-ce 2.5.8); `image.load` sí funciona sin display y conserva `SRCALPHA`, y `subsurface`/`transform.scale`×2 también. Cargar perezosamente dentro de `dibujar_frame`/`_tile`/`_sprite`, nunca a nivel de módulo, y `convert_alpha` en try/except.
- `tests/test_embeddings.py:105-110` lee **el fuente de `render.py`** y prohíbe las subcadenas `tribal.llm`, `IndiceRecuerdos`, `embeddings`, `recuperar_memoria`.
- `tests/test_motor.py:190-201` exige que importar `core.mundo`/`sim` no cargue `pygame`: el loader no puede colgar de `core` ni de `sim`.
- Muertos: `sim.py:1519` pone `vivo=False` pero no los saca de `mundo.individuos`; `render.py:82` los dibuja y el HUD los cuenta como población.
- `tribal/paths.py:19` `ROOT_DIR` es la forma correcta de resolver `docs/art` (no cwd).
- `tests/conftest.py` no fija `SDL_VIDEODRIVER`: solo el fixture `pygame_dummy` (`test_render.py:11-16`) pone `dummy` y reinicia display; un loader de módulo se ejecutaría fuera de ese fixture.

## Sin verificar

- No ejecuté suite ni `./init.sh`; `git status` muestra `agents/evals`, `harness/featureslist.json` y `progress/current.md` tocados por otros agentes.
- No comparé píxel a píxel el PNG del kit con el `raw/` de origen (asumo layout idéntico porque `make_sheets.py:126-129` cuantiza sin reordenar).
- No comprobé visualmente qué contiene cada celda de personaje/prop.
- No elegí el mapeo concreto rol↔individuo: no hay base en el modelo y cualquier regla para `chaman` será arbitraria.
- No probé render en X11/Wayland real ni en CI headless fuera de esta máquina.
