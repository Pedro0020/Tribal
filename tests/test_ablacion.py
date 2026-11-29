"""ABLACION-001: cada canal cultural se apaga y el A/B se mide de verdad.

Cada test quita un canal y exige que el mecanismo que lo usa desaparezca del
lado apagado. Si `correr` devolviera el mismo lado dos veces, o si un flag
dejara de estar cableado, estos tests caen. Son corridas cortas (200 ticks):
la tabla publicada vive en `vault/01_PROYECTO/ablaciones.md` con 1-3 × 1200.
"""

from __future__ import annotations

from typing import Any

import pytest

from tribal.cli import main
from tribal.config import SimConfig
from tribal.culture.ablacion import CANALES, correr
from tribal.llm.cliente import ClienteLLM, Transporte, backend_stub
from tribal.llm.cola import ColaLLM
from tribal.sim import Simulacion, run


def _crisis() -> SimConfig:
    return SimConfig(crisis=True)


def test_el_registro_cubre_los_canales_y_sus_flags_nacen_encendidos() -> None:
    assert set(CANALES) == {
        "llm",
        "ensenanza",
        "imitacion",
        "combinacion",
        "interaccion",
        "persona",
        "relato",
    }
    assert all(canal.ablacionable for canal in CANALES.values())
    config = SimConfig()
    for canal in CANALES.values():
        if canal.flag is not None:
            assert getattr(config, canal.flag) is True


def test_llm_apagado_quita_los_nodos_llm_y_la_narracion() -> None:
    fila = correr("llm", (1,), 200, llm="script", config=_crisis()).filas[0]
    assert fila.antes.nodos_por_origen["llm"] > 0
    assert fila.despues.nodos_por_origen["llm"] == 0
    assert fila.antes.lineas_narradas > 0
    assert fila.despues.lineas_narradas == 0


def test_ensenanza_apagada_no_deja_eventos_de_ensenanza() -> None:
    fila = correr("ensenanza", (2,), 200, config=_crisis()).filas[0]
    assert fila.antes.eventos_ensenanza > 0
    assert fila.despues.eventos_ensenanza == 0


def test_imitacion_apagada_no_deja_eventos_de_imitacion_ni_tradiciones() -> None:
    fila = correr("imitacion", (1,), 200, config=_crisis()).filas[0]
    assert fila.antes.eventos_imitacion > 0
    assert fila.despues.eventos_imitacion == 0
    assert fila.antes.nodos_por_origen["interaccion"] > 0
    assert fila.despues.nodos_por_origen["interaccion"] == 0


def test_combinacion_apagada_quita_los_nodos_combinacion() -> None:
    fila = correr("combinacion", (1,), 200, config=_crisis()).filas[0]
    assert fila.antes.nodos_por_origen["combinacion"] > 0
    assert fila.despues.nodos_por_origen["combinacion"] == 0


def test_interaccion_apagada_quita_los_nodos_interaccion() -> None:
    fila = correr("interaccion", (1,), 200, config=_crisis()).filas[0]
    assert fila.antes.nodos_por_origen["interaccion"] > 0
    assert fila.despues.nodos_por_origen["interaccion"] == 0


def test_relato_apagado_quita_la_narracion_sin_tocar_el_kpi() -> None:
    fila = correr("relato", (1,), 200, llm="stub", config=_crisis()).filas[0]
    assert fila.antes.lineas_narradas > 0
    assert fila.despues.lineas_narradas == 0
    # El relato no fabrica nodos: si el KPI cambiara, sería otra cosa.
    assert fila.antes.pct_emergentes == fila.despues.pct_emergentes


def _transportes() -> tuple[Transporte, list[dict[str, Any]]]:
    """Envuelve el stub y guarda el cuerpo de cada petición."""
    cuerpos: list[dict[str, Any]] = []
    stub = backend_stub()

    def transporte(
        metodo: str, url: str, cuerpo: dict[str, Any] | None, timeout: float
    ) -> tuple[int, bytes]:
        if cuerpo is not None:
            cuerpos.append(cuerpo)
        return stub(metodo, url, cuerpo, timeout)

    return transporte, cuerpos


def _prompts(config: SimConfig) -> list[dict[str, Any]]:
    transporte, cuerpos = _transportes()
    cola = ColaLLM(ClienteLLM(transporte=transporte), sincrona=True)
    # 400 ticks: a 200 la tribu aún no entra en dilema y no hay prompt de
    # decisión donde mirar la persona.
    run(400, 1, headless=True, config=config, cola=cola)
    return cuerpos


def _tiene_persona(cuerpo: dict[str, Any]) -> bool:
    """El prompt de decisión lleva `persona` como clave del estado, no la palabra."""
    return any('"persona"' in mensaje.get("content", "") for mensaje in cuerpo["messages"])


def test_persona_apagada_quita_la_persona_del_prompt() -> None:
    con_persona = _prompts(SimConfig(persona=True, crisis=True))
    sin_persona = _prompts(SimConfig(persona=False, crisis=True))
    assert any(_tiene_persona(cuerpo) for cuerpo in con_persona)
    assert all(not _tiene_persona(cuerpo) for cuerpo in sin_persona)


def test_si_la_ablacion_devuelve_el_mismo_lado_el_test_cae() -> None:
    """Mutación: quitar la comparación deja delta 0 y este test cae."""
    fila = correr("imitacion", (1,), 200, config=_crisis()).filas[0]
    assert fila.delta_pct_emergentes != 0
    assert fila.antes.eventos_imitacion != fila.despues.eventos_imitacion


def test_los_canales_de_prompt_exigen_un_backend_encendido() -> None:
    for canal in ("llm", "persona", "relato"):
        with pytest.raises(ValueError):
            correr(canal, (1,), 200, llm="off")


def test_el_runner_pasa_fps_y_timeout_de_verdad(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mutación: ignorar `fps` o `timeout` en `correr` deja este test en rojo.

    El cliente es falso (`backend_stub`): el test no toca Ollama ni duerme la
    pausa real; solo mira que `1/fps` llegue a `run` y el plazo al cliente.
    """
    vistos: list[tuple[str, bool, float | None]] = []
    pausas: list[float] = []

    def crear_cola(llm: str, sincrono: bool, timeout: float | None = None) -> ColaLLM | None:
        vistos.append((llm, sincrono, timeout))
        if llm == "off":
            return None
        return ColaLLM(ClienteLLM(transporte=backend_stub()), sincrona=True)

    def run_espia(ticks: int, seed: int, headless: bool, **kwargs: Any) -> Simulacion:
        pausas.append(float(kwargs.get("pausa_s", 0.0)))
        return run(ticks, seed, headless, **kwargs)

    monkeypatch.setattr("tribal.gate_f2._crear_cola", crear_cola)
    monkeypatch.setattr("tribal.culture.ablacion.run", run_espia)
    resultado = correr("llm", (1,), 3, llm="http", fps=60, timeout=120.0, config=_crisis())

    assert vistos == [("http", True, 120.0)]
    assert pausas == [pytest.approx(1 / 60), pytest.approx(1 / 60)]
    assert (resultado.fps, resultado.timeout) == (60.0, 120.0)


def test_el_fps_negativo_se_rechaza() -> None:
    with pytest.raises(ValueError):
        correr("imitacion", (1,), 10, fps=-1)


class _TablaFalsa:
    """Lo mínimo que `_report_ablacion` consume de `correr`."""

    def a_json(self) -> dict[str, object]:
        return {}

    def texto(self) -> str:
        return ""


def test_la_cli_cablea_fps_y_timeout_a_correr_ablacion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`--fps` y `--timeout` llegan a `correr` tal cual.

    Mutación: dejar `fps=args.fps` en `0.0` o `timeout=args.timeout` en `None`
    deja este test en rojo. Es el mismo hueco que tumbó a F2-HTTP: la tabla se
    publica sin pausa y ningún test lo nota.
    """
    capturado: dict[str, object] = {}

    def falso(*_args: object, **kwargs: object) -> _TablaFalsa:
        capturado.update(kwargs)
        return _TablaFalsa()

    monkeypatch.setattr("tribal.cli.correr_ablacion", falso)
    base = [
        "report",
        "ablacion",
        "--canal",
        "imitacion",
        "--seeds",
        "1",
        "--ticks",
        "1",
        "--json",
    ]

    assert main([*base, "--fps", "60", "--timeout", "120"]) == 0
    assert capturado["fps"] == 60.0
    assert capturado["timeout"] == 120.0

    capturado.clear()
    assert main([*base, "--fps", "0"]) == 0
    assert capturado["fps"] == 0.0
    assert capturado["timeout"] is None


def test_la_cli_rechaza_fps_negativo_sin_medir(monkeypatch: pytest.MonkeyPatch) -> None:
    """`--fps -1` sale con 2 y no llega a correr ninguna simulación."""

    def explota(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("un fps inválido no debe medir")

    monkeypatch.setattr("tribal.culture.ablacion._correr_lado", explota)
    argv = ["report", "ablacion", "--canal", "imitacion", "--seeds", "1", "--ticks", "1"]
    assert main([*argv, "--fps", "-1"]) == 2
