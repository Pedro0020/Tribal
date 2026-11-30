# reviewer · RAMAS-E2E

- **Fecha:** 2026-11-30
- **Veredicto:** aprobado

# reviewer · RAMAS-E2E

## Criterios
1. **CUMPLIDO.** Partida real (semilla 1, 500 ticks, crisis, 12 ind.) funda `llm_2542a0be2be7` (`bifaz`+`ritual`, tick 101) y `llm_a1219276c786` (`bifaz`+`friccion`, tick 301); `rama == id`, fuera de `FAMILIAS`. Reproducido.
2. **CUMPLIDO.** `test_backend_diverso_funda_un_cluster_en_partida_real` ejecuta dos corridas y compara `grafo.a_json()` + etiquetas byte a byte. Verde.
3. **CUMPLIDO con una cifra falsa.** README §Ramas derivadas y arquitectura §9.6 dan las causas; verifiqué la 1 (el default propone `ahuyentar_depredadores`, que etiqueta `fuego` con cos 0.348/0.277/0.267) y la 2 (`validar` ancla «Une X y Y»). La 3 («a partir de ~tick 200 todos los pares >0.25; fundar solo en tick 101») es falsa: el propio informe trae el clúster de tick 301.

## Decisión A — escenario, no amarre
Enumeré, dentro de la corrida y en el instante del nacimiento, los pares activos: exactamente 5 puntúan <`UMBRAL` y son los 5 de `PARES_E2E`; el 6.º del cuarteto (`bifaz`+`raedera`) queda fuera. 3 de los 5 nunca llegan a proponerse, así que no son «los que funcionaron»: son el censo de la ventana. Matiz honesto: el fixture conoce la respuesta; prueba que el motor funda en una partida real (criterio 1 literal), no que descubra la ventana solo.

## B — el default no se movió
`medir_semilla(1, 3000, script)`: 46 nodos, 18 `llm`, 19/30 aceptadas, 87.0/50.0, rechazos {duplicado 5, prerrequisito 6}. Idéntico a lo publicado. `git diff tribal/culture/` vacío → `etiquetar`/`validar`/`UMBRAL=0.25` intactos.

## E — el test distingue
`PARES_E2E = ()` → **0** derivadas, el test cae. Orden invertido → otros ids (`llm_82301ac8ad75`, `llm_d5b1418f17a8`), el test cae. No pasa por casualidad.

## Verificación
`uv run pytest -q`: 1490 passed, 15 skipped (707 s). `harness gate`: success=true, 834 passed, 0 warnings. ruff check + format `tribal/ tests/ tools/`: limpio; mypy: sin issues. `git status --short`: sin `agents/board.py`, `tribal-board.cmd`, `opencode.json`, `tribu.db`.

## Certeza
Certeza: 0.82
Alta: todo ejecutado por mí, mutaciones discriminan, default sin mover. No subo más porque el fixture conoce la respuesta y los márgenes son 0.241–0.249 frente a 0.25.

## Bloqueantes
Ninguno.

## No bloqueante
- «Fundar solo es posible en tick 101 / a partir de ~tick 200 todos >0.25» contradice el clúster de tick 301: corregir en README y §9.6.
- Márgenes al filo del umbral: golden frágil ante retoques de texto/embedder; un assert de propiedad (≥1 derivada con `rama==id`) sería más robusto que fijar el orden.
- `secrets scan`: 13 hallazgos, todos en `agents/tests/test_redaction.py` y `test_secrets_agent.py` (fixtures del escáner, preexistentes, sin diff).
