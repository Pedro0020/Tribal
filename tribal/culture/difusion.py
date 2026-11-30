"""
Difusión de un nodo por la red de interacción (Garg et al., 2021).

PAPER-004 midió la red —cuántas parejas contactan, con qué densidad— y dejó
fuera lo que la recorre: **cuántos individuos alcanza una técnica y en cuántos
ticks**. Este módulo guarda esa serie sin tocar el mundo: cada
`TICKS_MUESTREO` ticks anota cuántos vivos saben la habilidad de un nodo y
cuántos vivos hay, y de ahí salen alcance, primer portador, tick al 50 % y
velocidad.

Solo se mide sobre los cinco nodos que exigen habilidad (`HABILIDAD_POR_NODO`,
las combinaciones). El resto del árbol es práctica situacional y
`transmision.portadores` devuelve la población viva entera, así que su serie
sería 1.0 desde el tick 0: no informa de difusión y aquí no se usa. `cazar`
sirve a dos combinaciones (`turnos_de_vigilia` y `caceria_dirigida`), así que
su portador es el mismo conjunto; la serie es de la habilidad, no del nodo.

El nodo que se sigue es **el primero con habilidad que descubre la partida**,
por `(tick, id)`: una vez que existe, ningún descubrimiento posterior puede
adelantarlo, así que el selector es estable y no depende del orden del dict.
Sin ningún nodo con habilidad la serie está vacía y `alcance_max` es `None`
(n/a), nunca 0.0: no medir no es medir cero. Las muestras caen en múltiplos de
`TICKS_MUESTREO`, de modo que `tick_primer_portador` y `tick_50` tienen esa
resolución, no la del tick exacto.

La serie está acotada (`TOPE_MUESTRAS`, FIFO) para que una partida larga no
haga crecer el volcado sin tope. Nada de esto consume azar: se leen posiciones,
habilidades y el grafo, y la trayectoria queda igual que sin instrumentación.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tribal.core.modelos import Mundo
from tribal.culture.arbol import Nodo
from tribal.culture.grafo import Grafo
from tribal.culture.transmision import HABILIDAD_POR_NODO, portadores

#: Cada cuántos ticks se anota una muestra. Con 25, una partida de 1200 ticks
#: deja 48 filas: suficiente para ver la curva sin engordar el volcado.
TICKS_MUESTREO = 25

#: Muestras que caben en la serie. Al desbordar se descarta la más antigua
#: (FIFO), como la trayectoria: el análisis usa la cola de la partida.
TOPE_MUESTRAS = 400


@dataclass(frozen=True, slots=True)
class Muestra:
    """Una fila: portadores del nodo y población viva en ese tick."""

    tick: int
    portadores: int
    poblacion: int


def nodo_elegido(grafo: Grafo) -> Nodo | None:
    """Primer nodo con habilidad de la partida, por `(tick, id)`; `None` sin él."""
    candidatos = [nodo for nodo in grafo.nodos.values() if nodo.id in HABILIDAD_POR_NODO]
    if not candidatos:
        return None
    return min(candidatos, key=lambda nodo: (nodo.tick, nodo.id))


class Difusion:
    """Serie acotada de la difusión del primer nodo con habilidad.

    Las medidas se acumulan al observar y no se recalculan de `muestras`: la
    serie es FIFO y una partida larga puede soltar sus primeras filas, pero el
    alcance máximo y los hitos no deben perderse con ellas.
    """

    def __init__(self, muestras: list[Muestra] | None = None) -> None:
        self.muestras: list[Muestra] = list(muestras or ())
        self.nodo: str | None = None
        self.nodo_tick: int | None = None
        self.alcance: float | None = None
        self.tick_primer: int | None = None
        self.portadores_primer: int = 0
        self.tick_50: int | None = None
        self.portadores_50: int = 0

    def toca(self, tick: int) -> bool:
        """True si este tick entra en la serie."""
        return tick % TICKS_MUESTREO == 0

    def observar(self, grafo: Grafo, mundo: Mundo, tick: int) -> Muestra | None:
        """Anota el tick actual si ya hay un nodo con habilidad; `None` si no."""
        elegido = nodo_elegido(grafo)
        if elegido is None:
            return None
        self.nodo = elegido.id
        self.nodo_tick = elegido.tick
        muestra = Muestra(tick, portadores(mundo, elegido.id), len(mundo.individuos))
        self.muestras.append(muestra)
        if len(self.muestras) > TOPE_MUESTRAS:
            del self.muestras[0]
        if muestra.poblacion > 0:
            fraccion = muestra.portadores / muestra.poblacion
            if self.alcance is None or fraccion > self.alcance:
                self.alcance = fraccion
            if self.tick_50 is None and muestra.portadores >= muestra.poblacion / 2:
                self.tick_50 = tick
                self.portadores_50 = muestra.portadores
        if self.tick_primer is None and muestra.portadores > 0:
            self.tick_primer = tick
            self.portadores_primer = muestra.portadores
        return muestra

    def _velocidad(self) -> float | None:
        """Portadores nuevos por 100 ticks entre el primer portador y el 50 %.

        Sin dos muestras separadas —el 50 % ya estaba al aparecer, o nunca
        llegó— no hay denominador y devuelve `None`, no 0.0.
        """
        if self.tick_50 is None or self.tick_primer is None:
            return None
        if self.tick_50 <= self.tick_primer:
            return None
        return (
            (self.portadores_50 - self.portadores_primer)
            / (self.tick_50 - self.tick_primer)
            * 100.0
        )

    def a_json(self) -> dict[str, Any]:
        """Vista publicable: nodo seguido, alcance, hitos, velocidad y serie."""
        velocidad = self._velocidad()
        return {
            "nodo": self.nodo,
            "nodo_tick": self.nodo_tick,
            "intervalo": TICKS_MUESTREO,
            "tope": TOPE_MUESTRAS,
            "muestras": len(self.muestras),
            "alcance_max": None if self.alcance is None else round(self.alcance, 4),
            "tick_primer_portador": self.tick_primer,
            "tick_50": self.tick_50,
            "velocidad": None if velocidad is None else round(velocidad, 4),
            "serie": [[muestra.tick, muestra.portadores] for muestra in self.muestras],
        }

    def a_contadores(self) -> dict[str, Any]:
        """Estado serializable para la partida; `a_json` deriva las medidas."""
        return {
            "nodo": self.nodo,
            "nodo_tick": self.nodo_tick,
            "alcance": self.alcance,
            "tick_primer": self.tick_primer,
            "portadores_primer": self.portadores_primer,
            "tick_50": self.tick_50,
            "portadores_50": self.portadores_50,
            "muestras": [
                [muestra.tick, muestra.portadores, muestra.poblacion] for muestra in self.muestras
            ],
        }

    @classmethod
    def desde_contadores(cls, datos: Any) -> Difusion:
        """Reconstruye la serie guardada; sin datos, vacía como una partida nueva."""
        difusion = cls()
        if not isinstance(datos, dict):
            return difusion
        difusion.nodo = datos.get("nodo")
        difusion.nodo_tick = datos.get("nodo_tick")
        difusion.alcance = datos.get("alcance")
        difusion.tick_primer = datos.get("tick_primer")
        difusion.portadores_primer = int(datos.get("portadores_primer", 0))
        difusion.tick_50 = datos.get("tick_50")
        difusion.portadores_50 = int(datos.get("portadores_50", 0))
        difusion.muestras = [
            Muestra(int(fila[0]), int(fila[1]), int(fila[2]))
            for fila in datos.get("muestras", [])
            if len(fila) == 3
        ]
        return difusion
