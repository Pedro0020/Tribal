# reviewer · HARNESS-UTF8

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

## Criterios

### 1. Los prompts de implementer y reviewer ordenan `--content-file`, no `--content` — CUMPLIDO

Los cuatro ficheros (`.opencode/agents/{implementer,reviewer}.md` y sus espejos
`.claude/agents/{implementer,reviewer}.md`) contienen literalmente:

```
2. Regístralo con `--content-file`, **nunca** con `--content`: las comillas y
   el no-ASCII se truncan al pasar por PowerShell y el informe llega cortado a
   media frase.

   uv run python -m agents --json run harness record \
     --agent implementer --id <FEATURE-ID> --verdict ok \
     --content-file "$env:TEMP/implementer-<FEATURE-ID>.md"
```

(la variante reviewer con `--verdict "aprobado|rechazado"` y
`reviewer-<FEATURE-ID>.md`). Comprobado leyendo los cuatro como UTF-8, no por
grep de consola.

Espejos sincronizados de verdad, no a mano:

```
$ uv run python -m agents.prompts_sync
✔ Prompts y subagentes sincronizados con el código y con los contratos.
EXIT=0
```

Y el mecanismo detecta divergencia: sobre una copia del repo, editar
`.opencode/agents/implementer.md` y preguntar sin escribir devuelve el agente
desincronizado:

```
desincronizados antes: []
desincronizados tras editar el original: ['implementer']
claude NO recibe el cambio: True
```

Mutación de cada guardia del test nuevo, por separado (restaurado el fichero
tras cada una, hash idéntico al original):

- quitar `--content-file` de `.claude/agents/reviewer.md` →
  `AssertionError: .claude/agents/reviewer.md no usa --content-file` (FAILED).
- cambiar `$env:TEMP` por `/tmp` en `.opencode/agents/implementer.md` →
  `AssertionError: .opencode/agents/implementer.md no dice dónde va el fichero` (FAILED).
- reintroducir `--content "$(cat informe.md)"` →
  `AssertionError: .opencode/agents/implementer.md sigue con el heredoc` (FAILED).

Con el árbol restaurado:
`uv run pytest -q agents/tests/test_harness_agent.py -k content_file` → `1 passed`.

### 2. README con `**Versión:** X.Y.Z` coherente y `commit_feature` sin aviso — CUMPLIDO

Estado real del repo:

```
README.md:7:**Versión:** 0.1.47
README.md:4:![Version](https://img.shields.io/badge/Version-0.1.47-green)
pyproject.toml:3:version = "0.1.47"
```

Matiz importante: `git commit_feature --dry-run` **no** llama a `bump_version`
(git_agent.py:359 solo propone), así que su `"warnings": []` no demuestra este
criterio. La prueba que vale es ejecutar el bump real sobre el README actual; en
una copia (sin tocar el repo) con `new_version="0.1.99"`:

```
success: True
warnings: []
badge 0.1.99 presente: True
linea 0.1.99 presente: True
quedan restos 0.1.47: False
pyproject: ['version = "0.1.99"']
--- lineas tocadas ---
'![Version](https://img.shields.io/badge/Version-0.1.99-green)'
'**Versión:** 0.1.99'
```

Es decir, el formato de la línea puesta casa con el patrón
`(\*\*Versión:\*\*\s*)[^\s{·]+` de `documentation_agent.py:251`, y como
`commit_feature` solo propaga `bump.warnings`, ya no hay aviso
`No se encontró la línea '**Versión:** X'`. El test nuevo lo fija sobre el
README real (`test_el_readme_del_repo_lleva_la_linea_de_version_coherente`):
quitando la línea del README, el test cae (`1 failed`);
restaurada, `1 passed`.

### 3. Un bump hipotético actualiza línea y badge a la vez — CUMPLIDO

Ver salida anterior: tras `bump_version("0.1.99")` sobre la copia, badge y línea
valen 0.1.99 y `pyproject.toml` también; no quedan restos de 0.1.47 en el
README. No se actualiza solo uno.

### 4. Nada del arnés roto — CUMPLIDO

```
$ uv run python -m agents --json run harness gate
"success": true, "message": "ENTORNO LISTO — se puede trabajar."
"ready": true, "errors": 0, "warnings": 0
"check": "pytest", "detail": "568 passed in 384.53s (0:06:24)"
```

`AGENTS.md` y `CLAUDE.md`: no aparecen en `git status`/`git diff` (intactos).
`README.md`: los 129 encabezados son idénticos a `HEAD` en número y texto; la
única línea nueva es `**Versión:** 0.1.47` (más la línea en blanco). Numeración
y estructura intactas.

Estática y suite de agentes:

```
$ uv run ruff check tribal/ tests/        → All checks passed!
$ uv run ruff format --check tribal/ tests/ → 103 files already formatted
$ uv run mypy tribal/ tests/              → Success: no issues found in 103 source files
$ uv run ruff check agents/tests/         → All checks passed!
$ uv run pytest -q agents/tests           → 584 passed, 15 skipped in 84.29s
```

## Bloqueantes

Ninguno.

## No bloqueante

1. **`explorer.md` y `lider.md` siguen con el patrón antiguo.** `.opencode/agents/explorer.md`
   (y su espejo) registra con `--content "$(cat <<'EOF'` — exactamente el
   truncado que esta feature elimina — y `.opencode/agents/lider.md` instruye
   `harness record ... --content "<informe>"`. Está fuera de los criterios
   (que nombran solo implementer y reviewer) y por eso no bloquea, pero es la
   misma causa raíz: candidato claro a una feature de seguimiento.
2. **La sincronía de los espejos no la vigila la puerta.** El test nuevo
   comprueba el contenido de cada fichero por separado, pero ningún test sobre
   el repo real afirma `sync_assistants(write=False) == []`; `init.sh`/gate no
   ejecuta `prompts_sync`. Hoy están sincronizados (exit 0 verificado), y el
   mecanismo sí detecta la divergencia (probado en copia). Si quieres que no
   dependa de acordarse, `make prompts-check` debería entrar en la puerta.
3. **Ubicación del test de prompts:** `test_los_prompts_de_subagente_registran_por_content_file`
   vive en `agents/tests/test_harness_agent.py`; encaja mejor en
   `agents/tests/test_prompts_sync.py`. Cosmético.
4. **Finales de línea:** las copias de trabajo de `README.md` y `.claude/agents/*`
   quedan en CRLF (`core.autocrlf=true` + `.gitattributes: eol=lf`). El diff
   realmente almacenado es de +2 líneas (`git diff --stat README.md` → 2 ++),
   no un reformateo de 1854 líneas: git normaliza al indexar. Sin impacto en el
   commit, pero conviene saberlo si alguien revisa bytes.
5. **`secrets scan`** devuelve `success=false` con 13 hallazgos heurísticos,
   todos en fixtures preexistentes de `agents/tests/test_redaction.py` y
   `test_secrets_agent.py`; ninguno en ficheros tocados por esta feature.
   Falsos positivos esperados del propio test del detector.
