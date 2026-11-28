#!/usr/bin/env python3
"""
tools/guardrail.py — Guardrail automatizado: prohíbe patrones peligrosos.

Un guardrail bloquea directamente que el código contenga ciertos patrones, a
diferencia de una skill, que solo indica cómo debería hacerse. La lista es
deliberadamente corta y conservadora: añadir un patrón nuevo requiere
justificación.

Lo aplica `agents/tests/test_guardrail.py`, así que romperlo rompe la suite; se
puede lanzar a mano con `python tools/guardrail.py`.

Una línea con `# guardrail: allow` queda exenta: hay usos legítimos y acotados
(el `installer` ejecuta el código de un agente externo para validarlo) y una
lista de patrones no distingue uno de otro — la exención se ve en el diff.

Códigos de salida:
    0 — sin violaciones
    1 — se encontró al menos un patrón prohibido
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (patrón regex, descripción)
BANNED: list[tuple[str, str]] = [
    (r"\beval\s*\(", "eval() — ejecución arbitraria de código"),
    (r"\bexec\s*\(", "exec() — ejecución arbitraria de código"),
    (r"\bos\.system\s*\(", "os.system() — shell sin saneamiento"),
    (r"subprocess\.\w+\([^)]*shell\s*=\s*True", "subprocess con shell=True"),
]

#: Dónde se busca. `tribal/` es el código de producción (el paquete que declara
#: `project.yml`) y `agents/` el arnés, que también se ejecuta.
SCAN_DIRS = ("tribal", "agents")
SCAN_EXTS = {".py"}

EXEMPT = "guardrail: allow"


def scan(root: Path = ROOT) -> list[str]:
    """Las violaciones encontradas, como `ruta:línea: descripción`."""
    violations: list[str] = []
    for directory in SCAN_DIRS:
        base = root / directory
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.suffix not in SCAN_EXTS:
                continue
            if "tests" in path.parts:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            lines = text.splitlines()
            for pattern, desc in BANNED:
                for match in re.finditer(pattern, text):
                    line_no = text[: match.start()].count("\n") + 1
                    if EXEMPT in lines[line_no - 1]:
                        continue
                    violations.append(f"{path.relative_to(root)}:{line_no}: {desc}")
    return violations


def main() -> int:
    violations = scan()
    if violations:
        print("GUARDRAIL VIOLADO — patrones prohibidos en código:")
        for violation in violations:
            print(f"  x {violation}")
        print(f"\n{len(violations)} violacion(es). Corrigelas antes de continuar.")
        return 1

    print("OK guardrails - sin patrones prohibidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
