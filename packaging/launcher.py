"""Punto de entrada del .exe: doble clic abre el juego, argumentos van a la CLI.

`Tribal.exe` sin argumentos equivale a `tribal run`; un flag suelto como
`--ticks` o `--seed` también se interpreta como `run` (para que
`Tribal.exe --ticks 5` funcione). `--version` y `--help` se quedan en la raíz.
"""

from __future__ import annotations

import sys

from tribal.cli import main

RAIZ = ("-h", "--help", "--version")


def _argv(argv: list[str]) -> list[str]:
    if not argv:
        return ["run"]
    if argv[0].startswith("-") and argv[0] not in RAIZ:
        return ["run", *argv]
    return argv


if __name__ == "__main__":
    sys.exit(main(_argv(sys.argv[1:])))
