# implementer · F2-HTTP

- **Fecha:** 2026-11-29
- **Veredicto:** ok

# implementer · F2-HTTP (ronda 2)

- **Fecha:** 2026-11-29
- **Veredicto:** ok

## Qué cambié

Ronda 2 sobre el rechazo del reviewer: **sin tocar producto** (salvo un README y un
comentario de test). Cierra B1 (cableado de `--fps`/`--timeout`), B2 (publicación de
`llm_cola` y `kpi`) y la honestidad del texto.

- `tests/test_f2_http.py` — dos tests nuevos: `test_la_cli_cablea_fps_y_timeout_a_medir_puerta`
  (monkeypatch de `tribal.cli.medir_puerta`; captura kwargs) y
  `test_la_fila_publica_el_descarte_de_la_cola_y_el_kpi`. Imports nuevos: `pytest`, `main`.
- `tests/test_puerta_f2.py` — solo el comentario de `test_gate_f2_sincrono_es_determinista`
  corregido (decía que sin el `pop` era «imposible» pasar; es falso). La aserción no cambia.
- `README.md` §7.1 — párrafo nuevo: la corrida vigente es 3×1200 ticks, la histórica del
  14.8 % es 1×3000 y la puerta por defecto es 5×3000; el salto no se atribuye solo a la fórmula.

## Criterios de aceptación

### 1. `--fps` y `--timeout` cableados a un test (M12, y también el timeout)

`test_la_cli_cablea_fps_y_timeout_a_medir_puerta` sustituye `tribal.cli.medir_puerta` por un
doble que apunta los kwargs, invoca `main(["report","gate-f2",...])` y afirma:

- `--fps 60 --timeout 120` → `pausa_s == approx(1/60)` y `timeout == 120.0`.
- `--fps 0` → `pausa_s == 0.0` y `timeout is None`.
- `--fps -1` → exit 2 y `capturado == {}` (no se llega a medir).

Demostrado con la salida literal de las mutaciones M12 y M13 (§Mutaciones).

### 2. Descarte y KPI pineados (M9, M10, M11)

`test_la_fila_publica_el_descarte_de_la_cola_y_el_kpi`, sobre
`medir_puerta((1,), ticks=300, llm="script")`:

- `a_json()["llm_cola"]` existe y su conjunto de claves es **exactamente**
  `{enviadas, aplicadas, descartadas, fallos, corregidas, en_vuelo}`, todas `int`.
- `a_json()["kpi"]` existe con `hitos` (dict), `pct_fuera_seed` y `pct_emergentes` (float),
  `umbral == 50.0` y `veredicto` (bool).
- con `llm="off"`: `llm_cola == {}` y `llm_latencia_ms == {}`; `kpi` sigue publicado.

**Desviación del brief, a la vista:** el brief pedía «con `llm="off"`, ambos (`llm_cola` y
`kpi`) son `{}``. El producto no hace eso y no lo he cambiado: `kpi` se calcula sobre el grafo
(`evaluar_grafo(simulacion.grafo, era)`), no sobre el modelo, así que con `llm="off"` sigue
trayendo las 9 claves de `KPI.a_json`. El {} de verdad es la cola (`llm_cola` y
`llm_latencia_ms`, ambos `None`→`{}` sin cola). El test afirma el comportamiento real y el de
la cola; el reviewer pedía (`B2`) `{}` solo para `llm_cola`.

### 3. Honestidad del texto

- README §7.1, párrafo «No son comparables por duración»: 3×1200 vigente vs 1×3000 histórica
  vs 5×3000 de la puerta por defecto; el salto 14.8 → 23-28 % no se atribuye solo a la
  fórmula (cambian duración, semillas y resolver asíncrono).
- El comentario del `pop` ahora dice: es reloj de pared, no garantía de determinismo; con
  `script` síncrono coinciden por redondeo, no por contrato.

## Evidencia

### Lint / typecheck

```
$ uv run ruff check tribal/ tests/
All checks passed!
$ uv run ruff format --check tribal/ tests/
134 files already formatted
$ uv run mypy tribal/ tests/ tools/
Success: no issues found in 137 source files
```

### Invariantes + tests de la feature

```
$ uv run pytest -q tests/test_divergencia.py tests/test_final.py tests/test_cli_run.py tests/test_kpi.py tests/test_f2_http.py tests/test_puerta_f2.py
........................................................................ [100%]
72 passed in 213.14s (0:03:33)
```

### Suite completa

```
$ uv run pytest -q
........................................................................ [ 88%]
..........s.ssssssssssss..s............................................. [ 93%]
........................................................................ [ 98%]
......................                                                   [100%]
1448 passed, 15 skipped in 623.32s (0:10:23)
```

(1446 → 1448: los dos tests nuevos.)

### init.sh

```
$ & 'C:\Program Files\Git\bin\bash.exe' ./init.sh
━━ init.sh · arnés de Tribal ━━

Entorno
  ✔ python                 ./.venv/Scripts/python.exe 3.12
  ✔ uv                     uv 0.10.7 (08ab1a344 2026-02-27)
  ✔ venv                   .venv presente

Arnés
  ✔ AGENTS.md              presente
  ✔ featureslist.json      presente
  ✔ current.md             presente
  ✔ history.md             presente
  ✔ subagentes             lider, implementer, reviewer, explorer

Backlog
  ✔ featureslist           96 features · 12 pending · 1 in_progress · 70 done · 5 blocked · 8 discarded
  ✔ siguiente tarea        F2-HTTP — Puerta F2 con el modelo real y cifra vigente [in_progress]

Proyecto
  ✔ paquete                tribal/ presente (project.yml)
  ✔ pyproject              presente
  ✔ tests                  69 ficheros de test

Verificación
  ✔ pytest                 792 passed in 541.88s (0:09:01)

━━ ENTORNO LISTO ━━  0 aviso(s)
```

(La salida original trae códigos ANSI de color; aquí van limpios. `init.sh` corre
`pytest tests/ -q --no-header`: 792 vs 1448 de `uv run pytest` es la diferencia de
recogida, ya documentada en el informe anterior.)

### Mutaciones (las 4 del reviewer + las 7 que ya caían)

Script: `%TEMP%\opencode\mutaciones_f2_ronda2.py` (aplica el parche, corre solo el test que
lo cubre con `-x`, restaura el original y verifica que el patrón aparece una sola vez).

```
M1 hitos + primer umbral OR (no AND): CAE (bien) -> 1 failed in 0.45s
M2 sin _muestras_ms.append: CAE (bien) -> 1 failed in 0.53s
M3 _crear_cola ignora el timeout: CAE (bien) -> 1 failed in 0.45s
M4 sin time.sleep en el bucle headless: CAE (bien) -> 1 failed in 0.50s
M5 hueco de latencia None -> 0.0: CAE (bien) -> 1 failed in 0.48s
M6 evaluar con grafo vacio: CAE (bien) -> 1 failed in 0.83s
M7 %emerg fuera de la tabla de texto: CAE (bien) -> 1 failed in 1.00s
M9 a_json sin llm_cola: CAE (bien) -> 1 failed in 0.99s
M10 a_json sin kpi: CAE (bien) -> 1 failed in 0.99s
M11 _fila esconde la cola (llm_cola={}): CAE (bien) -> 1 failed in 1.00s
M12 pausa_s fija en 0.0: CAE (bien) -> 1 failed in 0.50s
M13 la CLI ignora args.timeout: CAE (bien) -> 1 failed in 0.47s

mutaciones que sobreviven o abortan: 0/12
```

M9-M13 reproducen los bloqueantes B1/B2 **con los nombres del reviewer** en lo posible:
M9 quitar `llm_cola` de `a_json`; M10 quitar `kpi`; M11 `llm_cola={}` en `_fila`;
M12 `pausa_s = 0.0` fijo; M13 `timeout=None` en la llamada de `cli.py` (el «ignorar
args.timeout» del brief, que el reviewer cubre como parte de B1).

### Diff de lo tocado en esta ronda

```
$ Select-String -Path README.md -Pattern 'No son comparables'
README.md:319:**No son comparables por duración.** Esta corrida es **3 semillas × 1200 ticks**;
```

## Qué falta

- **`kpi` con `llm="off"` no es `{}`** (ver §2): el brief lo asumía, el producto hace lo
  contrario y es lo correcto — el KPI es del grafo. Si el líder quería `{}` también ahí, eso
  es un cambio de producto que no estaba en el alcance de esta ronda.
- Nada más: producto intacto salvo el `README.md` y el comentario del test.
