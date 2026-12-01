# explorer · AUDITORIA

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Respuesta
Arranca y simula, pero **no es jugable y no usa el kit**: `render.py:2` dice «sin assets» y pinta con `pygame.draw.rect`; `app.py` solo entiende ESC. 15 tareas en 3 bloques.

Hechos medidos:
- Sprites que el modelo puede pedir: 5 (adulto m/f, cría m/f, depredador) + 3 tiles + 3 marcadores. Hay 4 personajes adultos × 8 direcciones **estáticas** (`Anciano-Idle.json`: celda 48×48, hoja 384×48 = 8 celdas; `rows` = `rotations`), 4 tilesets y 7 props.
- **No hay animación idle**: el JSON solo trae 8 rotaciones; `docs/art/README.md:158` lista las animaciones como no generadas. El bucle no animaría a nadie.
- No hay estado de dirección, aldea ni estructuras en `Individuo`/`Mundo` (`modelos.py:58-179`): el arte no tiene de dónde salir sin decidirlo.

**BLOQUE A — arte y juego** (objetivo a)
- **A1 ART-CABLEADO** (P0, sin ticket; `docs/art/README.md:344` lo marca «NO aplicado»). Falta: localizar `docs/art/kit-8px`, `convert_alpha()`, fallback procedural. Crit.: (a) frame con kit ≥95 % de píxeles en `palette.json` (el procedural no); (b) sin `docs/art`, `test_render` sigue verde; (c) no depende del CWD. Fich.: `tribal/ui/assets.py` (nuevo), `render.py`, `tests/test_render.py`. Bloquea A2–A4.
- **A2 ART-TILES**. Autotiling por esquinas reutilizando `make_sheets.py:339/346`. Crit.: AGUA tiene 1 sola componente conexa en seed 42 (calculable sobre `mundo.tiles`, sin mirar píxeles); todo píxel de mapa en paleta. Fich.: `render.py`, `tribal/ui/autotile.py` (nuevo).
- **A3 ART-PERSONAJES**. Mapping `sexo`×`edad`→4 personajes; cría sin arte (escala 0.5 pierde detalle). Crit.: 12 individuos dan ≥2 siluetas distintas; umbral de anciano como constante nueva (no existe). Fich.: `render.py`, `modelos.py`, `tests/test_render.py`.
- **A4 ART-PROPS**. Solo `bayas` mapea a `Recurso`; tipi/campfire/silex/rocas/cueva/acacia no tienen entidad en el modelo. Crit.: posiciones derivadas de seed y repetibles, o decisión de dejarlos procedurales; contar props dibujados. Fich.: `render.py`.
- **A5 DECISION-16PX**. `docs/art/README.md:362` recomienda `TILE_PX=16` y dice que no se tocó; hoy 8 (`modelos.py:28`). Crit.: decisión en `vault/01_PROYECTO/arquitectura.md`; si 16, ventana 960×558 y tests de tamaño al día. Fich.: `modelos.py`, `vault/`.
- **A6 UI-JUGABLE**. No hay pausa, velocidad, guardar/cargar por teclado ni inicio (`app.py:36-38`; HUD `render.py:112-125` = tick/pob/energía/sed/estación). Crit.: SPACE para el tick y sigue redibujando; S guarda y `--resume` lo reanuda; +/- cambia ticks/frame; test con eventos inyectados. Fich.: `app.py`, `cli.py`, `tests/test_render.py`.
- **A7 RUN-SEGUNDA-VEZ**. Default `data/world.db` (`cli.py:1208-1211`) y si existe aborta (`1240-1246`): la segunda partida no abre sin `--fresh/--resume`. Crit.: decisión + mensaje con el comando. Es decisión, no bug.

**BLOQUE B — RAG** (verificado ahora, no del informe previo)
- **B1 RAG-POSIX** (en curso en `RAG-EVAL-WINDOWS`; `rag_eval.py:82` ya normaliza, sin commitear). Crit.: 0 fuentes con `\` tras reindexar; `--file_type prompt` >0; `--source agents/` casa. Fich.: `agents/tools/rag_tool.py`, `agents/tests/test_rag_agent.py`.
- **B2 RAG-DECODE**. `rag_tool.py:666-670` se traga `UnicodeDecodeError` y deja el fichero **fuera del índice sin avisar**. Crit.: un .md cp1252 se indexa (fallback) o sale en `skipped` con motivo. Mismo fichero que B1 ⇒ serial.
- **B3 RAG-TESTS-ENC**. Los 4 rojos son de `test_rag_agent.py:400,437,447,489`: fixtures `write_text()` sin `encoding`, cp1252 ⇒ `_leer` los descarta. Crit.: `pytest agents/tests/test_rag_agent.py` verde en Windows. Fich.: ese test. Independiente de B1/B2 (mismo fichero ⇒ coordinar).
- **B4 RAG-EXTRA-FANTASMA**. `rag_tool.py:150` manda `uv sync --extra rag_multilingual`; `pyproject.toml` no tiene ese extra. Crit.: extra real o mensaje corregido, y test que compare con `pyproject`.
- **B5 GATE-SCOPE**. `init.sh:275` solo corre `pytest tests/`; CI (`ci.yml:40`) corre todo. Por eso 4 rojos de `agents/tests` no los ve nadie en Windows. Crit.: gate incluye `agents/tests` o se documenta el recorte.

**BLOQUE C — config/publicación**
- **C1 VERSION-DRIFT**. `project.yml:13` = 0.1.34 vs `pyproject.toml:3` = 0.1.86 vs badge `README.md:4`; `doctor` imprime 0.1.34. Crit.: `commit_feature` sube las tres; test compara.
- **C2 ENV-BASURA**. `.env.example:9` `PROJECT_NAME="MeshHarmes"` y DB_*/OPENAI_* de plantilla. Crit.: solo variables que el código lee.
- **C3 MAKE-WINDOWS**. `make` no existe en esta máquina y README/AGENTS lo documentan (4 veces); `init.sh` es bash sin `.ps1/.cmd`. Crit.: comandos `uv run` en README o wrapper `.cmd`; medible con `Get-Command make`.

**No merece la pena / no medible**: cablear las 8 direcciones (no hay animación; generar cuesta 1 generación/dirección, `README.md:158`); `tierra-hierba.png` y `agua-hierba-seca.png` (no hay `TipoTile.TIERRA`; usarlos exige tipo nuevo y tocar generación y telemetría); tests de píxeles exactos (brittle): usar la paleta como criterio. Assets fuera del wheel (`pyproject.toml:57` solo empaqueta `tribal`): si se distribuye, A1 necesita `package-data`; hoy `tribal run` desde el repo basta.

## Dónde está
`tribal/ui/render.py:2,56,68-84,112-125,157-166` · `tribal/ui/app.py:19,36-38` · `tribal/core/modelos.py:26-38,58-179` · `tribal/cli.py:1208-1211,1240-1246` · `agents/tools/rag_tool.py:78,150,655,682,666-670,1064,1078` · `agents/tests/test_rag_agent.py:29,321,400,437,447,489` · `init.sh:275` · `docs/art/README.md:158,344,362` · `docs/art/make_sheets.py:339,346` · `project.yml:13` · `.env.example:9` · `pyproject.toml:3,57`

## Riesgos y sorpresas
- `init.sh` verde **no** dice nada de `agents/tests` (808 chunks de test indexados, 57 ficheros; índice desfasado 11+4).
- El kit es de 16 px y el juego de 8 (`docs/art/README.md:24`): `kit-8px` es la vía, pero los personajes siguen siendo 48→24 px de celda, 3 tiles por figura.
- Un render con assets rompe el criterio actual de `test_render` solo si los colores dejan de ser ≥4 distintos (sigue pasando: no detecta que el kit no se usa).
- `agents/tests` tiene 1 skip real (`test_rag_agent.py:321`) que oculta el mensaje multilingüe en máquinas con `sentence-transformers`.

## Sin verificar
- No abrí ventana real: el arte no cableado se deduce de `render.py` completo y del tamaño de los PNG (medidos con cabecera IHDR).
- No reindexé (habría escrito `.rag-index`): 808 chunks y 9928/10379 fuentes con `\` salen de `chroma.sqlite3` en solo lectura.
- No medí el coste de cargar 15 PNG/frame; `convert_alpha` y caché lo mitigan, pero no lo cronometré.
- No comprobé por qué `deleted_chunks` daría 0 sin el artefacto de encoding: con ficheros UTF-8 el borrado sí funciona (reproducido).
