# implementer · EMERGENCIA-MEDIDA

- **Fecha:** 2026-12-01
- **Veredicto:** ok

# implementer · EMERGENCIA-MEDIDA (ronda 2)

- **Fecha:** 2026-12-01
- **Veredicto:** ok

## Qué cambié

- `tribal/culture/emergencia.py`:
  - `retencion` ya no cuenta portadores de todo el que está vivo. Solo mira los
    nodos con `HABILIDAD_POR_NODO`; publica `nodos_con_habilidad`,
    `portadores_verificables`, `con_portador_verificable`,
    `pct_retenidos_verificable` (n/a si no hay ninguno) y, aparte,
    `sin_habilidad: {nodos, pct_retenidos: null, motivo: "sin HABILIDAD_POR_NODO"}`.
    Añade `nota_retencion` (el 100 % de `pct_retenidos` es por construcción) y
    `motivo_sin_habilidad` cuando la corrida no descubre ningún nodo con habilidad.
  - `_con_portador_desde_poblacion` recibe la habilidad y solo devuelve `True`
    si algún vivo la sabe: sin rama «sin habilidad = población entera».
  - `huella(informe)`: SHA-256 de `json.dumps(sort_keys, separators fijos)`
    excluyendo `db` y `huella`. Misma partida en rutas distintas → misma huella.
- `tribal/cli.py`: `_report_emergencia` y `_report_emergencia_db` añaden
  `huella` al JSON; `_texto_emergencia` publica retención verificable, nodos sin
  habilidad, `limite` y la huella.
- `tests/test_emergencia.py`: retención con 2 nodos con habilidad (1 con
  portador, 1 sin) y 1 sin habilidad; n/a cuando no hay nodos con habilidad;
  huella independiente de la ruta; dos corridas de `report emergencia` byte a
  byte. 8 tests.
- `vault/01_PROYECTO/kpi-emergencia.md` §2, §5 y §10 y `README.md`: cifras
  nuevas, el 100 % etiquetado como trivial, SHA reproducido y `huella`.

No cambié KPI, defaults, RNG de la simulación ni la novedad (z 0.4391 sigue como
«no se separa del azar»). El efecto sigue `n/a`/asociación con `causal:false`.

## Criterios de aceptación

1. **Retención separada.** `uv run python -m tribal report emergencia --seed 42
   --ticks 1200 --llm off --json` → `nodos_con_habilidad: 0`,
   `portadores_verificables: 0`, `con_portador_verificable: 0`,
   `pct_retenidos_verificable: null`, `sin_habilidad.nodos: 28` con
   `motivo: "sin HABILIDAD_POR_NODO"`, `pct_retenidos: 100.0` junto a
   `nota_retencion` que lo declara trivial.
2. **Retención verificable con nodos reales.** `--crisis`: 33 nodos,
   `nodos_con_habilidad: 5`, `portadores_verificables: 5`,
   `con_portador_verificable: 5`, `pct_retenidos_verificable: 100.0` (medido
   sobre 5), 28 sin habilidad no medibles.
3. **SHA reproducible.** Dos corridas consecutivas del comando de §10: 3152
   bytes y `5D0C6041E2B0663C7BB2E76E5B367D9FDBB665FB6C2646DA55A8B5B13D04B278`,
   iguales; `huella` = `FBADDB75DEBF3E41365923D64A42C856A5065734C044AA5BA679AE32C15CBDE4`.
4. **Mutaciones que caen** (aplicadas y revertidas sobre el árbol):
   - `_con_portador_desde_poblacion` → `return True`:
     `test_retencion_separa_nodos_con_y_sin_habilidad` falla (1 failed, 7 passed).
   - `pct_retenidos_verificable` fijo a `100.0`: fallan los dos tests de
     retención (2 failed, 6 passed).
   - `CLAVES_VOLATILES = frozenset()`: fallan
     `test_huella_cubre_solo_contenido_estable` y el de reproducibilidad
     (2 failed, 6 passed).
   - Restaurado: `8 passed`.
5. **Tests exigidos.** `uv run pytest tests/test_emergencia.py
   tests/test_cli_run.py tests/test_divergencia.py tests/test_final.py -q` →
   `48 passed in 186.18s`.

## Evidencia

`uv run ruff check tribal/ tests/ agents/ tools/`

```
All checks passed!
```

`uv run ruff format --check tribal/ tests/ tools/`

```
147 files already formatted
```

`uv run mypy tribal/ tests/ tools/`

```
Success: no issues found in 147 source files
```

`uv run pytest` (suite completa; `make` no existe en este PowerShell, es el
mismo comando que el target `test`):

```
1502 passed, 15 skipped in 709.42s (0:11:49)
```

`uv run python -m agents --json run harness gate` (equivale a `./init.sh`; el
`bash` de este Windows es el stub de WSL y no arranca):

```
exit 0 · success true · warnings [] · needs []
pytest: "846 passed in 631.88s (0:10:31)"
```

Dos corridas de `report emergencia --seed 42 --ticks 1200 --llm off --json`:

```
3152 5D0C6041E2B0663C7BB2E76E5B367D9FDBB665FB6C2646DA55A8B5B13D04B278
3152 5D0C6041E2B0663C7BB2E76E5B367D9FDBB665FB6C2646DA55A8B5B13D04B278
iguales True   huella FBADDB75DEBF3E41365923D64A42C856A5065734C044AA5BA679AE32C15CBDE4
```

`report emergencia` (texto, corrida base):

```
retencion: 28/28 vivos (100.0%, trivial), vida media 1067.1
retencion verificable: 0/0 con portador real, n/a; 28 nodos sin HABILIDAD_POR_NODO (no medibles)
```

Escenario de la mutación que sobrevivió, ahora cubierto: 2 nodos con habilidad
(1 con portador, 1 sin) → `con_portador_verificable: 1`,
`pct_retenidos_verificable: 50.0`; con `return True` daría 2/100.0 y el test cae.

## Qué falta

- La corrida base sigue sin descubrir nodos de `HABILIDAD_POR_NODO`: la
  retención medible solo aparece con `--crisis`. No es un defecto de la
  medición (ahora se publica `n/a` en vez de un 100 %), pero limita la lectura
  de la corrida base.
- El efecto conductual sigue siendo asociación sin contrafactual; la ablación
  por nodo no existe y no se ha tocado.
- `pct_retenidos`, `vida_media` y el 100 % de la corrida base se conservan en el
  informe porque describen los nodos totales, pero llevan `nota_retencion`
  declarándolos triviales; si el reviewer prefiere retirarlos del todo, es un
  cambio de una línea.
