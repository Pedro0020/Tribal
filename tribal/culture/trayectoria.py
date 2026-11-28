"""
Trayectoria temporal del sistema: ¿sigue produciendo patrones no redundantes?

Dolson, Vostinar, Wiser y Ofria (2019) proponen MODES, un juego de medidas para
decidir si un sistema evolutivo es *abierto* o se queda quieto. Su tesis no es
que la cultura crezca para siempre: es que un sistema cerrado agota pronto lo
que sabe producir y la serie temporal lo delata. Mirar solo el estado final
—cuántos nodos hay, cuántas formas— confunde tamaño con dinamismo: un grafo que
lleva 300 ticks sin abrir un clúster puede tener muchos más nodos que uno que
acaba de nacer.

Por eso este módulo guarda una **serie** y no una foto. Cada `TICKS_MUESTREO`
ticks se anota una muestra con:

- `tick`;
- `novedad`: la distancia del tick al archivo de formas (PAPER-011), `None` si
  aún no había archivo;
- `complejidad`: cuántas características distintas tiene la huella del grafo
  (`len(novedad.descriptor)`), es decir, clústeres ocupados más relaciones entre
  clústeres distintos. Se elige el tamaño de la huella y no el número de nodos
  porque un nodo redundante en una rama existente **no** hace más compleja la
  cultura: solo la agranda. Es la misma decisión que toma `novedad.py`, y por
  eso las dos medidas no pueden contar cosas distintas;
- `potencial_ecologico`: nichos ocupados por la tribu viva —clústeres con al
  menos un nodo activo con efecto cuyo portador sigue vivo—. Los parches de
  recurso no se asignan a una rama sin inventar un reparto que el motor no
  tiene; se mide lo que sí existe (ver `potencial_ecologico`);
- `estructuras`: contador acumulado de formas distintas que entraron en el
  archivo de novedad —la primera incluida, porque el tick 1 no tiene archivo
  contra el que compararse y `aporta` es `None`, no 0—. Es el número de
  patrones no redundantes producidos hasta ese tick.

La serie está acotada (`TOPE_MUESTRAS`, FIFO) para que una partida larga no
haga crecer el volcado sin tope; el contador acumulado viaja aparte y no se
pierde al desbordar el archivo de muestras.

El estancamiento se decide con la **pendiente** del contador acumulado en la
última ventana, expresada en estructuras nuevas por 100 ticks. Una partida que
dejó de añadir formas tiene pendiente 0; una que sigue produciendo, pendiente
positiva. `cambio` compara la última ventana con la primera para distinguir una
producción sostenida de una que se enfría. Sin dos muestras separadas en el
tiempo no hay denominador y la pendiente es `None`, nunca 0.0.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from tribal.culture import beneficios

if TYPE_CHECKING:
    from tribal.core.modelos import Mundo
    from tribal.culture.grafo import Grafo

#: Cada cuántos ticks se anota una muestra. Con 10, una partida de 1200 ticks
#: deja 120 filas: suficiente para ver la curva sin engordar el volcado.
TICKS_MUESTREO = 10

#: Muestras que caben en la serie. Al desbordar se descarta la más antigua
#: (FIFO), como el archivo de novedad: el análisis usa la cola de la partida,
#: no su historia entera. El contador acumulado no se pierde con las muestras.
TOPE_MUESTRAS = 300

#: Ticks de cada ventana del análisis. Con la serie completa se comparan los
#: primeros y los últimos 100 ticks; si la partida dura menos de 200, la ventana
#: se encoge a la mitad del recorrido para que las dos quepan sin solaparse del
#: todo.
VENTANA_TICKS = 100


@dataclass(frozen=True, slots=True)
class Muestra:
    """Una fila de la serie; `estructuras` es el acumulado hasta este tick."""

    tick: int
    novedad: float | None
    complejidad: int
    potencial_ecologico: int
    estructuras: int


def potencial_ecologico(grafo: Grafo, mundo: Mundo) -> int:
    """Clústeres que la tribu viva ocupa con una técnica con efecto.

    Un nodo activo con efecto (`beneficios.perfil_de`) cuenta solo si algún vivo
    sabe su habilidad: una técnica que nadie porta no es un nicho ocupado. Se
    cuentan **clústeres distintos**, no nodos, para no premiar repetir la misma
    técnica en varias versiones.

    No se mide la diversidad de parches de recurso: el motor no reparte los
    parches entre ramas, y asignarlos sería inventar la correspondencia. Lo que
    sí se puede medir —qué roles de la cultura están en uso— es lo que se
    publica.
    """
    vivas = {
        habilidad for individuo in mundo.individuos for habilidad in individuo.habilidades.conocidas
    }
    nichos: set[str] = set()
    for nodo in grafo.nodos.values():
        if nodo.estado != "activo":
            continue
        perfil = beneficios.perfil_de(nodo, grafo)
        if perfil is not None and perfil.habilidad in vivas:
            nichos.add(nodo.rama)
    return len(nichos)


def _tasa(tramo: list[Muestra]) -> float | None:
    """Estructuras nuevas por 100 ticks en el tramo; `None` sin dos muestras."""
    if len(tramo) < 2:
        return None
    ticks = tramo[-1].tick - tramo[0].tick
    if ticks <= 0:
        return None
    return (tramo[-1].estructuras - tramo[0].estructuras) / ticks * 100.0


class Trayectoria:
    """Serie acotada de muestras y el análisis de su tramo final."""

    def __init__(self, muestras: list[Muestra] | None = None, estructuras: int = 0) -> None:
        self.muestras: list[Muestra] = list(muestras or ())
        self.estructuras = estructuras

    def contar(self, aporta: bool) -> None:
        """Suma una forma si el archivo ganó una estructura nueva (la primera también)."""
        if aporta:
            self.estructuras += 1

    def toca(self, tick: int) -> bool:
        """True si este tick entra en la serie."""
        return tick % TICKS_MUESTREO == 0

    def observar(
        self,
        tick: int,
        *,
        novedad: float | None,
        complejidad: int,
        potencial_ecologico: int,
    ) -> Muestra:
        """Anota el tick actual; el acumulado se lee del propio contador."""
        muestra = Muestra(tick, novedad, complejidad, potencial_ecologico, self.estructuras)
        self.muestras.append(muestra)
        if len(self.muestras) > TOPE_MUESTRAS:
            del self.muestras[0]
        return muestra

    def _ventanas(self) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int | None]:
        """Primera y última ventana, con su tasa; `None` si no hay serie bastante."""
        if len(self.muestras) < 2:
            return None, None, None
        inicio = self.muestras[0].tick
        fin = self.muestras[-1].tick
        recorrido = fin - inicio
        if recorrido < 2 * TICKS_MUESTREO:
            return None, None, None
        ventana = min(VENTANA_TICKS, recorrido // 2)
        primera = [muestra for muestra in self.muestras if muestra.tick <= inicio + ventana]
        ultima = [muestra for muestra in self.muestras if muestra.tick >= fin - ventana]
        return _resumen_ventana(primera), _resumen_ventana(ultima), ventana

    def a_json(self) -> dict[str, Any]:
        """Vista publicable: ventanas, pendiente, ejes y la serie entera."""
        primera, ultima, ventana = self._ventanas()
        tasa_primera = None if primera is None else primera["tasa_por_100"]
        tasa_ultima = None if ultima is None else ultima["tasa_por_100"]
        pendiente = tasa_ultima
        cambio = (
            None
            if tasa_primera is None or tasa_ultima is None
            else round(tasa_ultima - tasa_primera, 4)
        )
        if pendiente is None:
            veredicto = "sin_datos"
        elif pendiente > 0.0:
            veredicto = "crece"
        else:
            veredicto = "estanca"
        return {
            "muestras": len(self.muestras),
            "intervalo": TICKS_MUESTREO,
            "tope": TOPE_MUESTRAS,
            "ventana": ventana,
            "estructuras": self.estructuras,
            "primera": primera,
            "ultima": ultima,
            "pendiente": pendiente,
            "cambio": cambio,
            "veredicto": veredicto,
            "complejidad": _eje(self.muestras, lambda muestra: muestra.complejidad),
            "potencial_ecologico": _eje(self.muestras, lambda muestra: muestra.potencial_ecologico),
            "serie": [
                [
                    muestra.tick,
                    None if muestra.novedad is None else round(muestra.novedad, 4),
                    muestra.complejidad,
                    muestra.potencial_ecologico,
                    muestra.estructuras,
                ]
                for muestra in self.muestras
            ],
        }

    def a_contadores(self) -> dict[str, Any]:
        """Forma serializable y determinista para el volcado de la partida."""
        return {
            "estructuras": self.estructuras,
            "muestras": [
                [
                    muestra.tick,
                    muestra.novedad,
                    muestra.complejidad,
                    muestra.potencial_ecologico,
                    muestra.estructuras,
                ]
                for muestra in self.muestras
            ],
        }

    @classmethod
    def desde_contadores(cls, datos: dict[str, Any] | None) -> Trayectoria:
        """Reconstruye la serie guardada; una partida vieja arranca vacía."""
        if not datos:
            return cls()
        return cls(
            [
                Muestra(
                    tick=int(fila[0]),
                    novedad=fila[1],
                    complejidad=int(fila[2]),
                    potencial_ecologico=int(fila[3]),
                    estructuras=int(fila[4]),
                )
                for fila in datos.get("muestras", [])
            ],
            estructuras=int(datos.get("estructuras", 0)),
        )


def _resumen_ventana(tramo: list[Muestra]) -> dict[str, Any]:
    """Extremos y tasa de un tramo; la tasa es `None` sin dos muestras."""
    tasa = _tasa(tramo)
    return {
        "tick_inicio": tramo[0].tick,
        "tick_fin": tramo[-1].tick,
        "estructuras": tramo[-1].estructuras - tramo[0].estructuras,
        "tasa_por_100": None if tasa is None else round(tasa, 4),
    }


def _eje(muestras: list[Muestra], valor: Callable[[Muestra], int]) -> dict[str, Any]:
    """Inicial, final y delta de un eje de la serie; `None` sin muestras."""
    if not muestras:
        return {"inicial": None, "final": None, "delta": None}
    inicial = valor(muestras[0])
    final = valor(muestras[-1])
    return {"inicial": inicial, "final": final, "delta": final - inicial}
