# explorer · WORLD-RESUME

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# WORLD-RESUME — mapa (explorer, 2026-12-01)

## Respuesta
- `tribal run` sin `--db` y **sin** `--headless` asigna `args.db = data/world.db` (cli.py:1208-1211). Si el fichero existe sin `--fresh`/`--resume`, imprime a **stderr** `error: la base data/world.db ya existe; usa --fresh para empezar de cero o --resume para continuarla` y hace `return 2` (1240-1246). **No es mudo**: el print existe; se percibe mudo solo si el lanzador no tiene stderr (doble clic/pythonw) — no verificado.
- `--resume` con ventana ya funciona sin `--db`: el default se asigna antes del bloque `if args.resume` (1208→1212). En **headless** sí exige `--db` (1212-1215); test test_save.py:219.
- `Simulacion.reanudar` (sim.py:872-907): abre `Repositorio(db, crear=False)`, exige `estado.partida` no nulo (889-891), toma seed/config/RNG/contadores de la DB y no admite cambiarlos. `run_sim` lanza `ValueError` si `resume` sin db (2668-2671).
- Encaje con la CLI: (b) **ya está implementado** (1240-1246); (c) ya existe como `tribal world reset` (archiva o borra + crea tick 0, cli.py:1313-1362, reset.py:33-71). (a) auto-reanudar contradice el contrato explícito y rompe 2 tests (abajo).

## Dónde está
- Precedencia y exit 2: cli.py:1208-1249 (default 1208-1211; resume 1212-1228; fresh 1230-1239; existe 1240-1246; fresh sin db 1247-1249).
- Flags: cli.py:160-176. Subcomando `world`: cli.py:205-246; `_world_reset` 1313-1362; reset.py:28-74.
- Ruta por defecto: literal `Path("data")/"world.db"` en cli.py:1211 y 1322; **no** sale de paths.py (paths.py:19-27 solo define ROOT_DIR/DIRS). Relativa al CWD.
- Gitignore: `.gitignore:82: data/` → ignora data/world.db y data/save_meta.json (verificado con `git check-ignore -v`).
- `run_sim`: sim.py:2649-2689; cierre/vuelca en `Simulacion.cerrar` sim.py:909-916.

## Riesgos y sorpresas
- tests/test_save.py:203-226 fija: 2 + "ya existe" (210-211); resume suma 60+60=120 (213-217); `--resume` headless sin db → 2 + "--resume necesita --db" (219-220); db inexistente → "no existe" (222-226).
- tests/test_telemetria.py:255-262 fija: 2 + "usa --fresh para empezar de cero" y que `--fresh` reinicia telemetría.
- tests/test_final.py:36-61 corre dos veces **con `--fresh`** (no depende del error).
- tests/test_cli_run.py:95-129 son todos `--headless` sin `--db` → RAM; no cubren el default de ventana ni el exit 2.
- Ningún test espera un exit 2 **mudo**: los tres releen `capsys.readouterr().err`. Cambiar a auto-resume o quitar el texto rompe test_save y test_telemetria.
- `world db` existe con datos reales en este árbol (data/world.db, save_meta.json, _revviva.db), pero está ignorado.

## Sin verificar
- Que el lanzador de ventana (acceso directo/pythonw) descarte stderr; no ejecuté la GUI.
- Que `data/world.db` actual sea una partida reanudable válida (no abrí la DB).
- Comportamiento real de Pygame en segundo arranque; solo leí el código.
