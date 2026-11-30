# reviewer · CONFORMIDAD

- **Fecha:** 2026-11-30
- **Veredicto:** aprobado

## Criterios
1. Dirección causal única — CUMPLIDO. README 2226-2230 y vault §6 144-148: «no permite atribuir **ni descartar** el efecto del sitio: sin migración no hay copias, pero el flujo RNG diverge (sin `shuffle`) y no es un contrafactual apareado». Barrido UTF-8: `la subida` 0, `no es un artefacto` 0, `descarta que` 0 en ambos ficheros; «efecto del sitio» solo en la frase negada. Fuerza «antes» `null` declarada (README 2225, vault 146).
2. Test limpio — CUMPLIDO. Leído con Python: `utf8 ok: True`, `mojibake count: 0` (0 `Ã`, 0 `Â`, 0 `â`). Renombrado a `test_la_fuerza_solo_aparece_tras_migrar`; el nombre no promete subida.
3. Números intactos — CUMPLIDO. Semilla 1: 29 copias, 1.000, 3.276, tras=204. Semilla 2: 13 copias, 0.846, 3.0, tras=881. Semilla 42 por el test: 4 copias, 1.000, 3.25, tras=244. Coinciden con mi informe y la tabla README.
4. Gate+lint — CUMPLIDO. `harness gate` success=true, 826 passed in 629.95s, 0 warnings; ruff check/format limpios; mypy 66 ficheros sin issues.
5. Árbol — CUMPLIDO. `git status --short` no incluye `agents/board.py`, `tribal-board.cmd`, `opencode.json` ni `tribu.db`.

## Certeza
Certeza: 0.93
Ejecuté gate y lint en esta sesión y reproduje dos semillas fuera de la suite; el cambio es una frase y un renombrado, sin tocar mecanismo ni RNG. Bajaría si apareciera otra afirmación causal fuera de la sección, y no la hay.

## Bloqueantes
(nada)

## No bloqueante
- La cabecera de `implementer-CONFORMIDAD.md` ya no está duplicada; queda solo el docstring del test citando la predicción del paper, que es correcta como cita.
