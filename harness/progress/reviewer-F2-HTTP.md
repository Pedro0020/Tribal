# reviewer · F2-HTTP

- **Fecha:** 2026-11-29
- **Veredicto:** aprobado

# reviewer · F2-HTTP (ronda 2)

Corrida autoritativa: 2026-11-29 04:39 local. `harness gate` → `success: true` (audit.jsonl, 551.6 s,
`792 passed`). Suite completa: `1448 passed, 15 skipped in 626.91s`.

## Criterios
**B1 cerrado.** M12 (`pausa_s` fija en 0.0) → CAE con `assert 0.0 == 0.0166666...`; M13 (CLI ignora
`args.timeout`) → CAE con `assert None == 120.0`. Ambos sobre el test nuevo, por la guardia correcta.
**B2 cerrado.** M9 (sin `llm_cola`) → `KeyError: 'llm_cola'`; M10 (sin `kpi`) → `KeyError: 'kpi'`;
M11 (`llm_cola={}` en `_fila`) → falla el conjunto exacto de 6 claves. Ninguna otra guardia los tapa.
**Sin relajación.** M1-M7 vuelven a caer (12/12, 0 supervivientes), con el mismo test que en ronda 1.
**KPI con `llm="off"` (desviación de mi B2): correcto.** El KPI se calcula sobre el grafo
(`evaluar_grafo`), no sobre el modelo: con `llm="off"` el grafo existe y su veredicto es un dato, no un
hueco. Devolver `{}` habría escondido la fórmula justo cuando no hay modelo — lo contrario de «no se
esconde». Mi B2 pedía `{}` solo para `llm_cola`; la desviación es mía, no del implementer.
**Caveat 1200 vs 3000 (§7.1, 319-324).** Nombra los tres confundidores (3×1200 vigente, 1×3000
histórica, 5×3000 por defecto — verificado en `SEMILLAS_PUERTA_F2`/`TICKS_PUERTA_F2`) y dice que §7.1 no
aísla ninguno: el salto no se atribuye solo a la fórmula. 14.8 % y 4/27 intactos (212, 229, 235, 1549,
1589, 1593; el diff no borra ninguna línea que los contenga) y concordantes con §11.
**Comentario del test determinista.** Ahora dice la verdad (reloj de pared, coinciden por redondeo, no
por contrato) y la aserción sigue siendo `uno == otro` sobre todo el JSON menos `llm_latencia_ms`.
**Alcance.** `git status --short` sin `agents/board.py`, `tribal-board.cmd` ni `opencode.json`; 10
ficheros en `git diff --stat`, los mismos de ronda 1; producto sin líneas nuevas (releído hunk a hunk).

## Certeza
Certeza: 0.9
Sube porque ejecuté gate y suite completos, muté 12 líneas y comprobé el motivo de cada caída.
Bajaría si el salto 14.8→23-28 tuviera que explicarse causalmente, no solo declararse confundido.

## Bloqueantes
Ninguno.

## No bloqueante
- §7.1 dice «más ticks son más ocasiones de acumular tradiciones», pero la histórica de **más** ticks
  (3000) mide **menos** (14.8 %). La frase no sostiene la dirección del salto; el párrafo ya se salva
  al no aislar causas, pero sobra esa inferencia.
- «La fórmula anterior medía **solo** `pct_emergentes`» sigue impreciso (los hitos contaban); §11 lo
  redacta bien.
- `assert "kpi" in sin_llm` con `llm="off"` solo pinea presencia; el contenido ya lo cubre la otra aserción.
- `secrets scan`: 13 hallazgos, 0 en `tribal/`, todos fixtures preexistentes de `agents/tests/`.

VEREDICTO REVIEWER: aprobado
Certeza: 0.9
