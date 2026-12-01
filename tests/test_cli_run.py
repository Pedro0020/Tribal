"""Subcomando `run`: JSON headless, validación de población y presupuesto de tick."""

from __future__ import annotations

import json
import re

import pytest

from tribal import cli as modulo_cli
from tribal.cli import main
from tribal.llm.cliente import Calentamiento, ClienteLLM, backend_stub

CLAVES = {
    "seed",
    "ticks",
    "poblacion_inicial",
    "poblacion_final",
    "nacimientos",
    "coste_reproduccion",
    "muertes",
    "media_energia",
    "media_sed",
    "media_genes",
    "habilidades_distintas",
    "habilidades",
    "individuos_movidos",
    "depredador",
    "agrupamiento_max",
    "huidas",
    "n_divergentes",
    "n_conformistas",
    "n_neutros",
    "mean_divergencia_inicial",
    "mean_divergencia_nacidos",
    "mean_divergencia_reproductores",
    "reproductores",
    "S",
    "S_fecundidad",
    "S_viabilidad",
    "descubrimientos",
    "descubrimientos_divergentes",
    "descubrimientos_conformistas",
    "divergentes_registrados",
    "conformistas_registrados",
    "tasa_descubrimiento_divergente",
    "tasa_descubrimiento_conformista",
    "tasa_imitacion",
    "longevidad_media_descubridores",
    "longevidad_media_conformistas",
    "muertes_descubridores",
    "muertes_conformistas",
    "intentos_divergentes",
    "combinaciones_logradas",
    "descubridores",
    "supervivencia_descubridores",
    "supervivencia_no_descubridores",
    "diferencial_seleccion",
    "tradiciones",
    "imitaciones",
    "imitaciones_con_eleccion",
    "imitaciones_por_prestigio",
    "media_social",
    "prestigio_medio",
    "prestigio_max",
    "transmision",
    "beneficios",
    "utilidad_media",
    "escasez",
    "estacion",
    "parches",
    "migraciones",
    "crisis",
    "social",
    "conformidad",
    "reparto",
    "red",
    "nodos",
    "aristas",
    "pct_fuera_seed",
    "nodos_semilla",
    "nodos_por_origen",
    "nivel_max",
    "novedad",
    "efecto",
    "trayectoria",
    "memoria",
    "saliencia",
    "diario",
    "era",
    "config",
}


def test_run_headless_json_imprime_un_objeto(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["run", "--headless", "--json", "--ticks", "120"]) == 0
    salida = capsys.readouterr().out
    datos = json.loads(salida)
    assert set(datos) == CLAVES
    assert datos["ticks"] == 120
    assert datos["poblacion_inicial"] == 12
    assert datos["nacimientos"] == 0
    assert datos["memoria"] == {"recuerdos": 0, "recuperaciones": 0}
    assert datos["config"]["seed"] == 42


def test_dos_ejecuciones_json_dan_la_misma_salida(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["run", "--headless", "--json", "--ticks", "300"]) == 0
    primera = capsys.readouterr().out
    assert main(["run", "--headless", "--json", "--ticks", "300"]) == 0
    segunda = capsys.readouterr().out
    assert primera == segunda


def test_run_headless_sin_json_imprime_resumen_legible(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["run", "--headless", "--ticks", "60"]) == 0
    salida = capsys.readouterr().out
    assert "seed" in salida
    assert "poblacion" in salida


def test_poblacion_fuera_de_rango_falla_con_mensaje(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["run", "--headless", "--ticks", "10", "--individuos", "5"]) != 0
    assert "--individuos" in capsys.readouterr().err


def test_benchmark_cabe_en_el_presupuesto_de_frame(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["run", "--benchmark", "--headless", "--json", "--ticks", "600"]) == 0
    capturado = capsys.readouterr()
    assert "ms_tick_medio" not in capturado.out
    assert json.loads(capturado.out)["ticks"] == 600
    veredicto = re.search(r"benchmark: ([0-9.]+) ms/tick, cabe en 16.67 ms", capturado.err)
    assert veredicto is not None
    assert float(veredicto.group(1)) < 16.67


def test_run_http_calienta_el_modelo_salvo_con_no_warmup(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    precalentados: list[bool] = []

    class _ClienteCalentado(ClienteLLM):
        """Cliente que habla por el stub y apunta si el arranque lo calentó."""

        def __init__(self, *args: object, **kwargs: object) -> None:
            super().__init__(transporte=backend_stub())

        def precalentar(self) -> Calentamiento:
            precalentados.append(True)
            return Calentamiento(True, 2800.0)

    monkeypatch.setattr(modulo_cli, "ClienteLLM", _ClienteCalentado)
    assert main(["run", "--headless", "--llm", "http", "--ticks", "5"]) == 0
    assert precalentados == [True]
    assert "llm: modelo caliente en 2800.0 ms" in capsys.readouterr().err

    precalentados.clear()
    assert main(["run", "--headless", "--llm", "http", "--no-warmup", "--ticks", "5"]) == 0
    assert precalentados == []
