# reviewer · LLM-REAL

- **Fecha:** 2026-12-01
- **Veredicto:** aprobado

# reviewer · LLM-REAL
- **Fecha:** 2026-12-01 · **Veredicto:** aprobado

## Criterios
1. Efecto del enum / selector / latencia medidos con Ollama real: **cumplido**. `llm benchmark --backend http --enum|--no-enum --timeout 120` corrido por mí.
2. n, semilla, fecha en tabla: **cumplido** (n=20, semilla 42, 2026-12-01, en README y §4.1 del vault).
3. Sin servicio se declara: **cumplido** (hoy respondió `GET /api/tags`, modelo presente).
4. Conformidad ≠ calidad: **cumplido**; el 20/20 de cumplimiento se publica aparte y se dice que no mide calidad. Mi corrida: acierto 12/20 vs cumplimiento 20/20.

## Checks ejecutados
- `harness gate` → `success: true`, `854 passed in 576.13s`.
- GPU real: tras inferencia, `/api/ps` → `size_vram=3674336132`, `size=3674336132` (no 0). Etiqueta GPU correcta.
- Nulo del enum reproducido: enum `20/20/0/12/20/18` (mediana 786,7; p95 910,5) vs no-enum `20/20/0/12/20/18` (798,8; 935,1); **acciones idénticas caso a caso**. Se publica como resultado nulo, no como mejora.
- Latencia: mediana/p95 con `latencias[1:]`; `primera` aparte (mi primera fría 5422 ms vs 786,7 en caliente). Mutar `_resumen` a incluir la primera → cae `test_la_latencia_publica_la_primera_aparte`. Mutar `_peticion` a `enum=True` → cae `test_sin_enum_el_decodificador_puede_salir_de_las_candidatas`.
- `enum=True` sigue siendo default (CLI y `ClienteLLM`); nuevos tests con transporte falso, sin red.
- ruff `All checks passed!`; mypy `no issues found in 147 source files`. `git status` sin board/opencode.json/tribu.db.

## Certeza
Certeza: 0.87 — reproducido con el servicio real y mutaciones propias; baja por n=20 de una réplica y por cifras de `primera` del informe que no reproducen exactamente (dependen de si el modelo seguía cargado).

## Bloqueantes
Ninguno.

## No bloqueante
- `secrets scan` marca 13 hallazgos, todos fixtures de `agents/tests/test_redaction.py` y `test_secrets_agent.py` (preexistentes, no del diff).
- `review_package`: `build_parser` ya tenía 995 líneas; el bloque nuevo suma ~41. Preexistente.
- `primera` 1109/836 ms del informe solo se sostiene con el modelo ya cargado del calentamiento; convendría decir «primera tras calentamiento».

VEREDICTO REVIEWER: aprobado
Certeza: 0.87
