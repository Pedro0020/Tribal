#!/usr/bin/env python3
"""
tools/mutate.py — Mutation testing sin dependencias (flujo Robert C. Martin).

Muta pequeñas partes del código de producción (comparaciones, operadores
booleanos y literales True/False) y ejecuta la suite de tests por cada mutante.
Si un test falla, el mutante está "killed" — los tests muerden. Si los tests
siguen pasando, el mutante "survives": hay un hueco en la suite que la
cobertura por líneas no detecta.

Uso:
    python tools/mutate.py <archivo.py> [--tests tests/] [--timeout 60] [--max-mutants 20]

Determinismo: los sitios se recorren en un orden fijo y cada mutante cambia
siempre la PRIMERA aparición de su operador, así que dos ejecuciones sobre el
mismo código producen los mismos mutantes. Además se corre pytest con
`PYTHONHASHSEED=0` y sin cache de pytest, para que dos pasadas no difieran por
el azar del hash.

`--max-mutants` (20 por defecto) pone un tope: un módulo grande puede tener
decenas de operadores y la suite se paga entera por cada uno. El tope es parte
del contrato, no un detalle — 20 mutantes × 60 s ya son 20 minutos.

El score es `killed / (killed + survived)`. Sin denominador no hay score: si
ningún mutante llegó a evaluarse (todos en `error`/`timeout`, o un módulo sin
sitios) el resumen imprime `n/a` en vez de un 100 % que no significa nada.

El archivo objetivo se muta EN SITIO con backup y se restaura siempre en un
`finally`: si el proceso muere a mitad, el código original queda intacto.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

#: Tope de mutantes por ejecución (ver docstring).
DEFAULT_MAX_MUTANTS = 20

#: Operadores que se mutan, en este orden: es lo que hace determinista la lista
#: de sitios de un módulo.
SITES = ("Lt", "GtE", "Gt", "LtE", "Eq", "NotEq", "And", "Or", "True", "False")

#: Para cada operador, el que lo sustituye. La clave es el nombre del nodo (lo
#: que compara `_swap`); el valor, la clase con la que se construye el mutante.
COMPARISON_FLIPS: dict[str, type[ast.cmpop]] = {
    "Lt": ast.GtE,
    "GtE": ast.Lt,
    "Gt": ast.LtE,
    "LtE": ast.Gt,
    "Eq": ast.NotEq,
    "NotEq": ast.Eq,
}

BOOLEAN_FLIPS: dict[str, type[ast.boolop]] = {"And": ast.Or, "Or": ast.And}

#: Cómo se imprime cada estado en el detalle. `timeout` y `error` NO son
#: supervivientes vivos —el mutante no llegó a evaluarse—, así que llevan marca
#: propia: si se imprimieran como `✘ survived`, el informe diría justo lo
#: contrario de lo que pasó.
MARKS = {
    "killed": "✔ killed",
    "survived": "✘ survived",
    "timeout": "~ timeout",
    "error": "! error",
}


class _OperatorFlip(ast.NodeTransformer):
    """Aplica la mutación del operador `flip` a la PRIMERA aparición real.

    Cada llamada muta exactamente un operador objetivo (p. ej. "Lt"), no
    "cualquier operador que se parezca". El flag `_applied` corta tras la
    primera aparición para que un `mutate_file` sobre la misma fuente genere
    un mutante por sitio real, no N mutantes del mismo sitio.
    """

    def __init__(self, flip: str):
        self._flip = flip
        self._applied = False

    def _swap(self, node: ast.AST) -> bool:
        if self._applied:
            return False
        if type(node).__name__ == self._flip:
            self._applied = True
            return True
        return False

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        if self._applied:
            return node
        new_ops: list[ast.cmpop] = []
        for op in node.ops:
            if not self._applied and self._swap(op):
                new_ops.append(COMPARISON_FLIPS[self._flip]())
            else:
                new_ops.append(op)
        node.ops = new_ops
        return self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        if self._applied:
            return node
        if self._swap(node.op):
            node.op = BOOLEAN_FLIPS[self._flip]()
        return self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if self._applied:
            return node
        if self._flip == "True" and node.value is True:
            self._applied = True
            node.value = False
        elif self._flip == "False" and node.value is False:
            self._applied = True
            node.value = True
        return node


def _mutated_source(source: str, flip: str) -> str | None:
    """Aplica UNA mutación a `source`. Devuelve None si ya no hay sitios que mutar."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    transformer = _OperatorFlip(flip)
    transformer.visit(tree)
    if not transformer._applied:
        return None
    return ast.unparse(tree)


def _mutation_sites(source: str, max_mutants: int) -> list[str]:
    """Los distintos operadores mutables presentes, en orden fijo y acotados."""
    sites = [name for name in SITES if _mutated_source(source, name) is not None]
    return sites[:max_mutants]


def _run_tests(root: Path, tests_dir: Path, timeout: int) -> str:
    """Ejecuta la suite. Devuelve 'killed' | 'survived' | 'timeout'."""
    args = [
        sys.executable,
        "-m",
        "pytest",
        str(tests_dir),
        "-q",
        "--no-header",
        "-p",
        "no:cacheprovider",
    ]
    env = {**os.environ, "PYTHONHASHSEED": "0"}
    try:
        proc = subprocess.run(
            args,
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return "timeout"
    return "killed" if proc.returncode != 0 else "survived"


def mutate_file(
    path: Path,
    tests_dir: Path,
    timeout: int = 60,
    max_mutants: int = DEFAULT_MAX_MUTANTS,
) -> dict:
    """Muta `path` en sitios reales y mide si los tests los detectan."""
    if not path.exists():
        return {"error": f"No existe el archivo objetivo: {path}"}
    try:
        # `utf-8-sig`: un BOM al principio hace que `ast.parse` falle y el
        # módulo se quedaría en «0 sitios, 100%» sin analizar nada.
        source = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return {"error": f"No se pudo leer {path}: {exc}"}

    original = path.read_bytes()
    root = Path.cwd()
    sites = _mutation_sites(source, max_mutants)
    results: dict[str, Any] = {
        "killed": 0,
        "survived": 0,
        "timeout": 0,
        "total": len(sites),
        "detail": [],
    }

    restaurable = False
    try:
        for site in sites:
            mutated = _mutated_source(source, site)
            if mutated is None:
                continue
            try:
                path.write_text(mutated, encoding="utf-8")
            except OSError as exc:
                results["detail"].append({"site": site, "status": "error", "error": str(exc)})
                continue
            restaurable = True
            kind = _run_tests(root, tests_dir, timeout)
            results[kind] = results.get(kind, 0) + 1
            results["detail"].append({"site": site, "status": kind})
    finally:
        # Sólo se restaura si algún mutante llegó a escribirse: con el fichero
        # de solo lectura nada se tocó, y un restore que falla aquí taparía el
        # informe con un traceback. Si SÍ se escribió, el restore tiene que
        # fallar a la vista — el árbol quedaría mutado en silencio.
        if restaurable:
            path.write_bytes(original)

    killed = results["killed"]
    total_mutants = killed + results["survived"]
    # Sin denominador no hay score: si ningún mutante llegó a evaluarse (todos
    # en error/timeout, o un módulo sin sitios), publicar 100 % sería un cien
    # sin nada debajo. Se deja `None` y el resumen imprime `n/a`.
    results["score"] = round(killed / total_mutants * 100, 1) if total_mutants else None
    return results


def _ensure_utf8_stdout() -> None:
    """La salida lleva ✔/✘: en la consola cp1252 de Windows revienta al imprimir."""
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is None:
        return
    with contextlib.suppress(ValueError, OSError):
        reconfigure(encoding="utf-8")


def main() -> int:
    _ensure_utf8_stdout()
    parser = argparse.ArgumentParser(description="Mutation testing sin dependencias.")
    parser.add_argument("target", help="Archivo Python a mutar (ruta al módulo).")
    parser.add_argument(
        "--tests", default="tests/", help="Directorio de tests (por defecto tests/)."
    )
    parser.add_argument("--timeout", type=int, default=60, help="Timeout por mutante en segundos.")
    parser.add_argument(
        "--max-mutants",
        type=int,
        default=DEFAULT_MAX_MUTANTS,
        help=f"Tope de mutantes por ejecución (por defecto {DEFAULT_MAX_MUTANTS}).",
    )
    args = parser.parse_args()
    if args.max_mutants < 1:
        print("--max-mutants debe ser >= 1.", file=sys.stderr)
        return 1

    root = Path.cwd()
    target = Path(args.target).resolve()
    if not target.is_relative_to(root.resolve()):
        print("El archivo objetivo debe estar dentro del proyecto.", file=sys.stderr)
        return 1
    tests_dir = Path(args.tests).resolve()

    report = mutate_file(target, tests_dir, args.timeout, args.max_mutants)
    if "error" in report:
        print(report["error"], file=sys.stderr)
        return 1

    print(f"Mutación de {target.name}:")
    errores = sum(1 for fila in report["detail"] if fila["status"] == "error")
    resumen = (
        f"  {report['total']} sitio(s) · killed {report['killed']} · "
        f"survived {report['survived']} · timeout {report['timeout']}"
    )
    if errores:
        resumen += f" · error {errores}"
    print(resumen)
    score = report["score"]
    if score is None:
        print("  Score de mutación: n/a (0 evaluados)")
    else:
        print(f"  Score de mutación: {score}%")
    for item in report["detail"]:
        mark = MARKS.get(item["status"], f"? {item['status']}")
        print(f"    {mark:<12} {item['site']}")

    if report["survived"]:
        print("\nSurvivientes: hay código de producción que los tests no protegen.")
        print("Considera añadir tests para esos casos (mira los sitios marcados con ✘).")

    if errores:
        print("\nMutantes que no se pudieron aplicar: no son muertos ni supervivientes.")
        print("No hay veredicto sobre los tests en esos sitios; revisa el motivo.")

    return 0 if report["survived"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
