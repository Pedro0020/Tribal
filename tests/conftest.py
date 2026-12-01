"""Guarda de red de la suite y barridos/procesos compartidos entre tests."""

from __future__ import annotations

import subprocess
import urllib.request
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pytest

from tribal.config import SimConfig
from tribal.core import mundo as modulo_mundo
from tribal.core.modelos import Individuo, Mundo
from tribal.gate_f1 import Barrido, Brazo, Fila, brazo_de
from tribal.sim import Simulacion


@pytest.fixture(autouse=True)
def sin_red(monkeypatch: pytest.MonkeyPatch) -> None:
    """Bloquea `urllib.request.urlopen` en todos los tests.

    El cliente LLM habla HTTP real solo cuando lo ejecuta el producto; la suite
    le inyecta `backend_falso`. Si un test se salta la inyección, falla aquí en
    vez de depender de que la máquina tenga o no red.
    """

    def prohibido(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("la suite no debe abrir red: inyecta un transporte falso")

    monkeypatch.setattr(urllib.request, "urlopen", prohibido)


def _energia_total(mundo: Mundo) -> float:
    return sum(individuo.necesidades.energia for individuo in mundo.individuos)


class _SimulacionAuditada(Simulacion):
    """Simulación que anota la energía neta que crea cada nacimiento.

    Solo lee la energía antes y después de criar: el flujo RNG es idéntico al de
    `Simulacion`, así que el `Brazo` que publica es el mismo.
    """

    def __init__(self, mundo: Mundo, config: SimConfig) -> None:
        super().__init__(mundo, config)
        self.balance: list[float] = []

    def _nacer(self, madre: Individuo, padre: Individuo) -> None:
        antes = _energia_total(self.mundo)
        super()._nacer(madre, padre)
        self.balance.append(_energia_total(self.mundo) - antes)


@dataclass(frozen=True)
class CorridaCompartida:
    """Lo que un test necesita de una corrida de barrido, ya calculado."""

    brazo: Brazo
    nacimientos: int
    persona_ticks: int
    balance: tuple[float, ...]


class BarridosCompartidos:
    """Lanza una vez cada configuración exacta y la reusa en el resto de tests.

    La clave incluye semilla, régimen, ticks, individuos y `reparto`: nada que
    difiera en comportamiento comparte caché, así que un `monkeypatch` de las
    probabilidades del motor no puede contaminar una corrida cacheada.
    """

    def __init__(self) -> None:
        self._corridas: dict[tuple[int, bool, int, int, bool], CorridaCompartida] = {}

    def corrida(
        self,
        seed: int,
        crisis: bool,
        *,
        ticks: int,
        individuos: int = 12,
        reparto: bool = False,
    ) -> CorridaCompartida:
        clave = (seed, crisis, ticks, individuos, reparto)
        if clave not in self._corridas:
            config = replace(
                SimConfig(seed=seed, individuos=individuos),
                crisis=crisis,
                reparto=reparto,
            )
            simulacion = _SimulacionAuditada(
                modulo_mundo.crear(seed, individuos, config=config), config
            )
            persona_ticks = 0
            try:
                for _ in range(ticks):
                    simulacion.step()
                    persona_ticks += simulacion.poblacion
                corrida = CorridaCompartida(
                    brazo_de(
                        simulacion.resumen(),
                        [individuo.genoma.divergencia for individuo in simulacion.mundo.individuos],
                    ),
                    simulacion.nacimientos,
                    persona_ticks,
                    tuple(simulacion.balance),
                )
            finally:
                simulacion.cerrar()
            self._corridas[clave] = corrida
        return self._corridas[clave]

    def barrido(
        self,
        semillas: tuple[int, ...],
        *,
        ticks: int,
        individuos: int = 12,
        reparto: bool = False,
    ) -> Barrido:
        filas = tuple(
            Fila(
                seed=seed,
                calma=self.corrida(
                    seed, False, ticks=ticks, individuos=individuos, reparto=reparto
                ).brazo,
                crisis=self.corrida(
                    seed, True, ticks=ticks, individuos=individuos, reparto=reparto
                ).brazo,
            )
            for seed in semillas
        )
        return Barrido(ticks=ticks, individuos=individuos, filas=filas, reparto=reparto)


class ProcesosCompartidos:
    """Cachea **dos** corridas independientes de un mismo comando.

    Dos tests que piden el mismo binario reusan el par ya ejecutado en vez de
    lanzar otros dos procesos. El objeto del test —dos procesos distintos dan
    la misma salida— se conserva: nunca se devuelve la misma corrida dos veces.
    """

    def __init__(self) -> None:
        self._salidas: dict[tuple[tuple[str, ...], str | None], list[str]] = {}

    def dos_veces(self, argumentos: list[str], *, cwd: str | Path | None = None) -> tuple[str, str]:
        clave = (tuple(argumentos), str(cwd) if cwd is not None else None)
        salidas = self._salidas.setdefault(clave, [])
        while len(salidas) < 2:
            resultado = subprocess.run(
                argumentos, cwd=cwd, capture_output=True, text=True, check=True
            )
            salidas.append(resultado.stdout)
        return salidas[0], salidas[1]


@pytest.fixture(scope="session")
def barridos() -> BarridosCompartidos:
    return BarridosCompartidos()


@pytest.fixture(scope="session")
def procesos() -> ProcesosCompartidos:
    return ProcesosCompartidos()
