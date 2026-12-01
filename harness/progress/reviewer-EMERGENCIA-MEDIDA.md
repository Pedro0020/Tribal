# reviewer · EMERGENCIA-MEDIDA

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · EMERGENCIA-MEDIDA (ronda 2)

## Criterios
1. Retención — cumplido. Base (42/1200, `--llm off`): `nodos_con_habilidad 0`, `portadores_verificables 0`, `con_portador_verificable 0`, `pct_retenidos_verificable null`, `sin_habilidad {nodos:28, motivo:"sin HABILIDAD_POR_NODO"}`, `nota_retencion` declara trivial el 100 %. `--crisis`: 33 nodos, `nodos_con_habilidad 5`, `portadores_verificables 5`, `con_portador_verificable 5` → 100.0 sobre 5. README (1128-1135) y vault §5 (149-162) etiquetan el 100 % base como trivial y el verificable como `n/a`.
2. Mutación — cumplido. `_con_portador_desde_poblacion → return True` aplicado y revertido: `1 failed, 7 passed` (`assert 2 == 1`, test_emergencia.py:100). Restaurado: `13 passed`.
3. SHA — cumplido. Dos corridas por subprocess: 3152/3152 bytes, `5D0C6041E2B0663C7BB2E76E5B367D9FDBB665FB6C2646DA55A8B5B13D04B278` idéntico; README:1139 y vault §10:250-251 tienen ese hash; los viejos (`E54B403F…`, `0045C017…`) solo quedan en el informe anterior.
4. Novedad/efecto — cumplido. z 0.4391, pct_nulos_superados 45.0, 28 nodos; efecto base `n/a` con `motivo`; crisis `tipo:"asociacion"`, `causal:false`, `atribucion` sin contrafactual.
5. `run --json` — cumplido. `tests/test_cli_run.py` + `test_emergencia.py` → 13 passed.
6. Suite/gate/calidad — cumplido. `harness gate`: `success true`, `846 passed in 634.57s`; ruff check/format OK; mypy `Success: no issues found in 147 source files`.
7. Alcance — cumplido. `git status --short` sin `agents/board.py`, `tribal-board.cmd`, `opencode.json`, `tribu.db`.

## Certeza
Certeza: 0.85
Verificado ejecutando: n/a real en base, 5/5 con portador en crisis, mutación que ahora cae, SHA reproducido bit a bit y gate verde. Bajaría si la retención de `--crisis` (5/5) resultara también por construcción con otra semilla.

## Bloqueantes
(vacío)

## No bloqueante
- Vault §5 línea 56 titula la dimensión «Sí, medida» apoyándose en `--crisis`; el texto de §5 sí matiza que la base es trivial. Aceptable.
- El 5/5 de `--crisis` sigue siendo 100 %; conviene otra semilla para ver un valor no extremo.
