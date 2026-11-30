# implementer · RAMAS-E2E

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# implementer · RAMAS-E2E · ronda 2

- **Fecha:** 2026-11-30
- **Veredicto:** ok

## Qué cambié

- `README.md` §Ramas derivadas: la causa (3) ya no dice «fundar solo en tick
  101»; dice que el censo de pares que fundan es fijo (5 en el grafo del tick
  101) y que el guion solo llega a proponer dos: tick 101 y tick 301. El
  escenario publica los dos clústeres.
- `vault/01_PROYECTO/arquitectura.md` §9.6: misma corrección, y nota nueva
  «Golden frágil, conocido» (márgenes 0.241-0.249, <0.01 de `UMBRAL`; no se
  arregla moviendo el umbral).
- `tests/test_puerta_f2.py:257-269`: docstring del test actualizado (dos
  clústeres, tres pares que nunca se proponen) + el aviso de golden frágil. No
  se tocó ninguna aserción.

## Criterios de aceptación

1. **Dos clústeres descritos (101 y 301)** — `README.md:1168-1180` y
   `vault/01_PROYECTO/arquitectura.md:1000-1020`, cotejados con
   `tests/test_puerta_f2.py::test_backend_diverso_funda_un_cluster_en_partida_real`
   → `1 passed, 12 deselected in 2.70s`.
2. **Fragilidad anotada en §9.6 y en el test** — §9.6:1016 y docstring:265.
3. **Solo texto/comentarios** — `git diff --stat` (abajo) + `ruff` en verde.

## Evidencia

```
$ uv run ruff format --check tests/test_puerta_f2.py
1 file already formatted
$ uv run ruff check tests/test_puerta_f2.py
All checks passed!
$ uv run pytest tests/test_puerta_f2.py -k funda_un_cluster_en_partida_real -q
.                                                                        [100%]
1 passed, 12 deselected in 2.70s
```

```
$ git diff --stat
 README.md                         | 27 ++++++++++++++++++++-
 harness/featureslist.json         |  6 +++--
 harness/progress/current.md       | 22 ++++++++---------
 tests/test_puerta_f2.py           | 48 ++++++++++++++++++++++++++++++++++++
 tribal/gate_f2.py                 | 51 +++++++++++++++++++++++++++++++++++----
 vault/01_PROYECTO/arquitectura.md | 35 +++++++++++++++++++++++++++
 6 files changed, 169 insertions(+), 20 deletions(-)
```

El diff es contra `HEAD` e incluye la ronda 1, que sigue sin commitear. En esta
ronda no escribí ni una línea de lógica: `tribal/gate_f2.py`,
`harness/featureslist.json` y `harness/progress/current.md` no los he tocado;
en `tests/test_puerta_f2.py` la única escritura es el docstring (líneas
257-269), y las tres aserciones del test siguen intactas.

## Qué falta

- Nada mío: commitea el líder, tras el reviewer. Sin cambios de comportamiento,
  no hace falta suite completa; la corrida autoritativa es del reviewer.
