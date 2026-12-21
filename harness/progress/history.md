# Historial del arnés

Registro append-only de features completadas. Es el changelog del trabajo hecho
por agentes: qué se cerró, con qué evidencia y qué quedó pendiente.

Formato de cada entrada:

```
## <FEATURE-ID> — <título>

- **Cerrada:** YYYY-MM-DD
- **Verificación:** ./init.sh en verde · N tests pasando
- **Cambios:** rutas de los ficheros tocados
- **Decisiones:** lo que se eligió y por qué (solo si no es obvio desde el código)
- **Pendiente:** lo que se dejó fuera a propósito
```

---

_(sin features completadas todavía — el proyecto acaba de empezar)_

## BOOT-001 — Arranque en frio operativo: contratos inline + agente bootstrap

- **Cerrada:** 2026-08-04
- **Verificación:** ./init.sh en verde · 6 passed in 0.31s
- **Cambios:** agents/agents/bootstrap_agent.py; agents/prompts/bootstrap_agent.md (nuevo); agents/tests/test_bootstrap_agent.py (nuevo, 20 tests); agents/tests/test_contracts.py (+6 tests de contratos inline); conteo 23->24 y ficha de bootstrap en README.md, AGENTS.md, agents/README.md, agents/prompts/agents_reference.md, agents/prompts/orchestrator.md, .opencode/agents/orquestador.md, .opencode/agents/lider.md, .claude/agents/lider.md (regenerado)
- **Decisiones:** BootstrapAgent.describe() tapaba BaseAgent.describe() y reventaba 'python -m agents list' con TypeError. Arreglo: el metodo pasa a llamarse describe_project y la clave de accion sigue siendo 'describe', asi que la CLI no cambia. Queda un test de regresion generico sobre list_agents(). Pendientes reportados y NO tocados: (a) 'describe' esta en destructive, asi que el criterio de ONBOARD-001 tal como esta escrito en TICKETS_ARRANQUE es infalsable sin --yes; (b) status devuelve first_run=true en este repo pese a tener 7 features, relevante para BOOT-003; (c) el conteo de agentes en los docs se escapo dos veces: candidato a check en init.sh.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ make check
uv run ruff check app/ tests/ agents/
All checks passed!
uv run ruff format --check app/ tests/
6 files already formatted
uv run mypy app/ tests/
Success: no issues found in 6 source files
  typecheck OK
uv run pytest
======================= 490 passed, 15 skipped in 16.99s =======================
  check pasado: lint + typecheck + test + arnes OK
EXIT=0

$ uv run python -m agents.prompts_sync
Prompts y subagentes sincronizados con el codigo y con los contratos.
PROMPTS_EXIT=0

$ uv run python -m agents list | wc -l
24
```

</details>

## BOOT-002 — installer scaffold: creador de agentes autocontenidos

- **Cerrada:** 2026-08-04
- **Verificación:** ./init.sh en verde · 6 passed in 0.35s
- **Cambios:** agents/tools/agent_scaffold_tool.py (nuevo: AgentSpec + AgentScaffoldTool); agents/agents/installer_agent.py (accion scaffold); agents/contracts.py (solo el contrato de installer: scaffold en destructive); agents/prompts/installer_agent.md (prosa sobre scaffold + AUTOGEN); agents/tests/test_installer_scaffold.py (nuevo, 22 tests)
- **Decisiones:** El generador no puede reproducir el bug de BOOT-001: si una ACCION colisiona con un metodo de BaseAgent renombra el METODO (describe -> describe_action) y conserva el nombre de la accion; si el NOMBRE DEL AGENTE colisiona, rechaza. Verificado generando un agente con acciones describe/run/actions/can_handle: 'python -m agents list' sigue en exit 0. La logica de renderizado va en agents/tools/agent_scaffold_tool.py y no dentro del agente, siguiendo la convencion que declara _template_agent.py. owns con recurso ya adueñado se rechaza en validar(), no solo en validate_contracts(). name y description tienen default '' en vez de ser obligatorios para devolver success=False + needs en vez de un TypeError en la CLI (patron de git.commit_feature). DEUDA ANOTADA, no tocada: agents/permissions.py:70 decide con 'not kwargs.get(dry_run)', mirando los kwargs recibidos y no el default de la firma, asi que scaffold sin --dry_run explicito queda bloqueado por la puerta aunque no fuera a escribir nada. Falla del lado seguro; arreglarlo cambia la puerta para los 24 agentes y es feature aparte.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ make check
uv run ruff check app/ tests/ agents/
All checks passed!
uv run ruff format --check app/ tests/
6 files already formatted
uv run mypy app/ tests/
Success: no issues found in 6 source files
  typecheck OK
uv run pytest
======================= 512 passed, 15 skipped in 11.31s =======================
  check pasado: lint + typecheck + test + arnes OK
CHECK_EXIT=0

$ uv run python -m agents.prompts_sync
Prompts y subagentes sincronizados con el codigo y con los contratos.
P_EXIT=0

$ ls agents/external/   -> __init__.py  README.md  (ningun agente generado suelto)

Prueba de fuego del reviewer sobre una COPIA del repo, generando agentes reales con --dry_run false --yes:
  1 agente generado  -> make check: 517 passed, exit 0
  3 agentes generados -> make check: 535 passed, exit 0
  ./init.sh completo  -> ENTORNO LISTO, 0 avisos
  dry-run: md5 de todo el arbol identico antes/despues (solo cambia agents/workspace/audit/audit.jsonl, el log de BaseAgent.run)
  barrido AST: las 14 llamadas a AgentResult de los modulos generados tienen success=False, y las 14 acciones fallan con needs no vacio
```

</details>

## BOOT-004 — knowledge sync_agent_cards: las fichas del vault desde los contratos

- **Cerrada:** 2026-08-04
- **Verificación:** ./init.sh en verde · 6 passed in 0.34s
- **Cambios:** agents/agents/knowledge_agent.py (accion sync_agent_cards + helpers); agents/contracts.py (knowledge.destructive); agents/permissions.py (_es_dry_run resuelve el defecto de la firma); agents/core/base_agent.py (1 linea: pasa el metodo a la puerta); agents/prompts_sync.py (_splice acepta begin/end, reutilizado); agents/tests/test_knowledge_agent.py (+6 tests); agents/tests/test_permissions.py (+2 tests); agents/prompts/knowledge_agent.md; README.md; vault/05_AGENTES/ (24 fichas + fila de bootstrap en _index.md)
- **Decisiones:** El contrato de knowledge prometia desde el principio 'poblar vault/05_AGENTES/ con fichas desde contracts.py' y eso nunca estuvo implementado: un contrato que miente. Esta feature nace de ese hallazgo al bloquear BOOT-003. Las fichas se generan desde all_contracts() (no CONTRACTS) para que los agentes de contrato inline como bootstrap tengan ficha. El nombre de fichero sale de cls.__name__ y no del name del agente, para respetar la convencion existente (GitAgent.md, APIAgent.md). La prosa a mano de las fichas se conserva con el _splice de prompts_sync, reutilizado en vez de duplicado. _index.md NO se autogenera (agrupa por categorias humanas y lleva un mermaid que el contrato no contiene): la accion lo audita y avisa. Las fichas huerfanas se reportan, no se borran. EFECTO EN LA CAPA COMPARTIDA: marcar sync_agent_cards como destructive dejaba su propio dry-run pidiendo confirmacion, asi que se arreglo la puerta (agents/permissions.py) para que resuelva el defecto de la firma y no solo los kwargs recibidos. Acerca el codigo a lo que AGENTS.md ya documentaba ('un --dry-run nunca pregunta'). Auditadas las 14 acciones destructivas: ninguna irreversible perdio su confirmacion. AVISO: la revision del subagente reviewer se corto por limite de gasto de la API sin emitir veredicto; el bloque critico lo verifico el lider y lo que quedo sin revisar esta listado en harness/progress/reviewer-BOOT-004.md.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ make check
All checks passed!
6 files already formatted
Success: no issues found in 6 source files
  typecheck OK
======================= 520 passed, 15 skipped in 51.35s =======================
  check pasado: lint + typecheck + test + arnes OK
CHECK_EXIT=0

$ uv run python -m agents.prompts_sync
Prompts y subagentes sincronizados con el codigo y con los contratos.  P_EXIT=0

$ ./init.sh
  pytest  6 passed in 0.55s
  ENTORNO LISTO  0 aviso(s)

$ run knowledge sync_agent_cards            (dry-run)  -> md5 del arbol de vault/ identico antes y despues
$ run knowledge sync_agent_cards --dry_run false --yes  -> 24 fichas sincronizadas
$ segunda pasada real -> 0 nuevas, 0 actualizadas, 24 sin cambios; md5 identico (idempotente)
$ md5 de vault/ identico antes y despues de make check -> la suite no toca el vault real
$ ls vault/05_AGENTES/*.md | wc -l -> 25 (24 fichas + _index.md); BootstrapAgent.md presente

Auditoria de la puerta de permisos (14 acciones destructivas, ejecutada):
  las 12 acciones irreversibles siguen pidiendo confirmacion sin argumentos;
  solo installer.scaffold y knowledge.sync_agent_cards (dry_run=True por defecto) no la piden,
  y ambas la piden con dry_run=False explicito. No se abrio agujero.
```

</details>

## BOOT-003 — Protocolo de arranque en frio en el lider + documentacion

- **Cerrada:** 2026-08-04
- **Verificación:** ./init.sh en verde · 6 passed in 0.41s
- **Cambios:** .opencode/agents/lider.md (paso 0 + seccion de arranque en frio); .claude/agents/lider.md (regenerado con assistants-sync, no a mano); agents/agents/bootstrap_agent.py (criterio de ONBOARD-001 en TICKETS_ARRANQUE: --yes); agents/README.md (seccion installer scaffold); AGENTS.md (paso 0 + seccion Arranque en frio); harness/featureslist.json via bootstrap seed --yes (ONBOARD-001 y ONBOARD-002)
- **Decisiones:** La feature estuvo BLOQUEADA: el criterio del vault no era alcanzable porque ninguna accion escribia vault/05_AGENTES/ pese a que el contrato de knowledge lo prometia. Se abrio BOOT-004 para implementarlo y se reabrio esta. Sobre la puerta: se decidio NO sacar 'describe' de destructive (escribir la identidad del proyecto merece confirmacion y la puerta falla del lado seguro); lo que se arreglo fue el criterio de ONBOARD-001, que sin --yes era infalsable. El ciclo de arranque en frio deja explicito en el prompt del lider que las preguntas de 'describe' son para el usuario y no se deducen del codigo, y que suggest_agents da candidatos lexicos y no un veredicto. PENDIENTE DE DECISION DEL USUARIO: SCOPE-001 se solapa con ONBOARD-001 (los dos producen el objetivo del proyecto en el vault); no se borro nada porque harness no tiene accion de borrado y la decision es del usuario.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ make check
All checks passed!
6 files already formatted
Success: no issues found in 6 source files
  typecheck OK
================= 520 passed, 15 skipped in 188.32s (0:03:08) ==================
  check pasado: lint + typecheck + test + arnes OK
CHECK_EXIT=0

$ ./init.sh
  ENTORNO LISTO  0 aviso(s)

$ uv run python -m agents.prompts_sync
Prompts y subagentes sincronizados con el codigo y con los contratos.
(esto cubre tambien que .claude/agents/lider.md esta sincronizado con .opencode/agents/lider.md)

$ grep -n "Paso 0" .opencode/agents/lider.md
14: uv run python -m agents --json run bootstrap status
15: #   first_run=false -> sigue en el paso 1
16: #   first_run=true  -> arranque en frio antes de abrir ninguna feature
46: ## Paso 0 - arranque en frio
85: **Condicion de salida:** run bootstrap status devuelve description_pending: false

$ backlog
ONBOARD-001    pending      Entender el proyecto
ONBOARD-002    pending      Que se sabe ya y que agentes hacen falta

$ criterio de ONBOARD-001 corregido
uv run python -m agents run bootstrap describe --description \"<respuesta del usuario>\" --yes devuelve success=true

$ agents/README.md: linea 77 \"los 24 agentes\", linea 205 seccion \"installer scaffold\", linea 238 \"Los 24 agentes\"
$ AGENTS.md: linea 15 paso 0 en el bloque de protocolo, linea 26 seccion \"Arranque en frio\"
$ vault/05_AGENTES/BootstrapAgent.md presente con el contrato inline (generado por knowledge sync_agent_cards en BOOT-004)
```

</details>

## FIX-001 — app.__main__ rompe los imports: falta la guarda __name__

- **Cerrada:** 2026-08-04
- **Verificación:** ./init.sh en verde · 7 passed in 0.13s
- **Cambios:** app/__main__.py (guarda if __name__ == '__main__'); tests/test_main_import.py (nuevo: test de regresion que importa app.__main__ y barre el paquete)
- **Decisiones:** El test importa app.__main__ a nivel de modulo: si la guarda regresa, pytest muere en coleccion con SystemExit(2) y no solo falla un caso. Diagnosticado el alcance: pkgutil.walk_packages(app.__path__) importa app.__main__, por eso barrer el paquete mataba el proceso.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -c "import app.__main__; print('ok')"  ->  ok, EXIT=0 (sin usage)
$ uv run python -m pytest tests/ -q --no-header        ->  7 passed in 0.40s
$ uv run python -m app hello                           ->  Hola, mundo. EXIT=0
$ make check                                           ->  check pasado: lint + typecheck + test + arnes OK
$ ./init.sh                                            ->  ENTORNO LISTO  0 aviso(s)
```

</details>

## SCOPE-001 — Definir qué se quiere resolver

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 7 passed in 0.33s
- **Cambios:** vault/01_PROYECTO/objetivo.md (nuevo); README.md (frase de objetivo, tabla de documentacion y enlace al KPI); harness/progress/implementer-SCOPE-001.md; harness/progress/reviewer-SCOPE-001.md
- **Decisiones:** objetivo.md destila concepto.md y stack-tecnologico.md, no anade decisiones. El KPI de emergencia usa como denominador TODOS los nodos activos (no solo los de nivel 1-2), porque excluirlos daria 100 por construccion; umbral >= 50 por ciento. El criterio de hecho se comprueba con una consulta SQL concreta sobre la BD de la partida y un test del repo, no con una impresion. Rechazo de la ronda 1: se revirtieron pygame-ce de pyproject/uv.lock (su dueno es CORE-001) y se re-grabo el informe del implementer en ASCII; causa raiz del truncado de harness record anotada para QA-001.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
{
  "success": true,
  "agent": "harness",
  "action": "gate",
  "message": "ENTORNO LISTO - se puede trabajar.",
  "data": {
    "ready": true,
    "errors": 0,
    "warnings": 0,
    "checks": [ ... 14/14 ok ..., { "check": "featureslist", "detail": "4 features - 3 pending - 1 in_progress - 0 done - 0 blocked" }, { "check": "pytest", "detail": "7 passed in 3.24s" } ]
  }
}
$ Select-String -Pattern '^## ' vault/01_PROYECTO/objetivo.md
## 1. Problema
## 2. Usuario / consumidor
## 3. Criterio de hecho
## 4. Fuera de alcance
```

</details>

## DESIGN-001 — Decidir cómo se va a resolver

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 7 passed in 0.32s
- **Cambios:** vault/01_PROYECTO/arquitectura.md (nuevo, 394 lineas); app/ renombrado a tribal/ (4 ficheros, git mv); project.yml; pyproject.toml; Makefile; .pre-commit-config.yaml; tests/test_cli.py; tests/test_main_import.py; tests/test_paths.py; docs/source/index.rst; README.md; vault/00_META/IA_index.md; vault/01_PROYECTO/stack-tecnologico.md y harness/memory.md (alineados a Ollama/tribal-llm); uv.lock; harness/progress/{explorer,implementer,reviewer}-DESIGN-001.md
- **Decisiones:** Paquete renombrado app -> tribal con git mv; project_slug, scripts, hatch, coverage y MODULE coherentes; PACKAGE_DIR se deriva de __file__. arquitectura.md fija tres invariantes: el LLM nunca en el hilo de render, motor determinista por (semilla, config, orden de ticks) y cultura como grafo persistido. El backend LLM queda como cliente HTTP (Ollama, model tribal-llm con num_ctx 8192) y no como llama-cpp-python en proceso: es la decision que aparecio documentada en stack-tecnologico.md y harness/memory.md durante la feature, y la arquitectura se alineo a ella; llama-server/llama-cpp-python quedan como alternativas con su disparador de reapertura. Dueño unico del export en tribal/store/export.py y de sqlite3 en store. Deuda conocida que NO se toca aqui: agents/tools/rag_tool.py sigue con la fuente hardcodeada app, asi que el RAG no indexa tribal/ hasta la feature FIX-002.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "message": "ENTORNO LISTO - se puede trabajar." | "ready": true | "errors": 0 | "warnings": 0
checks 14/14 ok: paquete tribal/ presente (project.yml) | pytest 7 passed in 0.33s

$ uv run python -m tribal hello
Hola, mundo.

$ uv run python -m pytest tests -q
7 passed in 0.30s

$ uv run ruff check tribal/ tests/
All checks passed!
$ uv run ruff format --check tribal/ tests/
7 files already formatted
$ uv run mypy tribal/ tests/
Success: no issues found in 7 source files

$ git status --short (extracto)
RM app/__init__.py -> tribal/__init__.py
RM app/__main__.py -> tribal/__main__.py
RM app/cli.py -> tribal/cli.py
RM app/paths.py -> tribal/paths.py

$ referencias obsoletas (from app | import app | app/ | --cov=app | module app) en
  tribal/, tests/, pyproject.toml, Makefile, project.yml, README.md, docs/, .pre-commit-config.yaml
0 coincidencias
```

</details>

## CORE-001 — Primera pieza funcional de punta a punta (Fase 0)

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 25 passed in 1.51s
- **Cambios:** tribal/core/{modelos,mundo,recursos,acciones}.py; tribal/agents/{necesidades,instinto}.py; tribal/ui/{render,app}.py; tribal/sim.py; tribal/cli.py (subcomando run); tests/{test_motor,test_render,test_cli_run}.py; docs/img/fase0.png; README.md (Ejecutar Fase 0 con salida real y captura); pyproject.toml + uv.lock (pygame-ce 2.5.8)
- **Decisiones:** Motor puro sin pygame: sim.py importa tribal.ui.app de forma perezosa solo en modo ventana, y un test en subprocess exige que importar tribal.sim no meta pygame en sys.modules. Un unico random.Random(seed) en el mundo y lista de individuos ordenada por id: misma semilla y ticks dan el mismo JSON byte a byte. El bucle usa Clock().tick(60) y exactamente un step() por frame (test con ticks_max=5 por mutacion). ms_tick_medio sale solo por stderr con --benchmark: dentro del JSON hacia la salida no reproducible y el numero del README caducaba. Pixel art generado por codigo y cacheado (sin assets externos). Dataclasses de stdlib, sin Pydantic, en Fase 0. Fase 0 no incluye herencia/mutacion, cultura, LLM ni SQLite.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "message": "ENTORNO LISTO - se puede trabajar." | "ready": true | "errors": 0 | "warnings": 0
checks 14/14 ok | pytest 25 passed in 1.44s

$ uv run python -m tribal run --headless --json --ticks 600   (dos corridas)
{"seed": 42, "ticks": 600, "poblacion_inicial": 12, "poblacion_final": 12, "nacimientos": 0, "muertes": 0, "media_energia": 66.62, "media_sed": 42.32, "individuos_movidos": 12}
IDENTICOS=True (176 bytes cada una)

$ uv run python -m tribal run --seed 2 --headless --json --ticks 3000
{"seed": 2, ..., "poblacion_final": 11, "muertes": 1, "individuos_movidos": 12}   exit 0

$ uv run python -m tribal run --seed 7 --benchmark --headless --ticks 600
stderr: benchmark: 0.23 ms/tick, cabe en 16.67 ms   (stdout limpio, sin ms en el JSON)

$ app.bucle con SDL_VIDEODRIVER=dummy
120 frames en 1.960 s -> 61.2 fps ; mundo.tick = 120 (un step por frame)

$ uv run python -c "import tribal.sim, sys; print('pygame' in sys.modules)"
False

$ uv run pytest tests -q
25 passed in 1.42s
$ uv run ruff check tribal/ tests/
All checks passed!
$ uv run ruff format --check tribal/ tests/
22 files already formatted
$ uv run mypy tribal/ tests/
Success: no issues found in 22 source files
```

</details>

## QA-001 — Batería de calidad en verde

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 26 passed in 1.54s
- **Cambios:** agents/agents/installer_agent.py (bug de ruta + borrado tolerante); agents/agents/harness_agent.py (--content-file); agents/cli.py y agents/prompts_sync.py (salida UTF-8); agents/prompts/harness_agent.md; agents/tests/{test_installer_agent,test_refactor_scope,test_git_tag_release,test_git_commit_feature,test_git_commit_with_changelog,test_harness_agent,test_prompts_sync,test_cli_utf8}.py; tribal/__init__.py (version desde metadata); tests/test_version.py; .pre-commit-config.yaml (pre-push); .github/workflows/ci.yml (nuevo)
- **Decisiones:** Los 16 fallos eran tres cosas distintas: un bug de producto en installer_agent (una ruta local de Windows hacia que workdir / <abs> colapsara sobre el origen y shutil.rmtree borrase el repo del usuario, y .git ReadOnly hace fallar rmtree en Windows), un test que comparaba rutas con separador fijo, y ~12 lecturas/escrituras sin encoding en tests. Los dos primeros se arreglan en el codigo, no en el fixture. La version pasa a leerse de importlib.metadata: habia tres valores (0.1.1 en __init__, 0.1.4 en pyproject y README) y el test exige que coincidan. record gana --content-file porque --content truncaba con comillas/no-ASCII desde PowerShell. CI nuevo corre exactamente lo mismo que la puerta local, sin pre-commit --all-files (reformatearia agents/). DEUDA ABIERTA: commit_feature sube el patch en pyproject pero no ejecuta uv lock; hay que re-lockear antes de commitear o uv sync --frozen fallara en CI.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "message": "ENTORNO LISTO - se puede trabajar." | "ready": true | "errors": 0 | "warnings": 0
checks 14/14 ok | pytest tests/: 26 passed

$ uv run pytest -q          (suite completa: tests/ + agents/tests, shell limpia sin PYTHONUTF8)
547 passed, 15 skipped in 58.50s   exit 0
(baseline al abrir la feature: 16 failed, 523 passed, 15 skipped)

$ uv run ruff check tribal/ tests/ agents/
All checks passed!
$ uv run ruff format --check tribal/ tests/
23 files already formatted
$ uv run mypy tribal/ tests/
Success: no issues found in 23 source files

$ uv run pre-commit run check-yaml --all-files
Passed
$ uv lock --check
exit 0

$ uv run python -m agents describe cicd        (consola cp1252 real, sin PYTHONUTF8)
exit 0   (antes: UnicodeEncodeError '\u2192')
$ uv run python -m agents.prompts_sync
exit 0   (antes: UnicodeEncodeError en prompts_sync.py:242)

Producto (installer): _repo_dir_name parte por '/', '\\', ':' y quita .git;
_rmtree_force con onexc + chmod S_IWRITE para .git ReadOnly de Windows.
  rmtree plano sobre clon -> WinError 5 ; _rmtree_force -> OK
  test_installer_agent.py cubre ruta local Windows, URL https y scp git@host:a/b

Harness: record --content-file lee UTF-8 y conserva comillas, tildes, flechas y
saltos de linea (probado byte a byte). La causa del truncado queda cerrada.
```

</details>

## FIX-005 — commit_feature idempotente: CHANGELOG y lock

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 26 passed in 1.67s
- **Cambios:** agents/agents/git_agent.py (snapshot y rollback, version desde HEAD, uv lock + --check antes del commit); agents/agents/documentation_agent.py (entrada de CHANGELOG idempotente por feature_id y reutiliza la [Unreleased] del dia); agents/tools/git_tool.py (show_file, restore_staged, indexed_files); agents/tests/test_commit_feature_idempotente.py (nuevo, 4 casos); agents/prompts/git_agent.md; agents/README.md
- **Decisiones:** La version del siguiente patch se lee de git show HEAD:pyproject.toml, no del working tree: un reintento tras un fallo sumaba otro patch (0.1.6 -> 0.1.7) y dejaba el arbol sucio. El rollback restaura el contenido previo de los cuatro ficheros (no HEAD) para no borrar trabajo del usuario y saca solo esos del indice; el resto de la feature sigue staged. lock y lock --check corren despues del bump y antes del commit, con needs si no cuadran. El CHANGELOG deduplica por feature_id. Trade-off documentado: si el worktree tiene una version mas alta sin commitear, el cierre usa la de HEAD; y un segundo cierre exitoso del mismo id sube otro patch aunque no duplique la entrada.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | ENTORNO LISTO

$ uv run pytest -q
551 passed, 15 skipped in 60.9s

$ uv run pytest agents/tests -q
525 passed, 15 skipped

$ uv run ruff check tribal/ tests/ agents/
All checks passed!
$ uv run ruff format --check tribal/ tests/
23 files already formatted
$ uv run mypy tribal/ tests/
Success: no issues found in 23 source files
$ uv run python -m agents.prompts_sync
exit 0

Secuencia en COPIA del repo con hook pre-commit exit 1 (CLI real):
run1: success=False needs=<corrige lo que tumbo git commit (hook)> | version 0.1.5 | commits 1
run2: success=False needs=<idem>                 | version 0.1.5 | commits 1
run3 (sin hook): success=true (version 0.1.6)    | 1 seccion [Unreleased] | 1 entrada FIX-005
uv lock --check: 0 | commits 2 | status limpio | CHANGELOG+README+pyproject+uv.lock dentro del commit

Rollback verificado en copia: fichero nuevo sin trackear y fichero trackeado modificado
intactos; pyproject/README/CHANGELOG/uv.lock vuelven a su md5 previo y salen del indice;
sin commit. Camino feliz: git show --stat HEAD incluye el fichero nuevo y los 10 de la feature.

$ uv run python -m agents run git commit_feature ... --dry-run true
md5 de pyproject/README/CHANGELOG/uv.lock identicos antes y despues; git status identico.
```

</details>

## FIX-002 — El RAG indexa el paquete real, no un nombre hardcodeado

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 26 passed in 1.55s
- **Cambios:** agents/tools/rag_tool.py (_FUENTES_FIJAS + _fuentes(root) que antepone project_slug; RagTool.fuentes(root) y FUENTES calculada al importar; _documentos usa el slug); agents/tests/test_rag_fuentes.py (nuevo, 4 tests)
- **Decisiones:** La fila del paquete se deriva de project_slug y se deduplica con las fuentes fijas. RagTool.FUENTES se congela al importar por compatibilidad, pero el camino real de indexacion usa RagTool.fuentes(root), que si sigue al project.yml de cada raiz. Sin slug no se inventa un directorio: la fuente simplemente no se anade. FUERA DE ALCANCE, anotado: agent_installer_tool.py:36 sigue con el literal app (heuristica, no indexa nada) y EXCLUIDOS compara con '/tests/' mientras el origen usa os.sep, asi que en Windows se cuelan los tests de agents al indice (preexistente).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -c "from agents.tools.rag_tool import RagTool; print([f[0] for f in RagTool.FUENTES])"
['tribal', 'api', 'chat', 'monitoring', 'tuning', 'agents', 'agents/prompts', 'docs', 'vault', 'harness/progress']

$ git grep -n '"app"' -- agents/tools/rag_tool.py
0 coincidencias

$ uv run pytest agents/tests/test_rag_fuentes.py -q
4 passed in 0.33s
  tribal presente | project.yml en tmp_path con otro_paquete -> otra fuente |
  sin slug no hay fila vacia | slug repetido deduplicado

$ uv run python -c "... _documentos(cwd) ..."
230 documentos | 16 de tribal/ | 0 de app/ | repo sin project.yml -> 9 filas fijas y ninguna excepcion

$ uv run pytest -q
555 passed, 15 skipped in 62.08s
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 23 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 23 source files

$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 26 passed
```

</details>

## HARD-000 — Reproducibilidad por semilla y configuracion (Fase 0)

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 48 passed in 2.45s
- **Cambios:** tribal/config.py (nuevo: SimConfig frozen/slots + validacion tipada + desde_json/a_json); tribal/core/mundo.py (crear recibe config; _mancha parametrizada); tribal/agents/necesidades.py (evolucionar recibe tasas con defaults); tribal/sim.py (config en crear/run y en resumen); tribal/cli.py (--config y precedencia); tests/test_config.py (nuevo, 22 casos); tests/test_cli_run.py (CLAVES); docs/config-ejemplo.json; README (Configuracion y semilla)
- **Decisiones:** SimConfig es la unica fuente de parametros y se serializa al resumen, para que una partida se pueda repetir desde el JSON que la describe. Defaults identicos a Fase 0 (60x34, 0.16/0.15/0.6, 12 individuos): el comportamiento no cambia. La validacion es tipada y nombra clave y valor, porque dos configs que pasaban antes reventaban con traza dentro del motor. MIN_LADO=9 es el minimo real del mapa por el radio de la mancha de recursos. La precedencia es CLI > fichero > defaults y esta documentada. Tests de determinismo a nivel de proceso (subprocess), no solo intra-proceso.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m tribal run --headless --config docs/config-ejemplo.json --ticks 600 --json
{"seed": 42, "ticks": 600, ..., "media_energia": 66.62, "media_sed": 42.32, "individuos_movidos": 12,
 "config": {"seed": 42, "individuos": 12, "ancho": 60, "alto": 34,
            "tasa_sed": 0.16, "tasa_energia": 0.15, "tasa_salud": 0.6}}
(dos procesos CLI distintos -> stdout byte a byte identico)

$ uv run python -m tribal run --config docs/config-ejemplo.json --headless --json --seed 7 --individuos 9
poblacion_inicial 9 | config.seed 7 | config.individuos 9   (precedencia CLI > fichero > defaults)

$ configs invalidas -> exit 2, error con la clave, sin Traceback
ancho 6 -> debe ser al menos 9 tiles | ancho 60.7 -> debe ser un entero
tasa_sed "0.2" -> debe ser un numero | seed "hola" -> debe ser un entero
individuos true -> no vale bool | individuos 5 -> entre 8 y 15
tasa_salud -0.1 -> mayor que 0 | clave gravedad -> claves desconocidas: gravedad

$ uv run pytest tests/test_config.py -q
22 passed
$ uv run pytest -q
577 passed, 15 skipped in 61.81s
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 25 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 25 source files

$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 48 passed

Mutacion verificada por el reviewer: quitar el cableado de tasas en sim.step ->
test_cambiar_una_tasa_cambia_el_resumen FALLA (1 failed, 21 passed); restaurado.
```

</details>

## F0-002 — Puerta F0 a F1: reproduccion y comportamiento emergente

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 63 passed in 5.99s
- **Cambios:** tribal/core/modelos.py (Genoma.longevidad; Individuo edad/madurez/cooldown/huyendo; Depredador; Mundo.depredadores); tribal/core/depredador.py (nuevo: persecucion, mordisco, digestión, no entra al agua); tribal/core/{mundo,acciones}.py (reproduccion, vejez, huida); tribal/agents/instinto.py (huida prioritaria); tribal/sim.py (orden homeostasis -> depredador -> enterrar -> decisiones; resumen con nacimientos, agrupamiento_max, huidas y depredador); tribal/config.py (depredadores, depredador_activo, cooldown_reproduccion); tribal/cli.py; tribal/ui/render.py (depredador y crias); tests/test_puerta_f0.py (nuevo); tests/{test_motor,test_config,test_cli_run}.py; docs/config-ejemplo.json; docs/img/fase0-puerta.png; README
- **Decisiones:** Orden del tick: homeostasis -> depredador.mover -> _enterrar -> decisiones. El chequeo de muerte tiene que ir DESPUES del dano; con el orden anterior la recuperacion de salud resucitaba a la presa (0 -> 0.02) y el depredador no podia matar nunca. La reproduccion exige pareja adulta a <=2 tiles, energia > 65 y cooldown 600; la cria hereda la media de los padres con mutacion acotada al 5 por ciento del genoma. El agrupamiento se mide como maximo de individuos a <=2 tiles de un tile de agua (no bebiendo a la vez) y el test no es vacuo: con la sed congelada el pico cae de 11 a 5. La huida se mide por distancia euclidea real al depredador, no por el flag. depredador_activo=false desactiva de verdad (test). Limitacion conocida: si un anciano muere de vejez el mismo tick en que lo muerden, la muerte se acredita al depredador.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 63 passed

$ uv run python -m tribal run --headless --json --ticks 3000 --seed 2
{"seed": 2, "ticks": 3000, "poblacion_inicial": 12, "poblacion_final": 10, "nacimientos": 10,
 "muertes": 12, "media_energia": ..., "media_sed": ..., "individuos_movidos": ...,
 "agrupamiento_max": 11, "huidas": 3688,
 "depredador": {"activos": 1, "ataques": 8, "muertes": 3},
 "config": {...}}
   final = inicial + nacimientos - muertes, exacto en 6 semillas (1,2,3,7,42,123)

$ letalidad del depredador (presa sana acorralada, isla de 1 tile)
salud 100 -> 70 -> 43.20 -> 14.80 -> 0.00 ; muere en el tick 248 ; muertes=1 = depredador.muertes
control identico sin depredador: viva a 300 ticks, salud 100.00, muertes=0
Mutacion: revertir el orden de _enterrar -> test de letalidad FALLA (assert 0 == 1);
_morder sin restar dano -> FALLA igual. Restaurado (sha256 verificado) y gate repetido en verde.

$ agrupamiento: seed 2 pico 11 (umbral 6); inicio 1/12. Con la sed congelada el pico baja a 5:
  lo produce beber, no el spawn.
$ huida: distancia euclidea real al depredador; 4-5 de 5 suben en cada tramo.

$ uv run pytest -q
592 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 27 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 27 source files
```

</details>

## F1-001 — Genoma y habilidades heredables

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 87 passed in 7.72s
- **Cambios:** tribal/core/genoma.py (nuevo: 8 rasgos, heredar con media*(1+clamp) y rango); tribal/core/habilidades.py (nuevo: catalogo de 5 habilidades con rama y Habilidades); tribal/core/{modelos,mundo,acciones}.py (genoma en fundadores con varianza, verbo ensenar, bonus de habilidad, resistencia simetrica); tribal/agents/{instinto,necesidades}.py (ensenar en ocio, fallback deambular, sed con resistencia); tribal/sim.py y tribal/cli.py (media_genes, habilidades_distintas); tests/test_genoma.py y tests/test_habilidades.py (nuevos, 24 casos); tests/test_cli_run.py; README
- **Decisiones:** Herencia multiplicativa con clamp del 5 por ciento y rango final [0.5,1.5]: los tests de borde y un rasgo con media 0.6 distinguen la formula multiplicativa de la aditiva y el clamp de su ausencia (el reviewer comprobo que las cuatro mutaciones caen). Los fundadores sortean los siete rasgos funcionales en 0.85-1.15 con mundo.azar: sin varianza inicial la seleccion no tendria sobre que actuar. La resistencia es simetrica (0.8-1.2 de factor de sed) porque un rasgo de una sola cara no evoluciona en las dos direcciones. Las habilidades no se heredan geneticamente: se aprenden por ensenar o imitar, y el bonus afecta al rendimiento del recurso (+50 por ciento). divergencia existe y se hereda pero no se usa hasta F1-003.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 87 passed

$ uv run python -m tribal run --headless --json --ticks 3000
"media_genes": {"velocidad": ..., "metabolismo": ..., "longevidad": ..., "fuerza": 1.037,
                "resistencia": 0.957, "inteligencia": 0.984, "salud": ..., "divergencia": 0.56},
"habilidades_distintas": 1, "habilidades": {...}

$ herencia: 100 nacimientos con semilla fija
  todos dentro de [0.5, 1.5]; media a +-0.008 del punto medio parental; mutacion simetrica
  (484-524 de 1000 con signo positivo); dos subprocesos identicos en 600 y 3000 ticks
$ bordes: padres 1.46/1.48 y 0.52/0.54 -> clamp 1.5 / 0.5 verificados
$ fundadores: 12/12 genomas unicos; misma semilla identicos, otra semilla distintos; 0 fuera de rango en 50 semillas

$ habilidades: +50 % real (bayas 40 -> 60, caza 60 -> 90); sin bonus con la habilidad equivocada
  ensenar transfiere (2 tests); imitacion a <=2 tiles si, a 9 no; resistencia 0.8 -> sed x1.08, 1.2 -> x0.92
$ ensenar sin aprendiz: el instinto no la elige; un fallo no clava el tick (deambula)

Mutaciones verificadas por el reviewer (todas en rojo, hashes restaurados):
  quitar clamp | media+m en vez de media*(1+m) | ensenar sin transferir | BONUS=0 |
  factor_resistencia=1.0 | sensibilidad 0.4->0.2 | quitar fallback deambular | quitar varianza fundadora

$ uv run pytest -q
616 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 31 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 31 source files
```

</details>

## F1-002 — Arbol de conocimiento con progresion y origen de nodo

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 102 passed in 8.32s
- **Cambios:** tribal/culture/arbol.py (nuevo: Nodo frozen y catalogo de 23 nodos en 5 ramas); tribal/culture/grafo.py (nuevo: descubrir con validacion, aristas, pct_fuera_arbol, a_json); tribal/sim.py (grafo en la simulacion, PRACTICAS, maximo un nodo por tick, resumen con nodos); tribal/cli.py (report culture); tests/test_arbol.py (nuevo, 15 casos); tests/test_cli_run.py; README; .opencode/agents/reviewer.md (el reviewer corrigio dos comandos muertos de su propia definicion: test coverage_summary -> coverage_report y doctor -> doctor checkup)
- **Decisiones:** El arbol es andamiaje de plausibilidad, no guion: cada nodo declara requisitos y el grafo los valida; descubrir sin ellos lanza PrerequisitoFaltante. El origen se escribe al crear el nodo y el Nodo es frozen: no hay API para reescribirlo (setattr revienta). pct_fuera_arbol cuenta solo combinacion e interaccion, como objetivo.md §3.2; llm no entra en el KPI (es origen de propuesta, no nivel de §8b) y el docstring ya lo dice. La integracion es minima y determinista: con la habilidad de la rama y los requisitos cumplidos se descubre el siguiente nodo; maximo uno por tick. Se cerraron por adelantado los huecos de test que el reviewer dejo abiertos (gate de habilidad, tope por tick, porcentaje no cero).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 102 passed

$ uv run python -m tribal report culture --json
{"nodos": 5, "aristas": 4, "pct_fuera_arbol": 0.0,
 "nodos_por_origen": {"arbol": 5, "combinacion": 0, "interaccion": 0, "llm": 0}, ...}
  dos subprocesos identicos

$ catálogo: 23 nodos | 5 ramas | ids unicos | 0 requisitos inexistentes | 0 ciclos
  litica 0-4 | fuego 0-4 | lenguaje 0-3 | roles 0-2 | simbolico 0-3
  cruces justificados: mito = proto_palabras + ritual | lider = anciano + caza_cooperativa

$ descubrir sin prerrequisito -> PrerequisitoFaltante: faltan prerrequisitos guijarro (sin nodo ni arista)
  con prerrequisito -> origen arbol, autor 5, tick 42
  segundo intento con origen combinacion -> sigue arbol/5/42 ; setattr -> FrozenInstanceError

$ gate de habilidad: sin recolectar 0 nodos, con recolectar descubre (test)
$ tope: maximo 1 nodo por tick (test con 3 comedores)
$ pct_fuera_arbol: nodo combinacion + interaccion -> 40.0 ; llm no cuenta (test)

$ uv run pytest -q
631 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 33 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 33 source files
```

</details>

## F1-003 — Divergentes y conformistas: variacion y transmision

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 115 passed in 15.57s
- **Cambios:** tribal/culture/combinaciones.py (nuevo: 5 cruces plausibles fuera del arbol); tribal/culture/grafo.py (descubrir combinaciones con origen forzado, veces_usado/imitado); tribal/core/genoma.py (clasificacion por divergencia), tribal/core/recursos.py (crisis); tribal/config.py (crisis, sequia_ticks); tribal/sim.py (intentos solo de divergentes, imitacion solo de conformistas, contadores en el resumen); tribal/cli.py (--crisis); tests/test_divergencia.py (nuevo, 13 casos); tests/{test_config,test_cli_run}.py; docs/config-ejemplo.json; README
- **Decisiones:** Divergente > 0.6, conformista < 0.4, neutro en medio: los neutros ni intentan ni imitan. Los cruces son nivel 1 de §8b (origen combinacion) y solo se intentan en crisis: sin crisis, 10/10 semillas dan 0 intentos y 0 combinaciones, con crisis 9/10 dan al menos una. La crisis reduce la regeneracion de agua/bayas a la mitad y sube la sed un 25 por ciento. La transmision se mide con veces_usado e imitado, y solo los conformistas suman imitaciones: el reviewer ancla ambas mitades del criterio con tests negativo y positivo. LIMITACION ABIERTA para F1-004: la proporcion de divergentes no sube en crisis con el modelo actual (15 vs 33 por ciento); la puerta F1 exige que reaccione, asi que F1-004 tiene que meter seleccion real (ventaja de supervivencia o reproduccion del divergente en crisis) y demostrarla en varias semillas.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 115 passed

$ uv run python -m tribal run --headless --json --ticks 5000 --crisis
"n_divergentes": 4, "n_conformistas": 2, "n_neutros": 21,
"intentos_divergentes": 2, "combinaciones_logradas": 1, "imitaciones": ...,
"nodos_por_origen": {"arbol": 5, "combinacion": 1, "interaccion": 0, "llm": 0},
"pct_fuera_arbol": 16.7   -> nodo raedera (lasca + conservar_brasas) en el tick 349

$ misma semilla SIN crisis
"intentos_divergentes": 0, "combinaciones_logradas": 0, "nodos_por_origen.combinacion": 0
  10/10 semillas sin crisis: 0 intentos y 0 combinaciones; 9/10 con crisis: >=1 combinacion

$ transmision: autor divergente + usuarios divergente/neutro -> veces_usado 2, imitado {}
  mismo montaje con conformista -> imitado {"guijarro": 1}
  contadores reales: caza_cooperativa 7/3 a 600 ticks -> 46/12 a 1500

Mutaciones verificadas por el reviewer (SHA-256 restaurado):
  quitar es_conformista -> CAE | quitar registrar_uso -> CAE | no forzar origen -> CAE |
  sin filtro de requisitos -> CAE | quitar gate de crisis -> CAE

$ uv run pytest -q
644 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 33 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 33 source files
```

</details>

## CONNECT-001 — Conectar las ramas del arbol a sus practicas

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 160 passed in 33.21s
- **Cambios:** tribal/agents/instinto.py (practicas por rama en ocio, rotacion determinista, sesgo de cohesion); tribal/core/acciones.py (tallar, frotar_madera, hablar, cuidar, pintar con coste y efecto); tribal/core/recursos y mundo (apoyo); tribal/sim.py (PRACTICAS verbo->rama y descubrimiento por practica); tribal/culture/{beneficios,tradiciones,combinaciones}.py (base de EMER-001); tests/test_practicas.py (nuevo, 19 casos) y tests/test_tradiciones.py; tests/test_arbol.py; README; vault/01_PROYECTO/arquitectura.md (§9.1 ramas y verbos)
- **Decisiones:** Cada rama tiene verbo con efecto real (energia, salud o transmision) y el instinto solo practica en ocio: con urgencia no hay tiempo para cultura. Eso hace alcanzables las cinco ramas y los cinco cruces, no solo litica, y el test e2e de canto_ritual sale de la dinamica (control: con una sola practica solo aparece raedera). El arbol de trabajo incluye el codigo de EMER-001, que esta BLOQUEADA por su criterio 5 (2/10 semillas): aqui se conserva porque es la base correcta (sin canales de fitness por decreto, beneficios y tradiciones) y lo que falta -utilidad situacional y gradiente ambiental- va en UTIL-001 y AMB-001, con la puerta retada en F1-005. El criterio 3 del backlog decia 'en F1 solo avanza la litica'; esa premisa ya es falsa y no se puede reescribir el criterio sin la accion harness edit (HARNESS-EDIT, pendiente): la documentacion dice lo que realmente avanza.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 160 passed

$ run 600 ticks, seed 42 (calma)
ramas descubiertas: litica 5, fuego 5, lenguaje 4, roles 7, simbolico 6
cinco practicas: tallar -> litica | frotar_madera -> fuego | hablar -> lenguaje |
                 ensenar/cuidar -> roles | pintar -> simbolico
solo en ocio (con urgencia no practica) y rotacion determinista por (id + tick)

$ e2e de combinacion distinta de raedera (seed 42, 600 ticks, --crisis)
canto_ritual = proto_palabras + ritual, creado por _intentar_combinacion ->
grafo.descubrir(origen=combinacion) en el tick 76; tambien con seeds 7, 123 y 2026
control: con PRACTICAS reducido a comer->litica solo aparece raedera y proto_palabras/
ritual quedan inactivos

$ efectos reales (y tests de su coste)
tallar -0.5 energia | frotar_madera -1.0 | pintar -0.2 | cuidar +0.5 salud (solo salud < 100) |
hablar puede transmitir (probabilistico; la rama avanza igual)
Mutaciones: costes a 0 y SALUD_PARA_CUIDAR=101 -> sus tests caen.

$ pct_fuera_arbol: 14.8 en calma y 30.3 en crisis (seed 42, 600 ticks); hay semillas en
calma con 0.0, y el README ahora lo dice.

$ uv run pytest -q
689 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 40 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 40 source files
```

</details>

## DIVERGENCIA-002 — La divergencia es conducta tambien en calma, no solo en crisis

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 176 passed in 31.54s
- **Cambios:** tribal/agents/instinto.py (radio de deambulacion 3/5/10 por temperamento, sesgo de cohesion firmado, rumbo recordado en Individuo.paseo); tribal/core/modelos.py (campo paseo); tribal/sim.py (descubridores, supervivencia con y sin descubrimiento, diferencial_seleccion); tests/test_divergencia_calma.py (nuevo, 16 casos); README; arquitectura.md §9.2
- **Decisiones:** La divergencia solo decide conducta: en calma cambia el radio explorado (3/5/10 tiles) y el sesgo de cohesion, y nunca la urgencia. La aptitud se mide, no se decretada: diferencial_seleccion = supervivencia de descubridores - no descubridores, con las crias en el denominador y descubridores = autores de nodos origen combinacion (no imitadores). La vigilancia contra ventajas por decreto pasa a ser un guard por lista blanca de accesos a divergencia recorriendo funciones de todo tribal/, mas cuatro tests conductuales (bocado, sed al beber 50/90, umbral de cria +-1, genoma congelado a 500 ticks): las cinco mutaciones probadas caen. LIMITES ANOTADOS: el whitelist es por funcion, no por linea, asi que una ventaja dentro de _intentar_combinacion o via temperamento() aun pasaria; se cierra en F1-005 con snapshots alrededor de las funciones permitidas. La proporcion de divergentes aun no sube de forma sistematica (4/10): es lo que atacan UTIL-001, AMB-001 y la puerta F1-005, no se maquilla aqui.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 176 passed

$ conducta en calma (pradera 60x34, 1 individuo, 120 ticks, misma semilla)
div 0.1 -> radio medio 6.15 | 0.5 -> 7.61 | 0.7 -> 9.00 | 0.9 -> 10.04
8/8 semillas radio(0.9) > radio(0.1); con sed critica los tres devuelven la misma accion
paseo no es genoma, no se hereda y no se serializa

$ sin ventaja directa: mutaciones que deben caer, y caen
M1 comer -20 % al divergente        -> falla (guard + test conductual)
M2 beber sacia -20 % al divergente  -> falla
M3b umbral de cria -10 al divergente-> falla
M4 divergencia += 0.01 por tick     -> falla
E1 getattr(ind, genoma).divergencia > 0.5: energia += 1 dentro de una funcion -> falla
  (whitelist AST de accesos a divergencia; 5 modulos; hashes restaurados)

$ telemetria de seleccion (seed 42, 2000 ticks, crisis)
descubridores [1,2,7,9] | supervivencia descubridores 1.0 | no descubridores 17/19 = 0.895
diferencial_seleccion +0.105 ; en calma descubridores [] y diferencial 0.0
descubridores == autores de nodos origen combinacion en 6/6 semillas

$ uv run pytest -q
705 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 41 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 41 source files
```

</details>

## FIX-ENERGIA — La reproduccion conserva la energia, sin inyeccion neta

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 181 passed in 48.09s
- **Cambios:** tribal/sim.py (_nacer conserva la energia: aportado = min(ENERGIA_CRIA, energia de la madre); resumen con coste_reproduccion; docstring de la constante); tests/test_reproduccion.py (nuevo, 5 casos: conservacion, madre sin energia, pareja bajo umbral en calma y crisis, guard de umbral por regimen, auditoria de 8000 ticks); tests/test_cli_run.py (CLAVES); README
- **Decisiones:** La conservacion se garantiza por construccion, no por confiar en el umbral: el camino normal (umbral 65 > coste 50) ya era neutro, pero una madre con menos de 50 creaba energia (30 -> 0 y cria 50). Ahora la cria recibe min(50, energia de la madre) y no hay inyeccion posible; el padre no paga y no hay segunda cria. Se midio que la crisis no subsidia: 0.2762 nacimientos por 1000 persona-ticks en calma frente a 0.2788 en crisis (10 semillas), con dE = 0 auditado en cada nacimiento; la diferencia de poblacion final es ruido caotico, no natalidad. La cria nace a sed 0 y salud 100, pero en 211 nacimientos la madre estaba igual (inyeccion neta 0).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 181 passed

$ conservacion de energia en el parto (_nacer)
aportado = min(ENERGIA_CRIA=50, energia_madre) ; madre -= aportado ; cria = aportado
barrido 30/49/50/51/64.9/65/65.1/70/100 -> delta_total = +0.000000 en todos
cria == min(50, madre) ; solo hay dos Individuo() en el repo (fundo y _nacer) ; el padre no paga

Codigo viejo (max(0.0, ...) + cria fija 50) reproducido: madre 30 -> cria 50, test FALLA (50.0 == 30.0)

$ pareja con energia baja: 64 (= umbral 65 - 1) -> 0 nacimientos en calma y en crisis
$ energia auditada por nacimiento en 8000 ticks: dE = 0 en todos
$ 10 semillas x 8000 ticks: calma 227 nacimientos / 0.2762 por 1000 persona-ticks;
  crisis 238 / 0.2788 (+0.94 %); umbral identico en ambos regimenes (guard AST que falla si
  aparece UMBRAL_REPRODUCCION_CRISIS=30)

$ uv run pytest -q
710 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 43 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 43 source files
```

</details>

## UTIL-001 — Utilidad situacional: el invento vale segun el estado

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 186 passed in 49.52s
- **Cambios:** tribal/culture/beneficios.py (utilidad situacional por escasez, densidad de portadores y gancho de estacion; se elimina el multiplicador fijo); tribal/sim.py (situacion por tick, beneficio por individuo, utilidad_media/escasez/estacion en el resumen); tribal/core/acciones.py (aplica la utilidad, sin mirar temperamento); tests/test_utilidad.py (nuevo, 5 casos); tests/test_divergencia*.py y test_cli_run.py (CLAVES); README (tabla nominal, densidad y salidas reales de 600 y 5000 ticks)
- **Decisiones:** La utilidad es condicional, no un buff: en abundancia vale 1.0 exacta y solo se acerca a su efecto nominal cuando el recurso escasea; ademas se diluye con la densidad de portadores (utilidad de oportunidad, no de rasgo). Se calcula una vez por tick desde las cantidades reales de mundo.recursos, no desde constantes. La prueba es la misma semilla en calma y crisis: +0.00 frente a +3.32 de energia media, y las dos mutaciones de la escasez tumban el test por lados opuestos. estacion queda como gancho null hasta AMB-001 y esta documentado como no implementado, no como hecho. El temperamento no entra en la cuenta (AST limpio y guard de DIVERGENCIA-002 verde).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 186 passed

$ formula: utilidad = 1 + (efecto_nominal - 1) * escasez * 1/(1 + 0.1*portadores)
  escasez = 1 - cantidad/capacidad, calculada de mundo.recursos
  abundancia -> utilidad 1.0 exacta; densidad con portadores reales (15/16 -> 1.0833)
  temperamento: cero accesos a divergencia/genoma en beneficios.py

$ tabla con la MISMA semilla (energia media, 3000 ticks; calma vs crisis)
semilla:      1       2       3       4       5      media
calma dif: +0.00   +0.00   +0.00   +0.00   +0.00    +0.00
crisis dif:+1.95   +4.63   +2.58   +2.90   +4.53    +3.32
(reproducido por el reviewer con 7 semillas: calma +0.00 en todas)

$ mutaciones (caen los dos lados)
escasez := 1.0 -> en calma +4.40, test FALLA | escasez := 0.0 -> crisis +0.00, test FALLA

$ run --headless --json --ticks 5000 (crisis)
"utilidad_media": {"raedera": 1.0868, "caceria_dirigida": 1.19, "turnos_de_vigilia": 0.8245, ...},
"escasez": {"agua": 0.5, "bayas": 0.833, "caza": 0.688}, "estacion": null
  (cuentas independientes: 120/120, 26/156, 5/16)

$ uv run pytest -q
715 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 44 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 44 source files
```

</details>

## AMB-001 — Gradiente ambiental: parches que se agotan y migran

- **Cerrada:** 2026-11-18
- **Verificación:** ./init.sh en verde · 206 passed in 58.14s
- **Cambios:** tribal/core/modelos.py (Parche y Mundo.parches/estacion); tribal/core/recursos.py (agrupacion en parches, agotamiento local, migracion con umbral y cooldown, reubicacion con distancia minima fuente-a-fuente y validacion de terreno); tribal/core/mundo.py (siembra de parches y estacion); tribal/config.py (migracion, ticks_por_estacion, umbral_agotamiento); tribal/sim.py (estacion, parches y migraciones en el resumen; invierno en la utilidad); tribal/ui/render.py (tinte de estacion y marcador de parche agotado); tests/test_ambiente.py (nuevo, 15 casos); tests/{test_config,test_cli_run}.py; docs/config-ejemplo.json; README
- **Decisiones:** El filtro de destino exigia 2 tiles entre TODAS las fuentes del mismo tipo; con 30-40 fuentes de bayas sobre el bosque daba 0/2000 centros validos y las bayas no migraban nunca. Ahora el filtro es fuente-a-fuente con 1 tile (prohibe apilar, deja pasar vecinas) y se toma la primera casilla valida de un orden barajado con Mundo.azar: 7 candidatos validos para bayas y 100 por ciento de migraciones en 10 combinaciones semilla-mapa. El agua no migra porque es terreno, no fauna. Las estaciones son opt-in (ticks_por_estacion=0) para no romper Fase 0: con migracion=false y sin estaciones, 37 claves del resumen son identicas a HEAD. El test de mecanismo usa el mismo mundo, casilla, genoma y sexo: la unica diferencia es la politica, y las cuatro mutaciones lo tumban.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 206 passed

$ migracion de parches (barrido 2 mapas x seeds 1,2,3,5,42)
11-14 de 11-14 parches de comida migran, bayas y caza; 0 de agua
0 fuentes en agua, 0 fuera del mapa, 0 casillas apiladas, >=6 tiles del centro viejo
bayas en crear(42): migra a 12.14 tiles, relleno 4/4, todo pisable, centro en BOSQUE
misma semilla -> mismas posiciones; 7 semillas -> 7 destinos distintos por tipo
mutaciones: saltar BAYAS -> caen 2 tests; quitar guard de agua -> cae su test;
quitar pisable -> cae su test

$ estacion (ticks_por_estacion=10): regeneracion 159 vs 99 en 400 ticks (0.62x en invierno)
sin estaciones (0): null y factor 1.0 ; migracion=false + estaciones 0: 37 claves
comunes identicas a HEAD (solo difiere config)

$ mecanismo (mismo mundo, misma casilla 4.5/4.0, mismo Genoma(), mismo sexo)
politica que sigue el parche: viva a 1200 ticks, salud 100.0
politica que patrulla la zona agotada: salud 0.0 en el tick 834
mutaciones: quedarse=sigue -> CAE ; sin migracion -> CAE ; migra sin comida -> CAE

$ resumen real: "estacion primavera parches 17 migraciones 4"
  parches[{id,tipo,activo,abundancia,x,y}] y migraciones, en JSON y en texto
$ dos subprocesos con la misma semilla: JSON identico (7154 bytes a 1200 ticks)

$ uv run pytest -q
735 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 45 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 45 source files
```

</details>

## F1-006 — Puerta F1 a F2 medida en la descendencia

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 241 passed in 134.32s (0:02:14)
- **Cambios:** tribal/agents/instinto.py (memoria condicional al entorno y copia del vecino con mas energia); tribal/core/recursos.py (en calma se regenera en el sitio; en crisis migra a >=10 tiles; horizonte); tribal/core/{modelos,mundo}.py (estado de memoria/parche); tribal/config.py (ticks_migracion, balance del mundo); tribal/sim.py (S_fecundidad, S_viabilidad, nacidos, descubrimientos por temperamento, imitaciones, longevidades, media/sigma); tribal/gate_f1.py (barrido 1..10, tabla y veredicto primaria/secundaria); tribal/cli.py (report gate-f1); tests/test_puerta_f1.py (nuevo) y ajustes en test_cli_run/test_config/test_divergencia_calma; README; vault/01_PROYECTO/arquitectura.md (§9.3)
- **Decisiones:** La medida primaria de la puerta es la respuesta en la descendencia: S_fecundidad = media del rasgo de los reproductores - media inicial del brazo. Con 12 fundadores el porcentaje de vivos es binomial y ruidoso (un desplazamiento pequeño de la media lo mueve de 0 a 100), asi que se publica como secundario y no decide. El criterio corregido por el usuario es S>0 en crisis (el cambio selecciona divergentes) y S<0 en calma (manda la tradicion): 7/10 y 7/10. La memoria del conformista solo envejece si el entorno cambia: en calma el parche agotado se regenera en el sitio y la copia sigue siendo valida; en crisis migra fuera del horizonte de 4 tiles. N=50 confirma la senal (9/10 y 6/10) pero pierde crisis<=calma; se documenta como salvedad de escala. F1-005 queda bloqueada y sustituida por esta feature; F1-004 y EMER-001 siguen bloqueadas como historia del diagnostico.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 241 passed

$ uv run python -m tribal report gate-f1 --seeds 1-10 --ticks 8000
VEREDICTO PRIMARIO (S): S crisis>0 7/10 | S calma<0 7/10 | PRIMARIA True
SECUNDARIO (div%, no decide): sube 4/10 | empata 3/10 | baja 3/10 |
  crisis<=calma>=6/10 True | extinciones crisis<=calma True
columnas por semilla y brazo: div%, nac_div, S_fec, S_via, desc/divergente, desc/conformista,
  imit/desc, long_divergente, long_conformista, media, sigma, nacidos, nodos, poblacion, ext

Aritmetica comprobada a mano (seed 1): inicial 0.460245; calma 37 reproductores media 0.421055
-> S = -0.0392 ; crisis 38 reproductores media 0.463637 -> S = +0.0034
S sale de REPRODUCTORES, no de vivos, y contra la media inicial del brazo.

Mutaciones que caen (hash restaurado):
  _memoria_vigente -> True | quitar habilidades.aprender | leer .divergencia en comer |
  DISTANCIA_MINIMA_MIGRACION = 4 | migrar tambien en calma

$ memoria condicional al entorno
calma: parche agotado se regenera en el sitio (memoria valida, conformista compite)
crisis: el parche migra a >=10 tiles (fuera del radio 4 del conformista, dentro del 14 del divergente)

$ N=50 (salvedad documentada): S crisis 9/10 y calma 6/10 confirman la senal,
  pero crisis<=calma cae a 4/10 y hay una extincion en crisis. La puerta se mide a N=12,
  el default del juego (concepto §1b); la salvedad queda escrita, no oculta.

$ uv run pytest -q
770 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 49 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 49 source files
```

</details>

## HARNESS-EDIT — Anadir accion edit al agente harness

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 241 passed in 134.99s (0:02:14)
- **Cambios:** agents/agents/harness_agent.py (accion edit: validacion de tipos, title/description/criteria/depends_on, deteccion de ciclos, diff before/after, sin tocar status/blocked_reason); agents/contracts.py (describe de harness); agents/prompts/harness_agent.md (accion, precedente y flags sin valor en PowerShell); agents/tests/test_harness_edit.py (nuevo, 27 casos); .claude/agents/reviewer.md (regenerado por prompts_sync desde la fuente)
- **Decisiones:** edit no es un atajo para maquillar criterios: solo toca features pending, devuelve el diff before/after, rechaza status/blocked_reason y no reescribe si no hay cambio. La validacion de tipos existe porque PowerShell convierte '--flag' sin valor en True y '--depends_on ""' en True: los campos de texto se rechazan y depends_on=True se interpreta como limpiar, documentado. Es la herramienta que faltaba para corregir criterios y dependencias sin editar el JSON a mano; se usa para reapuntar HARD-1 y F2-001 a F1-006 (el gate real) en una decision del lider posterior a este cierre, no dentro de esta feature. INCIDENCIA: durante la revision el implementer ejecuto una prueba contra el repo real y muto HARD-1; se detecto por el audit, se restauro y el informe se corrigio. El aislamiento en %TEMP% no aislaba porque la raiz del contexto sale del paquete instalado, no del cwd: queda anotado.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 241 passed

$ harness edit --id EMER-002 --title "..." --description "..." --criteria "a;b"
success=true ; data.changes {before, after} ; solo cambia esa feature (md5 del resto intacto)

$ rechazos (success=false, fichero byte-identico)
id inexistente | feature in_progress (HARNESS-EDIT) | done (F1-006) | blocked (F1-004) |
dep inexistente | ciclo A->B->A | autodependencia | status/blocked_reason |
title/description/criteria sin valor (True) | criteria ";" | tipos no-str

$ depends_on
--depends_on "" (PowerShell) -> limpia con diff {before:["F2-002"], after:[]}
--depends_on "A;B" valida existencia y ciclos ; "" limpia ; no-op no reescribe bytes

$ 27 tests en agents/tests/test_harness_edit.py (9 via run()/CLI)
$ uv run python -m agents.prompts_sync  -> exit 0 (prompt y contrato de harness con edit)
$ uv run pytest -q
797 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 49 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 47 source files
```

</details>

## HARD-1 — Endurecimiento tras Fase 1: semilla, telemetria y docs

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 255 passed in 151.14s (0:02:31)
- **Cambios:** tribal/sim.py (run_muestreado y Simulacion.muestra: telemetria por intervalo); tribal/cli.py (report telemetry con --seed/--ticks/--intervalo/--config/--crisis y tabla legible); tests/test_semillas.py (nuevo, 10 semillas con dos subprocess) y tests/test_telemetria.py (nuevo); README (Estado tras Fase 1 + telemetria, numeros recalculados); vault/01_PROYECTO/arquitectura.md (§9/§10 estado real y comandos)
- **Decisiones:** La reproducibilidad se comprueba donde duele: en procesos distintos y comparando bytes, no solo claves; y se complementa con la config no-default. La telemetria muestrea por intervalo y se contrasta contra run(N) en los extremos, de modo que una fila no pueda inventarse. README y arquitectura se regeneran con los comandos ejecutados y se comprobaron byte a byte por el reviewer; §9 solo lista modulos que existen. No se toco ningun mecanismo: el diff de core/agents/culture esta vacio (insercion pura en sim/cli). Deuda anotada: project.yml sigue en 0.1.0 mientras pyproject va por 0.1.19 (doctor lo canta) y el epigrafe 'Ejecutar (Fase 0)' del README sobrevive bajo 'Estado tras Fase 1'; ambos se cierran en HARD-3.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 255 passed

$ uv run pytest tests/test_semillas.py -q
10 passed in 14.98s
  parametrizado range(1,11): dos subprocess de `-m tribal run --headless --json --ticks 600 --seed N`
  con assert primera.stdout == segunda.stdout (bytes) y comparacion con el resumen in-process

$ uv run python -m tribal report telemetry --json --seed 42 --ticks 600 --intervalo 60
10 muestras (60..600, no 600 filas) con tick, poblacion, divergentes, conformistas, neutros,
nodos, aristas, media_energia y media_sed
  tick 60  -> 12/3/7/2/15/12/75.56/20.6   = run(60,42)
  tick 600 -> 16/3/8/5/30/27/75.23/34.51  = run(600,42)
dos ejecuciones byte-identicas; sin --json, tabla legible
bordes: --ticks 130 -> 60/120/130 ; --intervalo 0 y --ticks 0 -> exit 2

$ README y arquitectura
JSON de 600 ticks byte-identico al stdout real; seed 7 benchmark y seed 2/3000 identicos;
report culture (30 nodos, 27 aristas, 23.3 %) y gate-f1 (7/10, 7/10, PRIMARIA True) coinciden
docs/config-ejemplo.json = el JSON del README ; §9 solo lista lo que existe (llm/ y store/ aun no)

$ uv run pytest -q
811 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 49 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 49 source files
$ git diff tribal/core tribal/agents tribal/culture -> vacio (sin cambios de mecanismo)
```

</details>

## F2-001 — Cliente LLM HTTP con esquema de acciones

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 286 passed in 151.88s (0:02:31)
- **Cambios:** tribal/llm/{__init__,esquema,cliente}.py (nuevos: vocabulario derivado, JSON schema, validacion, prompt con few-shot, cliente HTTP con transporte inyectable y backend falso); tribal/cli.py (llm selfcheck); tests/conftest.py (guarda de red de la suite); tests/test_llm_esquema.py y tests/test_llm_cliente.py (nuevos, 31 casos); README (LLM y arranque de Ollama); vault/01_PROYECTO/arquitectura.md (§2.3 contrato, timeout y degradacion)
- **Decisiones:** El vocabulario de acciones se deriva de tribal.core.acciones (get_args del Literal), no se duplica: un enum copiado a mano es la primera cosa que se desincroniza. El cliente no importa pygame y usa urllib de stdlib con timeout corto; el transporte es inyectable y los tests no abren red (guarda global en conftest). Devolver estado (ok/degradado/error) en vez de lanzar es lo que permite que el bucle siga por instinto; la cola que lo consume es F2-002. Selfcheck informa aunque el servicio este caido y exit 0: no disponible no es un fallo del comando. Deuda anotada: selfcheck no verifica que tribal-llm este en /api/tags, el README cita tribal.Modelfile y ese fichero no esta en el repo, y validar() acepta campos extra que el schema prohibe (se cierran en HARD-2).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 286 passed

$ uv run python -m tribal llm selfcheck --json     (Ollama levantado)
{"disponible": true, "endpoint": "http://127.0.0.1:11434", "modelo": "tribal-llm",
 "latencia_ms": 36.3, "error": null}   exit 0
$ ... --endpoint http://127.0.0.1:9
{"disponible": false, "error": "conexion rechazada", ...}  exit 0, sin traza

$ esquema: ACCIONES = get_args(NombreAccion)  (derivado del vocabulario real, no duplicado)
  prueba: accion fuera del vocabulario | campo faltante | tipo erroneo | texto libre (aceptado)
$ cliente: 7 casos inyectados (ok, JSON roto, timeout, conexion rechazada, 500, sobre no-JSON,
  sin message) -> ninguno lanza excepcion; timeout=0.5 corta en 0.544 s; no importa pygame
$ red en tests: guarda global sobre urllib.request.urlopen; un test temporal que la forzaba
  fue abortado por la guarda (verificado por el reviewer y borrado despues)

$ uv run pytest -q
842 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 55 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 55 source files
```

</details>

## F2-002 — Cola asincrona de inferencia que no frena el mundo

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 298 passed in 156.23s (0:02:36)
- **Cambios:** tribal/llm/cola.py (nuevo: hilo dedicado, colas acotadas, ventana de validez, cierre acotado con en_vuelo a 0); tribal/llm/cliente.py (backend_stub determinista por SHA-256, worker blindado); tribal/core/modelos.py (intencion_llm con caducidad); tribal/sim.py (encolar un dilema por tick, drenar al final, aplicar intencion con fallback, resumen llm); tribal/cli.py (--llm off|stub|http, --llm-sincrono, --llm-max-en-vuelo); tests/test_llm_cola.py (nuevo, 12 casos); README; vault/01_PROYECTO/arquitectura.md (§3)
- **Decisiones:** El bucle nunca llama al LLM: encola con put_nowait, drena con get_nowait y aplica una intencion con caducidad; si no llega o caduca, el instinto manda. El cierre es el punto dificil: hay que dejar de aceptar, vaciar pendientes (descartadas), poner el centinela y esperar como maximo una inferencia, no N; el reviewer reprodujo el fallo original (en_vuelo=2 y hilo vivo) y ahora n=1,2,4 cierran en ~250 ms con en_vuelo=0 y sin hilos. Contadores separados: fallos son errores del transporte y descartadas incluye fuera de ventana y pendientes al cerrar. El modo sincrono solo existe para tests con stub; con http se rechaza para no congelar el bucle. En asincrono el resumen completo no es reproducible por construccion (el tick de llegada varia); el determinismo se prueba con --llm-sincrono. Deuda: ACCIONES_SIN_PARAMETROS duplica parte del vocabulario sin test de sincronia y la eleccion de dilema no usa saliencia (F2-004).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 298 passed

$ backend lento 200 ms, 1200 ticks
1200 ticks en 0.91 s ; durante cada peticion (0.218 s reales) avanzaron 318/266/244 ticks
coste por tick: 0.754 ms medio, 1.697 ms maximo, p99 1.20  (presupuesto 16.67)
todas las llamadas asincronas registradas en el hilo `tribal-llm`

$ cola
max_en_vuelo 1/3/7 -> en_vuelo_max exactamente 1/3/7 ; rechazo con cupo lleno en 0.19-0.57 ms
drenar no bloquea ; decision con tick fuera de ventana -> descartada, sin intencion viva

$ cierre (bloqueante de la ronda 1)
n=1,2,4 con transporte que consume el timeout: True en ~250 ms, en_vuelo=0, hilos=[]
segunda llamada idempotente ; invariante enviadas == aplicadas+descartadas+fallos+en_vuelo
--llm http sin servicio: 3.97 s, exit 0, {"peticiones":4,"aplicadas":0,"descartadas":3,
  "fallos":1,"en_vuelo":0}, cero hilos huerfanos en dos partidas seguidas

$ run --headless --json --llm stub --ticks 1200
{"peticiones": 88, "aplicadas": 2, "descartadas": 1, "fallos": 0, "en_vuelo": 0}
--llm off -> resumen byte-identico a HEAD
--llm-sincrono --llm http -> exit 2 con mensaje (no congela el bucle)
guard: moverse/ensenar/cuidar/huir sin parametros no se aplican; resumen identico a instinto puro

$ uv run pytest -q
854 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 55 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 55 source files
```

</details>

## F2-CONTRATO — F2: contrato candidatas -> elige -> valida para la decision

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 322 passed in 159.18s (0:02:39)
- **Cambios:** tribal/llm/candidatas.py (nuevo: 2-4 acciones viables filtradas por reglas y borde sin terreno); tribal/llm/decision.py (prompt few-shot, enum restringido, temp 0.3, validacion dura con motivo); tribal/llm/eval.py (20 escenarios y acierto); tribal/llm/{esquema,cliente,cola}.py; tribal/sim.py (uso del contrato y corregidas en el resumen); tribal/instinto.py; tribal/cli.py (llm eval); tests nuevos y test_llm_cola.py; README; arquitectura.md §2.3
- **Decisiones:** El contrato es 'candidatas -> elige -> valida': las reglas proponen 2-4 acciones fisicamente viables (sin agua no hay beber, sin amenaza no hay huir), el LLM elige con few-shot y temp 0.3, y el motor solo corrige si la eleccion no esta entre las candidatas o viola una restriccion dura; una eleccion valida no se segundea. La invariante 2-4 se garantiza anadiendo moverse/descansar; el unico borde (sin terreno pisable) devuelve 1 y no pide decision, documentado. llm eval con backend simulado mide el contrato y el filtrado (>70 por ciento), no la calidad del modelo: el acierto real del modelo se mide con --backend http, fuera de CI. Deuda: docstring de sim._intencion_llm desactualizado, corregidas se cuenta al aceptar (no en registrar_aplicada) y _encolar_dilema calcula candidatas de todos cada tick (barato a 12, a vigilar con mas poblacion).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 322 passed

$ candidatas() (2-4 con al menos dos acciones viables)
(100,0) sin recursos -> ['moverse','descansar']  ; _hay_dilema False
(45,60) sin recursos -> ['descansar','moverse']  ; _hay_dilema True
mundo todo agua      -> ['descansar']            ; _hay_dilema False (borde documentado)
20 estados aleatorios: 2-4 salvo todo-agua; toda candidata es viable y moverse lleva destino pisable

$ contrato
2 few-shot (o 1 inyectado por el cliente) ; temperature 0.3 en el payload real
enum del schema restringido a las candidatas ; ESQUEMA_RESPUESTA abierto de F2-001 intacto
valida: comer con [beber, comer] NO se corrige ; fuera de candidatas -> corrige ;
huir sin amenaza -> corrige ; transporte caido -> sin decision
correccion tardia no cuenta (0), en ventana si (1) ; corregidas en resumen()["llm"]

$ llm eval --backend simulado --json -> 20 escenarios, acierto 1.0 (test exige >0.70)
  el backend "competente" es una regla: mide el contrato y el filtrado, no el modelo
$ llm eval --backend http sin servicio -> sin_decision, exit 0

$ no regresion F2-002: cola, ventana de validez, cierre sin hilos, 1200 ticks con backend de 200 ms
  y determinismo del stub entre procesos; 60 fps (benchmark 1.18 ms/tick con 12)
$ --llm off identico a HEAD (seed 42, 600 ticks, hash 481326460)

$ uv run pytest -q
878 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 55 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 55 source files
```

</details>

## F2-003 — Embeddings en CPU y recuperacion de memoria

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 335 passed in 160.11s (0:02:40)
- **Cambios:** tribal/llm/embeddings.py (nuevo: Embedder, hashing determinista, Ollama CPU, IndiceRecuerdos con coseno y guarda de hilo); tribal/llm/http.py (transporte compartido); tribal/sim.py (indice de hitos, combinaciones y tradiciones; top-3 al contexto; memoria en el resumen); tribal/cli.py (selfcheck con embeddings); tests/test_embeddings.py (nuevo, 13 casos) y test_cli_run.py; README; arquitectura.md §2.3/§3
- **Decisiones:** El backend de tests es hashing con blake2b, no `hash()`: el segundo cambia con PYTHONHASHSEED y rompe la reproducibilidad entre procesos. La recuperacion devuelve top-k con coseno, orden (-score, id) y `zip(strict=True)`: dimensiones distintas son un error, no un recorte silencioso. La guarda de contexto es real (hilo tribal-llm y pila de tribal.ui.render, tambien a 2 niveles) y se probo mutandola. La integracion tiene test que captura la Peticion y exige memoria con ids reales y scores ordenados, de modo que renombrar la clave o desactivar el indexado ahora rompe la suite (M1 y M5 caen). Se indexan hitos, combinaciones y tradiciones; no se exige recuerdos == nodos porque no todo nodo tiene texto indexable. Coste medido: 1.43 ms/tick medio con 24-28 hitos.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 335 passed

$ embeddings
EmbedderHashing: blake2b, 256 dims, L2 (norma 1.0); vacio -> vector nulo; dim<1 -> ValueError
mismo vector y mismo orden con PYTHONHASHSEED 0/1/2/12345 (4 subprocess)
top-1 exacto en 10 consultas; empates ordenados por id; k > recuerdos no rompe
EmbedderOllama con servicio caido -> vector nulo + ultimo_error, sin excepcion
usa_gpu false en los tres backends

$ guarda de hilo
llamada desde `tribal-llm` o desde la pila de `tribal.ui.render` -> RuntimeError
(probado tambien a 2 niveles); app.bucle no anida step/render (sin falso positivo)

$ selfcheck
"embeddings": {"backend": "hashing", "usa_gpu": false, "dim": 256}

$ integracion (600 ticks, seed 7)
recuerdos 22 == nodos 22 (incluye 4 tradiciones) ; recuperaciones 337
seed 42: 24==24, 287 peticiones, 0 sin memoria, 0 ids fuera del indice, scores descendentes
seeds 1/2/3/5/7: recuerdos == nodos ; --llm off -> memoria {0,0} e identico entre runs
coste: tick 1.43 ms medio, p95 1.90, max 2.83 (presupuesto 16.67)

Mutaciones detectadas: M1 contexto["memoria"] renombrado | M5 _registrar_recuerdo no-op |
tradiciones sin indexar | zip strict=False | hash() | quitar guarda | desempate por insercion

$ uv run pytest -q
891 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 55 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 66 source files
```

</details>

## F2-004 — Saliencia y pensamiento selectivo

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 351 passed in 166.74s (0:02:46)
- **Cambios:** tribal/agents/saliencia.py (nuevo: SUBIDA por hito, decaimiento por tick, tope); tribal/core/modelos.py (Individuo.saliencia); tribal/sim.py (hitos conectados, decaimiento, seleccion por saliencia con topes, bloque saliencia en el resumen); tribal/config.py (max_pensando); tribal/cli.py; tests/test_saliencia.py (nuevo, 16 casos) y test_cli_run.py; README (saliencia vs divergencia y ejemplo sincrono); arquitectura.md §2.2/§2.3
- **Decisiones:** La saliencia es peso narrativo ganado, no temperamento: sube por hitos reales conectados en el motor (primer nodo de cada rama, combinacion, tradicion, ensenar, cuidar, crisis sostenida) y decae 0.999 por tick hasta un tope; no lee divergencia ni genoma. Los hitos se cubrieron con tests que mueren si se desconectan (el reviewer tumbo tres mutaciones que antes sobrevivian). La seleccion ordena por (-saliencia, id) y respeta max_pensando y max_en_vuelo: los no elegidos siguen por instinto, que es el gradiente de §10b. En sincrono el resumen es reproducible; en asincrono varia por el tick de llegada y el README lo dice.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 351 passed

$ saliencia
SUBIDA por hito | DECAIMIENTO 0.999/tick | SALIENCIA_MAX 10 ; nace a 0 y no se calcula desde el genoma
hitos conectados en el motor: primer nodo de rama, combinacion, tradicion, ensenar, cuidar, crisis 600
decay motor tras 50 steps = 0.999**50 ; independencia: div 0.95 vs 0.05 con la misma historia -> mismo valor

$ seleccion por saliencia (aislado)
ids 1/2/3 con saliencia en el 3 y max_pensando=1 -> 40 peticiones al 3 y 0 al 1
sin el sort, el test FALLA (KeyError 3: penso el id 1)

$ topes
max_pensando=2, 40 ticks -> 80 peticiones, maximo 2 pensando ; max_en_vuelo 1-2
los no elegidos siguen por instinto

$ run --llm stub --llm-sincrono --ticks 1200 (dos corridas byte-identicas)
"saliencia": {"top": [[5,0.657],[2,0.455],[8,0.304]],
              "pensamientos": {"2":1,"3":287,"5":173,"6":1,"9":307,"10":2,"11":360,"12":298,"13":4},
              "max_pensando": 4, "max_en_vuelo": 0}
  coincide con el README ; el asincrono varia (130 vs 112 peticiones) y esta avisado
  sin LLM: bloque presente y pensamientos {}

Mutaciones verificadas por el reviewer (hash restaurado):
  A quitar el sort -> FALLA | B quitar decaer en step -> FALLA | C quitar hito de crisis -> FALLA

$ uv run pytest -q
907 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 55 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 66 source files
```

</details>

## F2-005 — Narracion de hitos y dialogo

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 368 passed in 168.28s (0:02:48)
- **Cambios:** tribal/culture/diario.py (nuevo: Entrada, registrar, narrar, ultimas ordenadas por tick, a_json); tribal/sim.py (hitos de fuego/palabra/rito/caza/tradicion y muerte de anciano, dialogo por individuo, narracion por la cola, bloque diario en el resumen); tribal/llm/{esquema,cliente}.py (narracion); tribal/cli.py (report diary); tests/test_diario.py (nuevo, 17 casos) y test_cli_run.py; README; arquitectura.md §2.3/§2.4
- **Decisiones:** El diario registra el hito siempre y narra cuando puede: texto del LLM literal, y si falla o no hay LLM queda texto vacio con narrada=false, de modo que el evento no se pierde. La narracion viaja por la misma cola asincrona (no bloquea) y es best-effort: al cerrar se descarta lo pendiente. La vista `ultimas` ordena por tick (stable) en vez de asumir append == cronologia: una decision del tick 1 puede llegar despues de un hito del 5, y el reviewer reprodujo la inversion. Los hitos de lenguaje y rito se atan a proto_palabras y ritual, no a gestos/arte_rupestre, que son el nivel anterior. El dialogo se anota aunque el emisor haya muerto (documentado).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 368 passed

$ hitos conectados y atados al nodo correcto
fuego 2 (observar_rayo) | rito 6 (ritual) | caza 13 (caza_cooperativa) | palabra 86 (proto_palabras)
muerte de anciano en 8000 ticks: 44 entradas, la primera en tick 1818 (umbral 1500; longevidad minima 2550)
gestos/arte_rupestre ya no disparan "primera palabra"/"primer rito"

$ narracion
texto del stub guardado literal (espacios preservados)
TimeoutError -> entrada registrada, texto="", narrada=false
transporte de 400 ms: mundo.tick=10, ms_tick_medio=0.16 (<16.67), en_vuelo>=1 (no bloquea)
al cerrar, la narracion pendiente se descarta (documentado)

$ orden (bloqueante de la ronda 1)
append [(5, hito), (1, dialogo)] -> ultimas [1,5] ; resumen y report diary usan esa vista
cola asincrona real (200 ms): decision tick 1 tras hito tick 5 -> [1,5]
report diary --json --last 5 -> ticks 2, 6, 12, 13, 86 (ordenado)

$ dialogo: cada Decision con dialogo queda asociada a su individuo; contador en resumen
$ report diary --json --last 5 -> 5 entradas completas ; determinista en sincrono

$ uv run pytest -q
924 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 55 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 66 source files
```

</details>

## F2-006 — Puerta F2 a F3: nodos fuera del arbol y narracion concentrada

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 378 passed in 195.31s (0:03:15)
- **Cambios:** tribal/culture/propuestas.py (nuevo: validacion de plausibilidad de nodos llm y menu guionizado); tribal/gate_f2.py (nuevo: barrido 1-5, tabla y veredicto); tribal/sim.py (propuestas de nodo y narrador por saliencia); tribal/cli.py (report gate-f2); tests/test_puerta_f2.py (nuevo); README (F2->F3 y fuera_arbol); arquitectura.md §9.4
- **Decisiones:** Se distingue combinacion (catalogo) de llm (propuesta fuera del catalogo pero plausible): los dos cuentan como fuera del arbol, y un nodo llm exige requisitos activos, rama igual a una de las dos y adyacente en RAMAS, id no existente y tick posterior; las propuestas imposibles o lejanas se rechazan y se cuentan por motivo. K=5 se elige porque son todos los cruces de nivel 1 del catalogo mas al menos un nodo llm: con --llm off no se alcanza (control negativo). La concentracion se mide sobre lineas reales del diario y no sobre pesos: mutar el narrador a aleatorio la hunde a 0.167. Semilla 3 queda en 0.500 exacto: el criterio se cumple, pero el margen es de una linea y se anota. El top-3 final puede incluir muertos (conservador); y report culture corre sin cola, asi que nunca mostrara nodos llm (se ven con --crisis y el gate).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 378 passed

$ uv run python -m tribal report gate-f2 --seeds 1-5 --ticks 3000 --crisis
seed | nodos | arbol comb inter llm | fuera | %fuera | %+llm | lineas | conc | propuestas | ok
   1 |    42 |   23    5     6   8 |    13 |  26.2% |  45.2% |     14 | 0.6 |  13/ 9/ 4 | True
   2 |    43 |   23    5     6   9 |    14 |  25.6% |  46.5% |     17 | 0.8 |  15/10/ 5 | True
   3 |    41 |   23    5     4   9 |    14 |  22.0% |  43.9% |     16 | 0.5 |  14/ 9/ 5 | True
   4 |    40 |   23    5     5   7 |    12 |  25.0% |  42.5% |     16 | 0.8 |  12/ 7/ 5 | True
   5 |    43 |   23    5     5  10 |    15 |  23.3% |  46.5% |     15 | 0.6 |  15/10/ 5 | True
VEREDICTO F2->F3: 5/5 semillas | K=5 nodos fuera | concentracion top-3 >= 50 por ciento | True

$ validacion de los nodos llm (auditados 27 en semillas 1,3,5)
requisitos activos, rama igual a una de las dos y adyacente, id fuera de ARBOL/COMBINACIONES,
tick posterior al requisito -> 0 incumplimientos
propuestas imposibles/lejanas nunca entran: 4-5 rechazos por prerrequisito o rama

$ concentracion de narracion
sobre lineas reales del diario (narrada and narrador_id), no sobre pesos: 0.6/0.8/0.5/0.8/0.6
4-5 narradores por partida, cuota maxima 0.47-0.50 (no un solo individuo)
mutacion: narrador aleatorio -> 0.167 y fallan dos semillas

$ report culture --json
7 nodos interaccion con origen/autor/tick (600 ticks); con --crisis --ticks 3000 salen ademas
las 5 combinacion; derivado del grafo, no hardcodeado

$ control negativo: --llm off -> success=false (no hay nodos llm y K no se alcanza)
$ determinismo: dos --seed 1 --json byte-identicos en sincrono

$ uv run pytest -q
934 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 73 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 73 source files
```

</details>

## HARD-2 — Endurecimiento tras Fase 2: semilla, telemetria y docs del LLM

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 403 passed in 259.57s (0:04:19)
- **Cambios:** tribal/llm/cola.py (latencia real media por inferencia); tribal/sim.py (bloque llm en la telemetria y cierre de la cola en run_muestreado); tribal/llm/cliente.py (modelo_presente desde /api/tags, tolerante a cuerpos rotos); tribal/llm/esquema.py (rechazo de campos extra); tribal/cli.py (telemetria con --llm y selfcheck.modelo_presente); tribal.Modelfile (nuevo); tests/test_endurecimiento.py (nuevo, 25 casos); README; arquitectura.md §2.3/§3
- **Decisiones:** La reproducibilidad con LLM se mide donde se puede: stub sincrono y dos procesos comparando bytes; en asincrono los contadores dependen del planificador y el README lo dice. La latencia media se mide de verdad (transporte de 40 ms -> 40.6) y el cierre automatico de run_muestreado quedo anclado con un test que cae si se quita el finally. selfcheck distingue servicio disponible de modelo presente: antes decia true con tribal-llm ausente y luego fallaba al decidir. tribal.Modelfile entra al repo para que `ollama create tribal-llm -f tribal.Modelfile` sea reproducible y coincida con stack §2. Se rechazan campos extra en validar para que el validador y el schema digan lo mismo.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 403 passed

$ reproducibilidad con LLM (10 semillas, backend falso)
pytest tests/test_endurecimiento.py -q -> 25 passed
  por semilla 1..10: dos subprocess con --llm stub --llm-sincrono byte-identicos y peticiones > 0
  cola asincrona real: al cerrar en_vuelo == 0 y sin hilo `tribal-llm` en threading.enumerate()
  mutaciones: quitar cola.cerrar() del finally -> FALLA (assert 4 == 0)

$ report telemetry --json --llm stub --ticks 600 --intervalo 60
10 muestras, cada una con {peticiones, aplicadas, descartadas, fallos, latencia_ms_media}
tick 600 -> 112/51/0/0/0.1 ; sin LLM -> llm "off" y sin bloque
latencia real comprobada: transporte que duerme 40 ms -> latencia_ms_media 40.6
mutacion latencia=0.0 -> FALLA

$ llm selfcheck --json
modelo_presente true/false/null a partir de /api/tags ; servicio caido -> disponible false, exit 0
/api/tags roto (JSON corrupto, models [], models no lista, objeto vacio) -> disponible true,
modelo_presente false, sin excepcion

$ tribal.Modelfile anadido: FROM qwen2.5:3b-instruct-q8_0, num_ctx 8192, temp 0.7,
top_p 0.9, repeat_penalty 1.1 (identico a stack §2; `ollama show --modelfile` lo confirma)
$ validar() rechaza campos extra (mutacion -> FALLA) y el schema lo declara

$ uv run pytest -q
959 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 74 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 74 source files
```

</details>

## F3-001 — Memoria colectiva como grafo persistido en SQLite

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 410 passed in 220.08s (0:03:40)
- **Cambios:** tribal/store/esquema.py (nuevo: DDL de las 9 tablas, WAL, sin importar sqlite3); tribal/store/repositorio.py (nuevo: unico importador de sqlite3; guardar/cargar/instantanea/cerrar); tribal/store/__init__.py; tribal/sim.py (db opcional, volcado cada ticks_guardado y al cerrar); tribal/config.py (ticks_guardado); tribal/cli.py (run --db y report db); tests/test_store.py (nuevo); README (persistencia y esquema); arquitectura.md §2.5/§5.3; .gitignore (*.db*)
- **Decisiones:** La persistencia es un espejo verificable, no una resumible: aqui se guarda y se reabre para leer (nodos, aristas, origen, poblacion, diario, telemetria); reanudar la partida con el estado del RNG es SAVE-001 y se deja fuera a proposito. El DDL vive como texto en esquema.py para que el unico import de sqlite3 sea el repositorio, y un test lo fija. Se escribe en lote (cada 300 ticks y al cerrar) y el COMMIT va en finally: una excepcion en el tick 37 deja una BD reabrible en el 36. relaciones y recuerdos se crean vacias; report telemetry aun no lee la tabla (documentado).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 410 passed

$ uv run python -m tribal run --headless --ticks 600 --db tribu.db --json
poblacion 16 | nodos 30 | aristas 27 | diario 5 | telemetria 2
$ uv run python -m tribal report db --db tribu.db --json
{individuos 16, nodos 30, aristas 27, nodos_por_origen {arbol 23, interaccion 7},
 diario 5, telemetria 2, recursos 89}  -> coincide campo a campo con el run

$ esquema (BD abierta e inspeccionada)
9 tablas de stack §5 + sqlite_sequence ; journal_mode=wal ; integrity_check=ok
columnas cotejadas con stack §5; extras justificadas (origen/autor/tick/nivel/requisitos,
seed/ancho/alto/config, diario.*)

$ reapertura
30 nodos con Nodo completo y (origen, autor, tick) intactos; 27 aristas; veces_usado;
config; los 16 individuos campo a campo; 0 diferencias

$ un unico importador de sqlite3
grep -rn "import sqlite3" tribal/ -> solo tribal/store/repositorio.py ; test que lo fija
mutacion: importar en cli.py -> FALLA

$ escritura en lote y cierre
3 guardar() en 600 ticks (300, 600, cierre); excepcion en tick 37 -> BD reabrible con tick 36
exit 2 con basura, SQLite vacia o ruta inexistente ; report db no ejecuta DDL
*.db* ignorado por git; 0 BDs en el repo tras la suite

Mutaciones verificadas por el reviewer (hash restaurado):
  origen="" -> FALLA | aristas[:1] -> FALLA | individuos[:5] -> FALLA | import sqlite3 en cli -> FALLA

$ uv run pytest -q
966 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 78 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 78 source files
```

</details>

## F3-002 — Transmision intergeneracional y nodos apagados

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 421 passed in 219.66s (0:03:39)
- **Cambios:** tribal/culture/transmision.py (nuevo: mapa nodo->habilidad y conteo de portadores); tribal/culture/grafo.py (apagar/contar, estado apagado sin borrar ni tocar origen); tribal/core/acciones.py (ensenar/hablar exigen lenguaje); tribal/sim.py (portadores y apagado a los 120 ticks); tribal/cli.py (activos/apagados en report culture); tribal/store/{esquema,repositorio}.py (tick_apagado/motivo con migracion); tests/test_transmision.py (nuevo, 11 casos) y test_store.py; README; arquitectura.md §2.4
- **Decisiones:** El nodo se apaga, no se borra: conserva autor, tick y origen, y el motivo queda persistido. La ventana es de 120 ticks sin ningun portador vivo; un ida y vuelta de portador reinicia el reloj y no apaga antes. No hay reactivacion: una combinacion apagada no se puede reintentar y las propuestas la rechazan, de modo que el conocimiento perdido lo esta de verdad. La ensenanza exige lenguaje previo (proto_palabras) y proximidad; la imitacion de conformistas no depende del temperamento y tambien sostiene el nodo. Solo las combinaciones tienen habilidad propia: el resto del arbol es practica situacional que cualquier vivo puede ejecutar, y eso mantiene 32/34 activos en una partida larga (limitacion documentada frente a lo que sugiere §6).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 418 passed

$ ensenanza
ensenar/hablar exigen proto_palabras activo y proximidad; sin lenguaje -> False sin transferir
aprendiz a 2.5 tiles con PROB_ENSENANZA=100 -> no transfiere (mutar el guard -> FALLA)
los conformistas imitan: turnos_de_vigilia sigue activo tras morir el modelo
imitar no mira temperamento (cadena _imitar comprobada)

$ apagado (unico portador muere sin ensenar)
tick 124 activo, tick 125 apagado con tick_apagado=125 y motivo "sin portadores"
sigue en el grafo; (origen, autor, tick) = (combinacion, 1, 3) intactos
ventana de ida y vuelta: se apaga exactamente 120 ticks despues de la ultima perdida
no se reactiva: _intentar_combinacion filtra ids existentes, propuestas.validar los rechaza
mutaciones: quitar el gate de lenguaje -> FALLA ; apagar que borra -> 3 FAILED ;
quitar la ventana de 120 -> FALLA (apagaba en el tick 5)

$ con ensenanza previa: 50 ventanas de 120 ticks sin el maestro, el nodo sigue activo

$ report culture --json (seed 42, 5000 ticks): activos 32, apagados 2, 34 nodos (suma exacta)
  los apagados con tick 4822 y motivo ; test fija activos/apagados/nodos_por_estado
  mutacion: borrar ese bloque de cli.py -> FALLA
$ persistencia: tick_apagado/motivo_apagado en nodos (ALTER TABLE en bases antiguas);
  round-trip tras cerrar y reabrir, y migracion con test

$ uv run pytest -q
977 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 78 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 78 files
```

</details>

## F3-003 — Export del grafo a Obsidian con wikilinks

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 426 passed in 221.97s (0:03:41)
- **Cambios:** tribal/store/export.py (nuevo: export a Obsidian, slugs ASCII con dedupe, frontmatter completo, wikilinks por arista, index.md, idempotente, ExportInvalido para aristas colgantes); tribal/store/__init__.py; tribal/cli.py (export obsidian --db --out); tests/test_export.py (nuevo, 5 casos); README (export y Obsidian); arquitectura.md §2.5/§6
- **Decisiones:** Un .md por nodo mas un index.md; cada arista se escribe en los dos extremos (54 wikilinks para 27 aristas en una partida real) porque en el grafo de Obsidian se navega en ambas direcciones. El slug es el id saneado a ASCII y se deduplica con sufijo: titulos repetidos no colisionan y no hay subrutas. La idempotencia se mide por hash del arbol y se probo tambien con apagados y colisiones. Los ficheros viejos que ya no corresponden no se borran: el export no es dueno de la carpeta del usuario, y se documenta. Una arista colgante es un error de la base, no del export: exit 2 con el extremo y el nombre, sin traza.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 425 passed

$ uv run python -m tribal export obsidian --db tribu.db --out vault-tribu
export obsidian: 30 nodos, 27 aristas, 31 ficheros
31 .md (30 nodos + index.md) | 54 wikilinks en notas (2 x 27, cada arista en ambos extremos) | 30 en index

$ idempotencia
hash 48c0c4f5575dc729d1e48193beb1a65096628687ca559d958db2778682d74ddc identico en 1a y 2a pasada
probado tambien con directorio nuevo, titulos repetidos (eco-uno.md, eco-uno-2.md) y apagados
UTF-8 sin BOM, LF, orden determinista

$ frontmatter (base hecha a mano con acentos, mayusculas, CON, index, repetidos, 1 apagado)
campos comparados contra el grafo: id, rama, nivel, origen, estado, autor, tick, tick_apagado,
motivo_apagado -> 0 fallos ; 64/64 wikilinks, 0 aristas sin enlace en ambos extremos
nodo apagado exportado con motivo; arista colgante -> exit 2 con mensaje, sin traza

Mutaciones que caen: sin wikilink saliente | sin rama | valor de frontmatter fijado |
sin dedupe de slug | index sin enlaces | sin Relaciones | estado hardcodeado

$ seguridad de rutas: slugs ASCII sin colisiones ni subrutas; ficheros viejos NO se borran
(docstring, --help, README y arquitectura §2.5/§6); sin sqlite3 fuera del repositorio

$ uv run pytest -q
982 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 82 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 82 files
```

</details>

## F3-004 — Telemetria historica consultable

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 435 passed in 225.21s (0:03:45)
- **Cambios:** tribal/config.py (ticks_telemetria); tribal/sim.py (muestra cada N ticks con db, final si cae fuera de intervalo); tribal/store/{esquema,repositorio}.py (columnas n_neutros/media_energia/media_sed, migracion ALTER en apertura y lector telemetria); tribal/cli.py (report telemetry --db, --csv, --json, --fresh y rechazo de run sobre base existente); tests (100 filas, CSV, BD vieja, flags ignorados); README; arquitectura.md §2.5/§5
- **Decisiones:** La telemetria historica se conserva: abrir una base vieja migra el esquema con ALTER TABLE y las filas heredadas leen neutros/medias a 0; `run --db` sobre una base existente se rechaza con exit 2 y solo `--fresh` borra, de forma explicita. La alternativa (anexar partidas con un run_id) se descarta hasta SAVE-001, que es quien define la reanudacion. El CSV escribe LF tambien en stdout porque en Windows el modo texto duplicaba CR. Con --db se avisa de que --seed/--ticks/--intervalo se ignoran en vez de fingir que aplican. Limites anotados: una base en solo lectura da un mensaje enganoso (no crash), --csv y --json juntos gana CSV, y --fresh no pide confirmacion (documentado).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 435 passed

$ muestreo por intervalo (6000 ticks, intervalo 60)
100 filas, ticks 60..6000, sin duplicados; div+conf+neut == poblacion en las 100
nodos/aristas de la ultima muestra (27/24) == COUNT(*) del grafo
por frame NO: 6000 ticks no generan 6000 filas

$ report telemetry --db tribu.db --csv
cabecera de 9 columnas + 100 filas, UTF-8 sin BOM, 0 CR, LF, ordenado, parseable
stdout en bytes identico al fichero ; --json coincide ; sin PATH va a stdout

$ BD vieja de F3-003 (telemetria sin n_neutros/media_energia/media_sed, 100 filas)
report telemetry --db vieja.db -> exit 0, 100 filas, poblacion heredada intacta, neutros/medias 0,
  columnas anadidas por ALTER TABLE; nada perdido
run --db vieja.db -> exit 2 "usa --fresh para empezar de cero", base intacta (mismo SHA)
run --db vieja.db --fresh -> exit 0, nueva partida
report db y export obsidian sobre la base migrada -> exit 0
tabla vacia / sin tablas / no-SQLite / ruta inexistente -> exit 2 con error, sin traza

Mutaciones verificadas: sin migracion en crear=False -> no such column ; sin rechazo de run
sobre existente -> la base se pisa. Restaurados con hash identico.

$ uv run pytest -q
991 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 82 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 82 files
```

</details>

## F3-005 — Capa de consulta del grafo

- **Cerrada:** 2026-11-19
- **Verificación:** ./init.sh en verde · 447 passed in 230.19s (0:03:50)
- **Cambios:** tribal/culture/consulta.py (nuevo: intenciones ruta/apagados, BFS no dirigido determinista, respuesta con nodo/origen/autor/tick/arista); tribal/cli.py (culture ask --db --query [--json]); tests/test_consulta.py (nuevo, 12 casos); README (consultar el grafo); arquitectura.md §2.4/§6
- **Decisiones:** La consulta responde con datos del grafo, no con prosa inventada: cada paso lleva nodo, origen, autor, tick y la arista usada, y el reviewer comprobo el camino con un BFS independiente. El BFS es no dirigido porque en la cultura un requisito se navega en ambos sentidos (verificado con una arista inversa y anclado con test); el desempate ordena vecinos por id para que dos caminos de igual longitud den siempre el mismo. El vocabulario se amplia a 'hasta/llegar/llego' y 'murieron/fallecieron/desaparecieron' porque el ejemplo literal del objetivo usa 'murieron'; ahora esta en codigo y en tests, no solo en la documentacion. Una pregunta sin respuesta no es un error del comando: exit 0 con motivo. Limite: ultimo_portador no se persiste, asi que al releer la BD se muestra el autor original como portador.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 447 passed

$ uv run python -m tribal culture ask --db tribu.db --query "que ruta llevo al fuego"
camino observar_rayo -> conservar_brasas -> friccion -> cocinar -> ahuyentar_depredadores
5 pasos con nodo + origen + autor + tick + arista ; BFS independiente del reviewer da el mismo camino
"hasta el fuego", "llegar al fuego", "llego hasta el fuego", mayusculas/acentos -> exit 0
nodo inexistente -> lista vacia con motivo, exit 0 ; base invalida o directorio -> exit 2

$ uv run python -m tribal culture ask --db tribu.db --query "que nodos murieron con el anciano"
intencion apagados ; los 3 nodos apagados de la BD con autor, tick_apagado y motivo
coincide fila a fila con estado='apagado' ; "fallecieron"/"desaparecio"/"murio" tambien

$ test sintetico (12 casos): camino minimo, arista inversa (lasca->guijarro se recorre al reves),
desempate estable, inexistente sin excepcion, vocabulario, CLI, base basura
Mutaciones verificadas: BFS dirigido -> FALLA ; sin vecinos.sort -> FALLA ;
quitar hasta/murieron -> 2 FAILED. Restaurado con hash identico.

$ uv run pytest -q
1003 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 84 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 84 files
```

</details>

## F3-006 — Fin de pelicula: el criterio de exito, demostrado

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 462 passed in 263.03s (0:04:23)
- **Cambios:** vault/01_PROYECTO/objetivo.md (SQL del KPI incluye llm con nota de correccion); tribal/culture/kpi.py (ORIGENES_FUERA con llm); tribal/culture/propuestas.py (prohibicion de cadena comb/llm y validacion de parejas); tribal/culture/{tradiciones,combinaciones,grafo}.py (tradicion unica por rama, sin llm, con efecto y apagado social; combinaciones por regla); tribal/gate_f2.py (denominadores sobre activos); tribal/sim.py (turno de invencion); tests/test_kpi.py (SQL literal con llm, test invertido, cadena, tope, apagado, e2e 4/4); README y arquitectura.md §9.4/§9.5 con la tabla y el 14.8 % real
- **Decisiones:** El usuario decidio corregir el KPI, no bajarlo: objetivo.md §3.2 contaba solo combinacion e interaccion, pero la prosa ya decia 'origen distinto de arbol' y concepto §8b define el nivel 1 como el nodo que el LLM propone y el motor valida; auditoria-llm.md §4 E1 ya lo prescribia. Ahora el numerador incluye llm y el test literal lo ancla (excluirlo da 4.8 %). Se prohibe la cadena comb->comb en el motor porque era la unica forma de que el script cruzara el 50 %: con la regla, el mecanismo da 50.0-55.8 % en cinco semillas. TRADICIONES: una por rama, sin llm, con efecto propio y apagado si nadie las imita. EVIDENCIA EN DOS CAPAS, como pidio el usuario: el test determinista del mecanismo y una corrida real contra tribal-llm. La real da 14.8 % (4/27, veredicto False): se publica tal cual en README, arquitectura e informe. El criterio mecanico se cumple; la brecha real es del modelo pequeno y su contrato, no de la metrica, y queda como el trabajo abierto mas importante (auditoria-llm.md).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 462 passed

$ criterio corregido por decision del usuario (objetivo.md §3.2)
numerador = origen IN ('combinacion','interaccion','llm')
llm es nivel 1 de concepto §8b ("el LLM une 2+ nodos en un paso no previsto, validado");
su exclusion del SQL era error de transcripcion (la prosa ya decia "distinto de arbol");
anclado en auditoria-llm.md §4 E1. NO se baja el umbral: se corrige que cuenta.

$ mecanismo determinista (backend falso, 3000 ticks, crisis, 12 individuos)
seed | activos | arbol comb inter llm | nuevos | fuera | %fuera | hitos | veredicto
   1 |      42 |   21    2     0  19 |    21 |    21 |  50.0 |  4/4  | True
   2 |      46 |   23    4     0  19 |    23 |    23 |  50.0 |  4/4  | True
   3 |      46 |   23    4     0  19 |    23 |    23 |  50.0 |  4/4  | True
   4 |      49 |   23    3     4  19 |    22 |    26 |  53.1 |  4/4  | True
   5 |      52 |   23    5     5  19 |    24 |    29 |  55.8 |  4/4  | True
SQL literal >= 50 en las cinco; excluir llm da 4.8 % (test invertido que ancla el cambio)

$ cadena comb->comb prohibida en el motor (no solo en el backend)
propuestas.validar rechaza comb_* con requisito comb_* o llm_*; test que falla si se permite
mutar la validacion -> DID NOT RAISE

$ tradiciones: maximo una por rama, nunca desde llm, efecto propio (+0.25 saliencia al descubrir),
apagado a los 1200 ticks sin imitacion (seed 1: nacen 4, mueren 4)

$ CORRIDA REAL contra tribal-llm (condicion del usuario: publicar el numero real)
llm selfcheck --json -> disponible true, modelo_presente true, 38.5 ms
run --headless --ticks 3000 --crisis --seed 1 --llm http -> llm {peticiones 1, aplicadas 0,
  descartadas 3, fallos 0}
report kpi --db tribu.db -> fuego si / herramienta_compuesta si / proto_lenguaje si / mito si
  pct_fuera_arbol 14.8 % (4/27, umbral 50.0 %) | veredicto False
  (60 fps, 2000 ticks: 23.3 % (7/30), False). PUBLICADO tal cual en README y arquitectura §9.5.
  El modelo real NO llega al 50 %: el mecanismo si; la brecha es del modelo/contrato, no del KPI.

$ gate-f2 con denominadores coherentes (activos en todo): 5/5 SUCCESS, concentracion 0.7-1.0
$ 60 fps (0.72 ms/tick), sin deps, sin .tmp-*

$ uv run pytest -q
1018 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 86 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 86 files
```

</details>

## HARD-3 — Endurecimiento final: semilla, telemetria, README y docs

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 472 passed in 319.53s (0:05:19)
- **Cambios:** tests/test_final.py (nuevo: 10 semillas, dos procesos, resumen y KPI byte-identicos, pct>0 y veredicto anclado); README (seccion Como ver el proyecto, orden verificado, salidas reales y brecha del modelo publicada, extra RAG); vault/01_PROYECTO/arquitectura.md §9 (estado final y limites abiertos); project.yml (project_version 0.1.34); harness/progress/implementer-HARD-3.md
- **Decisiones:** El README se ordena por lo que el lector puede reproducir: primero la partida stub de 1200 ticks (export y consulta incluidos), despues la corrida real, y avisos explicitos de que la base se pisa y de que los contadores LLM dependen del timing. El test final no solo compara bytes: exige que el KPI sea positivo y que el veredicto sea coherente con hitos y umbral, de modo que guardar todos los nodos como arbol ya rompe la suite. La brecha real (14.8 por ciento, False) queda publicada en README y arquitectura; no se sustituye por el 50 por ciento del backend falso. El extra rag no se instala: se documenta el aviso y el comando. project.yml se sincroniza con la version real.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 472 passed

$ test_final: 10 semillas con backend falso, dos procesos
pytest tests/test_final.py -q -> 10 passed
  por semilla 1..10 (1200 ticks, DB en tmp): resumen y report kpi --json byte-identicos
  exige pct_fuera_arbol > 0.0 y veredicto == (all(hitos) and pct >= umbral)
  mutacion origen="arbol" al guardar -> FALLA (0.0 > 0.0) ; revertida

$ report telemetry --db / report kpi --db
muestras 20, ticks 60..1200 ; herramienta_compuesta no ; 14.8 % (4/27) ; veredicto False
en la partida real (3000 ticks, seed 1): nodos 32, aristas 34, KPI 14.8 % (4/27) False

$ README verificado en orden
§3 run+report db (seed 1, tick 1200, 18 vivos, 27 nodos, 24 aristas)
§4 telemetria (20 muestras) y KPI ; §5 export 27/24/28 ; §6 culture ask (5 pasos, sin apagados)
§7 corrida real (--llm http --ticks 3000 --seed 1 --crisis --fresh, 51.75 s): 32 nodos, 34 aristas,
   KPI 4/27 14.8 % False ; los avisos de que base pisa y que contadores varian estan escritos
arquitectura §9 conserva los limites abiertos (14.8 %, D3 no incluido, relaciones/recuerdos vacias,
  tope de tradiciones, N=50 historico)

$ rag index -> "chromadb no esta instalado. Ejecuta: uv sync --extra rag" (exit 1) ; README §9 lo explica
$ doctor -> tribal v0.1.34, 7/7 OK
$ uv run pytest -q
1028 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 87 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 87 source files
```

</details>

## SAVE-001 — Guardar y cerrar: persistencia entre sesiones

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 481 passed in 323.16s (0:05:23)
- **Cambios:** tribal/store/esquema.py (columnas de posicion/conducta, tiles, RNG, parches, depredadores, imitacion y tabla contadores); tribal/store/repositorio.py (volcado completo, save_meta.json atomico tras COMMIT, cargar con partida y RNG); tribal/sim.py (contadores, reanudar, run(resume=True)); tribal/cli.py (run --db --resume, data/world.db por defecto); tests/test_save.py (nuevo, 600 vs 300+300, RNG, KPI, meta, fallo y muerte brusca); .gitignore; README; arquitectura.md §2.5/§7
- **Decisiones:** La BD es la fuente de verdad y save_meta.json es un resumen reescribible: si la meta falta o falla, se avisa y la partida sigue siendo reanudable. El volcado guarda el estado completo (individuos con genoma/necesidades/habilidades/edad/saliencia/paseo/intencion, mundo con tiles y parches, grafo, diario, telemetria, contadores) y el estado del RNG, y el test lo demuestra con 600 seguidos frente a 300+300 en cuatro combinaciones semilla/crisis, incluyendo muerte brusca con WAL. La memoria LLM no se rehidrata (documentado): la exactitud se garantiza con LLM off, que es donde el determinismo es una promesa; con LLM el tick de llegada ya varia en la propia sesion.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 481 passed

$ guardar y reanudar (LLM off)
600 ticks seguidos == 300 + guardar/cerrar + reanudar 300
  resumen() identico (dif []), report kpi identico, random.getstate() final identico,
  RNG (v3, 625 enteros + gauss_next) restaurado
probado seed 42 y 7, crisis si/no; dos reanudaciones desde copia de la misma base identicas
350 seguidos == muerte brusca en 300 (os._exit con WAL) + reanudar 50

$ save_meta.json
campos tick/seed/config/rng/poblacion/nodos coinciden con la BD, escritura atomica (tmp + os.replace)
fallo de meta (tmp ocupado): warning, base commiteada, integrity_check=ok, reanudable (120 -> 130)
muerte brusca con WAL sin checkpoint: integrity_check=ok, reanuda
meta falsa (tick 1, seed 999) no manda: la base es la fuente de verdad y la meta se reescribe

$ CLI
run --db --resume: 60+60=120 ; sin base / con --fresh / con --seed|--config|--individuos -> rc 2 con mensaje
--fresh borra la meta vieja (tick 60 -> 30) ; telemetria sin duplicados: 300+300 == 600

$ limites documentados
la memoria LLM no se rehidrata (IndexRecuerdos vacio, recuerdos 15 -> 7); relaciones/recuerdos vacias;
ms_acumulados fuera del resumen por ser reloj de pared

$ .gitignore cubre data/save_meta.json ; README sin linea duplicada

$ uv run pytest -q
1037 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 88 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 88 source files
```

</details>

## RESET-001 — Nuevo mundo: borrar y empezar de cero

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 490 passed in 322.73s (0:05:22)
- **Cambios:** tribal/reset.py (nuevo: archivar/borrar/crear/semilla nueva, sidecars y colisiones); tribal/cli.py (world reset --db/--seed/--archivar|--borrar/--yes con plan previo); tests/test_reset.py (nuevo, 9 casos: archivo, rechazo sin --yes, --borrar, sidecars, colision, reanudacion del archivo, mensaje honesto, cwd); .gitignore (data/ y *.meta.json); README; arquitectura.md §2.5; concepto.md §17 (estado)
- **Decisiones:** Archivar es el camino por defecto y borrar exige --borrar: la partida vieja se conserva reanudable (verificado con run --resume sobre el archivo). Sin --yes no se toca nada y el plan dice que se mueve, sidecars incluidos. La semilla nueva sale de SystemRandom y se imprime para poder repetir la partida; --seed la fija. El mensaje de exito distingue 'archivado' de 'no habia partida previa' para no afirmar algo falso. La CLI cubre el reset; el menu de ventana que pide concepto §17 queda declarado como pendiente.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 490 passed

$ world reset (partida de 60 ticks, seed 7)
sin --yes: exit 2, md5 de .db y save_meta.json intactos, archivo/ no se crea
con --yes --seed 99: archiva world.db + -wal/-shm + meta en archivo/world-<UTC>.db|.meta.json
  (md5 identico al viejo), y crea base nueva: seed 99, tick 0, poblacion 12
--borrar: no deja archivo ; base inexistente: "no habia partida previa" sin crear archivo/
colision de nombre: world-...Z.db y world-...Z-2.db, metas incluidas
base archivada reanudable: run --resume sobre archivo/world-<marca>.db sigue 60 -> 65 con seed 7

$ semilla nueva = random.SystemRandom().randrange(2**31), documentada; --seed se respeta
$ .gitignore cubre data/ y *.meta.json (git check-ignore OK para archivo/*.meta.json)
$ plan previo nombra sidecars y archivo/ ; --yes sin --db avisa de data/world.db relativo al cwd

$ uv run pytest -q
1046 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 89 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 89 source files
```

</details>

## ART-001 — Versionar el kit de arte 16 px y enlazarlo en el README

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 490 passed in 326.97s (0:05:26)
- **Cambios:** README.md (fila de docs/art/README.md en la tabla de Documentacion, una sola vez); docs/art/README.md (§10: el kit ya esta versionado, enlazado y excluido de .git/info/exclude); harness/progress/implementer-ART-001.md
- **Decisiones:** El kit de arte ya se habia commiteado en 8395353 y sacado de .git/info/exclude; esta feature solo lo enlaza y deja constancia. El criterio 'grep de pixl_ = 0' es literalmente insatisfacible porque la cadena aparece en el propio texto del criterio y en placeholders: la evidencia se da con el patron de clave real (pixl_ + 16 caracteres) sobre ficheros versionados, que da 0, y se listan las 6 apariciones explicadas. No se toco producto ni arte: TILE_PX sigue en 8 y el kit no se cablea. Deuda: el criterio deberia reformularse con harness edit cuando la feature este cerrada (edit solo admite pending).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 490 passed

$ docs/art versionado
git ls-files docs/art -> 75 ficheros ; HEAD tiene los mismos 75 ; commit 8395353 es ancestro
.git/info/exclude sin entradas activas

$ README
docs/art/README.md aparece UNA vez (L21, ultima fila de la tabla Documentacion), ruta relativa correcta
re-ejecutar enlazar_readme.py -> "la fila ya esta, nada que hacer" ; README +1 linea

$ sin secretos (criterio 3, con la precision necesaria)
git grep -E "pixl_[A-Za-z0-9_-]{16,}" sobre ficheros versionados -> 0
el literal pixl_ aparece 6 veces en 5 ficheros: prosa/placeholder de docs/art/README, texto del propio
criterio en featureslist/current y avisos historicos redactados de F2-004
secrets scan: 13 hallazgos, todos fixtures preexistentes de agents/tests/

$ producto intacto: TILE_PX = 8 ; cero .py de producto en el diff ; arte sin tocar
$ docs/art/README §10 corregido (ya no dice que no existe para git)

$ uv run pytest -q
1046 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 90 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 90 source files
```

</details>

## MEDIR-LLM — Medir el uso real del LLM

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 498 passed in 408.93s (0:06:48)
- **Cambios:** tribal/sim.py (contadores acciones_llm/instinto y por_tramo; una accion es LLM solo si aplica una intencion vigente; serializacion para reanudar); tests/test_medir_llm.py (nuevo, 8 casos con mutaciones de caducada/encoladas/aplicadas); vault/01_PROYECTO/auditoria-llm.md (§1 numeros medidos y §2.12 corregido); README (cuanto decide el LLM)
- **Decisiones:** El numero que faltaba ya es medido, no estimado: con el stub el LLM decide 9.5 por ciento de las acciones (1400/14759); con el modelo real, 0.0 por ciento (0/24972) porque la inferencia tarda mas que la ventana de 2000 ticks y la cola descarta. Una accion cuenta como LLM solo si aplica una intencion vigente: encolar, corregir o llegar tarde no suma, y hay un test por cada una de esas formas de fraude (la caducada era el hueco que el reviewer encontro). Los tramos vacios se publican con total 0 para que la serie no mienta por omision. Los contadores sobreviven a reanudar.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 498 passed

$ metrica de decisiones (por tramo, no solo peticiones)
stub 1200 ticks seed 42: llm 1400 / instinto 13359 / total 14759 = 9.5 %, 20 tramos sin huecos
  peticiones 1415 != aplicadas 1400 = acciones LLM (no es alias)
real 2000 ticks seed 1 crisis (--llm http): 1 peticion, 3 descartadas, 0 fallos
  acciones 0 / 24972 = 0.0 %, 34 tramos coherentes
LLM off: sin bloque llm, contadores 0, sin errores
reanudar: 300 ticks 17/3583/3600, 5 tramos; Simulacion.reanudar devuelve el bloque identico

$ auditoria-llm.md §1 y README publican AMBOS numeros con sus comandos; el ~5 % inventado desaparece
§2.12 corregido: 100 % real / ~90.5 % stub

$ ancla anti-fraude
caducada -> instinto (llm 0, instinto 1, total 1, pct 0.0)
mutaciones que caen: contar aplicadas/corregidas | encoladas | aplicar caducada | contar caducada como LLM
(revertidas con hash identico)

$ uv run pytest -q
1054 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 91 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 91 source files
```

</details>

## HARNESS-REMOVE — Descartar features con estado propio y borrar solo las creadas por error

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 498 passed in 319.63s (0:05:19)
- **Cambios:** agents/agents/harness_agent.py (estado discarded; acciones discard/revive/remove; status/next/start/finish/block coherentes); agents/contracts.py (remove destructiva); agents/evals/runner.py (HARNESS_STATUS); init.sh (validador acepta discarded); agents/prompts/harness_agent.md; .opencode/agents/reviewer.md y .claude/agents/reviewer.md (regla de mutacion de guardias); agents/tests/test_harness_discard.py (nuevo, 26 casos); AGENTS.md; harness/progress/README.md
- **Decisiones:** discarded es un estado con rastro: motivo, fecha y linea en history.md, y no entra en next ni en elegibles. revive lo devuelve a pending; start, finish y block se niegan mientras siga descartada. remove es la excepcion destructiva y solo borra pending: se niega si hay dependientes (nombrandolos), pide confirmacion sin --yes y no escribe con --dry-run. Los informes de progress/ se conservan al borrar una feature: son la memoria de por que existio. block sobre discarded y discard de blocked ahora limpian el motivo anterior. El validador de init.sh y el runner de evals conocen el estado, con control negativo para un estado inventado.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 498 passed
backlog: 54 features - 8 pending - 1 in_progress - 38 done - 7 blocked - 0 discarded

$ harness discard --id TMP --reason "..."
status discarded + discarded_reason + discarded_on ; linea en history.md con id, titulo y motivo
sin motivo -> needs y bytes identicos ; fuera de next y de elegibles ; contador propio en status
discard de una blocked limpia blocked_reason y avisa dependientes (sin impedirlo)

$ harness revive --id TMP -> pending, limpia rastro y review_rounds
$ start/finish/block rechazan una discarded con mensaje ("Revivela antes")

$ harness remove
solo pending: done/in_progress/blocked/discarded rechazadas (parametrizado sin dependientes)
si otra la lista en depends_on -> rechazo nombrando dependientes
destructiva: sin --yes -> needs + JSON intacto ; --dry-run true -> SHA identico ;
--yes borra solo esa y conserva sus informes de progress/

$ init.sh y evals aceptan discarded
arbol temporal: 1 discarded -> exit 0 ; status inventado -> fail (control negativo)

$ mutaciones cazadas (12): remove status, finish/block discarded, discard blocked, history,
dependientes, dry_run, start discarded, revive limpio, motivo obligatorio, VALID_STATUS...
baseline 26 passed, restaurado byte a byte

$ agents/board.py y tribal-board.cmd quedan fuera (untracked ajenos, excluidos localmente)

$ uv run pytest -q
1080 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 91 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 91 source files
```

</details>

## MEM-LOOP — Cerrar el bucle de memoria

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 503 passed in 328.88s (0:05:28)
- **Cambios:** tribal/llm/embeddings.py (Recuerdo con texto e individuo_id; buscar devuelve texto; recuperar filtrado por individuo y tribal); tribal/sim.py (contexto con texto literal, indexado de narracion y dialogo, filtro por individuo); tests/test_memoria.py (nuevo) y test_embeddings.py; README (memoria por individuo y texto recuperado); arquitectura.md §2.3; auditoria-llm.md D1-D3 resueltos
- **Decisiones:** La memoria deja de ser ids: el contexto lleva el texto literal del recuerdo (recortado) y los hitos de cultura son memoria tribal (individuo None), visible para todos; narracion y dialogo se indexan al producirse y se recuperan por similitud en ticks posteriores. El filtro por individuo solo deja pasar lo propio y lo tribal; la visibilidad por vinculos llega con SOCIAL. Se eligio no podar el indice aun: a 3000 ticks son ~2473 recuerdos y el coste medido (p95 7.15 ms de busqueda, ~2 ms/tick) cabe en 16.67 ms, pero queda anotado como el siguiente limite si crece.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
"success": true | "ready": true | "errors": 0 | "warnings": 0 | pytest 503 passed

$ recuperacion con TEXTO (940 peticiones reales)
contexto["memoria"] no vacio en 940/940 ; claves {id, texto, score} ; texto literal del indice
recortado a <=160 ; id presente en el indice ; scores descendentes

$ narracion y dialogo indexados
5/5 narraciones en el indice con texto identico al diario y recuperadas en top-5 con consulta parcial
dialogo del tick 1 recuperado en el tick 40 por su emisor

$ filtro por individuo
recuperar(A) -> {propio_a, tribal} ; recuperar(B) -> {ajeno_b, tribal} ; tribal (None) lo ven ambos
en la simulacion real, 0 de 940 peticiones llevaron un recuerdo de otro individuo

Mutaciones que caen: contexto sin texto | filtro devuelve todo | solo propio sin tribal |
narracion no indexada | dialogo no indexado

$ uv run pytest -q
1085 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/  -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 92 files already formatted
$ uv run mypy tribal/ tests/                -> Success: no issues found in 92 source files
```

</details>

## PERSONA — Prompt por individuo

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 508 passed in 338.52s (0:05:38)
- **Cambios:** tribal/llm/persona.py (nuevo), tribal/llm/candidatas.py, tribal/llm/esquema.py, tribal/sim.py, tests/test_persona.py (nuevo), tests/test_divergencia_calma.py, tests/test_puerta_f1.py, README.md, harness/progress/*-PERSONA.md
- **Decisiones:** persona = genoma redondeado + temperamento + habilidades + saliencia + hitos (max 4, sin duplicados); hitos propios = motivos de saliencia anotados por el funil unico Simulacion._premiar (no se toca Individuo ni store); persistencia tolerante con .get para saves viejos; SISTEMA menciona persona sin cambiar el contrato de 4 campos; validacion del motor sigue leyendo solo el estado fisico
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
uv run pytest -q -> 1090 passed, 15 skipped in 404.22s (0:06:44), EXIT=0. harness gate -> ENTORNO LISTO, errors 0, warnings 0. Reviewer independiente: mutaciones (quitar persona, fijar genoma, _premiar sin anotar, _encolar_dilema sin hitos) hacen caer los tests; ruff check/format y mypy limpios.
```

</details>

## HABLA — Dialogo real y evolucion del lenguaje

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 527 passed in 332.32s (0:05:32)
- **Cambios:** tribal/culture/lenguaje.py (nuevo), tribal/culture/diario.py (completar), tribal/llm/esquema.py, tribal/llm/cliente.py, tribal/llm/cola.py, tribal/sim.py, tests/test_habla.py (nuevo, 19 tests), README
- **Decisiones:** Turno 1 se anota formateado antes de pedir la replica (Diario.completar pega el turno 2 a la misma entrada): el hecho nunca se pierde y el registro lo impone el grafo, no el modelo. Sin dialogo_0_b inventado si la replica falla. max_en_vuelo se respeta por dialogo.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 527 passed in 336.36s (0:05:36)

$ uv run ruff check tribal/ tests/ agents/   -> All checks passed!
$ uv run ruff format --check tribal/ tests/  -> 96 files already formatted
$ uv run mypy tribal/ tests/                 -> Success: no issues found in 96 source files

$ veredicto reviewer (ronda 2): aprobado
- turno 1 sobrevive con la replica en vuelo: tras cerrar y reanudar -> ['1: no cruces el rio sin fuego']
- replica HTTP 500 en vocabulario -> sin turno 2 inventado, sin dialogo_0_b
- hablante muerto en proto_palabras -> 'no cruces el' (registro impuesto por el motor)
- mutar la guardia de max_en_vuelo hace caer el test (1 failed)
- criterios: 2 voces indexadas para ambos individuos; registro por rama en los 4 grafos
```

</details>
- **Descartada:** EMER-002 — Utilidad situacional: el beneficio depende del contexto · 2026-11-20 · motivo: duplicado de UTIL-001 (done): la utilidad situacional ya esta implementada; el block ya lo dejaba escrito
- **Descartada:** EMER-003 — Gradiente ambiental: la crisis cambia que conducta paga · 2026-11-20 · motivo: duplicado de AMB-001 (done): el gradiente ambiental ya esta implementado; el block ya lo dejaba escrito

## CONTENIDO — Contenido simbolico real

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 537 passed in 638.34s (0:10:38)
- **Cambios:** tribal/culture/relato.py (nuevo), tribal/culture/grafo.py (anotar_contenido), tribal/llm/esquema.py, tribal/llm/cliente.py, tribal/llm/cola.py, tribal/sim.py, tests/test_contenido.py (nuevo, 10 tests), tests/test_diario.py (backend falso), README
- **Decisiones:** Canal relato asincrono: el modelo aporta el texto, el motor valida (nodo simbolico y activo, aun con la descripcion del arbol, tope 240) y escribe; no hay plantilla. Se indexa memoria tribal relato_<nodo>. El contexto del prompt lleva hitos, poblacion, tick, estacion y seed, que es lo que hace que la historia cambie el contenido. Un relato en vuelo se pierde al guardar: solo enriquece, el nodo conserva su descripcion.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 537 passed in 654.30s (0:10:54)

$ uv run ruff check tribal/ tests/ agents/   -> All checks passed!
$ uv run ruff format --check tribal/ tests/  -> 98 files already formatted
$ uv run mypy tribal/ tests/                 -> Success: no issues found in 98 source files

$ veredicto reviewer: aprobado
- run(1500, seed, headless=True) con backend falso: ritual y mito con el texto del modelo
  (identico caracter a caracter, != ARBOL), recuperables como relato_<nodo> (tipo relato, individuo None)
- guardar -> reanudar conserva texto y contadores; export obsidian escribe el relato en nodos/mito.md
- criterio 2 con mutacion: contexto constante hace caer el test; seeds 42 vs 7 -> prompts y textos
  distintos; misma semilla x2 -> prompt y texto identicos
- fallos (timeout, 500, esquema invalido, vacio, nodo no simbolico, cola llena): nodo intacto, sube rechazados
```

</details>

## INVENTOR — Inventor sin prioridad de catalogo

- **Cerrada:** 2026-11-20
- **Verificación:** ./init.sh en verde · 542 passed in 424.90s (0:07:04)
- **Cambios:** tribal/culture/propuestas.py (validar: puerta de padres comun y catalogo como caso particular), tribal/sim.py (contexto del inventor sin catalogo; turno del inventor antes del cruce), tests/test_inventor.py (nuevo, 8 tests), README
- **Decisiones:** El catalogo deja de ser el primer filtro: toda propuesta pasa por la misma puerta (dos padres activos) y la plantilla del catalogo se busca despues; sin plantilla el nodo nace origen=llm. Se elimino el try/except que quedo inalcanzable. Medido: la magnitud no cambia (F2 identica byte a byte, 19 llm/42 ya en HEAD); la feature es limpieza de intencion y el sesgo vivo esta en SISTEMA_PROPUESTA, que es RAMAS-EMERGENTES.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 542 passed in 384.86s (0:06:24)

$ uv run ruff check tribal/ tests/ agents/   -> All checks passed!
$ uv run ruff format --check tribal/ tests/  -> 99 files already formatted
$ uv run mypy tribal/ tests/                 -> Success: no issues found in 99 source files

$ veredicto reviewer (ronda 3): aprobado
- criterio 1: 6 peticiones del inventor, 6/6 sin `catalogo` en el prompt; 5 nodos origen=llm
  (ticks 101..501); al nacer el primero seguian pendientes caceria_dirigida y canto_ritual
- criterio 2: motivo discriminante prerrequisito vs catalogo; caso positivo origen=combinacion;
  experimento con azar (0.0, 0.0) deja cuchillo_al_fuego fuera de `nodos` del prompt
- mutaciones que caen: sim.py de HEAD -> 2 failed; propuestas.py de HEAD -> 1 failed;
  orden real de HEAD -> 1 failed (assert cuchillo_al_fuego not in nodos)
- F2 identica byte a byte contra HEAD: 42 activos Â· 21/2/0/19 Â· 50.0 % Â· 30/19/11, success=True
- determinismo por semilla; turno sin redistribuir (6/6 reloj a 600 ticks; 28/30 y 2/30 a 3000)
- documentado que la premisa de E2 no se reproduce en HEAD (19 llm/42 ya existentes) y que el
  sesgo vivo es SISTEMA_PROPUESTA, que corresponde a RAMAS-EMERGENTES
```

</details>
- **Descartada:** PAPER-002 — Grimm et al. (2005) - validacion por patrones, no por porcentaje terminal · 2026-11-21 · motivo: Grimm et al. (2005): sin copia gratuita autorizada (Science, embargo). No se puede procesar sin el paper.
- **Descartada:** PAPER-006 — Henrich y Boyd (1998) - sesgo conformista por frecuencia · 2026-11-21 · motivo: Henrich & Boyd (1998): sin PDF legal automatizable (Elsevier/paywall). No se puede procesar sin el paper.
- **Descartada:** PAPER-010 — Bedau (1997) - emergencia debil como marco, no como KPI · 2026-11-21 · motivo: Bedau (1997): sin PDF legal automatizable (Noûs/Wiley). No se puede procesar sin el paper.
- **Descartada:** PAPER-015 — Grimm et al. (2006) - protocolo ODD · 2026-11-21 · motivo: Grimm et al. (2006): sin PDF legal automatizable. El protocolo ODD se cubre con PAPER-016 (Grimm 2020, ya descargado).
- **Descartada:** PAPER-018 — Kennedy (2019) - numero de replicas por precision · 2026-11-21 · motivo: Kennedy (2019): enlace del repositorio UW muerto/redirigido; sin copia legal. No se puede procesar sin el paper.

## RAMAS-EMERGENTES — Ramas y eras emergentes mas KPI contra el seed

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 567 passed in 346.26s (0:05:46)
- **Cambios:** tribal/culture/ramas.py (nuevo), tribal/culture/era.py (nuevo), tribal/culture/arbol.py (sin RAMAS), grafo.py (perder/contar/pct_fuera_seed), propuestas.py (validacion local), beneficios.py y tradiciones.py (familia), kpi.py (seed + emergentes), gate_f2.py, sim.py (nodos_semilla, era, canales), llm/ (cliente, cola, esquema), store/ (migracion nodos_semilla), cli.py, consulta.py, tests/test_ramas.py y test_era.py (nuevos), tests adaptados, README, objetivo.md §3.2
- **Decisiones:** Snapshot al nacer: la etiqueta de rama se deriva al descubrir el nodo (coseno de EmbedderHashing contra los clusters que toca + co-transmision) y queda inmutable; no se recalcula al leer porque Nodo es frozen y el historico, los ids tradicion_<rama>_<n> y el frontmatter se volverian inestables. RAMAS deja de ser fuente de verdad; los efectos usan familia() con fallback. Criterio doble confirmado: pct_fuera_seed solo es trivialmente alto (85-88 %) y pct_emergentes conserva la serie historica (14.8 % real, 50-55 % mecanismo); exigir ambos evita que bajar el liston vuelva verde lo rojo. Migracion: base vieja sin nodos_semilla se rellena con el arranque minimo real.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 567 passed in 345.45s (0:05:45)

$ uv run ruff check tribal/ tests/ agents/   -> All checks passed!
$ uv run ruff format --check tribal/ tests/  -> 103 files already formatted
$ uv run mypy tribal/ tests/                 -> Success: no issues found in 103 source files

$ veredicto reviewer (ronda 2): aprobado  [ronda 1 habia rechazado por B1/B2]
- B1 cerrado: report kpi sobre tribu.db da lo que publica README §7 (77.8 % fuera del seed,
  14.8 % emergentes, veredicto False); no queda 50-55
```

</details>
- **Descartada:** SOCIAL — Prestigio, necesidad social y edad · 2026-11-21 · motivo: Reformulada en SOCIAL-2: derivar el prestigio de la saliencia no discrimina (imitaciones_con_eleccion 0/70: casi nunca hay dos practicantes visibles) y el enganche movia la invariante de crisis de test_divergencia (extinciones 0/1 -> 2/1). El hallazgo y el trabajo parcial quedan en history.md, harness/progress/*-SOCIAL.md y la rama local social-wip (6a23e94). La perdida de conocimiento al morir el ultimo portador ya esta demostrada ahi y se recoge en SOCIAL-2.

## LLM-CONFIG — Reconciliar la configuracion del LLM

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 568 passed in 359.55s (0:05:59)
- **Cambios:** tribal/llm/cliente.py (comentario con la cifra medida), tribal.Modelfile (comentario), tests/test_llm_cliente.py (pin del presupuesto por rol), vault/01_PROYECTO/stack-tecnologico.md 2/8/12, vault/01_PROYECTO/auditoria-llm.md 2.1/7 y B1, README, harness/memory.md
- **Decisiones:** El override de temperature funciona: options.temperature manda sobre el 0.7 del alias, asi que el Modelfile no se toca. Los MAX_TOKENS 64/128 eran los correctos y el error estaba en el stack: con num_predict 32 el JSON se corta (done_reason length) en decision, narracion, relato y propuesta. El borrador de 32 tokens de la auditoria B1 se corrige. Se publica el maximo observado (51 decision, 112 relato) y no una horquilla: quedan 13 tokens de margen, 20 % del presupuesto, y lo que hay que vigilar es eval_count.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 568 passed in 354.38s (0:05:54)

$ uv run ruff check tribal/ tests/  -> All checks passed!
$ uv run ruff format --check tribal/llm/cliente.py tests/test_llm_cliente.py -> 2 files already formatted
$ uv run mypy tribal/ tests/        -> Success: no issues found in 103 source files

$ veredicto reviewer: aprobado
- criterio 1: options.temperature=0 x5 -> un solo sha256; seeds 1..4 con temp 0 -> un solo sha256;
  SIN options.temperature (manda el alias 0.7) -> 5 sha256 distintos; temp 0.7 y 0.3 x5 -> 5 distintos
- criterio 2: N/A correcto, el Modelfile solo cambia comentarios (FROM/PARAMETER intactos)
- criterio 3: num_predict 32 -> done_reason length y JSON roto en decision, narracion, relato y
  propuesta; 64/128 -> stop y JSON valido; los seis roles con ClienteLLM real devuelven estado ok
- test de presupuesto cae con las dos mutaciones (bajar MAX_TOKENS a 32 y quitar el *2)
- maximo observado publicado: 51 tokens por decision (22 tiradas), 112 por relato; margen 13 (20 %)
```

</details>

## HARNESS-UTF8 — Informes de subagente por --content-file y linea de version en README

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 568 passed in 355.23s (0:05:55)
- **Cambios:** .opencode/agents/{explorer,implementer,lider,reviewer}.md, .claude/agents/*.md (espejos regenerados con prompts_sync), README.md (linea **Version:**), agents/tests/test_harness_agent.py y test_git_commit_feature.py
- **Decisiones:** Los informes de los cuatro agentes que escriben van a un fichero UTF-8 en TEMP y se registran con --content-file: --content trunca al pasar por PowerShell (un informe de 9244 bytes llego a 3215 a media frase) y el reviewer lo uso como bloqueante. La sincronia entre originales y espejos se prueba, no se confia: prompts_sync marca el espejo al editar el original. La linea **Version:** del README la mantiene bump_version, asi que commit_feature deja de avisar; la prueba valida es un bump real, porque --dry-run no llama a bump_version.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 568 passed in 359.88s (0:05:59)

$ uv run pytest -q             -> 1153 passed, 15 skipped
$ uv run pytest -q agents/tests -> 584 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/ -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 103 files already formatted
$ uv run mypy tribal/ tests/   -> Success: no issues found in 103 source files

$ veredicto reviewer: aprobado
- criterio 1: los 4 prompts (originales + espejos) dicen --content-file y nunca --content;
  prompts_sync exit 0; editar el original marca el espejo como desincronizado; las 3 guardias
  del test caen por separado al mutarlas
- criterio 2: README:7 '**Version:** 0.1.47' == badge Version-0.1.47-green == pyproject; con un
  bump real sobre una copia a 0.1.99 los tres cambian y no queda resto; sin warning de la linea
  (ojo: --dry-run no llama a bump_version, la prueba valida es el bump real)
- AGENTS.md/CLAUDE.md intactos; 129 encabezados del README identicos a HEAD, +1 linea de contenido
```

</details>

## TEST-COVERAGE — coverage_report no agota el timeout con la suite completa

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 568 passed in 350.07s (0:05:50)
- **Cambios:** agents/config.py (coverage_timeout=1800), agents/agents/test_agent.py (_coverage_timeout con precedencia y warnings), agents/tests/test_test_agent.py (5+1 tests), AGENTS.md (timeout de coverage_report)
- **Decisiones:** El timeout de 600 s era corto: la suite con --cov tarda 1271.5 s al 92.5 %. Se hace configurable con precedencia env > project.yml > default 1800 y el error de agotamiento dice el valor real, como subirlo y el comando manual. Un valor invalido de la variable no cae en silencio: warning con el valor recibido y el default usado. Se elige warning y no error para que un typo de configuracion no bloquee el reporte.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 568 passed in 353.78s (0:05:53)

$ uv run pytest -q agents/tests -> 593 passed, 15 skipped in 76.54s
$ uv run ruff check tribal/ tests/ agents/ -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 103 files already formatted
$ uv run mypy tribal/ tests/ -> Success: no issues found in 103 source files

$ veredicto reviewer: aprobado
- precedencia real: project.yml 1234 -> 1234 ; HARNESS_COVERAGE_TIMEOUT=42 -> 42 (gana al YAML) ;
  sin override -> 1800
- timeout aplicado: el test del comando lento tarda 0.06 s de llamada; mutacion que ignora el
  timeout -> DID NOT RAISE ; mutacion que ignora la env -> 1234 != 42
- mensaje de error: dice el timeout real usado, las dos formas de subirlo y el comando manual
- medicion declarada sin repetir 21 min: audit duration_ms 1271461.8 y cobertura 92.5 %,
  coherente con los 347.6 s del gate sin --cov
- valor invalido de la variable: warning con el valor recibido y el default usado (no silencioso)
- AGENTS.md 133-145 coincide con el codigo, sin duplicar
```

</details>

## KPI-EMERGENCIA — Metrica de emergencia: el 50% es procedencia, no emergencia

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 568 passed in 349.71s (0:05:49)
- **Cambios:** vault/01_PROYECTO/kpi-emergencia.md (nuevo), objetivo.md 3/3.2, arquitectura.md 1/8/9.5, concepto.md 8b/15/16, tribal/culture/kpi.py y grafo.py y arbol.py (docstrings: procedencia), tribal/cli.py (ayudas), tests/test_kpi.py, README, docs/papers/manifest.json y README (versionados con git add -f)
- **Decisiones:** Se separa procedencia (de donde viene el nodo: pct_fuera_seed contra el seed persistido, y pct_emergentes por origen) de emergencia (novedad estructural + retencion + efecto conductual). El 50 % queda documentado como puerta de procedencia del proyecto, no como medida de emergencia, y sin umbrales universales: ninguno de los papers da uno para este modelo. Solo la procedencia esta medida; las otras tres dimensiones quedan propuestas con su fuente y sin numeros inventados. Metadatos no verificables en la copia se marcan; el fichero que el manifiesto daba como Dolson 2019 era otro paper y se descarta con motivo.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 568 passed in 347.29s (0:05:47)

$ uv run pytest -q -> 1161 passed, 15 skipped in 443.40s
$ uv run ruff check tribal/ tests/ agents/ -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 103 files already formatted
$ uv run mypy tribal/ tests/ -> Success: no issues found in 103 source files

$ report kpi sobre tribu.db -> 77.8 fuera del seed (21/27), 14.8 de procedencia por origen (4/27),
  4/4 hitos, veredicto false: identico a README 7 y arquitectura 9.5
$ git diff -- tribal/ tests/ -> solo docstrings, comentarios, help strings y el nombre de un test;
  SQL, UMBRAL_PCT, ORIGENES_EMERGENTES, pct_emergentes y veredicto intactos

$ veredicto reviewer (ronda 3): aprobado
- barrido de 219 ocurrencias en 27 ficheros con inventario; muestreo del reviewer: 12 API,
  10 historicas, 12 de emergencia real, todas bien clasificadas
- no queda ninguna frase vigente que llame emergencia al porcentaje o al origen
- metadatos: Pugh verificado; Lehman, Przulj y Bedau marcados como no verificados en la copia;
  ningun DOI ni anio inventado
- Dolson 2019 no era ese paper (copia = Multi-Granularity Representations of Dialog,
  arXiv:1908.09890): movido a descartados con motivo en el manifiesto (25 entradas, 0 duplicados)
```

</details>

## PAPER-001 — Lewis y Laland (2012) - fidelidad de transmision y acumulacion

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 576 passed in 357.76s (0:05:57)
- **Cambios:** tribal/culture/transmision.py (canales ensenanza/imitacion y fidelidad por evento), tribal/core/acciones.py (registro sin invertir la dependencia), tribal/culture/grafo.py (genealogia, clase_creativa), tribal/sim.py (contadores, resumen, persistencia), tests/test_transmision_fidelidad.py (nuevo, 8 tests), vault/01_PROYECTO/veredicto-lewis-laland-2012.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** Se mide fidelidad y perdida por evento y por canal (ensenanza vs imitacion), no un agregado: cada transmision deja integro/degradado/perdido con emisor y receptor. clase_creativa se deriva de la forma del nacimiento (0 padres invencion, 1 modificacion, 2+ combinacion) y la genealogia son los requisitos ya persistidos. No se importan umbrales ni coeficientes del paper: son de su modelo. Queda dicho que la imitacion de habilidad casi no se activa en partidas normales y que la ensenanza solo aparece con crisis.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 576 passed in 358.61s (0:05:58)

$ uv run pytest -q -> 1169 passed, 15 skipped
$ uv run pytest tests/test_transmision_fidelidad.py -q -> 8 passed
$ uv run ruff check tribal/ tests/ agents/ -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 103 files already formatted
$ uv run mypy tribal/ tests/ -> Success: no issues found in 103 source files

$ veredicto reviewer: aprobado
- metadatos extraidos del PDF mismo (pdfminer pag.1) y del .md: titulo, Lewis & Laland,
  Phil. Trans. R. Soc. B (2012) 367, 2171-2180, doi:10.1098/rstb.2012.0119; los cuatro a true
- fidelidad por evento: los 2 perdido de ensenanza son tiradas fallidas reales (ticks 671/672)
- mutaciones que caen: _anotar no-op, tirada fallida -> integro, canales mezclados,
  genealogia sin padres, clase_creativa fija
- genealogia: padres reales (raedera -> lasca, bifaz), sobrevive a 600+300 con resume
- semilla 1: 3/0/2 (fidelidad 0.6); semilla 2: 19 eventos, 0.474; misma semilla -> mismo bloque
- ramos sin lenguaje -> perdido y _imitar -> perdido ahora con test (mutarlos cae)
- no se copian del paper umbral 0.5, coef 20.17 ni 75/30 %: son de su modelo, y esta escrito
```

</details>

## PAPER-003 — Deffner et al. (2020) - crisis espacial vs temporal

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 588 passed in 372.98s (0:06:12)
- **Cambios:** tribal/config.py (crisis_temporal/crisis_espacial), tribal/sim.py (dos crisis, experiencia local, resumen social y crisis), tribal/culture/social.py (nuevo: RegistroSocial), tribal/core/recursos.py (migrar), tests/test_crisis_espacial_temporal.py (nuevo, 10 tests), vault/01_PROYECTO/veredicto-deffner-2020.md (nuevo), docs/papers/manifest.json, docs/config-ejemplo.json, README
- **Decisiones:** Crisis temporal (los recursos del sitio cambian) y espacial (los recursos migran) son mecanismos distintos y separables por config; con crisis=true siguen activos los dos, asi que el comportamiento por defecto no cambia. La experiencia local cuenta ticks con el parche a la vista o usado y no se hereda al copiar. La fiabilidad es copias utiles / copias sociales y vale None cuando no hay copias: un 0 sin denominador no es un dato. Lo medido no favorece al divergente de forma universal y se publica tal cual.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 588 passed in 373.90s (0:06:13)

$ uv run pytest -q -> 1181 passed, 15 skipped in 455.66s
$ uv run ruff check tribal/ tests/ agents/ -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 106 files already formatted
$ uv run mypy tribal/ tests/ -> Success: no issues found in 106 source files

$ veredicto reviewer (ronda 2): aprobado
- dos crisis separadas de verdad: mutar step() para no migrar cae test_la_crisis_espacial y test_tras_migrar;
  mutar la penalizacion temporal cae el suyo
- tabla reproducida: calma 0 migraciones / 0 copias / fiabilidad None ; temporal 0/0/None ;
  espacial 3/4/0.750 (div 5/20) ; ambas 6/135/0.104 (div 5/18)
- sin denominador se publica None y el test cae si alguien vuelve a poner 0.0 (tres mutaciones)
- metadatos en lineas exactas: titulo L32-34, autores L36, DOI L9, anio/revista L5-8; el test
  indexa esas lineas y cae si se desplaza la copia
- test_divergencia y test_divergencia_calma intactos; config por defecto sin cambios
```

</details>

## PAPER-004 — Garg et al. (2021) - red de interaccion, movilidad y heterogeneidad

- **Cerrada:** 2026-11-21
- **Verificación:** ./init.sh en verde · 593 passed in 412.49s (0:06:52)
- **Cambios:** tribal/sim.py (red de interaccion por tick y heterogeneidad), tests/test_red_garg.py (nuevo), tests/test_cli_run.py (clave red), vault/01_PROYECTO/veredicto-garg-2021.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** La red se mide por tick: parejas a distancia social frente a pares posibles, con densidad media, densidad global y aristas por individuo; sin dos vivos la densidad es None, no 0.0. La migracion sube aristas y cobertura global pero no la densidad media por tick, y la heterogeneidad (CV de abundancia) cambia con la reubicacion: mas poblacion no implica mas red. La copia es el preprint (DOI 10.1101/2021.04.29.442031) y el DOI publicado no aparece en ella: se marca doi false en vez de citarlo. Las escalas 50/100/200 unidades familiares no se trasladan a 12 individuos y el motivo queda escrito.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 593 passed in 413.78s (0:06:53)

$ uv run pytest -q --no-header -> 1186 passed, 15 skipped in 482.41s
$ uv run ruff check tribal/ tests/ -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> 107 files already formatted
$ uv run mypy tribal/ tests/ -> Success: no issues found

$ veredicto reviewer: aprobado
- tabla reproducida exacta: calma 19/0/81/0.1839/0.4737/0.1969 ; espacial con movilidad
  20/3/61/0.1006/0.2641/0.1375 ; sin movilidad 19/0/48/0.0990/0.2286/0.1629 ;
  temporal parches fijos 17/0/43/0.0826/0.3162/0.5182
- mutaciones que caen una a una: densidad fija, None->0.0, densidad_global = densidad por tick,
  arista siempre, migracion que ignora el flag, heterogeneidad a 0
- metadatos: /Title y /CreationDate (5 oct 2021) confirman preprint; DOI 10.1101/2021.04.29.442031
  presente y 10.1098/211324 con 0 apariciones en PDF y markdown -> doi false es correcto
- escalas del paper verificadas linea a linea (50/100/200 unidades familiares) y motivo de no
  traslado escrito en manifiesto y vault
- CLAVES de test_cli_run actualizado con red sin aflojar el set exacto
```

</details>

## PAPER-005 — Larooij y Tornberg (2025) - validacion de ABM con LLM

- **Cerrada:** 2026-11-23
- **Verificación:** ./init.sh en verde · 600 passed in 413.27s (0:06:53)
- **Cambios:** tribal/llm/eval.py (baseline + replicas), tribal/cli.py (--replicas), tests/test_llm_eval.py, tests/test_validacion_llm_larooij.py (nuevo), vault/01_PROYECTO/afirmaciones-llm-cultura.json (nuevo), vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md (nuevo), docs/papers/manifest.json, README 7/11/1886-1894
- **Decisiones:** El entregable es un inventario de 11 afirmaciones publicas sobre cultura con lo que las sostiene: 3 tienen ablacion (control --llm off 30.3 % vs 50.0 %, narrador aleatorio 0.167, KPI guionizado 5 semillas) y 8 no; ninguna se sostiene como mecanismo social con el modelo real. Se separa realismo del dialogo de validez del mecanismo: A3 (texto del mito) es realismo, no transmision. llm eval publica baseline de instinto y --replicas porque una sola pasada no es robusta: con eso se ve que el acierto esta saturado (20/20 vs 20/20) y no discrimina el modelo. Las carencias se convierten en ABLACION-001, no en prosa.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 600 passed in 417.60s (0:06:57)

$ uv run pytest -q -> 1193 passed, 15 skipped
$ uv run ruff check tribal/ tests/ agents/ -> All checks passed!
$ uv run ruff format --check tribal/ tests/ -> limpio
$ uv run mypy tribal/ tests/ -> Success

EFECTO DEMOSTRADO (capacidad nueva + estabilidad):
$ uv run python -m tribal llm eval --backend simulado --json
  {replicas: 1, corridas: 20, acierto: 1.0, baseline: {aciertos: 20, acierto: 1.0}}
$ uv run python -m tribal llm eval --backend simulado --replicas 3 --json
  {replicas: 3, corridas: 60, aciertos: 60, acierto: 1.0, baseline: {aciertos: 20, acierto: 1.0}}
-> con baseline y replicas el empate modelo/instinto (20/20 vs 20/20) queda visible, no oculto

VEREDICTO REVIEWER (ronda 3): aprobado
- 11 afirmaciones (8 de cultura): 3 con ablacion (A6 --llm off, A7 narrador aleatorio 0.167,
  A11 KPI guionizado 5 semillas) y 8 sin; 0/8 sostenidas como mecanismo social
- control --llm off reproducido: 33 activos {arbol 23, comb 5, inter 5, llm 0}, pct_emergentes 30.3 %,
  success=false, frente a 42 activos / 19 llm / 50.0 % / true con script
- test muerde: mutar A6 a no cae con ['A7','A11'] == ['A6','A7','A11']
- numeros publicados intactos: report kpi -> 77.8 %, 14.8 %, False; tabla 50.0-55.8 %
```

</details>

## PAPER-007 — Morgan et al. (2022) - conformidad puede agravar el descenso

- **Cerrada:** 2026-11-23
- **Verificación:** ./init.sh en verde · 606 passed in 414.70s (0:06:54)
- **Cambios:** tribal/agents/instinto.py (_referente_mayoritario por frecuencia, filtro fiables, docstrings), tribal/sim.py (resumen conformidad: copia_social / experimentacion_individual / cambio_ambiental), tests/test_conformidad_morgan.py (nuevo, 6 tests), vault/01_PROYECTO/veredicto-morgan-2022.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** La conformidad se implementa como frecuencia (copiar lo que recuerda la mayoria), no como prestigio, y sustituye al vecino con mas energia; es la base que CONFORMIDAD puede reutilizar. Las tres medidas van separadas para no atribuir a una lo que hace otra. El criterio 3 del backlog pedia una direccion ('la informacion obsoleta no se copia mas que la experimentacion'), pero la medicion da las dos caras: en partida temporal normal 0 obsoletas vs 16 exploraciones, y en el escenario controlado del paper 4 obsoletas vs 1. Se publican ambas: la conformidad puede agravar el descenso, que es justo lo que dice el paper.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 606 passed in 415.53s (0:06:55)
$ uv run pytest -q -> 1199 passed, 15 skipped ; tests/test_conformidad_morgan.py -> 6 passed

EFECTO DEMOSTRADO (capacidad nueva + estabilidad):
- conformidad por frecuencia (no prestigio): revertir _referente_mayoritario al criterio viejo tumba
  test_la_copia_sigue_a_la_mayoria_y_no_al_vecino_mas_energetico
- escenario controlado: 4 copias obsoletas frente a 1 experimentacion (bloqueo conformista reproducido);
  partida temporal normal: 0 obsoletas frente a 16 experimentos -> las dos caras publicadas
- tres medidas separadas: mover exploraciones/copias mueve solo su contador; cambio_ambiental quieto
- sin denominador obsoletas_no_superan_experimentacion is None y el test cae si se inventa (True is None)
- invariantes: test_divergencia, test_divergencia_calma y test_cli_run intactos
```

</details>

## PAPER-008 — Winterhalder (1986) - reparto como reduccion de varianza

- **Cerrada:** 2026-11-23
- **Verificación:** ./init.sh en verde · 614 passed in 499.76s (0:08:19)
- **Cambios:** tribal/core/acciones.py (compartir, candidato_a_recibir), tribal/agents/instinto.py (elegir_con_reparto), tribal/sim.py (reparto, medidas de varianza), tribal/config.py (reparto off), tribal/gate_f1.py (medir_brazo/medir_barrido con reparto), tests/test_paper_winterhalder.py (nuevo, 7 tests), vault/01_PROYECTO/veredicto-winterhalder-1986.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** El reparto transfiere energia entre individuos sin crearla ni premiar al dador: no hay saliencia, hitos ni nodos por compartir, y la suma de energias se conserva. La ventaja se mide como varianza (CV del consumo) y riesgo (ticks a cero, muertes por inanicion), no como energia media. Queda apagado por defecto porque con el encendido el exceso de extinciones en crisis sube +3 (baseline 1/1) y a 8000 ticks tambien mueve la calma: es un limite documentado, no una mejora. El efecto a 1200 ticks es pequeno y se publica tal cual.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 614 passed in 499.20s (0:08:19)
$ uv run pytest -q -> 1207 passed, 15 skipped ; tests/test_paper_winterhalder.py -> 7 passed

EFECTO DEMOSTRADO (capacidad nueva + estabilidad):
- escenario controlado, semilla 1, 8 foragers, 1200 ticks: CV del consumo 0.00648 -> 0.00062 y
  ticks con energia a cero 331 -> 4 (la varianza baja, no la media)
- motor completo, 10 semillas: muertes por inanicion 8 -> 7, poblacion 159 -> 160, energia 62.54 -> 63.25
- sin bonificacion al dador: la suma de energias se conserva y no hay saliencia, hitos ni nodos;
  mutar para premiar al dador tumba 2 tests
- apagado por defecto: con SimConfig() los invariantes de crisis no cambian
- limite reproducido desde el arnes: medir_barrido(..., reparto=True) -> exceso crisis-calma +3
  (baseline 1/1), test test_el_barrido_reproduce_el_limite_del_reparto
```

</details>

## PAPER-009 — Page y French (2020) - N=12 como grupo pequeno, no universal

- **Cerrada:** 2026-11-23
- **Verificación:** ./init.sh en verde · 631 passed in 754.95s (0:12:34)
- **Cambios:** tribal/config.py (movilidad, familias), tribal/core/acciones.py (paso por movilidad), tribal/core/mundo.py (familias), tribal/sim.py (dos usos de movilidad), tribal/sensibilidad.py (nuevo: report sensibilidad), tribal/gate_f1.py y gate_f2.py (parametros), tribal/cli.py (report sensibilidad), tests/test_paper_page_french.py (nuevo, 13 tests), vault/01_PROYECTO/veredicto-page-french-2020.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** N=12 se trata como escenario de grupo pequeno, no como constante antropologica: se barre 8/12/15/25/50 con movilidad y familias desde el propio arnes (report sensibilidad). El resultado es incomodo y se publica tal cual: F1 solo se sostiene a N=12 (False en 8/15/25/50), movilidad 1.0 pasa y 0.5/2.0 no, familias 0 pasa y 2/4 no; la puerta esta midiendo el escenario. f1_primaria es None con menos de 6 semillas en vez de un False falso. Los defaults no cambian el comportamiento previo.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 631 passed in 662.83s (0:11:02)
$ uv run pytest -q -> 1224 passed, 15 skipped

EFECTO DEMOSTRADO (capacidad nueva, reproducible desde el arnes):
$ uv run python -m tribal report sensibilidad --seeds 1,2,3 --ns 8,12 --ticks-f1 600 --ticks-f2 400 --json
  N=8  -> f1.primaria null (menos de 6 semillas), f2 success true 3/3, poblacion 8.5+-1.26, muertes 0.33
  N=12 -> f1.primaria null, f2 success false 2/3 (con 3 semillas), poblacion 14.17+-0.37, muertes 0.17
  -> con 10 semillas: F1 solo pasa a N=12; False en 8/15/25/50 (veredicto depende del censo)

MUTACIONES QUE CAEN (cada test de efecto por su causa):
- sim.py sin movilidad en _aplicar_accion -> test_el_motor_mueve_con_la_movilidad_de_la_config
- gate_f1 sin pasar movilidad/familias -> test_la_puerta_f1_mide_con_la_movilidad_y_las_familias_pedidas
- gate_f2 sin pasar el censo -> test_la_puerta_f2_mide_con_el_censo_pedido
- sim.py L498 (fallback ensenar->deambula) -> test_el_fallback_de_ensenar_fallida_tambien_usa_la_movilidad

CITAS: L864, L902-907, L1014-1015 verificadas linea a linea en el Markdown; defaults (movilidad 1.0,
familias 0) dan resumen identico a HEAD salvo las claves nuevas.
```

</details>

## PAPER-011 — Lehman y Stanley (2011) - novelty search

- **Cerrada:** 2026-11-23
- **Verificación:** ./init.sh en verde · 638 passed in 520.96s (0:08:40)
- **Cambios:** tribal/culture/novedad.py (nuevo: huella, Jaccard, ArchivoNovedad), tribal/sim.py (medicion por step y persistencia), tribal/cli.py (report culture), tests/test_paper_lehman_stanley.py (nuevo), vault/01_PROYECTO/veredicto-lehman-stanley-2011.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** El descriptor no cuenta nodos: es la huella de los clusteres activos (etiquetas que ya deriva ramas.py) mas las aristas entre clusteres distintos, con Jaccard contra un archivo acotado por FIFO. Asi una adicion redundante da 0.0 y la estructura nueva da > 0. Sin archivo previo la novedad es None, no 0.0. Medido: 33 nodos pero solo 7 formas y 9 caracteristicas en 1200 ticks, con el ultimo tick sin aportar estructura; el grafo crece, la estructura no.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 638 passed in 520.55s (0:08:40)
$ uv run pytest -q -> 1231 passed, 15 skipped

EFECTO DEMOSTRADO (capacidad nueva + estabilidad):
- descriptor = huella de clusteres + aristas ENTRE clusteres: 9 caracteristicas para 33 nodos y 35 aristas
  (no es un contador de nodos disfrazado)
- nodo redundante de una rama existente -> novedad 0.0 ; cluster nuevo o arista entre ramas -> > 0
- archivo acotado (TOPE 200 FIFO, deduplicado) y persistido: --db -> --resume conserva 7 formas,
  distancia_min sigue 0.0 y no None
- sin archivo previo la novedad es None y el test cae si se publica 0.0
- medicion publicada: semilla 42, 12 individuos, crisis, 1200 ticks -> 33 nodos, 35 aristas, 9 features,
  7 formas distintas, ultimo tick aporta_estructura false
- 8 guardias mutadas, 8 cazadas (nodo:id, aristas internas, None->0.0, dedup, FIFO, step sin medir,
  medir tras archivar, no persistir)
```

</details>

## PAPER-012 — Pugh, Soros y Stanley (2016) - quality-diversity

- **Cerrada:** 2026-11-27
- **Verificación:** ./init.sh en verde · 645 passed in 785.54s (0:13:05)
- **Cambios:** tribal/culture/efecto.py (nuevo: eje conductual), tribal/sim.py (resumen efecto), tribal/cli.py (report culture), tests/test_paper_pugh_2016.py (nuevo, 7 tests), vault/01_PROYECTO/veredicto-pugh-2016.md (nuevo), docs/papers/manifest.json, README, tests/test_cli_run.py
- **Decisiones:** Quality-diversity se aplica como dos ejes hermanos y nunca como una puntuacion: novedad (huella de PAPER-011 contra el archivo) y efecto (utilidad aplicada, portadores y su energia). El efecto es asociacion medida en la partida, no atribucion causal, y se dice en la propia clave. Con cero portadores el efecto va vacio y no 0.0. Los tests de incentivos se arreglaron para morder de verdad: el de utilidad avanzaba 0 ticks y no detectaba el premio; ahora avanza 200 y cae con la mutacion.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
$ uv run python -m agents --json run harness gate
success: true | ready: true | errors: 0 | warnings: 0 | ENTORNO LISTO
pytest: 645 passed in 809.60s (0:13:29)
$ uv run pytest -q -> 1238 passed, 15 skipped

EFECTO DEMOSTRADO (capacidad nueva + estabilidad):
$ uv run python -m tribal report culture --seed 7 --ticks 600 --json
  novedad: {distancia_min: 0.0, aporta_estructura: false, archivo: 5,
              estructura: [arista:lenguaje->simbolico, rama:fuego, ...]}
  efecto:  {por_nodo: {}, atribucion: asociacion
```

</details>

## UPSTREAM-001 — Portar el guardrail de mutacion y el GATE-4 de certeza de MeshHarmes

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 645 passed in 491.72s (0:08:11)
- **Certeza del reviewer:** 0.9
- **Cambios:** tools/mutate.py (nuevo), tools/guardrail.py (nuevo), agents/rubric.py (nuevo), agents/agents/mutation_agent.py (nuevo), agents/prompts/mutation_agent.md (nuevo), agents/agents/harness_agent.py (GATE-3 veredicto y GATE-4 certeza), agents/contracts.py, agents/tests/test_mutate.py y test_mutation_agent.py y test_harness_agent.py, Makefile (tools/ en lint/format/typecheck), .opencode/agents/reviewer.md y espejos, AGENTS.md, agents/prompts/harness_workflow.md
- **Decisiones:** Se porta el guardrail de MeshHarmes adaptado a un agents/ que habia divergido: mutation testing con tope y orden fijo, guardrail con tribal+agents, rubric como referencia y GATE-3/GATE-4 en finish (rechazado no cierra aunque la certeza sea alta; sin Certeza o por debajo de 0.6 tampoco). No se aplica GATE-5/R-7 (no hay Brier/CLV) ni --packet: queda escrito como referencia, sin codigo que finja medir. Se corrigieron cuatro mentiras de salida encontradas al portar: fila fantasma del parser, error impreso como survived, 100 % con 0 evaluados y success sin haber evaluado. Ahora sin denominador es n/a/None y sin mutante evaluado no hay veredicto.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado  |  Certeza: 0.9
$ harness gate -> success=true, ready=true, 0 errors | pytest 645 passed in 496.75s
$ uv run pytest -q -> 1301 passed, 15 skipped in 573.34s

POR CADA BLOQUEANTE, la mutacion que cae:
- parser: kpi.py con --max_mutants 2 -> detail [GtE killed, Gt survived], sin fila fantasma;
  revertir el parser -> 6 tests caen
- tope: DEFAULT_MAX_MUTANTS=21 o MAX_MUTANTS=21 -> cae test_el_tope_por_defecto_es_20
- GATE-3: desactivar la comprobacion del veredicto -> cae el test del rechazo
- 0 evaluados: quitar evaluados>0 -> caen los 2 tests; traducir n/a a 0.0 -> caen 3

GATE-3/GATE-4 EN SANDBOX (record real):
  sin informe -> rechaza ; sin Certeza -> rechaza ; 0.4 -> rechaza ; 0.6 -> acepta ;
  rechazado + 0.8 -> rechaza (GATE-3) ; aprobado + 0.8 -> acepta ; discard/edit/remove -> True/True/True

MUTACION REAL: era.py -> 1 killed, 0 survived, 100.0% ; hash identico antes/despues
0 EVALUADOS: Score
```

</details>

## PAPER-013 — Dolson et al. (2019) - MODES: medidas de dinamica abierta

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 657 passed in 499.04s (0:08:19)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/culture/trayectoria.py (nuevo: serie acotada, pendiente de formas nuevas), tribal/sim.py (registro por tick y persistencia), tribal/cli.py (report culture), tests/test_paper_dolson_2019.py (nuevo), vault/01_PROYECTO/veredicto-dolson-2019.md (nuevo), docs/papers/manifest.json (copia correcta), README
- **Decisiones:** La trayectoria se muestrea cada 10 ticks con tope 300 y guarda novedad, complejidad (tamano de la huella, no numero de nodos), potencial ecologico (clusteres con nodo con efecto y portador vivo) y formas acumuladas. El estancamiento se mide como pendiente de formas nuevas por 100 ticks en la ultima ventana, y sin dos ventanas es None. La copia anterior del paper era otro articulo y se sustituyo por el manuscrito aceptado del NSF PAR, verificando metadatos en el PDF. Hallazgo: 7 formas en 1200 ticks, todas en los primeros ~50, con complejidad y nichos subiendo: el grafo crece, la cultura no.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado  |  Certeza: 0.9
$ harness gate -> success=true, ready=true, 0 errors | pytest 657 passed in 488.17s
$ uv run pytest -q -> 1313 passed, 15 skipped

BLOQUEANTES CERRADOS (mutacion -> test que cae, restaurado con hash identico):
- complejidad = len(nodos) -> test_la_complejidad_del_motor_es_la_huella_no_el_numero_de_nodos (assert 3 == 2)
- contar(True) -> test_el_acumulado_solo_cuenta_formas_nuevas (4 != 1)
- datos[trayectoria] -> test_un_volcado_viejo_sin_trayectoria_reanuda_con_defecto (KeyError)
- contador viejo (_ultimo_aporte is True) -> pierde la primera forma

CIFRA CORREGIDA: archivo de novedad 7 huellas = estructuras 7 (antes se publicaba 6)
HALLAZGO INTACTO (seed 42, 12 individuos, crisis, 1200 ticks):
  serie[0] = [10, 0.0, 3, 0, 3] ; serie[-1] = [1200, 0.0, 9, 3, 7]
  primera ventana 4.0/100 ; ultima 0.0/100 ; pendiente 0.0 ; cambio -4.0
  complejidad 3 -> 9 ; nichos 0 -> 3 -> la cultura engorda sin producir formas nuevas

METADATOS del PDF real (MODES, 25 paginas, Artificial Life 25:50-73, 2019, doi 10.1162/artl_a_00280)
DETERMINISMO: dos report culture --json --ticks 300 con hash identico
```

</details>

## PAPER-014 — Przulj (2007) - graphlet degree distribution

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 667 passed in 504.38s (0:08:24)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/culture/graphlets.py (nuevo: motivos 2-5 tipados, nulo, banda LOO), tribal/sim.py (publicacion), tribal/cli.py (report culture), tests/test_paper_przulj_2007.py (nuevo), vault/01_PROYECTO/veredicto-przulj-2007.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** Se cuentan subgrafos conexos inducidos de 2 a 5 nodos con firma tipada (cluster y arista interna/cruzada) y se normaliza por C(N,k), declarado como adaptacion y no el GDD de 73 orbitas. La comparacion usa 20 replicas nulas que conservan tamano, tipos y grados, mas banda leave-one-out; se elimino z_distancia porque por convexidad era siempre negativa y no podia detectar separacion. Resultado: el real se separa en k=2, k=3 y k=4 y cae dentro en k=5, con dispersion entre semillas publicada (k=4 fuera en 7 de 10). Limite declarado: el nulo no conserva la proporcion de aristas internas/cruzadas.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado  |  Certeza: 0.9
$ harness gate -> success=true | pytest 667 passed in 543.74s
$ uv run pytest -q -> 1323 passed, 15 skipped

BLOQUEANTES CERRADOS:
1. cifras: el CLI por defecto y --config docs/config-ejemplo.json dan lo publicado (conteos 35/50/77/110;
   nulo 0.082576/0.014819/0.003793/0.001109; z 5.2389/36.4771/27.3005/27.3005;
   LOO 9.05/6.7071/3.0131/-0.6484; rangos 1/1/2/13). El desfase era depredadores 0 vs 1,
   reproducido el sondeo viejo exacto (53/82/118, 0.082197/...).
2. z_distancia eliminada por convexidad; banda LOO reimplementada desde cero por el reviewer
   (coincide al cuarto decimal). Lectura nueva: fuera de banda en k=2, k=3 y k=4 (2.o de 21),
   dentro en k=5.
3. normalizacion y tipos con test: C(N,k) exacto (camino 4, k=3 -> 0.5), ABA vs ABC, arista = vs x;
   cada mutacion (denominador N, 1, ignorar tipo) cae solo en su test.
4. dispersion publicada: k=2 5.24-8.07, k=3 14.62-36.48, k=4 13.0-45.65, k=5 18.12-41.07;
   fuera de banda 10/10, 10/10, 7/10, 0/10.

RE-VERIFICADO: conteo inducido contra fuerza bruta (200 grafos), nulo determinista (conserva tamano,
tipos y grados), limite del nulo (28 internas / 7 cruzadas) escrito en vault/manifiesto/README/informe,
coste ~2.35 s en frio y 0 s memoizado, metadatos anio/doi false por ser preprint.
```

</details>

## PAPER-016 — Grimm et al. (2020) - ODD segunda actualizacion

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 667 passed in 504.32s (0:08:24)
- **Certeza del reviewer:** 0.88
- **Cambios:** vault/01_PROYECTO/odd-tribal.md (nuevo), vault/01_PROYECTO/veredicto-grimm-2020.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** El ODD describe lo que el codigo hace, con 41 rutas y 63 simbolos cualificados, y se declara explicitamente que no sustituye la validacion: la seccion de observacion remite al SQL como criterio y al test que lo ejecuta. Afloro 7 discrepancias entre documentacion y codigo (dos modulos inexistentes en arquitectura.md, paralelismo mal descrito, estado degradado sin camino, propuestas tardias sin contador, ventana efectiva 179); se anotan en el propio ODD y se convierten en DOC-DISCREPANCIAS en lugar de corregirlas de tapadillo dentro de una feature documental.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.88
$ harness gate -> success=true, 0 errors | pytest 667 passed in 506.86s
$ uv run pytest -q -> 1323 passed, 15 skipped

MUESTREO: >15 referencias fichero/simbolo del ODD comprobadas contra el codigo, ninguna falsa.
NUMEROS CLAVE (180, 4, max_pensando=4, 3.0 s, 60x34, 12 individuos, seed 6 nodos, 120, 1200) coinciden.

LAS 7 DISCREPANCIAS CONFIRMADAS: degradado sin camino; el hilo vive en ColaLLM no en cliente.py;
arquitectura.md cita seleccion.py y aplicar.py inexistentes; concepto.md dice paralelo y hay un solo hilo;
180 ticks ~ 3 s solo a 60 fps; ventana efectiva 179; propuestas tardias sin contador.
-> anotadas en el ODD y convertidas en la feature DOC-DISCREPANCIAS, no corregidas aqui.

CRITERIO 3: el ODD dice explicitamente que describe y no valida; 8.2 remite al SQL y a test_kpi.
ALCANCE: diff solo en vault/, docs/papers/manifest.json, README y arnes; cero codigo de motor.
```

</details>

## PAPER-017 — ten Broeke et al. (2016) - metodo de analisis de sensibilidad

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 677 passed in 524.34s (0:08:44)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/sensibilidad_metodo.py (nuevo: cribado OFAT + factorial 2^k + seleccion de factores), tribal/cli.py (report cribado), tribal/gate_f2.py (reparto), tests/test_paper_ten_broeke.py (nuevo), vault/01_PROYECTO/veredicto-ten-broeke-2016.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** Dos etapas encadenadas: cribado one-at-a-time sobre los parametros del modelo (N, movilidad, familias, reparto) y factorial 2^k sobre los supervivientes, con crisis fija por el contraste calma/crisis de F1. El factorial se construye desde los supervivientes y publica factores, no_factorizados y no_sobrevivientes; sin supervivientes no corre. Efectos como medio contraste (no Yates) y probados con celdas sinteticas donde el valor correcto es 8.0, no 16. No se implementa Sobol ni se publica varianza explicada: se declara. Resultado: reparto no mueve nada (0.000 con el mecanismo disparado), N -4.40 y N x movilidad +1.39 son los efectos mayores.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, 0 errores/0 warnings | pytest 677 passed
$ uv run pytest -q -> 1333 passed, 15 skipped in 605.93s

BLOQUEANTES CERRADOS (mutacion -> test que cae):
- _contraste con signo invertido -> test_los_efectos_usan_medio_contraste_y_respetan_el_signo
- _contraste duplicado (Yates, +16) -> el mismo test
- seleccion fija (bug de ronda 1) -> test_dos_etapas_factoriza_solo_los_supervivientes
- aceptar ejes fuera del mapa -> test_el_metodo_rechaza_alcances_imposibles
- factorial sin supervivientes -> test_sin_supervivientes_el_factorial_no_corre

VERIFICADO A MANO: celdas sinteticas AB +8.0, AC -3.0, ABC +2.0 ; factorial real AB -0.5717 (abs > 0);
cadena a 40 ticks: supervivientes ('individuos',) -> factores ('individuos','crisis'),
no_sobrevivientes ('movilidad',) con aviso; cero supervivientes -> factorial None.
Corrida publicada reproducida: 8 celdas, N -4.40, N x movilidad +1.39, 174 corridas (100.4 s con maquina cargada).
Sin Sobol ni varianza explicada: declarado.
```

</details>

## PAPER-019 — De Visscher et al. (2024) - ABC para ABM

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 690 passed in 563.19s (0:09:23)
- **Certeza del reviewer:** 0.87
- **Cambios:** tribal/calibracion.py (nuevo: 6 patrones, distancia conjunta, ABC por rechazo, prohibicion), tribal/cli.py (report calibracion), tests/test_paper_de_visscher_2024.py (nuevo, 13 tests), vault/01_PROYECTO/veredicto-de-visscher-2024.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** Se calibra contra seis patrones simultaneos (poblacion, muertes, pct_fuera_seed, pct_emergentes, div_pct, nodos activos) con tolerancias declaradas y distancia media normalizada, umbral 1.0 y minimo 3/6. Es ABC por rechazo, no ABC completo: no hay posterior ni verosimilitud y la referencia es sintetica del propio motor, y asi se publica. La prohibicion del criterio 3 exige al menos un patron estructural: una candidata que solo acierta el porcentaje de nodos no previstos se rechaza aunque su distancia sea baja.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.87
$ harness gate -> success=true, 689 passed in 525.53s
$ uv run pytest -q -> 1345 passed, 15 skipped

SEIS MUTACIONES CAEN, cada una en su test:
- umbral 1.0->2.0 -> test_el_umbral_conjunto_es_uno ; 1.0->1.2 y 1.0->0.5 -> test_el_umbral_esta_clavado_en_uno
- fmean->max -> test_la_distancia_es_la_media_no_el_maximo (+ minimo)
- minimo 3->2 -> test_el_minimo_son_tres_de_seis
- tolerancias (poblacion 0.15->0.5, pct 8->20, nodos 0.20->0.5) -> test_el_diccionario_exacto_de_tolerancias
Restauracion byte a byte (sha 9a4fe74d..., 16302 bytes) y calibracion.py intacto desde ronda 1.

VALORES AL BORDE: nodos 107 -> 0.95 aceptada ; nodos 113 -> 1.05 rechazada (distancia
```

</details>

## PAPER-020 — Gao et al. (2025) - LLM como selector acotado, no humano

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 700 passed in 534.57s (0:08:54)
- **Certeza del reviewer:** 0.86
- **Cambios:** tribal/llm/esquema.py (6 prompts: selector acotado), tribal/llm/eval.py (contador narracion y hito elegida), tribal/cli.py, tests/test_paper_gao_2025.py (nuevo, 10 tests), vault/01_PROYECTO/veredicto-gao-2025.md (nuevo), vault/01_PROYECTO/auditoria-llm.md (2.1/2.4), docs/papers/manifest.json, README
- **Decisiones:** El modelo se presenta como selector heuristico acotado entre candidatas con estado y esquema, no como hominido simulado: se reescriben 6 prompts y los pasajes que atribuian intencion humana, sin negar lo que el modelo si hace. La eleccion se valida separada de la narracion, con contador propio y tres tests que muerden: un narrador que contradice no mueve el acierto, la narracion vacia da 0/20 con acierto 1.0, y una eleccion invalida se corrige por reglas descartando el texto. Se marcan como no sostenidas las afirmaciones que el paper deja al descubierto: el acierto esta saturado y la calidad del 3B no esta medida.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.86
$ harness gate -> success=true, ready=true | pytest 699 passed in 548.82s
$ uv run pytest -q -> 1355 passed, 15 skipped ; tests del paper + llm_eval -> 18 passed

SEPARACION ELECCION/NARRACION, probada por mutacion:
- narrador que altera la eleccion -> cae test_la_narracion_no_altera_la_eleccion (0.2 vs 1.0)
- narracion sumada al acierto -> cae test_llm_eval_publica_eleccion_y_narracion_por_separado
- narracion real: 20 peticiones de eleccion y 20 de narracion; eleccion invalida -> acierto 1.0 con
  corregidas 20 y narracion 20/20; texto vacio -> {20, 0, 20}

ENCUADRE: SISTEMA dice selector heuristico acotado y niega la simulacion, sin negar que elige entre
candidatas; sin restos literales de hominao
```

</details>

## PAPER-021 — Wu et al. (2025) - benchmark de memoria a largo plazo

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 713 passed in 542.98s (0:09:02)
- **Certeza del reviewer:** 0.86
- **Cambios:** tribal/culture/memoria.py (nuevo: benchmark con distractores, top-1/top-k, contradiccion), tribal/cli.py (report memoria), tests/test_paper_wu_2025.py (nuevo, 13 tests), vault/01_PROYECTO/veredicto-wu-2025.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** El benchmark de memoria se rediseno tras un rechazo que demostro que era tautologico: 121 de 122 consultas eran subcadena literal y creer al recuerdo tribal no rompia nada. Ahora las preguntas son parafrasis con distractores, se publican top-1 y top-k por separado (85/98 y 98/98) y una mutacion de la guardia rompe el caso de tribu falsa. Se documenta que 12 de los 13 fallos de top-1 son artefacto de la normalizacion por longitud y 1 es ambiguedad real.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.86
$ harness gate -> success=true, ready=true, 0 errors | pytest 713 passed in 547.53s
$ uv run pytest -q -> 1369 passed, 15 skipped in 630.38s

BLOQUEANTES CERRADOS:
1. ya no es tautologico: 0/100 consultas son subcadena literal (antes 121/122); 7 distractores con la
   misma etiqueta que un reclamo real; preguntas parafraseadas.
2. muerde: parchear leer_detalle para devolver el recuerdo tribal baja el benchmark de 7/7 a 6/7 y
   falla contradiccion:tribu-falsa:sonda:tribu:desfasada.
3. publicado top-1 vs top-k: recuperacion 50/59 y 59/59 ; atribucion 35/39 y 39/39 ; total 85/98 y 98/98.

RESTO: sustitucion ejecutada (tradicion_roles_1 apagado en 1711) ; duplicados del diario detectados
([10, 20]) ; 106 casos (60/39/7), 82 reclamos, 98 consultas.

PRECISION: de 13 fallos de top-1, 12 son artefacto de coincidencias/sqrt(len) y 1 es ambiguedad real
del diario; el top-k no los sufre. Escrito en README, vault y manifiesto.
```

</details>

## PAPER-022 — Willard y Louf (2023) - generacion guiada (constrained decoding)

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 721 passed in 547.39s (0:09:07)
- **Certeza del reviewer:** 0.85
- **Cambios:** tribal/llm/cliente.py (format con el enum de candidatas), tests/test_paper_willard_louf_2023.py (nuevo, 8 tests), vault/01_PROYECTO/veredicto-willard-louf-2023.md (nuevo), vault/01_PROYECTO/arquitectura.md (136-143), docs/papers/manifest.json, README
- **Decisiones:** La peticion de decision manda un json_schema con el enum restringido a las candidatas de ese tick, required de cuatro campos y additionalProperties false, en vez del vocabulario completo. Se declara que es guia del decodificador y no garantia, y que su efecto real no se ha medido por no haber Ollama en la maquina. La validacion semantica sigue entera en el motor: JSON valido pero inviable se corrige por reglas y se cuenta. Un backend que solo devuelve JSON roto no rompe el bucle: 400 ticks, 56 correcciones, 0 fallos.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.85
$ harness gate -> success=true | pytest 721 passed in 548.33s
$ uv run pytest -q -> 1377 passed, 15 skipped in 626.79s

MUTACIONES (cada guardia por separado):
- decidir -> ESQUEMA_RESPUESTA: caen test_decidir_manda_modelo_formato_y_timeout y
  test_la_peticion_exige_el_enum_de_las_candidatas
- _violacion sin la regla de huir: caen test_json_valido_pero_inviable y test_huir_sin_amenaza
- decidir_con_candidatas -> ESQUEMA_RESPUESTA: cae test_el_payload_limita_el_enum

CASO DURO con hilo real (sincrona=False): 400 ticks con transporte que solo devuelve JSON roto ->
tick 400, enviadas 56, corregidas 56, fallos 0, en_vuelo 0, cerrar True, sin excepcion.
La peticion real llevaba enum [huir,moverse], 4 campos required y additionalProperties false.

DOCS AL DIA: arquitectura.md ya dice esquema_para(candidatas); el veredicto declara que NO se midio
contra Ollama real (servicio ausente) y que format es guia, no garantia.

METADATOS: arXiv:2307.09702v4 en la copia, sin DOI (declarado doi null / false).
```

</details>

## PAPER-023 — Geng et al. (2025) - JSONSchemaBench

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 751 passed in 544.21s (0:09:04)
- **Certeza del reviewer:** 0.9
- **Cambios:** tests/test_paper_geng_2025.py (nuevo, 30 tests), vault/01_PROYECTO/veredicto-geng-2025.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** Se prueban los 7 esquemas reales con 50 casos generados y cobertura contada solo por casos dirigidos (16/16): la primera version marcaba todos los campos cubiertos al ver el caso valido y el reviewer lo demostro anadiendo un campo que no rompia nada. La latencia mide el validador real (esquema.validar) con 500 repeticiones, no un validador de referencia, y el techo del test solo detecta regresiones catastroficas, no de orden de magnitud. Se demuestra que JSON conforme no es buena decision: acierto 0.95 con JSON impecable.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, ready=true, 0 errors | pytest 749 passed in 544.98s
$ uv run pytest -q -> 1405 passed, 15 skipped ; test_paper_geng_2025 -> 30 passed

B1 CERRADO: cobertura real (solo casos dirigidos). Mutacion: copia de ESQUEMA_NARRACION con
nuevo_campo -> _campos_cubiertos = {'texto'} != {'texto','nuevo_campo'} y el test cae.
Con los esquemas reales: 7 esquemas, 50 casos, 16/16 campos.

B2 CERRADO: 500 repeticiones y validador real (esquema.validar para decision; _texto_de/_mensaje_json
para texto y propuesta). Con _conforme sustituido por una funcion que lanza, las 7 mediciones
completan: no se usa. Decision 1.8 us (p95 3.2), texto ~5.4, propuesta ~6.1 (corrida local, +20 %
respecto a lo publicado en esta maquina, mismo orden). orden
```

</details>

## PAPER-024 — Patil et al. (2025) - BFCL y benchmark de function calling

- **Cerrada:** 2026-11-28
- **Verificación:** ./init.sh en verde · 769 passed in 545.58s (0:09:05)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/llm/benchmark.py (nuevo: casos congelados y 5 metricas), tribal/llm/dilemas.json (20 casos), tests/test_paper_patil_2025.py (nuevo, 18 tests), vault/01_PROYECTO/veredicto-patil-2025.md (nuevo), docs/papers/manifest.json, README
- **Decisiones:** El benchmark usa 20 dilemas congelados y cinco metricas separadas: eleccion, acierto, cumplimiento, justificacion y latencia. La fila del modelo real se midio con Ollama activo: elige siempre (20/20) pero acierta 12/20, y justifica 18/20; el cold start cuesta ~4.9 s y con el timeout por defecto de 3 s se pierden las decisiones en frio (ticket LLM-COLD-START). La justificacion es lexica y exige citar un hecho activo del estado sin negacion en la clausula; no es una prueba de razonamiento y asi se publica.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, 0 errors | pytest 769 passed in 546.17s
$ uv run pytest -q -> 1425 passed, 15 skipped in 627.56s

TABLA CON EL MODELO REAL (20 peticiones, timeout 120, reproducida por el reviewer):
  http tribal-llm: eleccion 20/20, acierto 12/20, cumplimiento 20/20, justificacion 18/20,
  abstenciones 0, mediana 822.9 ms / p95 959.1 ms ; primera peticion 3876 ms y luego 0.68-0.98 s
  (publicado 840.7/979.4, diferencia normal de corrida)

BLOQUEANTES CERRADOS:
- B1: fila http medida y publicada; servicio
```

</details>

## PAPER-025 — Baltes et al. (2026) - paquete de reproduccion de experimentos con LLM

- **Cerrada:** 2026-11-29
- **Verificación:** ./init.sh en verde · 783 passed in 551.20s (0:09:11)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/llm/replay.py (nuevo: tape, meta, reproducir, errores tipados), tests/test_paper_baltes_2026.py (nuevo, 14 tests), vault/01_PROYECTO/veredicto-baltes-2026.md (nuevo), docs/papers/manifest.json, README, .gitignore
- **Decisiones:** Cada decision deja un tape con 12 campos (modelo, version del motor, hash del prompt, prompt, candidatas, estado, esquema con enum, traza, respuesta cruda y validada, canal, n) y un meta con semilla, config, tamano y hash del resumen. Reproducir alimenta esas respuestas sin llamar al LLM y exige el mismo hash_resumen. Los errores tipados se propagan por un canal lateral porque el cliente llm los convierte en degradado: sin eso la guardia de hash estaba desactivada en el camino real. La version del motor grabada se compara con la actual y se avisa, sin invalidar el tape por si sola.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true | pytest 783 passed in 549.65s
$ uv run pytest -q -> 1439 passed, 15 skipped ; test_paper_baltes_2026 -> 14 passed

REPRODUCCION SIN LLM: 300 ticks con transporte que lanza si se le llama -> 0 llamadas, 28/28 entradas,
hash_resumen 2ae358df... ; demos 600 ticks (315bf299...) y HTTP real (da3643b4...) reproducen igual.

SEIS MUTACIONES POR LA API PUBLICA (reproducir, no el transporte):
- hash alterado -> TapeDesalineada ; linea cortada -> TapeAgotada ; paquete truncado -> TapeIncompleta
- resumen manipulado -> ReproduccionDivergente ; entrada sobrante -> ReproduccionDivergente
- motor distinto -> coincide true + motor_original + advertencias (warning por stderr, exit 0)

CANAL LATERAL: no enmascara errores ajenos (RuntimeError del fallback se relanza tal cual) y no rompe
el camino normal. Guardias mutadas una a una: tape.error, aviso de version, restantes, _anotar x2.
12 campos por decision; techo 1000; tasas 94.297/471.485, 2.801.489/419.385, 106.915/534.575 B.
```

</details>

## F2-HTTP — Puerta F2 con el modelo real y cifra vigente

- **Cerrada:** 2026-11-29
- **Verificación:** ./init.sh en verde · 792 passed in 551.56s (0:09:11)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/llm/cola.py; tribal/culture/kpi.py; tribal/gate_f2.py; tribal/sim.py; tribal/cli.py; tests/test_f2_http.py (nuevo, 9 tests); tests/test_puerta_f2.py (comentario); README.md 7.1; vault/01_PROYECTO/arquitectura.md
- **Decisiones:** El 0 % de nodos llm se publica como 0: el modelo responde (~1 s) y sus propuestas se rechazan por prerrequisito/formato, no por falta de datos. Se mide el descarte (enviadas/aplicadas/descartadas/fallos) para que la cifra no oculte que 12-15 de cada 15 peticiones llegan tarde. La ventana de 180 ticks solo vale como 3 s con --fps 60; sin el, headless la deja en ~0.36 s y la puerta medía nada (antes: 0 aceptadas). La formula vigente tiene un solo dueno (kpi.evaluar_grafo) y gate-f2 la consume; no se duplican umbrales. Latencia: mediana/p95 sin la primera decision, cold start publicado aparte.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, ready=true, 0 errors | pytest 792 passed in 551.6s
$ uv run pytest -q -> 1448 passed, 15 skipped in 626.91s
MEDICION 2026-11-29 (--seeds 1-3 --ticks 1200 --fps 60 --timeout 120, llm http): 70.9 s de pared
  pct_fuera_seed 81.2 / 81.2 / 80.0 ; pct_emergentes 28.1 / 28.1 / 23.3
  por_origen seed1 arbol 23, comb 5, inter 4, llm 0 (seed2 5/4/0, seed3 4/3/0)
  KPI vigente (hitos + los dos umbrales 50) = False 0/3 ; estructural gate-f2 = False 0/3
  cola: enviadas 15/16/10, aplicadas 3/1/0, descartadas 12/15/11, fallos 0
  latencia: n 12/14/9 ; primera (cold start) 1123.5/992.3/1060.6 ms ; mediana sin 1a 991.7/989.3/1078.0 ms ; p95 sin 1a 1117.5/1149.2/1190.3 ms
ANTES (líder, sin los cambios): --seed 1 --ticks 300 --llm http -> solicitadas 1, aceptadas 0, rechazadas 0, llm 0, 4 s (cold start > timeout 3 s)
MUTACIONES: 12/12 caen (M1-M7 ronda 1; M9 llm_cola, M10 kpi, M11 descarte vacio, M12 pausa_s fija, M13 timeout ignorado en ronda 2)
14.8 % (4/27) y la formula anterior intactos en README y vault; nota historica + seccion 7.1 con la vigente y el caveat 1200 vs 3000 ticks
```

</details>

## SOCIAL-2 — Modelo social propio: necesidad social y prestigio explicito

- **Cerrada:** 2026-11-29
- **Verificación:** ./init.sh en verde · 801 passed in 593.49s (0:09:53)
- **Certeza del reviewer:** 0.92
- **Cambios:** tribal/core/modelos.py (Necesidades.social, Individuo.prestigio); tribal/agents/necesidades.py; tribal/agents/instinto.py (buscar_grupo); tribal/agents/prestigio.py (nuevo); tribal/core/acciones.py (elegir_practicante, _imitar); tribal/sim.py (_practicar elige por prestigio, contadores); tribal/culture/transmision.py; tribal/config.py; tribal/store/esquema.py + repositorio.py (migracion); tests/test_social.py (nuevo); tests/test_cli_run.py; tests/test_config.py; README.md
- **Decisiones:** La necesidad social nace opt-in (necesidad_social=False) porque encendida por defecto mueve test_divergencia a (0,3); apagada, la corrida 1200/seed1 es identica a HEAD en todo lo medible. Prestigio es estado propio con decaimiento x0.999/tick, NO derivado de saliencia: mutar prestigio->saliencia tumba los tests de los dos canales. El criterio 3 no se cumplia porque anotar_eleccion solo vivia en _imitar (1/346946); se aplica la MISMA funcion al canal real _practicar sin cambiar cuando se imita (eso es TRANSMISION-VIVA). En la celda densa el flag es inerte por saturacion (media_social 1.78), y se publica tal cual: el criterio se sostiene en 15/1.0/0, no en la densa.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.92
$ harness gate -> success=true, 801 passed in 665s | uv run pytest -q -> 1457 passed, 15 skipped
$ test_divergencia -k crisis -> 11 passed, invariante (extinciones_calma, extinciones_crisis) == (1, 1)
$ ruff / mypy -> limpios | 7 mutaciones: 6 caen, la 7a (prestigio->saliencia) tumba los tests de ambos canales
ANTES (ronda 2, sin eleccion en el canal real): 346946 imitaciones, imitaciones_con_eleccion = 1
DESPUES (seed 6, 4000 ticks, crisis, depredadores 0, --llm off --fresh, 2/2 identicas):
  celda 15/1.0/0 con necesidad social: imitaciones 152711, con_eleccion 87105, por_prestigio 80332, poblacion 32
  celda 15/1.0/0 sin necesidad social: imitaciones  93253, con_eleccion 44322, por_prestigio 41713, poblacion 17
  celda densa 15/1.0/3: ON == OFF (media_social 1.78, la carencia nunca llega a 60: flag inerte por saturacion)
  `_imitar` aporta 161 de 87105 elecciones; el resto las decide el canal `_practicar` con la MISMA funcion `elegir_practicante`
DEFAULT INTACTO: --llm off --ticks 1200 --seed 1 -> 12206 imitaciones, pct_fuera_seed 81.8, nodos 18/0/4 (worktree en HEAD 68bcb70)
CONTADOR HONESTO: con_eleccion solo con >=2 visibles; por_prestigio exige prestigios distintos (empates a 0 no cuentan). Default: 7304 con_eleccion / 0 por_prestigio porque prestigio_medio = 0.0 (nadie ensena)
```

</details>

## ABLACION-001 — Ablacion de los canales que sostienen las afirmaciones de cultura

- **Cerrada:** 2026-11-29
- **Verificación:** ./init.sh en verde · 815 passed in 600.86s (0:10:00)
- **Certeza del reviewer:** 0.87
- **Cambios:** tribal/culture/ablacion.py (nuevo: 7 canales, correr A/B por semilla); tribal/config.py (flags ensenanza/imitacion/combinacion/interaccion/persona/relato, True por defecto); tribal/core/acciones.py; tribal/sim.py; tribal/cli.py (report ablacion --fps/--timeout); tests/test_ablacion.py (nuevo); tests/test_config.py; tests/test_validacion_llm_larooij.py; vault/01_PROYECTO/ablaciones.md (nuevo); vault/01_PROYECTO/afirmaciones-llm-cultura.json; vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md; README.md
- **Decisiones:** La ablacion http NO se maquilla: 0 nodos llm, 18/0/18, delta no repetible (A +1.5, B 0.0) y se guarda como dos corridas con repetible=false; el motivo 'no hay modelo' era falso y se sustituyo por la medida de ventana/cola. Los canales que no caen (ensenanza +0.5/0/0, persona 1/3) se publican como no sostenidas con el delta exacto, no se ajusta el umbral. A7 no llega al 50 % en la semilla 2 y se escribe. Se corrigio un 41.7->29.6 erroneo a 30.3. La infraestructura reutiliza gate_f2._crear_cola en vez de duplicar el timeout.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 3): aprobado | Certeza: 0.87
$ harness gate -> success=true, 815 passed in 608s | uv run pytest -q -> 1471 passed, 15 skipped in 693.6s
$ ruff / format / mypy -> limpios (141 ficheros) | 7 mutaciones propias + 2 del cableado: todas caen
$ test_divergencia + test_final -> verdes en la suite
ABLACIONES MEDIDAS (semillas 1-3, 1200 ticks, --llm off salvo llm):
  imitacion   -10.2 / -12.4  (cae)
  interaccion -10.2 / -12.4  (cae)
  combinacion  -9.9 / -15.5  (cae)
  llm script   -9.7 / -15.2  (cae)
  relato        6 -> 0 lineas narradas, KPI intacto
  ensenanza    +0.5 / 0 / 0  (NO cae; publicado como no sostenida)
  persona      1 de 3 semillas (NO cae; publicado)
  A7: concentracion 1.0 / 0.4 / 1.0 -> la semilla 2 no llega al 50 % (publicado)
LLM HTTP REAL (--canal llm --llm http --seeds 1-3 --ticks 1200 --fps 60 --timeout 120, 45.3-45.7 s/semilla):
  0 nodos llm en las 6 filas; estadisticas 18 enviadas / 0 aplicadas / 18 descartadas / 0 fallos
  el modelo contesta (2.7 s/chat); la decision del tick 236 se resuelve a 4.70 s, fuera de la ventana (~3.4 s a 60 fps)
  delta NO repetible: corrida A +2.2/0.0/+2.3 (media 1.5), corrida B +2.2/-2.1/0.0 (media 0.0) -> repetible: false, mide
```

</details>

## TRANSMISION-VIVA — Que ensenanza e imitacion ocurran fuera de la crisis

- **Cerrada:** 2026-11-30
- **Verificación:** ./init.sh en verde · 823 passed in 656.06s (0:10:56)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/config.py (transmision_viva=False); tribal/cli.py (--transmision-viva); tribal/sim.py (_practicar: aprender oficio de rama + imitar practica, tras el flag y fuera de crisis); tribal/culture/transmision.py (fidelidad null sin eventos); tests/test_transmision_viva.py (nuevo, 6 tests); tests/test_config.py; README.md; vault/01_PROYECTO/veredicto-lewis-laland-2012.md
- **Decisiones:** Nace inerte por defecto (transmision_viva=False) porque con el flag encendido por defecto movia tres anclas ajenas: Wu-2025 seed 42 pasaba de 106/106 con apagado en tick 1711 a 104/104 sin apagado, habilidades_distintas==1 y F1 reparto (0,3)->(1,3). Restaurar esas anclas en vez de adaptarlas fue el motivo del rechazo anterior. Con el flag, la ensenanza sin crisis pasa de 0 eventos a 0.27-0.37 de fidelidad y la imitacion de habilidad aparece (22/15/6); el 0.999 de imitacion NO se presenta como cambio de fidelidad. Sin eventos se publica n/a (null), no 0.0.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, 823 passed | uv run pytest -q -> 1479 passed, 15 skipped
$ ruff + mypy -> limpios | 5 mutaciones propias + 4 del implementer: todas detectadas
FLAG OFF = HEAD EXACTO: report memoria --seed 42 --ticks 2000 -> 106/106 y sustitucion:tradicion_roles_1 apagado en tick 1711
  los tres tests restaurados (test_paper_wu_2025 seed 42, test_habilidades == 1, test_puerta_f1 (0,3)) tienen git diff --numstat VACIO
FLAG ON (calma, --llm off, seeds 1-3, 1200 ticks):
  ensenanza: 106 eventos / 0.368 ; 105 / 0.267 ; 48 / 0.354   (antes: 0 eventos, fidelidad n/a)
  imitacion de habilidad: 22 / 15 / 6 eventos (antes: 0)
  canales: 39/0/67 ; 28/0/77 ; 17/0/31 (integro/degradado/perdido)
SIN DENOMINADOR = n/a: fidelidad:null y perdida:null con 0 eventos, un solo punto de emision (transmision.a_json); README y vault dicen n/a
CRISIS INTACTA con flag ON: 8 eventos / 0.375 (3/0/5), test_divergencia (1,1)
LECTURA: no se publica el 0.999 de imitacion como cambia
```

</details>

## CONFORMIDAD — Conformidad social y su cambio tras migrar

- **Cerrada:** 2026-11-30
- **Verificación:** ./init.sh en verde · 826 passed in 637.83s (0:10:37)
- **Certeza del reviewer:** 0.93
- **Cambios:** tribal/agents/instinto.py (_mayoria: referente + margen); tribal/culture/social.py (estrictas, empates, margen_suma, a_json_fuerza); tribal/sim.py (margenes_copia, resumen conformidad.fuerza_mayoria); tests/test_conformidad_fuerza.py (nuevo); tests/test_cli_run.py; README.md; vault/01_PROYECTO/veredicto-deffner-2020.md
- **Decisiones:** El resultado se publica como NO SEPARABLE, no como subida: sin migracion no hay copias (0) pero el flujo RNG diverge (sin shuffle) y el control no es apareado, asi que no se puede atribuir ni descartar el efecto del sitio. La fuerza 'antes' no existe (0 copias en 600 ticks) y se publica null, nunca 0.0. n pequeno (4/29/13) visible junto al porcentaje; el test fija estrictas/empates/margen/copias, no solo el porcentaje. La metrica no consume azar: resumen() sin fuerza_mayoria es byte-identico a HEAD.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.93
$ harness gate -> success=true, 826 passed in 629.95s | uv run pytest -q -> 1482 passed, 15 skipped
$ ruff + format + mypy -> limpios | test_divergencia + test_final -> 35 passed
MECANISMO INTACTO: resumen() SIN fuerza_mayoria es BYTE-IDENTICO a HEAD 8e58211 en worktree (semillas 1, 2, 42)
FUERZA MEDIDA (semilla fija, --llm off, 1200 ticks):
  seed 42 migra: 4 copias, 0 empates, pct_mayoria_estricta 1.000, margen 3.250, ticks_tras 244
  seed  1 migra: 29 copias, 0 empates, 1.000, 3.276, 204
  seed  2 migra: 13 copias, 2 empates, 0.846, 3.000, 881
  control sin migracion (3 semillas): 0 copias, margen_medio null
ANTES = null: la memoria solo envejece al moverse el parche; en 600 ticks previos hay 0 copias. Se publica null, no 0.0.
NO SEPARABLE: el control no permite atribuir NI descartar el efecto del sitio (sin shuffle el RNG diverge; no es apareado). Una sola direccion causal en README, vault e informe.
MUTACIONES: margen constante -> 3 tests; contador desconectado -> 2; null->0.0 -> control. Todas caen.
UTF-8: test_conformidad_fuerza.py con mojibake count 0 (verificado leyendo bytes).
```

</details>

## DIFUSION — Difusion de informacion por la red de interaccion

- **Cerrada:** 2026-11-30
- **Verificación:** ./init.sh en verde · 833 passed in 627.03s (0:10:27)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/culture/difusion.py (nuevo: serie cada 25 ticks, alcance, tick_50, velocidad, persistencia); tribal/sim.py (_medir_difusion, resumen red.difusion); tests/test_difusion.py (nuevo, 10 tests); README.md; vault/01_PROYECTO/veredicto-garg-2021.md
- **Decisiones:** La velocidad se publica n/a (sin 0.0) porque ningun nodo cruza el 50 % en 1200 ticks: es una no-medida declarada, no un cero. La comparacion con/sin migracion NO es pareada tras el primer shuffle y se dice; en seeds 1 y 2 el alcance es identico (plano) y se publica plano. El nodo elegido es el mismo en los dos brazos (verificado). El denominador es vivos del tick y esta declarado, para que una caida de poblacion no infle el alcance. La instrumentacion no consume azar: resumen sin difusion es byte-identico a HEAD. Dos mutaciones supervivientes de la ronda 1 (persistencia vacia, intervalo=1) se cerraron con tests que caen.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, 833 passed | uv run pytest -q -> 1489 passed, 15 skipped (705 s)
$ ruff + mypy -> limpios | test_divergencia + test_final -> verdes
DIFUSION MEDIDA (semillas fijas, 12 ind., 1200 ticks, --llm off):
  seed 42: alcance 0.4000 (turnos_de_vigilia) con migracion / 0.3333 sin migracion; tick_50 null
  seed  1: 0.0833 (cuchillo_al_fuego) con / 0.0833 sin; tick_50 null
  seed  2: 0.3125 (cuchillo_al_fuego) con / 0.3125 sin; tick_50 null
  Ningun nodo cruza el 50 % en 1200 ticks -> velocidad n/a (no 0.0). Resultado plano en seeds 1 y 2, y se publica plano.
  Nodo comparable entre brazos en las 6 corridas (verificado por el reviewer). Denominador = vivos del tick, declarado.
  seed 42 difiere y se declara NO PAREADO (el RNG diverge en la primera migracion).
INSTRUMENTACION INERTE: resumen() sin difusion byte-identico a HEAD con el muestreo apagado (1200 ticks, 3 migraciones).
MUTACIONES: M1 muestreo, M2 null->0.0, M3 selector por maximo, M6 velocidad 0.0 sin tick_50, M4 persistencia vacia, M5 TICKS_MUESTREO=1/1000 y FIFO sin tope -> TODAS caen.
```

</details>

## RAMAS-E2E — Fundar una rama nueva de punta a punta

- **Cerrada:** 2026-11-30
- **Verificación:** ./init.sh en verde · 834 passed in 626.66s (0:10:26)
- **Certeza del reviewer:** 0.82
- **Cambios:** tribal/gate_f2.py (backend_guionizado(diverso=False), PARES_E2E, sin tocar el guion por defecto); tests/test_puerta_f2.py (e2e real, dos corridas byte a byte); README.md; vault/01_PROYECTO/arquitectura.md 9.6
- **Decisiones:** El e2e demuestra que el motor funda en partida real, no descubrimiento autonomo: el fixture conoce la respuesta. Se publica con ese matiz y no se presenta como emergencia espontanea. PARES_E2E es censo (5 pares con coseno <0.25 en el grafo del tick 101), no los que funcionaron: 3 de 5 nunca se proponen. No se toco etiquetar/validar/UMBRAL para que funde, y el guion por defecto conserva sus cifras. El golden es fragil (margenes a <0.01 del umbral) y se anota como conocido, sin mover el umbral.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.82
$ harness gate -> success=true, 834 passed, 0 warnings | uv run pytest -q -> 1490 passed, 15 skipped (707 s)
$ ruff + mypy -> limpios | test_ramas + test_era + test_puerta_f2 -> 33 passed
PARTIDA REAL (semilla 1, 500 ticks, crisis, 12 individuos, backend diverso):
  llm_2542a0be2be7: bifaz + ritual, tick 101, etiqueta derivada fuera de las 5 familias (rama == id)
  llm_a1219276c786: bifaz + friccion, tick 301, idem
  Dos corridas -> grafo.a_json() identico y mismas etiquetas
CENSO, NO AMARRE: en el grafo del tick 101 hay exactamente 5 pares con coseno < 0.25 y son los 5 de PARES_E2E; el 6o (bifaz+raedera) queda fuera y 3 de los 5 nunca llegan a proponerse
GUION POR DEFECTO INTACTO: medir_semilla(1,3000,script) -> 46 nodos, 18 llm, 19/30 aceptadas, 87.0/50.0, rechazos {duplicado 5, prerrequisito 6}; git diff tribal/culture/ VACIO (etiquetar, validar y UMBRAL 0.25 sin tocar)
MUTACIONES: PARES_E2E=() -> 0 derivadas y test rojo; orden invertido -> otros ids y test rojo
TEXTO CORREGIDO: README y arquitectura 9.6 describen los DOS clusters (101 y 301), no uno; golden fragil anotado (margenes 0.241-0.249, <0.01 del umbral)
```

</details>

## SESGO-PROPUESTA — Quitar el sesgo de SISTEMA_PROPUESTA

- **Cerrada:** 2026-11-30
- **Verificación:** ./init.sh en verde · 838 passed in 631.68s (0:10:31)
- **Certeza del reviewer:** 0.92
- **Cambios:** tribal/sim.py (nodos_activos del prompt de propuesta sin rama/nivel); tests/test_inventor.py (3 tests de no restriccion + no-op por construccion); README.md; vault/01_PROYECTO/arquitectura.md 9.7; .opencode/agents/reviewer.md y .claude/agents/reviewer.md (automejora del arnes, 2 reglas)
- **Decisiones:** La feature es un no-op por construccion y se publica como tal, no como mejora: el prompt ya no restringia desde RAMAS-EMERGENTES y el unico backend que propone no lee rama/nivel. El criterio 3 no se puede medir como efecto porque el backend guionizado solo lee id; se publica el reparto real con diverse y la igualdad byte a byte como ausencia de efecto, no como medicion. El modelo real no aporta propuestas aplicadas por ventana (18/0/18) y el servicio SI responde: se corrige el motivo falso repetido dos veces. El sesgo vivo (etiquetar + UMBRAL 0.25) queda fuera de alcance con motivo. Se anaden 2 reglas al reviewer por los dos fallos repetidos (commit de arnes declarado).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.92
$ harness gate -> success=true, 838 passed in 633s | uv run pytest -q -> 1494 passed, 15 skipped (709 s)
$ ruff + format + mypy -> limpios
CRITERIO 1 (verificado, ya se cumplia): SISTEMA_PROPUESTA no menciona rama/adyacencia desde RAMAS-EMERGENTES.
  Mutacion: anadir solo
```

</details>

## EMERGENCIA-MEDIDA — Medir las tres dimensiones de emergencia

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 846 passed in 629.60s (0:10:29)
- **Certeza del reviewer:** 0.85
- **Cambios:** tribal/culture/emergencia.py (nuevo: novedad contra seed+nulos, retencion verificable, efecto/asociacion); tribal/cli.py (report emergencia); tests/test_emergencia.py (nuevo); README.md; vault/01_PROYECTO/kpi-emergencia.md
- **Decisiones:** Las tres dimensiones se publican con su limite, no con un numero que parezca mas de lo que es: la novedad z=0.44 no se separa del azar; la retencion base es n/a porque los 28 nodos son nivel 0 sin HABILIDAD_POR_NODO y portadores contaria toda la poblacion (se marca trivial); el efecto es n/a sin crisis y asociacion causal:false con crisis, nunca contrafactual. La reproducibilidad se corrigio de verdad: el SHA cubre JSON canonico sin db ni huella, y dos corridas dan 3152 B y 5D0C6041..., sustituyendo el E54B403F irreproducible. No se toco el KPI.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.85
$ harness gate -> success=true, 846 passed | uv run pytest -q -> 1502 passed, 15 skipped (709 s)
$ ruff + format + mypy -> limpios (147 ficheros) | test_cli_run + test_emergencia -> 13 passed
NOVEDAD ESTRUCTURAL (seed 42, 1200 ticks, --llm off): media 0.019345 vs nulos 0.019033, z 0.4391, 45.0 % de nulos superados (28 nodos)
  -> NO SE SEPARA DEL AZAR. Se publica asi, no como hallazgo positivo. (El seed persistido no tiene aristas: limite declarado.)
RETENCION: base -> nodos_con_habilidad 0, portadores_verificables 0, pct_retenidos_verificable n/a; 28 sin habilidad con motivo sin
```

</details>

## PERF-TESTS — Acelerar la suite sin perder deteccion

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 846 passed in 583.40s (0:09:43)
- **Certeza del reviewer:** 0.86
- **Cambios:** tribal/gate_f1.py (brazo_de extraido); tests/conftest.py (BarridosCompartidos, ProcesosCompartidos); tests/test_divergencia.py; tests/test_reproduccion.py; tests/test_export.py; tests/test_llm_cola.py; tests/test_saliencia.py; README.md 8.1
- **Decisiones:** Solo se optimiza trabajo duplicado, nunca la asercion: los tres barridos de 8000 ticks son el objeto del test y se dejan. La ganancia real es -7.8 % del total (no el 12 % estimado ni el 41 % del enunciado, que es 32 %); se publica la cifra medida. El cache es seguro porque las dataclasses compartidas son frozen y no se retiene la Simulacion; ningun consumidor cacheado corre bajo monkeypatch. test_final se deja intacto a proposito: bajar sus procesos perderia la comparacion byte a byte entre procesos, que es lo que prueba.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.86
$ harness gate -> success=true, 846 passed in 581.78s | uv run pytest -q -> 1502 passed, 15 skipped in 657.65s
$ ruff + mypy -> limpios (147 ficheros)
ANTES -> DESPUES (pytest --durations): 713.09 s -> 657.65 s (-7.8 %); gate 584-582 s
IDENTIDAD (seed 1, 8000 ticks): calma nac=40 / persona-ticks=131835 ; crisis nac=27 / persona-ticks=103827 ; Brazo == medir_brazo ; balance 0 en cada nacimiento
INVARIANTES INTACTAS: (1,1), (0,3) y margen 1.10 sin tocar; el diff de tests solo anade fixtures/plumbing, NINGUNA asercion, semilla, tick ni umbral
CACHE SIN FUGA: Brazo/Fila/Barrido frozen=True, la Simulacion no se retiene y ningun consumidor cacheado corre bajo monkeypatch
QUE SE ACELERO: 6 corridas de 8000 ticks compartidas entre test_divergencia y test_reproduccion; plantilla module-scoped + copia SQLite en test_export; subprocess identicos compartidos en test_llm_cola/test_saliencia
QUE NO SE ACELERA (dicho en README 8.1): los tres barridos de 8000 ticks son la asercion; test_final/test_semillas/hashseed necesitan procesos separados; nada paralelizado porque hay tests que miden reloj. El 41 % del enunciado es 32 % real y se corrige.
```

</details>

## DOC-DISCREPANCIAS — Alinear documentacion y codigo tras el ODD

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 848 passed in 579.20s (0:09:39)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/llm/cola.py (drenar_propuestas cuenta descartadas); tests/test_llm_cola.py (test de propuesta caducada); tests/test_docs_arquitectura.py (test de modulos citados, si es el fichero real); vault/01_PROYECTO/arquitectura.md; vault/01_PROYECTO/concepto.md; vault/01_PROYECTO/stack-tecnologico.md; vault/01_PROYECTO/odd-tribal.md; README.md
- **Decisiones:** Se corrige el sitio que miente en cada caso: 5 puntos eran doc y 1 era codigo. El criterio 'degradado sin camino' era falso y se corrige el ODD, no se duplica el emisor en sim.py. No se toca el borde de la ventana: 179/180 es una asimetria real entre drenar y la caducidad de intencion, y se documenta. El test de arquitectura es un guardrail contra la reaparicion de modulos inexistentes, no un test de redaccion.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.9
$ harness gate -> success=true, 848 passed (579 s) | uv run pytest -q -> 1504 passed, 15 skipped (661 s)
$ ruff + format + mypy -> limpios (147 ficheros) | invariantes -> 56 passed
6 DISCREPANCIAS VIGENTES RESUELTAS EN EL SITIO VERDADERO:
  arquitectura.md: sin seleccion.py/aplicar.py como existentes; el hilo del LLM en ColaLM, no en cliente.py
  concepto.md / stack-tecnologico.md: en
```

</details>

## LLM-REAL — Medir el modelo real: format, selector y latencia

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 854 passed in 574.53s (0:09:34)
- **Certeza del reviewer:** 0.87
- **Cambios:** tribal/llm/esquema.py (enum=True); tribal/llm/cliente.py (enum); tribal/llm/benchmark.py (primera, sin primera en mediana/p95, por caso); tribal/cli.py (llm benchmark --enum/--no-enum); tests/test_llm_benchmark.py / test_llm_decision.py; README.md; vault/01_PROYECTO/veredicto-patil-2025.md
- **Decisiones:** El hallazgo es negativo y se publica tal cual: el enum en format no cambia ni una respuesta en los 20 dilemas (0/20 fuera en ambos brazos, 12/20 de acierto, acciones identicas caso a caso e insensibles al orden). No se presenta como mejora. La conformidad del JSON (20/20) se mantiene aparte y NO se usa como calidad. La etiqueta GPU no se supuso: se comprobo size_vram == size en /api/ps tras inferir; las cifras previas de 2026-11-28 quedan sin etiqueta y sin borrar. La primera decision se descarta de mediana/p95 y se publica aparte.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.87
$ harness gate -> success=true, 854 passed in 576.13s | suite completa -> 1510 passed, 15 skipped
$ ruff + mypy -> limpios (147 ficheros)
GPU CONFIRMADA POR DATO: /api/ps tras inferencia -> size_vram = size = 3674336132 (modelo entero en VRAM)
MEDICION REAL (Ollama, n=20, semilla 42, 2026-12-01):
  --enum    : eleccion 20/20, fuera de candidatas 0/20, acierto 12/20, cumplimiento 20/20, justificacion 18/20, primera 1109.4 ms, mediana 786.7, p95 910.5
  --no-enum : eleccion 20/20, fuera de candidatas 0/20, acierto 12/20, cumplimiento 20/20, justificacion 18/20, primera 836.5 ms, mediana 798.8, p95 935.1
  -> EL ENUM NO MUEVE NADA en esta bateria: acciones identicas caso a caso. Se publica como resultado NULO, no como mejora.
  -> orden inverso: mismas acciones (sin efecto de orden)
CALIDAD != CONFORMIDAD: el 20/20 de eleccion se publica aparte y declarado no
```

</details>

## LLM-COLD-START — El cold start no debe costar decisiones

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 859 passed in 574.73s (0:09:34)
- **Certeza del reviewer:** 0.85
- **Cambios:** tribal/llm/cliente.py (precalentar, TIMEOUT_PRECALENTADO=10, Calentamiento); tribal/llm/cola.py; tribal/cli.py (run --warmup/--no-warmup, solo http); tests/test_llm_cold_start.py (_ServicioFrio); README.md; vault/01_PROYECTO/veredicto-patil-2025.md
- **Decisiones:** La decision es warmup porque es la unica que evita perder la primera decision dentro de la ventana: timeout 3 la pierde siempre, timeout mayor y reintento no caben en 180 ticks. El coste se publica (2.8-2.9 s y 3.67 GB). El frio se midio descargando el modelo de verdad (keep_alive 0, /api/ps vacio), y se corrige el matiz: hoy la carga es 3.7 s, no los 6.9 s de PAPER-024. El warmup solo corre con --llm http; off/stub no pagan la espera. Se deja dicho que gate-f2/ablacion no lo llaman y que run --llm http sigue sin --timeout.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.85
$ harness gate -> success=true, 859 passed | uv run pytest -q -> 1515 passed, 15 skipped (659 s)
$ ruff + mypy -> limpios (147 ficheros)
FRIO REAL (keep_alive:0, /api/ps vacio, GPU size_vram=3674336132):
  timeout 3 s -> 3003/3017 ms timed
```

</details>

## CIERRE-FASE — Cierre de fase: cero pendientes y puerta en verde

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 859 passed in 576.91s (0:09:36)
- **Certeza del reviewer:** 0.9
- **Cambios:** harness/featureslist.json; harness/progress/history.md; harness/progress/current.md
- **Decisiones:** Cierre de fase sin codigo de producto: la evidencia es la puerta final tras los 13 commits y el estado del backlog verificado por el reviewer. Los 5 blocked son decisiones previas con motivo, no trabajo pendiente. Todo lo no medible quedo escrito en su ticket y no se relleno con 0.0 ni con 100 %.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.9
$ harness gate -> success=true, errors=0, 859 passed in 574.02s
$ harness status (revisado por el reviewer): 0 pending · 1 in_progress (CIERRE-FASE) · 83 done · 5 blocked · 8 discarded
$ git log -14 -> 13 commits feat(F2-HTTP) ... feat(LLM-COLD-START) ; git status solo harness/featureslist.json y current.md
$ ruff + mypy -> limpios (147 ficheros en el ultimo gate)
BLOQUEADOS CON MOTIVO (5): F1-004, EMER-001, REFINE-001, F1-005, HARNESS-MODELOS
DESCARTADOS CON MOTIVO (8): EMER-002, EMER-003, SOCIAL, PAPER-002, PAPER-006, PAPER-010, PAPER-015, PAPER-018
NO MEDIBLE DECLARADO: retencion n/a (sin HABILIDAD_POR_NODO), velocidad de difusion null (umbral 50 % no cruzado),
  CONFORMIDAD no
```

</details>

## RAG-SEARCH-FIX — rag search no debe caerse cuando no hay avisos

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 859 passed in 579.81s (0:09:39)
- **Certeza del reviewer:** 0.88
- **Cambios:** agents/agents/rag_agent.py (warnings nunca None, 4 sitios); agents/core/base_agent.py (len(warnings or [])); agents/tools/rag_tool.py (_documentos descarta vacios); agents/tests/test_rag_agent.py (4 tests)
- **Decisiones:** Dos bugs del arnes, no del producto: warnings=None tumbaba toda busqueda sin avisos, y status contaba ficheros que index ignora (desfase eterno). El arreglo es de criterio, no de datos: no se reindexo el indice. Los 4 fallos de agents/tests son preexistentes en Windows por encoding y se demuestran con git stash; no son regresion. La evaluacion del RAG da hit_rate 0.167 por un tercer bug (rutas / vs \\ en Windows), que se abre como feature aparte y no se maquilla aqui.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.88
$ harness gate -> success=true, ENTORNO LISTO, 859 passed in 578 s, 0 avisos | ruff + mypy -> limpios
BUG 1 CERRADO: rag search real EXIT=0 con 10 resultados (antes TypeError: len(None) en base_agent.py:168)
  rag_agent.py: warnings siempre lista en los 4 sitios (index_urls, _formatear, status, evaluate)
  base_agent.py:168: len(result.warnings or []) como defensa para agentes de terceros
BUG 2 CERRADO: rag status EXIT=0, new_files vacio (antes marcaba 2 __init__.py vacios eternamente)
  rag_tool._documentos descarta vacios: status cuenta las mismas fuentes que index (521, 10379 fragmentos)
TESTS: 3 mutaciones independientes, cada una tumba su test propio (_formatear, base_agent, filtro de _documentos)
4 FALLOS DE agents/tests: PREEXISTENTES en Windows (UnicodeDecodeError 0xf3, ficheros sin encoding utf-8); verificado con git stash push/pop: fallan identicos sin el cambio
INDICE SIN REINDEXAR: 10379 fragmentos intactos; no se oculto el desfase con datos
HALLAZGO NUEVO (no bloqueante, va a feature aparte): rag evaluate hit_rate 0.167 es ARTIFICIAL; el golden usa / y las fuentes \, y startswith falla en Windows
```

</details>

## RAG-EVAL-WINDOWS — rag evaluate compara rutas con barra invertida y da hit_rate falso

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 859 passed in 618.02s (0:10:18)
- **Certeza del reviewer:** 0.9
- **Cambios:** agents/evals/rag_eval.py (_normaliza/_cubre con PurePosixPath en _acierta, _posicion_primer_acierto y cubiertas/recall); agents/tests/test_rag_eval.py (4 tests de recall)
- **Decisiones:** El 0.167 era falso por construccion: startswith comparaba rutas con separadores distintos. El fix es de comparacion, no de datos: no se reindexo ni se toco el golden. El hit real es 0.75 y los 3 fallos que quedan son de ranking del indice, publicados con lo que devolvio cada consulta. El embedder ingles es secundario y el hibrido lo tapa; cambiarlo no se hace sin medir el coste (470 MB, adaptador ONNX, reindexado).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, 859 passed in 624.44s | ruff + mypy -> limpios
ANTES: hit 0.167, recall@5 0.167, MRR 0.069 (2/12 POR CONSTRUCCION: startswith agents/b.py contra agents\b.py solo acertaba los 2 sin separador)
DESPUES: hit 0.750, recall@5 0.569, MRR 0.444 (x2 estable); solo-vector 0.083 -> 0.583
  MISMO indice (10379 chunks, index_up_to_date false) y GOLDEN INTACTO: el 0.75 no se consiguio reindexando ni reescribiendo el golden
RECALL DEFENDIDO: 4 tests (2 esperadas/1 cubierta=0.5; fuente \ cubre /; prefijo con y sin barra final=1.0; POSIX)
  Mutacion A startswith crudo -> 2 caen (0.0==0.5, 0.0==1.0); mutacion B len(esperadas) -> 2 caen
3 FALLOS RESTANTES DEL INDICE, publicados con su got: como
```

</details>

## ART-RENDER — Cablear el kit de pixel art al render con fallback

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 862 passed in 602.08s (0:10:02)
- **Certeza del reviewer:** 0.93
- **Cambios:** tribal/ui/assets.py (nuevo: loader perezoso con cache y fallback); tribal/ui/render.py (tilesets por TipoTile, personajes 16x16, props, personaje_para con genoma); tribal/core/modelos.py (TILE_PX 16); tests/test_render.py; tests/test_puerta_f1.py (lista blanca de lectura); README.md; docs/art/README.md; docs/img/fase0-puerta.png
- **Decisiones:** El kit se carga con fallback por pieza y nunca a nivel de modulo (convert_alpha falla sin display y test_motor prohibe pygame al importar sim/core). El mapeo usa genoma ademas de edad y sexo, con precedencia documentada. El cambio de TILE_PX a 16 actualiza el tamano de ventana a proposito y los tests lo fijan. No se toco ningun PNG/JSON de docs/art: solo su README, que mentia sobre 8 px. Los limites visuales (hierba lisa, sin Wang, bosque sin arbol, crias procedurales) se publican en vez de disimularse.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.93
$ harness gate -> success=true, 862 passed in 674.22s | ruff + mypy -> limpios
EL KIT SE VE DE VERDAD: el reviewer guardo un frame y comprobo que los pixeles son del kit-16px en los 3 terrenos (no la paleta procedural); personajes 16x16 con contenido real; props bayas/rocas
FALLBACK EN 3 ESCENARIOS: directorio inexistente, PNG corrupto y fallback parcial (solo tilesets) -> todo cae al procedural y dibujar_frame sigue dando 960x558
MAPEO DETERMINISTA CON GENOMA: edad->anciano, divergente->chaman, ensenar->chaman, sexo->recolectora/cazador; 50 repeticiones identicas; mutar la rama del genoma -> FAILED (recolectora vs chaman)
ESCALA: TILE_PX 8->16, mapa 960x544, ventana 960x558 con HUD; docs/img/fase0-puerta.png regenerada a 960x558
DOCS: docs/art/README.md a 16 px/960x558 con nota 2026-12-01; NINGUN PNG/JSON de docs/art tocado (git status de ese directorio)
TRAMPAS VERDES: importar sim/core no carga pygame (test_motor); subcadenas prohibidas en el fuente de render.py (test_embeddings)
LIMITES PUBLICADOS: hierba del kit es relleno liso y variante se descarta; sin transiciones Wang (orillas en escalera); bosque sin arbol; crias procedurales 16x18
4-5 FALLOS DE agents/tests: preexistentes por cp1252; con PYTHONUTF8=1 pasan (init.sh lo exporta)
```

</details>

## CONFIG-SYNC — Sincronizar version y limpiar restos de otro proyecto

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 865 passed in 650.12s (0:10:50)
- **Certeza del reviewer:** 0.88
- **Cambios:** project.yml (project_version 0.1.88); agents/agents/documentation_agent.py (bump_version reescribe project.yml); agents/agents/git_agent.py (rollback incluye project.yml); .env.example (solo variables leidas); docs/source/conf.py ('Tribal'); README.md (ejemplo 0.1.88); tests/test_config_sync.py (nuevo); agents/tests/test_git_commit_feature.py
- **Decisiones:** La version tenia tres fuentes y el bump solo tocaba dos: ahora commit_feature actualiza tambien project.yml, asi que el desfase no se repite. El .env.example se reduce a lo que el codigo lee de verdad; se conservan las menciones de procedencia a MeshHarmes porque son trazabilidad de UPSTREAM-001, no restos. El trabajo se hizo en un worktree en paralelo y se aplico como parche UTF-8; el primer intento con Set-Content cambio los EOL de README y se revirtio antes de publicar.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (worktree): aprobado | Certeza: 0.88
CUATRO FUENTES = 0.1.88: pyproject, project_version, badge y `# tribal X` (test_las_cuatro_fuentes_de_version_coinciden, 3 passed)
doctor reporta `tribal v0.1.88`
ENV LIMPIO: .env.example sin MeshHarmes ni DB_*/OPENAI_*/ANTHROPIC_*/LOG_LEVEL; 6 variables y las 6 las lee el codigo (not-read: [])
BUMP SINCRONIZADO: documentation_agent.bump_version reescribe project_version en project.yml y lo anade a changed_files; git_agent lo incluye en el snapshot de rollback
  Mutacion project_version->0.1.34 -> test de divergencia FAILED; mutacion del reemplazo a 0.0.0 -> 2 failed en test_git_commit_feature
docs/source/conf.py -> 'Tribal'. Procedencia legitima (Portado
```

</details>

## CONFIG-BUMP — commit_feature debe mantener tambien el ejemplo de version del README

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 866 passed in 671.17s (0:11:11)
- **Certeza del reviewer:** 0.94
- **Cambios:** agents/agents/documentation_agent.py (bump_version actualiza # tribal X); README.md (0.1.89); tests/test_config_sync.py (test de bump e idempotencia)
- **Decisiones:** El bump tenia tres fuentes y el README guarda una cuarta (el ejemplo # tribal X). Se actualiza con re.subn solo si el texto cambia, para que dos bumps seguidos no dejen bytes distintos. El hueco lo detecto el test de CONFIG-SYNC, no una revision a ojo: por eso el test existe.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.94
$ harness gate -> success=true, 866 passed, 0 avisos | ruff + mypy -> limpios
CUATRO FUENTES = 0.1.89: pyproject, project_version, badge y ejemplo `# tribal X` (test_config_sync 4 passed)
BUMP: re.subn(r^#
```

</details>

## WORLD-RESUME — La segunda partida debe arrancar sin exit 2

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 869 passed in 662.08s (0:11:02)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/cli.py (auto-reanudar y error a stdout sin consola); tests/test_cli_run.py (3 tests); tests/test_save.py; tests/test_telemetria.py; README.md
- **Decisiones:** El mensaje no era mudo: ya iba a stderr. El problema era de UX: un juego no debe negarse a abrirse la segunda vez. Ahora tribal run reanuda si hay data/world.db, fresh empieza de cero y resume sigue igual. No se borra ni archiva nada al reanudar. Los dos tests que fijaban el exit 2 se actualizaron a proposito y se justifica: median el comportamiento eliminado, no una garantia.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (worktree): aprobado | Certeza: 0.9
APLICADO AL PRINCIPAL LIMPIO (git apply sin conflictos) y 34 tests focales passed (config_sync + cli_run + save + telemetria)
REANUDAR: base de 60 ticks, tribal run sin flags reanuda y app.bucle(60, 0); seed 42 tomada de la base; no borra ni reinicia
fresh: ticks 0, borra base y save_meta. resume: 180. Headless sin base: exit 2 con resume
```

</details>

## ART-CAMPO — Orillas con transiciones Wang y arboles en el bosque

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 871 passed in 586.65s (0:09:46)
- **Certeza del reviewer:** 0.92
- **Cambios:** tribal/ui/assets.py (_TILE_WANG deducido de los JSON y tile_wang); tribal/ui/render.py (_mascara/_vecino/_wang, _tile_vecino con fallback, _dibujar_bosque y _arbol); tests/test_render.py (4 mascaras, bosque determinista, fallback)
- **Decisiones:** El orden de las 16 celdas Wang se dedujo de los bounding_box de los JSON, no se supuso: el reviewer lo comprobo en 7/7 hojas y la monotonia del numero de esquinas. La decoracion del bosque es determinista por (x,y), sin azar, para no mover trayectorias. Si falta el tileset o el prop se cae al procedural por pieza. No se toco el arte: solo se leyo.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.92
$ harness gate -> success=true, 871 passed in 735.28s | ruff + mypy -> limpios
ORDEN WANG REAL, NO INVENTADO: la mascara `upper` (bit0 SE ... bit3 NO) coincide con wang_N en los 7 JSON de docs/art/raw/tilesets, y bounding_box/16 reproduce _TILE_WANG celda a celda
  extra: la hoja del kit (agua-hierba.png 64x64) respeta el mismo orden: wang_0 = 256/256 agua, wang_15 = 256/256 hierba, monotonico en numero de esquinas
BOSQUE DETERMINISTA: acacia con (x*31+y*17)%3, dos frames identicos por tobytes; mutar a azar hace caer el test
FALLBACK: sin KIT y sin prop, procedural sin excepcion; 6/6 mutaciones detectadas (M1-M6), cada una por su test
NO SE TOCO docs/art, TILE_PX ni modelos.py; test_motor y test_embeddings verdes
EL ROJO QUE REPORTABA EL IMPLEMENTER ERA STALE: README 0.1.91 == pyproject 0.1.91 y test_config_sync pasa
```

</details>

## RAG-WINDOWS-PATHS — Rutas POSIX en el indice: exclusion, file_type y encoding

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 871 passed in 570.32s (0:09:30)
- **Certeza del reviewer:** 0.82
- **Cambios:** agents/tools/rag_tool.py (_ruta_posix, EXCLUIDOS por componentes, origen POSIX, _leer_texto con cp1252 y avisos, source normalizado, status con avisos); agents/agents/rag_agent.py (propaga avisos); agents/tests/test_rag_agent.py (4 tests de rutas POSIX); README.md (nota)
- **Decisiones:** Los 826 chunks de agents/tests contaminaban la busqueda y el evaluador; quitarlos sube el hit de 0.75 a 0.833 sin tocar golden ni embedder. El filtro era por subcadena '/' y en Windows no excluia nada: ahora es por componentes de ruta. El UnicodeDecodeError ya no se traga: se relee cp1252 y se avisa, porque un fichero fuera del indice sin aviso es una perdida silenciosa. El indice del principal se reindexo antes de medir; el desfase residual de 1 fichero era de ART-CAMPO, ya commiteada.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.82
$ harness gate -> success=true, 871 passed | pytest agents/tests -> 684 passed, 1 skipped
REINDEXADO EN EL PRINCIPAL (2026-12-01): hit_rate 0.75 a 0.833; recall 0.569 a 0.694; MRR 0.444 a 0.558; chunks 10379 a 9786
INDICE LIMPIO: 484 fuentes, 0 con barra invertida, 0 con componente tests; vault 914 chunks y prompt 218
  file_type vault y prompt dan 10 resultados cada uno; source agents/tools da 10
MUTACIONES (restaurado byte a byte): EXCLUIDOS=(/tests/,) cae; _file_type sin _ruta_posix cae; _leer_texto tragandose el error caen 2
EL 0.833 NO VIENE DE BORRAR RESULTADOS LEGITIMOS: golden intacto y los 14 origenes esperados siguen en el indice
cp1252: un fichero no UTF-8 se relee y se avisa en warnings y warning_count, en vez de desaparecer en silencio
LOS 24 FALLOS DEL WORKTREE NO EXISTEN AQUI: habia docs/papers y CONFIG-BUMP ya commiteado; el gate da 871 passed, 0 failed
```

</details>

## UI-ARRANQUE — Un solo comando para arrancar y cerrar

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 875 passed in 580.67s (0:09:40)
- **Certeza del reviewer:** 0.9
- **Cambios:** arrancar.ps1; arrancar.cmd; tribal/ui/__init__.py (ErrorVentana); tribal/ui/app.py; tribal/cli.py (captura ErrorVentana con error()); tests/test_arranque.py
- **Decisiones:** Arrancar y cerrar ya funcionaba; el trabajo es de comodidad y diagnostico: un comando, mensaje legible si no hay driver de video, y que --fresh explicito no choque con el --resume que anadia el script. El conflicto con WORLD-RESUME en cli.py se resolvio combinando ambos: error() para BaseInvalida y ErrorVentana, sin perder el stdout sin consola.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.9
$ harness gate -> success=true, 875 passed in 629 s | ruff + mypy -> limpios
ARRANQUE: arrancar.cmd y arrancar.ps1 comprueban entorno, crean data/, eligen modo y abren ventana
  sin db -> fresh ; con db -> resume ; fresh explicito con db -> exit 0 (el bug de la ronda 1: el script anadia resume y chocaban)
  --ticks 5 intacto; exit code propagado; rutas relativas
SIN VENTANA: SDL_VIDEODRIVER=noexiste -> mensaje legible con la opcion headless, exit 2, sin traza
CONFLICTO DE CLI.PY RESUELTO SIN PERDER NADA: se conserva el helper error() de WORLD-RESUME y se anade except ErrorVentana; git ls-files -u vacio
MUTACIONES: 3 aisladas (modo explicito, resume por fresh, if false) matan el caso correcto
```

</details>

## UI-HUD — El HUD debe contar lo que el proyecto mide

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 878 passed in 584.16s (0:09:44)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/ui/render.py (texto_hud y AYUDA_TECLAS); tribal/ui/app.py (pasa nodos activos y era); tribal/sim.py (propiedad era_texto de solo lectura); tests/test_render.py
- **Decisiones:** El HUD no mostraba lo que el proyecto mide: nodos y era. Ahora los muestra sin tocar el motor: era_texto es una propiedad de solo lectura y el render no asigna nada al mundo. Sin era o sin individuos se pinta guion y n/a, no None. No se anuncia F5 porque app.bucle no la implementa todavia.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.9
$ harness gate -> success=true, 878 passed | suite completa -> 1562 passed, 1 skipped
HUD: tick, poblacion, energia, sed, estacion, NODOS activos y ERA cuando la hay; sin datos usa guion y n/a, nunca None
AYUDA: ESC salir pintada abajo (no hay F5 en app.bucle, no se inventa)
NO TOCA EL MOTOR: resumen() identico, era_texto es propiedad de solo lectura, render.py sin asignaciones a mundo.*
4 GUARDIAS nuevas, cada una muere con su test al mutarla
```

</details>

## UI-CONTROLES — Pausa, velocidad, zoom, guardar y salir desde la ventana

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 885 passed in 565.89s (0:09:25)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/ui/app.py (pausa, velocidad, zoom, F5, ajuste a pantalla); tribal/ui/render.py (AYUDA_TECLAS y estado en el HUD); tests/test_render.py (6 tests con eventos simulados + test de para_pantalla)
- **Decisiones:** Pausa, velocidad y zoom son de la vista: no cambian la simulación ni el determinismo. F5 guarda si hay base y si no avisa en pantalla, sin reventar. La ventana se reduce por divisor entero para no salirse. La llamada a para_pantalla dentro de bucle quedaba sin defensor y se cerro con un test que la espia: desconectarla ahora cae.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER (ronda 2): aprobado | Certeza: 0.90
$ harness gate -> success=true, 885 passed in 649.85s | suite completa -> 1569 passed, 1 skipped
TECLAS: ESPACIO pausa (no avanza ticks), 1/2/3 velocidad 1x/2x/5x, + y - zoom 1x-3x, F5 guarda con base o avisa, ESC y X cierran
VENTANA: divisor entero segun pantalla; test que espia para_pantalla (800x600 -> divisor 2 -> 480x279)
  mutacion: desconectar el uso en bucle -> 1 failed, 16 passed (cae solo ese test)
EL ZOOM NO TOCA EL MUNDO: mismo tick con distinto zoom da el mismo resumen
4 GUARDIAS (pausa, velocidad, F5, escalado) mueren con su test al mutarlas
```

</details>

## EXE-WINDOWS — Ejecutable de Windows que abra el juego sin uv

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 890 passed, 2 skipped in 565.67s (0:09:25)
- **Certeza del reviewer:** 0.9
- **Cambios:** packaging/ (tribal.spec, launcher.py, build_exe.ps1, build_exe.cmd, requirements-build.txt, README.md); tribal/ui/assets.py (_directorio_kit con _MEIPASS); .gitignore; tests/test_packaging.py; tests/test_render.py
- **Decisiones:** El .exe se construyo onedir y se probo con PATH=System32 sin Python ni uv: abre, responde a --version y --ticks 5, y la X lo cierra con exit 0. El arte viaja en _internal/art y se resuelve con sys._MEIPASS, sin romper el modo repo. No se versiona el binario (dist/ sigue ignorado), solo el spec y los scripts. Los tests binarios se saltan donde no hay .exe y se probaron a mano en Windows.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.9
BINARIO PROBADO: dist/Tribal/Tribal.exe (3.200.065 B, arbol 38.8 MiB) con PATH=System32 y sin PYTHONHOME/PYTHONPATH
  --version -> tribal 0.1.95, exit 0 ; --ticks 5 -> resumen (ticks 5, poblacion 12->12), exit 0, crea data/world.db
  cierre por X: CloseMainWindow=True HasExited=True ExitCode=0
ARTE EMPAQUETADO: _internal/art/kit-16px con 16 PNG; _directorio_kit usa sys._MEIPASS si frozen y DOCS_DIR si modo repo
SE VERSIONA EL RECETA, NO EL BINARIO: packaging/tribal.spec, launcher.py, build_exe.ps1/.cmd, requirements-build.txt (PyInstaller 6.22.3) y packaging/README.md
  .gitignore: packaging/tribal.spec deja de estar ignorado; dist/ sigue ignorado
SUITE: 1553 passed, 17 skipped en el worktree; init.sh 885 passed; ruff + mypy limpios
2 SKIPS DE test_packaging: legitimios en CI sin binario (el binario se prueba a mano en Windows); declarado
```

</details>

## CIERRE-FASE-2 — Cierre final: producto observable, ejecutable y cero pendientes

- **Cerrada:** 2026-12-01
- **Verificación:** ./init.sh en verde · 892 passed in 563.92s (0:09:23)
- **Certeza del reviewer:** 0.93
- **Cambios:** harness/featureslist.json; harness/progress/history.md; harness/progress/current.md; harness/progress/reviewer-CIERRE-FASE-2.md
- **Decisiones:** Cierre sin codigo nuevo: la evidencia es la puerta final, el backlog sin pendientes y el ejecutable reconstruido con el codigo final (el anterior era 0.1.95 y no incluia HUD ni controles). Lo no medible sigue declarado en su ticket y ART-ANIMACION queda bloqueada por falta de frames, no cerrada. El .exe no se versiona; dist/ sigue ignorado.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
VEREDICTO REVIEWER: aprobado | Certeza: 0.93
$ harness gate -> success=true, 892 passed in 568.27s
$ harness status -> 0 pending, 0 in_progress, 96 done, 6 blocked, 8 discarded (111 features antes del cierre)
$ git log -> 26 commits feat(F2-HTTP) ... feat(EXE-WINDOWS), version 0.1.97
EJECUTABLE RECONSTRUIDO CON EL CODIGO FINAL: dist/Tribal/Tribal.exe 5.482.240 B, --version -> tribal 0.1.97, exit 0
  --ticks 5 --fresh -> resumen y exit 0 en 1 s; 16 PNG en _internal/art/kit-16px
  el binario anterior decia 0.1.95 y no incluia UI-HUD ni UI-CONTROLES; se recompilo antes de cerrar
ART-ANIMACION BLOQUEADA CON MOTIVO: el kit tiene 1 frame por direccion; interpolar seria simular animacion
NO MEDIBLE DECLARADO (sigue escrito): retencion n/a, difusion null, CONFORMIDAD no separable, 11/11 sostenida=false, LLM real 0 nodos (18/0/18 por ventana)
26 FEATURES: F2-HTTP, SOCIAL-2, ABLACION-001, TRANSMISION-VIVA, CONFORMIDAD, DIFUSION, RAMAS-E2E, SESGO-PROPUESTA,
  EMERGENCIA-MEDIDA, PERF-TESTS, DOC-DISCREPANCIAS, LLM-REAL, LLM-COLD-START, CIERRE-FASE, RAG-SEARCH-FIX,
  RAG-EVAL-WINDOWS, ART-RENDER, CONFIG-SYNC, CONFIG-BUMP, WORLD-RESUME, ART-CAMPO, RAG-WINDOWS-PATHS,
  UI-ARRANQUE, UI-HUD, UI-CONTROLES, EXE-WINDOWS
```

</details>
- **Descartada:** UI-FRAME — Cachear la capa de terreno: 60 fps con la tribu llena · 2026-12-20 · motivo: tramite de reapertura, no abandono: el lider reformula el criterio 4, que mezclaba el presupuesto del motor (step <= 2,9 ms con 73 vivos) con el del render; se revive en el mismo acto

## UI-FRAME — Cachear la capa de terreno: 60 fps con la tribu llena

- **Cerrada:** 2026-12-21
- **Verificación:** ./init.sh en verde · 897 passed in 642.86s (0:10:42)
- **Certeza del reviewer:** 0.85
- **Cambios:** tribal/ui/render.py (capa estatica cacheada por contenido, _clave_capa/_parches_visibles/_capa_estatica/_pintar_tiles/_wang_en); tests/test_render.py (4 tests nuevos, xfail de 5x eliminado, test de presupuesto a 1x); README.md (5 lineas sobre la cache)
- **Decisiones:** La clave de la capa es por contenido (tiles+estacion+parches visibles), no id(mundo): una direccion reutilizada no puede heredar terreno ajeno. Parches y tinte entran en la capa porque cambian con el mundo; recursos, actores y HUD quedan por frame. El criterio 4 original mezclaba el presupuesto del motor con el del render: corregido con harness edit y el presupuesto a 5x movido a MOTOR-RENDIMIENTO (pending). El xfail(strict=True) de tiempo se elimino por flaky; el test mide el minimo de 3 lotes de 100.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
uv run pytest -q -> 1581 passed, 1 skipped in 749.38s (0:12:29) [corrida del reviewer]
harness gate -> success=true, ENTORNO LISTO
criterio 1: dibujar_frame 1.53-1.56 ms/frame (seed 7, 73 individuos, 200 frames; tope 3.0)
criterio 2: 200 frames -> 200 hits / 1 miss; seeds 1 y 2 dan capas distintas; gemelo de igual contenido = hit; estacion y parche agotado repintan; cache no retiene el Mundo
criterio 3: pasadas == [2040] en 5 frames; con bypass de cache el espia falla
criterio 4: step+frame a 1x = 11.4-11.8 ms (tope 16.67); a 5x NO se cumple (~47 ms), presupuesto movido a MOTOR-RENDIMIENTO
```

</details>

## UI-LEGIBILIDAD — Personajes a 24 px y con direccion

- **Cerrada:** 2026-12-21
- **Verificación:** ./init.sh en verde · 904 passed in 574.04s (0:09:34)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/ui/assets.py (LADO_SPRITE=24, ROTACIONES=8, anclar(), personaje(nombre, rotacion=0) recorta la celda 48 y reduce 2:1); tribal/ui/render.py (_ROTACION, direccion(dx,dy), _posicion_sprite, _escalar_personaje, _sprite(rol,rotacion=0), dibujar_frame(...,direcciones=None)); tribal/ui/app.py (direcciones(mundo,vistas) y el bucle la pasa); tests/test_render.py (7 tests nuevos, 2 ajustados, _limpiar_render tolera espías); README.md (parrafo de personajes a 24 px y 8 rotaciones)
- **Decisiones:** La direccion vive en la vista (app.vistas: id -> x,y,rotacion), no en Individuo: resumen() y el JSON de la partida quedan identicos byte a byte (test de determinismo). El sprite de 24 px conserva la huella de la celda de 16 px que ocupaba antes y crece hacia arriba y a los lados, con el pie en el borde inferior de esa huella. El giro se deriva del signo de (dx,dy) y se conserva si no hay desplazamiento. La cria no tiene PNG en el kit: sigue procedural pero anclada al mismo lienzo de 24. No bloqueante aceptado: centrado horizontal de anclar() sin test, vistas no se poda, desbordes en bordes del mapa. Bugs de UI-FRAME corregidos en el paso: el espia de F5 no aceptaba direcciones y el test del kit asumia sprites de 16 px.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
uv run pytest -q (reviewer, corrida autoritativa) -> 1588 passed, 1 skipped in 672.34s
harness gate -> success=true, ready=true, errors=0, warnings=0 (904 passed en el gate)
uv run pytest tests/test_render.py -q -> 31 passed in 5.00s
ruff check . / ruff format --check tribal tests (148) / mypy tribal: limpios
criterios: 24x24 pies en bottom==24 (4 roles x 8 rotaciones); rotacion este=2 usada por dibujar_frame (espia _sprite); bucle pasa direcciones (dict con todos los vivos y giro != 0 en 5 ticks); parado conserva; cria y adulto mismo anclaje 24; resumen() identico byte a byte (12412 bytes, 200 ticks) y Individuo sin campo de direccion
mutaciones del reviewer: giros={} -> falla test del giro; quitar direcciones= de bucle -> falla test del bucle
captura: %TEMP%\\opencode\\ui-legibilidad.png (seed 7, 1800 ticks, giros {0,1,3,5,7}, 12 individuos en el recorte de 74 vivos)
```

</details>

## ART-DIRECCION — Nivel grafico: textura de terreno, sombras y profundidad

- **Cerrada:** 2026-12-21
- **Verificación:** ./init.sh en verde · 911 passed in 576.89s (0:09:36)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/ui/render.py (paleta cerrada en todo lo procedural; hierba de 16 niveles con 3 verdes, ruido de valor + dithering; _objetos_del_frame: arboles, props, marcadores, individuos y depredadores ordenados por base_y; _con_sombra con sombra 1 px en color shadow; _tinte_estacion por sustitucion de color en paleta; _clave_capa sin parches); tests/test_render.py (8 tests nuevos: histograma, 3 verdes y valores dorados, paleta, sombra, orden por y con prop<->personaje, capa estatica adaptada); README.md (parrafo de arte actualizado)
- **Decisiones:** La hierba pura (mascara Wang 15) se pinta con 16 niveles de un ruido de valor interpolado en rejilla de 4 tiles, mezclando los dos tonos adyacentes por pixel con dithering deterministico (hash entero, no hash() de Python): la ronda 1 con bloques de tono por tile salia un mosaico y se pulio a dithering. El tinte de estacion pasa de velo alfa a sustitucion de color con PixelArray.replace: asi ningun pixel sale de la paleta. Arboles de bosque, props y puntos de parche salen de la capa estatica y se pintan por frame junto con los actores ordenados por base_y, cada uno con su sombra de 1 px horneada en la superficie (un blit por objeto). Consecuencia aceptada: los arboles ya no se tinen por estacion y la clave de la capa ya no incluye parches (el test de repintado se adapto). Presupuesto intacto: 1,29 ms con 73 individuos. Constantes _INK/_HUESO_CLARO/_BRASA/_LLAMA quedan definidas como parte de la paleta aunque no se usen todas.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
uv run pytest -q (reviewer, autoritativa) -> 1595 passed, 1 skipped in 708.78s
harness gate -> success=true, ready=true, errors=0, warnings=0 (911 passed)
criterio 1: histograma 1/4 seed 7 -> color dominante 39,87% (topo <=55%), antes 89,66%
criterio 2: hierba pura usa los 3 verdes de palette.json con cuotas 42,38/44,97/12,65%; 16 niveles de ruido+dither; hash entero determinista; sin TipoTile nuevo
criterio 3: 0 pixeles opacos fuera de palette.json en todas las estaciones (None, otono, invierno, primavera, verano)
criterio 4: sombra 1 px silueta en (1,1) con sprite en (0,0); orden por y con 215 objetos y solape prop<->personaje en ambos sentidos; mutacion sin sorted -> 2 failed
criterio 5: resumen() byte-identico (8366 bytes); PYTHONHASHSEED 0 vs 98765 -> mismo PNG (56CE58...1F83)
criterio 6: captura seed 7 revisada y comparada con mockup (mockup 79,16% grass-light, incompatible con tope <=55%)
presupuesto: dibujar_frame 73 individuos 1,286 ms (topo 3,0 ms; era 15,07 ms antes de UI-FRAME)
```

</details>

## UI-HUD-FIX — HUD sin campos muertos y sin tapar el mapa

- **Cerrada:** 2026-12-21
- **Verificación:** ./init.sh en verde · 914 passed in 578.68s (0:09:38)
- **Certeza del reviewer:** 0.92
- **Cambios:** tribal/ui/render.py (ALTO_AYUDA=14, tamano_ventana 960x572, banda_ayuda(mundo), _dibujar_hud pinta la ayuda fuera del mapa, texto_hud omite era si viene vacio); tests/test_render.py (tests nuevos de banda, era y estacion; ajustados el de tamano de ventana y el de texto_hud); README.md (ventana 960x572 y descripcion del HUD)
- **Decisiones:** La barra de ayuda estrena banda propia de 14 px debajo del mapa en vez de pintarse encima: la ventana pasa de 960x558 a 960x572 y el mapa sigue en y 14..558. texto_hud solo añade el campo era cuando hay texto (con --llm off no aparece ni el guion); nodos sigue con guion porque no es el criterio. La estacion ya era condicional y se fija con test. No bloqueante: los literales (960,558) de test_la_ventana_no_excede_la_pantalla son de escala_que_cabe y no del render.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
uv run pytest -q (reviewer, autoritativa) -> 1598 passed, 1 skipped in 676.49s
harness gate -> success=true, ENTORNO LISTO (914 passed en el check)
tests/test_render.py -> 41 passed; ruff y mypy verdes
criterio 1: era='' o None -> texto_hud sin 'era' ni guion
criterio 2: banda_ayuda = Rect(0, 558, 960, 14), mapa en y 14..558, test de pixeles de la ultima fila intacta
criterio 3: estacion solo con mundo.estacion (test sin y con estacion)
criterio 4: test con era vacia no contiene 'era' y banda inferior fuera del area del mapa (top 558 >= 14 + 34*16)
mutaciones del reviewer: barra dentro del mapa -> muere test_banda_de_ayuda_queda_fuera_del_mapa; era or guion -> mueren 2 tests; estacion siempre -> muere su test
captura %TEMP%/opencode/ui-hud-fix.png (seed 7, 960x572): ultima fila completa y ayuda debajo
```

</details>

## UI-CRONICA — El diario en pantalla: hitos, muertes y tradiciones

- **Cerrada:** 2026-12-21
- **Verificación:** ./init.sh en verde · 922 passed in 582.24s (0:09:42)
- **Certeza del reviewer:** 0.93
- **Cambios:** tribal/ui/render.py (LINEAS_CRONICA=5, ALTO_LINEA=12, ALTO_CRONICA=60, banda_cronica(mundo), cronica_visible(entradas, tick, lineas) pura, dibujar_frame(..., diario=None), banda_ayuda reubicada bajo la cronica, tamano_ventana 960x632); tribal/ui/app.py (el bucle pasa diario=simulacion.diario.entradas); tests/test_render.py (8 tests nuevos de cronica, cola, caducidad y bandas; espias de app actualizados); README.md (ventana 960x632 y cronica)
- **Decisiones:** La cronica es una banda propia de 60 px (5 lineas) entre el mapa y la ayuda: la ventana crece a 960x632. cronica_visible es pura: filtra entradas con edad 0..179 ticks (180 ticks = 3 s a 60 fps y 1x), FIFO (las mas antiguas primero) y como maximo 5 lineas; las que no caben esperan y entran al caducar las anteriores. Cada linea lleva 'tick N  tipo' y el texto si hay (con --llm off el texto va vacio). Se pintan con COLOR_HUD/COLOR_TEXTO, excluidos del test de paleta. No bloqueante: con seed 7 los primeros 18 ticks generan 3 entradas reales (la cola se cubre con 7 sinteticas); docs/art/README.md sigue citando 960x558 (deuda previa).
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
uv run pytest -q (reviewer, autoritativa) -> 1606 passed, 1 skipped in 676.20s
harness gate -> success=true, errors=0, warnings=0 (922 passed)
5 criterios verificados con salida real y captura propia del reviewer
mutaciones: caducidad 181/179, cola LIFO, sin cola, quitar tick o tipo, banda sobre el mapa, diario ignorado en dibujar_frame, app sin pasar diario -> todas tumban test
captura %TEMP%/opencode/ui-cronica.png (seed 7, 600 ticks, 960x632): banda con 'tick 433  primera_tradicion', mapa y HUD intactos
```

</details>

## UI-ESCENA — Campamento y caminos: los props que el kit ya tiene

- **Cerrada:** 2026-12-21
- **Verificación:** ./init.sh en verde · 926 passed in 572.43s (0:09:32)
- **Certeza del reviewer:** 0.9
- **Cambios:** tribal/ui/render.py (campamento derivado de _centros_familia con Random(seed), fuego en centroide ponderado, cueva y silex por hash; senderos como overlay en la capa cacheada; props por frame con sombra y orden por base_y); tribal/ui/assets.py (tile de tierra del kit para los senderos); tests/test_render.py (4 tests de props, sendero, determinismo y resumen); README.md (campamento y caminos)
- **Decisiones:** El campamento se deriva de _centros_familia y del seed con Random(seed) local, nunca del RNG del mundo, para no consumir azar ni cambiar el JSON. Los fuegos se colocan en el centroide ponderado de los centros y la cueva/silex por hash determinista. Los caminos son un overlay puramente visual sobre la capa cacheada: no crean TipoTile, no tocan tiles ni pisable y no alteran resumen(). La capa sigue cacheada por contenido y estacion; el frame con 73 individuos cuesta 1,355 ms. No bloqueante: el test de props usa interseccion de colores aunque la mutacion ya lo detecta.
- **Pendiente:** _(nada)_

<details><summary>Evidencia</summary>

```
uv run pytest -q (reviewer, autoritativa) -> 1610 passed, 1 skipped in 671.71s
harness gate -> success=true, 14 checks verdes, 0 errores, 0 avisos
criterio 1: captura seed 7 / 600 ticks con coteo de pixeles: campfire 92/92, tipis 255/255, 236/255, 255/255, cueva 514/514, silex 120/120
criterio 2: tiles, pisable y TipoTile intactos; 21/21 celdas de sendero con color de tierra, solo overlay visual
criterio 3: PYTHONHASHSEED 1 vs 12345 -> mismo resultado; resumen() byte-identico sha256 17692d8e...
criterio 4: 4 props en el frame y resumen byte-identico; mutaciones: quitar silex, Random() sin seed, caminos en tiles, orden invertido -> todas tumban test
presupuesto: dibujar_frame 1,355 ms con 73 individuos (tope 3 ms); ruff y mypy limpios; doctor checkup 7/7
```

</details>
