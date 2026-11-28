"""
test_mutate.py — El mutador: qué muta, en qué orden, con qué techo y qué restaura.

Portado de la plantilla MeshHarmes (commit 7a0d8fa) y adaptado: aquí el mutador
está acotado (`--max-mutants`) y es determinista, y eso también se prueba. Los
tests no lanzan pytest de verdad: `_run_tests` se sustituye para que el test
mida la lógica del mutador, no la suite entera (que ya se paga por su cuenta).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agents.agents.mutation_agent import MAX_MUTANTS, MutationAgent
from tools import mutate


def test_mutar_una_comparacion_cambia_el_operador():
    mutado = mutate._mutated_source("resultado = a > b\n", "Gt")

    assert mutado is not None
    assert "resultado = a <= b" in mutado


def test_mutar_un_booleano_invierte_el_operador():
    mutado = mutate._mutated_source("x = a and b\n", "And")

    assert mutado is not None
    assert "x = a or b" in mutado


def test_sin_operadores_no_hay_sitios():
    assert mutate._mutation_sites("x = 1\n", mutate.DEFAULT_MAX_MUTANTS) == []


def test_los_sitios_van_en_orden_fijo_y_acotados():
    codigo = "def f(a, b):\n    return a < b or a == b\n"

    assert mutate._mutation_sites(codigo, 20)[:2] == ["Lt", "Eq"]
    assert mutate._mutation_sites(codigo, 1) == ["Lt"]


def test_mutate_file_cuenta_los_muertos_y_restaura(tmp_path, monkeypatch):
    objetivo = tmp_path / "m.py"
    original = "def f(a, b):\n    return a > b\n"
    objetivo.write_text(original, encoding="utf-8")
    monkeypatch.setattr(mutate, "_run_tests", lambda *_: "killed")

    report = mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5)

    assert report["killed"] == 1
    assert report["score"] == 100.0
    assert objetivo.read_text(encoding="utf-8") == original


def test_mutate_file_cuenta_supervivientes(tmp_path, monkeypatch):
    objetivo = tmp_path / "m.py"
    objetivo.write_text("def f(a, b):\n    return a > b\n", encoding="utf-8")
    monkeypatch.setattr(mutate, "_run_tests", lambda *_: "survived")

    report = mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5)

    assert report["survived"] == 1
    assert report["score"] == 0.0


def test_mutate_file_respeta_el_tope(tmp_path, monkeypatch):
    objetivo = tmp_path / "m.py"
    objetivo.write_text(
        "def f(a, b):\n    if a < b and a != b:\n        return True\n    return False\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(mutate, "_run_tests", lambda *_: "killed")

    report = mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5, max_mutants=2)

    assert report["total"] == 2
    assert len(report["detail"]) == 2


def test_mutate_file_restaura_aunque_los_tests_revienten(tmp_path, monkeypatch):
    objetivo = tmp_path / "m.py"
    original = "def f(a, b):\n    return a > b\n"
    objetivo.write_text(original, encoding="utf-8")

    def _boom(*_args):
        raise RuntimeError("la suite no arranca")

    monkeypatch.setattr(mutate, "_run_tests", _boom)

    with pytest.raises(RuntimeError):
        mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5)

    assert objetivo.read_text(encoding="utf-8") == original, "el finally debe restaurar"


def test_mutate_file_sin_objetivo_devuelve_error(tmp_path):
    report = mutate.mutate_file(tmp_path / "no_existe.py", tmp_path, timeout=1)

    assert "error" in report


def _falla_al_escribir(monkeypatch, objetivo: Path, motivo: str = "disco lleno") -> None:
    """Hace que escribir `objetivo` reviente, sin tocar el resto de escrituras."""
    real = Path.write_text

    def falla(self, *args, **kwargs):
        if self == objetivo:
            raise OSError(motivo)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", falla)


def test_un_mutante_que_no_se_puede_escribir_es_error_y_no_se_evalua(tmp_path, monkeypatch):
    """Un mutante que ni se aplica no es «superviviente vivo»: es un error."""
    objetivo = tmp_path / "m.py"
    original = "def f(a, b):\n    return a > b\n"
    objetivo.write_text(original, encoding="utf-8")
    evaluados: list[str] = []
    monkeypatch.setattr(
        mutate, "_run_tests", lambda *_: evaluados.append("corrida") or "survived"
    )
    _falla_al_escribir(monkeypatch, objetivo)

    report = mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5)

    assert report["detail"] == [{"site": "Gt", "status": "error", "error": "disco lleno"}]
    assert report["killed"] == 0
    assert report["survived"] == 0
    assert evaluados == [], "sin mutante aplicado no hay suite que correr"
    assert objetivo.read_text(encoding="utf-8") == original


def test_si_no_se_escribio_ningun_mutante_no_intenta_restaurar(tmp_path, monkeypatch):
    """Con el fichero de solo lectura, el restore también fallaría y taparía el informe."""
    objetivo = tmp_path / "m.py"
    original = "def f(a, b):\n    return a > b\n"
    objetivo.write_text(original, encoding="utf-8")
    _falla_al_escribir(monkeypatch, objetivo, "solo lectura")

    def _no_escribible(*_args, **_kwargs):
        raise OSError("solo lectura")

    monkeypatch.setattr(Path, "write_bytes", _no_escribible)

    report = mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5)

    assert report["detail"] == [{"site": "Gt", "status": "error", "error": "solo lectura"}]
    assert objetivo.read_text(encoding="utf-8") == original


def test_un_bom_no_deja_el_modulo_en_cero_sitios(tmp_path, monkeypatch):
    """Con BOM, `ast.parse` falla y el informe diría «0 sitios · 100%» sin analizar."""
    objetivo = tmp_path / "m.py"
    objetivo.write_bytes(b"\xef\xbb\xbfdef f(a, b):\n    return a > b\n")
    monkeypatch.setattr(mutate, "_run_tests", lambda *_: "killed")

    report = mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5)

    assert report["total"] == 1
    assert report["killed"] == 1


def test_un_modulo_sin_sitios_no_publica_score(tmp_path, monkeypatch):
    """Sin denominador no hay score: 100.0 sería un cien sin nada debajo."""
    objetivo = tmp_path / "m.py"
    objetivo.write_text("X = 1\n", encoding="utf-8")
    monkeypatch.setattr(mutate, "_run_tests", lambda *_: "killed")

    report = mutate.mutate_file(objetivo, tmp_path / "tests", timeout=5)

    assert report["total"] == 0
    assert report["score"] is None


def test_el_objetivo_tiene_que_estar_dentro_del_proyecto(tmp_path, monkeypatch):
    """`main` compara rutas ya resueltas: `..` no saca el mutador del repo."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["mutate.py", "../fuera.py"])

    assert mutate.main() == 1


def test_el_tope_no_puede_ser_cero(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["mutate.py", "m.py", "--max-mutants", "0"])

    assert mutate.main() == 1


def test_imprime_el_informe_que_parsea_el_agente(tmp_path, monkeypatch, capsys):
    """El formato de salida es un contrato: `mutation_agent._parse_report` lo lee.

    El round-trip es a propósito, y con un superviviente: el mutador imprime
    entonces un aviso que también lleva ✘, y ese aviso no es un sitio.
    """
    objetivo = tmp_path / "m.py"
    objetivo.write_text("def f(a, b):\n    return a > b\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(mutate, "_run_tests", lambda *_: "survived")
    monkeypatch.setattr("sys.argv", ["mutate.py", "m.py"])

    assert mutate.main() == 2  # 2 = hay supervivientes

    salida = capsys.readouterr().out
    assert "1 sitio(s) · killed 0 · survived 1 · timeout 0" in salida
    assert "Score de mutación: 0.0%" in salida
    assert "marcados con ✘" in salida  # el aviso está y no debe parsearse

    report = MutationAgent._parse_report(salida)

    assert report is not None
    assert report["survived"] == 1
    assert report["detail"] == [{"site": "Gt", "status": "survived"}]


def test_el_tope_por_defecto_es_20_y_lo_comparte_el_agente():
    """El README y el prompt prometen 20: el tope no es un número suelto.

    Un `DEFAULT_MAX_MUTANTS = 21` no rompía nada porque nadie lo ataba.
    """
    assert mutate.DEFAULT_MAX_MUTANTS == 20
    assert MAX_MUTANTS == mutate.DEFAULT_MAX_MUTANTS


def test_la_salida_distingue_error_de_superviviente(tmp_path, monkeypatch, capsys):
    """El `detail` impreso no puede llamar «superviviente» a algo que no se evaluó."""
    objetivo = tmp_path / "m.py"
    objetivo.write_text("def f(a, b):\n    return a > b\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["mutate.py", "m.py"])
    monkeypatch.setattr(mutate, "_run_tests", lambda *_: "survived")
    _falla_al_escribir(monkeypatch, objetivo.resolve(), "permiso denegado")

    assert mutate.main() == 0  # no hay supervivientes: hay un error

    salida = capsys.readouterr().out
    assert "! error" in salida
    assert "✘ survived" not in salida
    assert "· error 1" in salida  # el recuento no se pierde
    assert "no son muertos ni supervivientes" in salida
    # 0 evaluados: el score no inventa un 100 % sin denominador.
    assert "Score de mutación: n/a (0 evaluados)" in salida
    assert "100.0%" not in salida

    report = MutationAgent._parse_report(salida)

    assert report is not None
    assert report["detail"] == [{"site": "Gt", "status": "error"}]
    assert report["survived"] == 0
    assert report["score"] is None


def test_tests_dir_por_defecto_es_la_del_proyecto(tmp_path):
    """Una ruta relativa se resuelve contra el cwd, no contra el módulo mutado."""
    objetivo = tmp_path / "m.py"
    objetivo.write_text("X = 1\n", encoding="utf-8")

    report = mutate.mutate_file(objetivo, Path("tests"), timeout=1)

    assert report["total"] == 0
