"""
test_mutation_agent.py — El agente `mutation`: parsea el mutador y calcula CRAP.

Portado de la plantilla MeshHarmes (commit 7a0d8fa). Ni el mutador ni radon se
ejecutan de verdad: lo que se prueba es que el agente les pasa lo que debe, lee
el informe que devuelven y no decide por su cuenta (los supervivientes son un
aviso, no un veredicto del agente).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agents.agents.mutation_agent import (
    CRAP_THRESHOLD,
    MAX_MUTANTS,
    MutationAgent,
    crap_value,
)
from agents.tools.process_tool import ProcessResult

INFORME_CON_SUPERVIVIENTES = """Mutación de motor.py:
  2 sitio(s) · killed 1 · survived 1 · timeout 0
  Score de mutación: 50.0%
    ✔ killed       Lt
    ✘ survived     Eq

Survivientes: hay código de producción que los tests no protegen.
Considera añadir tests para esos casos (mira los sitios marcados con ✘).
"""

INFORME_LIMPIO = """Mutación de motor.py:
  1 sitio(s) · killed 1 · survived 0 · timeout 0
  Score de mutación: 100.0%
    ✔ killed       Lt
"""

INFORME_SIN_DENOMINADOR = """Mutación de motor.py:
  1 sitio(s) · killed 0 · survived 0 · timeout 0 · error 1
  Score de mutación: n/a (0 evaluados)
    ! error        Gt
"""

INFORME_SIN_SITIOS = """Mutación de motor.py:
  0 sitio(s) · killed 0 · survived 0 · timeout 0
  Score de mutación: n/a (0 evaluados)
"""


@pytest.fixture
def agente(context) -> MutationAgent:
    objetivo = context.root / "mi_paquete" / "motor.py"
    objetivo.write_text("def f(a, b):\n    return a > b\n", encoding="utf-8")
    tools = context.root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "mutate.py").write_text("# mutador\n", encoding="utf-8")
    return MutationAgent(context=context)


def _capturar(monkeypatch, stdout: str) -> list[list[str]]:
    """Sustituye `run_command` y devuelve la lista de invocaciones."""
    llamadas: list[list[str]] = []

    def fake(args, **_kwargs):
        llamadas.append(args)
        return ProcessResult(command=args, returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr("agents.agents.mutation_agent.run_command", fake)
    return llamadas


# -- CRAP: la fórmula ---------------------------------------------------------
def test_crap_sin_cobertura_penaliza_todo():
    # cc^2 + cc con cc=10: la complejidad se paga dos veces cuando no hay tests.
    assert crap_value(10.0, 0.0) == 110.0


def test_crap_con_cobertura_total_es_la_complejidad():
    assert crap_value(10.0, 100.0) == 10.0


def test_el_umbral_de_crap_es_30():
    assert CRAP_THRESHOLD == 30.0


# -- mutation testing ---------------------------------------------------------
def test_parsea_el_informe_del_mutador():
    report = MutationAgent._parse_report(INFORME_CON_SUPERVIVIENTES)

    assert report is not None
    assert report["total"] == 2
    assert report["killed"] == 1
    assert report["survived"] == 1
    assert report["score"] == 50.0
    # El aviso final también lleva ✘: no es un sitio y no puede colarse aquí.
    assert report["detail"] == [
        {"site": "Lt", "status": "killed"},
        {"site": "Eq", "status": "survived"},
    ]


def test_el_aviso_final_del_mutador_no_es_un_sitio():
    """El bug que esto cubre: `✘).` se colaba como una fila más de `detail`."""
    salida = (
        "Mutación de motor.py:\n"
        "  1 sitio(s) · killed 0 · survived 1 · timeout 0\n"
        "  Score de mutación: 0.0%\n"
        "    ✘ survived     Eq\n"
        "\n"
        "Survivientes: hay código de producción que los tests no protegen.\n"
        "Considera añadir tests para esos casos (mira los sitios marcados con ✘).\n"
    )

    report = MutationAgent._parse_report(salida)

    assert report is not None
    assert report["detail"] == [{"site": "Eq", "status": "survived"}]


def test_timeout_y_error_no_se_parsean_como_supervivientes():
    """`~ timeout` y `! error` son mutantes que no se evaluaron, no supervivientes."""
    salida = (
        "Mutación de motor.py:\n"
        "  3 sitio(s) · killed 1 · survived 0 · timeout 1\n"
        "  Score de mutación: 100.0%\n"
        "    ✔ killed       Lt\n"
        "    ~ timeout      Eq\n"
        "    ! error        Gt\n"
    )

    report = MutationAgent._parse_report(salida)

    assert report is not None
    assert report["detail"] == [
        {"site": "Lt", "status": "killed"},
        {"site": "Eq", "status": "timeout"},
        {"site": "Gt", "status": "error"},
    ]


def test_un_stdout_que_no_es_un_informe_no_se_parsea():
    assert MutationAgent._parse_report("Traceback: algo revienta") is None


def test_rechaza_sin_objetivo(agente):
    result = agente.run_mutation_testing(target="")

    assert not result.success
    assert result.needs


def test_rechaza_un_objetivo_inexistente(agente):
    assert not agente.run_mutation_testing(target="mi_paquete/no_existe.py").success


def test_rechaza_un_objetivo_fuera_del_proyecto(agente):
    fuera = agente.ctx.root.parent / "fuera.py"
    fuera.write_text("X = 1\n", encoding="utf-8")

    result = agente.run_mutation_testing(target="../fuera.py")

    assert not result.success
    assert "fuera del proyecto" in result.message


def test_sin_mutador_dice_donde_falta(agente):
    (agente.ctx.root / "tools" / "mutate.py").unlink()

    result = agente.run_mutation_testing(target="mi_paquete/motor.py")

    assert not result.success
    assert "tools/mutate.py" in result.message


def test_pasa_el_tope_y_el_timeout_al_mutador(agente, monkeypatch):
    llamadas = _capturar(monkeypatch, INFORME_LIMPIO)

    agente.run_mutation_testing(
        target="mi_paquete/motor.py", tests="tests/", timeout=7, max_mutants=3
    )

    args = llamadas[0]
    assert args[-4:] == ["--timeout", "7", "--max-mutants", "3"]
    assert args[4] == str(Path("mi_paquete") / "motor.py")


def test_sin_supervivientes_es_exito(agente, monkeypatch):
    _capturar(monkeypatch, INFORME_LIMPIO)

    result = agente.run_mutation_testing(target="mi_paquete/motor.py")

    assert result.success
    assert result.data["killed"] == 1
    assert result.data["score"] == 100.0
    assert "100.0%" in result.message  # el caso normal conserva su porcentaje
    assert not result.warnings


def test_un_informe_sin_denominador_publica_score_none():
    """`n/a` no se traduce a 0.0 ni a 100.0: se traduce a «no hay score»."""
    report = MutationAgent._parse_report(INFORME_SIN_DENOMINADOR)

    assert report is not None
    assert report["score"] is None
    assert report["detail"] == [{"site": "Gt", "status": "error"}]


def test_el_agente_no_convierte_el_n_a_en_un_porcentaje(agente, monkeypatch):
    _capturar(monkeypatch, INFORME_SIN_DENOMINADOR)

    result = agente.run_mutation_testing(target="mi_paquete/motor.py")

    assert result.data["score"] is None
    assert "n/a (0 evaluados)" in result.message
    assert "0.0%" not in result.message
    assert "100.0%" not in result.message
    assert any("0 mutantes evaluados" in w for w in result.warnings)


def test_sin_mutantes_evaluados_no_hay_verde(agente, monkeypatch):
    """0 evaluados no puede ser `success: true`: un verde sin evidencia."""
    _capturar(monkeypatch, INFORME_SIN_DENOMINADOR)

    result = agente.run_mutation_testing(target="mi_paquete/motor.py")

    assert result.success is False
    assert "Sin mutantes evaluados no hay veredicto" in result.message


def test_un_modulo_sin_sitios_tampoco_da_verde(agente, monkeypatch):
    _capturar(monkeypatch, INFORME_SIN_SITIOS)

    result = agente.run_mutation_testing(target="mi_paquete/motor.py")

    assert result.success is False
    assert result.data["score"] is None
    assert "Sin mutantes evaluados no hay veredicto" in result.message


def test_con_supervivientes_avisa_pero_no_decide(agente, monkeypatch):
    _capturar(monkeypatch, INFORME_CON_SUPERVIVIENTES)

    result = agente.run_mutation_testing(target="mi_paquete/motor.py")

    assert not result.success
    assert any("sobrevivieron" in w for w in result.warnings)


def test_rechaza_un_tope_invalido(agente):
    result = agente.run_mutation_testing(target="mi_paquete/motor.py", max_mutants=0)

    assert not result.success
    assert "max_mutants" in result.message


def test_tope_por_defecto_es_el_del_mutador(agente, monkeypatch):
    llamadas = _capturar(monkeypatch, INFORME_LIMPIO)

    agente.run_mutation_testing(target="mi_paquete/motor.py")

    assert llamadas[0][-1] == str(MAX_MUTANTS)


# -- CRAP in situ -------------------------------------------------------------
def test_crap_report_marca_las_funciones_por_encima_del_umbral(agente, monkeypatch):
    monkeypatch.setattr(
        agente,
        "_radon_complexity",
        lambda path: [{"name": "f", "lineno": 1, "complexity": 10.0}],
    )
    monkeypatch.setattr(agente, "_module_coverage", lambda path: 100.0)

    result = agente.crap_report(target="mi_paquete/motor.py")

    assert result.success
    assert result.data["functions"][0]["crap"] == 10.0
    assert result.data["worst"] == []


def test_crap_sin_cobertura_avisa_y_marca_riesgo(agente, monkeypatch):
    monkeypatch.setattr(
        agente,
        "_radon_complexity",
        lambda path: [{"name": "f", "lineno": 1, "complexity": 10.0}],
    )
    monkeypatch.setattr(agente, "_module_coverage", lambda path: None)

    result = agente.crap_report(target="mi_paquete/motor.py")

    assert not result.success
    assert result.data["coverage"] == 0.0
    assert result.data["worst"][0]["name"] == "f"
    assert any("cobertura" in w for w in result.warnings)


def test_crap_sin_radon_dice_que_falta(agente, monkeypatch):
    monkeypatch.setattr(agente, "_radon_complexity", lambda path: None)

    result = agente.crap_report(target="mi_paquete/motor.py")

    assert not result.success
    assert "radon" in result.message
