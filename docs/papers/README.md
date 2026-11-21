# Papers — Tribal

Directorio de trabajo para la adopción de literatura científica del documento
`vault/01_PROYECTO/investigacion-bibliografica-tribal.md`.

## Estructura

| Carpeta / fichero | Qué es | ¿Se versiona? |
|---|---|---|
| `pdf/` | PDFs descargados (acceso abierto) | No (gitignored) |
| `md/` | Conversión a Markdown de cada PDF (MarkItDown) | No (gitignored) |
| `descartados/` | Papers evaluados que **no encajan** en Tribal, con su motivo | No (gitignored) |
| `manifest.json` | Estado por paper: id, DOI, descargado/no_disponible, ruta, motivo | Sí |
| `README.md` | Este fichero | Sí |

## Estado (2026-11-21)

- **19/25** papers con PDF + Markdown.
- **1 descartado por copia equivocada** — `Dolson et al. (2019) MODES`
  (`dolson-2019`): el PDF descargado desde arXiv:1908.09890 es «Multi-Granularity
  Representations of Dialog» (Mehri & Eskenazi), no el paper de MODES. Está en
  `descartados/` con el motivo en `manifest.json`.
- **5 sin copia legal automatizable** — `Grimm 2005`, `Henrich & Boyd 1998`,
  `Bedau 1997`, `Grimm 2006`, `Kennedy 2019`. Sus features
  `PAPER-002/006/010/015/018` se han **descartado del backlog** (`harness discard`)
  con el motivo: no se puede procesar una tarea sin el paper. Se intentó urllib,
  Unpaywall, OpenAlex, Semantic Scholar, Europe PMC, Playwright (PMC/Royal
  Society/Wiley/UCF) y repositorios institucionales.
- `Grimm 2006` (ODD) queda cubierto por `PAPER-016` (Grimm 2020, ya descargado).

## Flujo

1. Cada paper del documento tiene una feature `PAPER-NNN` en el backlog.
2. La feature: verifica metadatos → veredicto (encaja / no encaja) → si encaja,
   implementa la recomendación con test → si no, mueve el PDF a `descartados/`.
3. El veredicto y la ruta quedan en `manifest.json`, no solo en la conversación.

## Reglas

- **No se commitean PDFs.** Solo el `manifest.json`, el `README.md` y el `.md`
  fuente (en `vault/`) van a git.
- **`descartados/` es append-only**: un paper descartado se deja ahí con su
  motivo; no se re-evalúa sin `revive` explícito del líder.
- El dueño del veredicto es el líder del arnés; el `implementer` solo ejecuta
  lo que el líder da por encajado.
