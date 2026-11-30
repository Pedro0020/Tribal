# reviewer · SESGO-PROPUESTA

- **Fecha:** 2026-11-30
- **Veredicto:** aprobado

# reviewer · SESGO-PROPUESTA (ronda 2)

- **Fecha:** 2026-11-30
- **Veredicto:** aprobado

Ejecutado en esta sesión: `harness gate` → `success=true`, 838 passed in 633.47s; `uv run pytest -q` → 1494 passed, 15 skipped in 708.92s; ruff+format+mypy limpios; mutación propia del backend.

## Criterios
1. **Cumplido.** El 0 se atribuye a la ventana, no al servicio: README:1204-1211 y arquitectura §9.7 → «18 enviadas / 0 aplicadas / 18 descartadas por ventana», 4.70 s vs ~3.4 s, «el servicio responde». Coincide con `history.md:2905,2925`. Sin rastro de «no hay servicio» como motivo (el informe, implementer:50, lo dice explícito).
2. **Cumplido.** README:1190-1196 y §9.7: «no-op por construcción, porque los backends … no leen esos campos»; tabla de **propuestas aceptadas** con `backend_guionizado(diverso=True)`, 3/semilla. Reproducida por mí con `$TEMP\medir_sesgo.py`: semillas 1-2 → `015daa72c7e5`, semilla 3 → `4f7143fbd8d8`, `enriquecido` true/false con reparto idéntico. No son nodos del candidato b.
3. **Cumplido.** Mutación en `tribal/gate_f2.py:_propuesta` (filtrar `ids` por `rama`) → `test_el_backend_guionizado_no_lee_rama_ni_nivel` FAILED: `{'requisitos': ['bifaz','observar_rayo']} != {'requisitos': ['bifaz','lasca']}`. Revertida (`git diff --stat tribal/gate_f2.py` vacío).
4. **Cumplido.** README:1187-1196 retira `rama`/`nivel` del contexto y acto seguido lo declara no-op; README:2095 remite a esta medida en vez de vender mejora. Sin contradicción: no hay frase de sesgo quitado.
5. **Cumplido.** `etiquetar`+`UMBRAL 0.25` fuera de alcance con motivo: mover cualquiera desplaza el censo dorado (0.241-0.249, <0.01 del umbral) y exige remedir `PARES_E2E` + escenario (README:1225-1229, §9.7).
6. **Cumplido.** gate 838/633s, pytest 1494/709s, ruff 145 formateados, mypy 145 ficheros — todo en esta sesión.
7. **Cumplido con nota.** Sin `agents/board.py`, `tribal-board.cmd`, `opencode.json`, `tribu.db`. **Sí** aparecen en el diff `.claude/agents/reviewer.md` y `.opencode/agents/reviewer.md` (+2 líneas cada uno: las dos reglas de la automejora previa) — decisión del líder, no de esta feature.

## Certeza
Certeza: 0.92
Gate, suite completa, tres linters y una mutación propia verificados en esta sesión sobre los bytes actuales; la tabla de reparto la reproduje yo. No 1.0 porque el reparto no puede medirse con modelo real (0 aceptadas por ventana) y el criterio «no empeora el KPI» queda sostenido por el no-op, no por una corrida A/B de KPI de esta variable.

## Bloqueantes
_(ninguno)_

## No bloqueante
- `current.md` con bitácora `_(pendiente)_`; `review_rounds: 1` pese a segunda ronda.
- `harness/progress/explorer-LLM-REAL.md` sin trackear y ajeno a esta feature: que no entre en su commit.
- El test del prompt sigue sin cubrir sinónimos («del mismo clúster» pasaría).
