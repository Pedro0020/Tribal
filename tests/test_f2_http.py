"""F2-HTTP: timeout real, ritmo, latencia por decisión y KPI vigente de la puerta F2.

Sin Ollama: los transportes son falsos y duermen lo justo para medir. La
medición con el modelo real se hace con `report gate-f2`, no en la suite.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from tribal.cli import main
from tribal.culture.arbol import Nodo, Origen
from tribal.culture.grafo import Grafo
from tribal.culture.kpi import evaluar, evaluar_grafo
from tribal.gate_f2 import _crear_cola, medir_puerta
from tribal.llm.cliente import TIMEOUT_POR_DEFECTO, ClienteLLM, Transporte, backend_stub
from tribal.llm.cola import ColaLLM, Peticion
from tribal.sim import run

CANDIDATAS = ("beber", "comer")


def _cuerpo() -> bytes:
    contenido = {"accion": "beber", "objetivo": "", "razon": "test", "dialogo": ""}
    return json.dumps({"message": {"role": "assistant", "content": json.dumps(contenido)}}).encode()


def _transportes_lentos(segundos: list[float]) -> Transporte:
    """Un transporte que duerme la siguiente duración de la lista en cada POST."""
    pendientes = list(segundos)

    def transporte(
        _metodo: str,
        _url: str,
        _cuerpo_http: dict[str, object] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        time.sleep(pendientes.pop(0))
        return 200, _cuerpo()

    return transporte


def _peticion(id_: int) -> Peticion:
    return Peticion(
        id=id_,
        tick=0,
        individuo_id=1,
        contexto={"tick": 0},
        candidatas=CANDIDATAS,
        valida_hasta=180,
    )


def _latencia(latencia: dict[str, float | int | None], clave: str) -> float:
    """La clave como float; falla si es `None` (el hueco que no debe haber)."""
    valor = latencia[clave]
    assert isinstance(valor, (int, float)), f"{clave} es {valor!r}"
    return float(valor)


def test_latencia_por_decision_separa_el_cold_start() -> None:
    cola = ColaLLM(ClienteLLM(transporte=_transportes_lentos([0.01, 0.03, 0.05])), sincrona=True)
    for id_ in range(3):
        assert cola.encolar(_peticion(id_)) is True

    latencia = cola.latencia_ms

    assert latencia["n"] == 3
    assert latencia["n_sin_primera"] == 2, "la primera se publica aparte, no se promedia"
    # Tolerante al jitter del sistema: solo se comprueba el orden de magnitud.
    assert 8.0 <= _latencia(latencia, "primera") <= 25.0
    assert 25.0 <= _latencia(latencia, "mediana") <= 40.0
    assert 40.0 <= _latencia(latencia, "p95") <= 60.0
    assert (
        _latencia(latencia, "min") <= _latencia(latencia, "mediana") <= _latencia(latencia, "max")
    )
    assert 35.0 <= _latencia(latencia, "mediana_sin_primera") <= 45.0
    assert 45.0 <= _latencia(latencia, "p95_sin_primera") <= 55.0
    # La media histórica sigue viva: la usan `sim.resumen` y sus tests.
    assert cola.latencia_ms_media > 0.0


def test_sin_decisiones_la_latencia_es_un_hueco_no_un_cero() -> None:
    latencia = ColaLLM(ClienteLLM(transporte=backend_stub())).latencia_ms

    assert latencia["n"] == 0
    assert latencia["primera"] is None
    assert latencia["mediana"] is None
    assert latencia["p95"] is None


def test_el_timeout_de_la_cli_llega_al_cliente_http() -> None:
    por_defecto = _crear_cola("http", False)
    assert por_defecto is not None
    assert por_defecto.cliente.timeout == TIMEOUT_POR_DEFECTO == 3.0

    con_timeout = _crear_cola("http", False, timeout=120.0)
    assert con_timeout is not None
    assert con_timeout.cliente.timeout == 120.0


def test_la_pausa_le_da_a_la_ventana_el_ritmo_del_juego() -> None:
    inicio = time.perf_counter()
    run(5, seed=1, headless=True, pausa_s=0.01)
    con_pausa = time.perf_counter() - inicio

    inicio = time.perf_counter()
    run(5, seed=1, headless=True)
    sin_pausa = time.perf_counter() - inicio

    assert con_pausa >= 0.04, f"5 ticks x 10 ms deberían durar >= 40 ms ({con_pausa:.3f} s)"
    assert sin_pausa < con_pausa, "sin pausa el bucle no duerme"


def test_evaluar_grafo_es_la_formula_de_evaluar(tmp_path: Path) -> None:
    db = tmp_path / "tribu.db"
    simulacion = run(400, 1, headless=True, db=db)

    desde_grafo = evaluar_grafo(simulacion.grafo)
    desde_db = evaluar(db)

    assert desde_grafo.a_json() == desde_db.a_json(), (
        "un solo dueño de la fórmula: el grafo en memoria y la base dan lo mismo"
    )


def _grafo_kpi(*, fuera_seed: bool, emergentes: bool) -> Grafo:
    """Grafo con los cuatro hitos y los dos porcentajes bajo control.

    9 nodos activos: los cuatro hitos cumplidos y un útil de lítica con dos
    padres (herramienta compuesta). `fuera_seed` deja 9/9 fuera del seed si es
    True y 1/9 si es False; `emergentes` marca 5/9 como `llm` si es True y 0/9
    si es False.
    """
    origen: Origen = "llm" if emergentes else "arbol"
    grafo = Grafo()
    for nodo_id in ("guijarro", "lasca", "observar_rayo", "gestos", "arte_rupestre"):
        grafo.descubrir(nodo_id, autor=1, tick=1, origen=origen)
    grafo.agregar(
        Nodo(
            "util_compuesto",
            "litica",
            3,
            "Útil compuesto",
            "Dos lascas montadas en un mango.",
            ("guijarro", "lasca"),
            origen=origen,
            autor=1,
            tick=1,
        )
    )
    # proto_palabras y mito son los hitos de lenguaje y símbolo; ritual es el
    # segundo padre del mito.
    for nodo_id in ("proto_palabras", "ritual", "mito"):
        grafo.descubrir(nodo_id, autor=1, tick=1, origen=origen)
    if not fuera_seed:
        grafo.semilla = tuple(nodo_id for nodo_id in grafo.nodos if nodo_id != "mito")
    return grafo


def test_el_kpi_vigente_exige_los_dos_umbrales() -> None:
    """Solo el 50 % de los DOS porcentajes: con uno basta para no cumplir."""
    assert evaluar_grafo(_grafo_kpi(fuera_seed=True, emergentes=True)).veredicto is True
    assert evaluar_grafo(_grafo_kpi(fuera_seed=True, emergentes=False)).veredicto is False
    assert evaluar_grafo(_grafo_kpi(fuera_seed=False, emergentes=True)).veredicto is False


def test_el_texto_publica_emergentes_y_separa_los_dos_veredictos() -> None:
    barrido = medir_puerta((1,), ticks=300, llm="script")
    texto = barrido.texto()
    fila = barrido.filas[0]

    assert "%emerg" in texto, "la tabla publica el segundo umbral, no solo el seed"
    assert f"{fila.pct_emergentes:.1f}%" in texto
    assert "KPI VIGENTE" in texto
    assert "LLM REAL" in texto
    assert "estructural=" in texto and "kpi=" in texto
    assert barrido.a_json()["veredicto"]["kpi"]["umbral"] == 50.0


class _BarridoFalso:
    """Lo mínimo que `_report_gate_f2` consume de `medir_puerta`."""

    def a_json(self) -> dict[str, object]:
        return {}

    def texto(self) -> str:
        return ""


def test_la_cli_cablea_fps_y_timeout_a_medir_puerta(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`--fps` se convierte en pausa y `--timeout` viaja tal cual.

    Sin esto la línea `pausa_s = 1.0 / args.fps` se puede dejar en 0.0 y la
    medición publicada (ventana en tiempo real) queda sin prueba.
    """
    capturado: dict[str, object] = {}

    def falso(*_args: object, **kwargs: object) -> _BarridoFalso:
        capturado.update(kwargs)
        return _BarridoFalso()

    monkeypatch.setattr("tribal.cli.medir_puerta", falso)
    base = ["report", "gate-f2", "--llm", "script", "--seed", "1", "--ticks", "1", "--json"]

    assert main([*base, "--fps", "60", "--timeout", "120"]) == 0
    assert capturado["pausa_s"] == pytest.approx(1.0 / 60)
    assert capturado["timeout"] == 120.0

    capturado.clear()
    assert main([*base, "--fps", "0"]) == 0
    assert capturado["pausa_s"] == 0.0
    assert capturado["timeout"] is None

    capturado.clear()
    assert main([*base, "--fps", "-1"]) == 2
    assert capturado == {}, "un fps inválido no debe llegar a medir"


def test_la_fila_publica_el_descarte_de_la_cola_y_el_kpi() -> None:
    """El descarte y el KPI viajan en el JSON de cada semilla, no se esconden."""
    fila = medir_puerta((1,), ticks=300, llm="script").filas[0].a_json()

    cola = fila["llm_cola"]
    assert set(cola) == {"enviadas", "aplicadas", "descartadas", "fallos", "corregidas", "en_vuelo"}
    assert all(isinstance(valor, int) for valor in cola.values())

    kpi = fila["kpi"]
    assert isinstance(kpi["hitos"], dict)
    assert isinstance(kpi["pct_fuera_seed"], float)
    assert isinstance(kpi["pct_emergentes"], float)
    assert kpi["umbral"] == 50.0
    assert isinstance(kpi["veredicto"], bool)

    # Sin capa LLM no hay cola que publicar; el KPI de la fórmula sigue saliendo
    # porque se calcula sobre el grafo, no sobre el modelo.
    sin_llm = medir_puerta((1,), ticks=300, llm="off").filas[0].a_json()
    assert sin_llm["llm_cola"] == {}
    assert sin_llm["llm_latencia_ms"] == {}
    assert "kpi" in sin_llm
