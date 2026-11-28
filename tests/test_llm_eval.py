"""`llm eval`: contrato, baseline y réplicas, sin abrir red.

El acierto del modelo solo se puede leer contra algo. `baseline` publica lo que
elegiría el instinto sin LLM en los mismos escenarios; con el backend competente
ese baseline ya acierta 20/20, así que el número prueba el contrato, no la
calidad de `tribal-llm`. `--replicas` deja de esconder que una sola pasada no
es una medición robusta.
"""

from __future__ import annotations

import json
import urllib.error

import pytest

from tribal.cli import main
from tribal.llm.candidatas import candidatas
from tribal.llm.cliente import ClienteLLM
from tribal.llm.eval import backend_competente, escenarios, evaluar


def test_el_contrato_supera_el_setenta_por_ciento() -> None:
    informe = evaluar(ClienteLLM(transporte=backend_competente()))
    assert informe["escenarios"] == 20
    assert informe["acierto"] > 0.70
    assert informe["aciertos"] == informe["escenarios"]


def test_cada_escenario_ofrece_entre_dos_y_cuatro_candidatas() -> None:
    for caso in escenarios():
        opciones = candidatas(caso.individuo, caso.mundo)
        assert 2 <= len(opciones) <= 4, caso.nombre


def test_el_informe_publica_baseline_y_replicas() -> None:
    """El baseline del instinto evita leer el contrato como calidad del modelo."""
    informe = evaluar(ClienteLLM(transporte=backend_competente()), replicas=3)

    assert informe["escenarios"] == 20
    assert informe["replicas"] == 3
    assert informe["corridas"] == 60
    assert informe["aciertos"] == 60
    assert len(informe["detalle"]) == 60
    assert [fila["replica"] for fila in informe["detalle"][:3]] == [1, 2, 3]

    # Hallazgo que hay que enseñar, no esconder: la batería es trivial y el
    # instinto ya acierta todo; no es un artefacto del backend falso.
    assert informe["baseline"]["fuente"] == "instinto (sin LLM)"
    assert informe["baseline"]["aciertos"] == 20
    assert informe["baseline"]["acierto"] == 1.0


def test_llm_eval_rechaza_replicas_no_positivas(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(ValueError):
        evaluar(ClienteLLM(transporte=backend_competente()), replicas=0)

    assert main(["llm", "eval", "--replicas", "0"]) == 2
    assert "--replicas debe ser mayor que 0" in capsys.readouterr().err


def test_llm_eval_json_con_backend_simulado(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["llm", "eval", "--json"]) == 0
    informe = json.loads(capsys.readouterr().out)
    assert informe["backend"] == "simulado"
    assert informe["acierto"] > 0.70
    assert informe["replicas"] == 1
    assert informe["corridas"] == informe["escenarios"]
    assert informe["baseline"]["aciertos"] == informe["escenarios"]
    assert informe["corregidas"] == 0
    assert informe["narracion"] == {"corridas": 20, "ok": 20, "fallos": 0}


def test_llm_eval_json_con_replicas(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["llm", "eval", "--replicas", "2", "--json"]) == 0
    informe = json.loads(capsys.readouterr().out)
    assert informe["replicas"] == 2
    assert informe["corridas"] == 40
    assert informe["aciertos"] == 40


def test_llm_eval_avisa_si_se_piden_mas_escenarios_que_la_bateria(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["llm", "eval", "--escenarios", "50", "--json"]) == 0
    salida = capsys.readouterr()
    assert "la batería tiene 20 escenarios" in salida.err
    assert json.loads(salida.out)["escenarios"] == 20


def test_llm_eval_http_sin_servicio_no_revienta(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def caido(*_args: object, **_kwargs: object) -> object:
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr("urllib.request.urlopen", caido)
    codigo = main(
        ["llm", "eval", "--backend", "http", "--escenarios", "2", "--timeout", "0.05", "--json"]
    )

    assert codigo == 0
    informe = json.loads(capsys.readouterr().out)
    assert informe["backend"] == "http"
    assert informe["sin_decision"] == 2
    assert informe["acierto"] == 0.0
