"""
Transmisión intergeneracional y nodos apagados (concepto §6 y §9).

Una técnica vive mientras alguien vivo pueda practicarla. `HABILIDAD_POR_NODO`
documenta el mapa nodo → habilidad con el que se cuenta eso: las combinaciones
exigen la habilidad que enseña su descubrimiento (`HABILIDAD_POR_COMBINACION`),
y el resto del árbol son prácticas situacionales —tallar, hablar, cuidar,
pintar— que puede ejercer cualquier vivo, así que su portador es cualquiera
que siga en la tribu. Un nodo sin portadores durante `TICKS_SIN_PORTADOR`
ticks se apaga con `Grafo.apagar`; nunca se borra, porque la técnica perdida es
parte del experimento.

La otra ruta de la transmisión, **enseñar**, la resuelve `core.acciones.ensenar`:
exige proximidad y que la tribu tenga lenguaje (`proto_palabras` activo). La
imitación pasiva de quien ve usar una habilidad no depende del lenguaje ni del
temperamento: los conformistas también copian.

Las **tradiciones** no pasan por este reloj de portadores: su persistencia es
social y la lleva `tradiciones.sostener`, que las apaga si el grupo deja de
imitarlas durante `TICKS_SIN_IMITACION`. Aquí no se les asigna habilidad, así
que `sostener` no las toca por la vía de los portadores.

El otro registro es `Registro`: la fidelidad de cada evento de transmisión,
separada por canal. Lewis & Laland (2012) muestran que la pérdida de rasgos al
transmitir es el factor que más pesa en la acumulación, y que la enseñanza y la
imitación no tienen la misma fidelidad, así que se cuentan aparte.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Protocol

from tribal.core.modelos import Mundo
from tribal.culture.beneficios import HABILIDAD_POR_COMBINACION
from tribal.culture.grafo import Grafo

#: Ticks que un nodo puede quedarse sin portadores antes de apagarse. Una
#: generación larga en la simulación: la técnica no se pierde el tick en que
#: muere su último portador, pero tampoco espera para siempre.
TICKS_SIN_PORTADOR = 120
#: Motivo con el que `sostener` apaga un nodo cuando nadie queda que lo sepa.
MOTIVO_SIN_PORTADORES = "sin portadores"

#: Habilidad que exige cada nodo. Las combinaciones piden la que enseña su
#: descubrimiento; ausente = práctica situacional, la puede hacer cualquier vivo.
HABILIDAD_POR_NODO: dict[str, str] = dict(HABILIDAD_POR_COMBINACION)


def portadores(mundo: Mundo, nodo_id: str) -> int:
    """Vivos que pueden ejercer el nodo: los que saben su habilidad, o todos."""
    habilidad = HABILIDAD_POR_NODO.get(nodo_id)
    if habilidad is None:
        return len(mundo.individuos)
    return sum(1 for individuo in mundo.individuos if individuo.habilidades.sabe(habilidad))


def sostener(grafo: Grafo, mundo: Mundo, desde: dict[str, int], tick: int) -> list[tuple[str, int]]:
    """Apaga los nodos que llevan `TICKS_SIN_PORTADOR` ticks sin nadie que los sepa.

    `desde` es la memoria del motor: nodo_id → tick en que se quedó sin
    portadores. Se limpia sola cuando el nodo vuelve a tener portador o se
    apaga, así que reiniciar la partida no arrastra deuda. Devuelve los nodos
    apagados en este tick como `(id, tick_apagado)`, en orden de grafo.
    """
    apagados: list[tuple[str, int]] = []
    for nodo in list(grafo.nodos.values()):
        if nodo.estado != "activo":
            continue
        if portadores(mundo, nodo.id) > 0:
            desde.pop(nodo.id, None)
            continue
        inicio = desde.setdefault(nodo.id, tick)
        if tick - inicio < TICKS_SIN_PORTADOR:
            continue
        if grafo.apagar(nodo.id, tick, MOTIVO_SIN_PORTADORES) is not None:
            apagados.append((nodo.id, tick))
        desde.pop(nodo.id, None)
    return apagados


#: Canales de transmisión que el motor distingue. La enseñanza exige proximidad
#: y lenguaje (`core.acciones.ensenar`); la imitación es copia pasiva de quien ve
#: usar una técnica. Lewis & Laland (2012) los tratan aparte porque la primera
#: tiene mucha más fidelidad que la segunda.
Canal = Literal["ensenanza", "imitacion"]
#: Lo que puede pasarle al rasgo en un evento: llega entero, llega mermado o no
#: llega. «Degradado» es copiar la práctica sin la habilidad que la sustenta.
Resultado = Literal["integro", "degradado", "perdido"]
CANALES: tuple[Canal, ...] = ("ensenanza", "imitacion")
RESULTADOS: tuple[Resultado, ...] = ("integro", "degradado", "perdido")
#: Eventos recientes que se conservan con su detalle. Todas las transmisiones
#: cuentan en los agregados; solo las últimas se guardan una a una para poder
#: citar un caso sin que el JSON de la partida crezca sin límite.
MAX_ULTIMOS = 40


class AnotadorTransmision(Protocol):
    """Quién recibe los eventos de transmisión; `Registro` lo cumple.

    `core.acciones` solo depende de esta costura —la importa bajo
    `TYPE_CHECKING`—, así que el motor de reglas no arrastra la capa cultural.
    """

    def anotar(
        self,
        canal: Canal,
        rasgo: str,
        emisor: int,
        receptor: int,
        resultado: Resultado,
        tick: int,
    ) -> None: ...

    def anotar_eleccion(self, *, por_prestigio: bool) -> None:
        """Una imitación con más de un practicante visible y quién decidió."""
        ...


@dataclass(frozen=True, slots=True)
class Evento:
    """Una transmisión: quién se lo pasó a quién, qué rasgo y cómo llegó."""

    tick: int
    canal: Canal
    rasgo: str
    emisor: int
    receptor: int
    resultado: Resultado

    def a_json(self) -> dict[str, Any]:
        return {
            "tick": self.tick,
            "canal": self.canal,
            "rasgo": self.rasgo,
            "emisor": self.emisor,
            "receptor": self.receptor,
            "resultado": self.resultado,
        }


class Registro:
    """Fidelidad y pérdida de la transmisión, contadas por canal y por rasgo.

    Cada evento se anota en su canal —`ensenanza` o `imitacion`— y con su
    resultado, así que la pérdida no es un agregado opaco: `perdida(canal)` es
    la fracción de eventos en que el rasgo no llegó, y `por_rasgo` permite
    seguir un rasgo concreto. Los agregados cuentan todos los eventos; el
    detalle (`ultimos`) se queda con los `MAX_ULTIMOS` últimos.
    """

    def __init__(self, ultimos: int = MAX_ULTIMOS) -> None:
        self.cuenta: dict[str, dict[str, int]] = {
            canal: {resultado: 0 for resultado in RESULTADOS} for canal in CANALES
        }
        self.por_rasgo: dict[str, dict[str, int]] = {}
        self._ultimos: list[Evento] = []
        self._max_ultimos = ultimos
        #: Elecciones de modelo con ≥2 practicantes visibles y cuántas de ellas
        #: las decidió el prestigio (no la cercanía ni un empate).
        self.imitaciones_con_eleccion = 0
        self.imitaciones_por_prestigio = 0

    def anotar(
        self,
        canal: Canal,
        rasgo: str,
        emisor: int,
        receptor: int,
        resultado: Resultado,
        tick: int = 0,
    ) -> None:
        """Suma el evento al canal y al rasgo."""
        evento = Evento(
            tick=tick,
            canal=canal,
            rasgo=rasgo,
            emisor=emisor,
            receptor=receptor,
            resultado=resultado,
        )
        self.cuenta[canal][resultado] += 1
        fila = self.por_rasgo.setdefault(rasgo, {clave: 0 for clave in RESULTADOS})
        fila[resultado] += 1
        self._ultimos.append(evento)
        del self._ultimos[: -self._max_ultimos]

    def anotar_eleccion(self, *, por_prestigio: bool) -> None:
        """Cuenta una imitación en la que había más de un modelo a la vista."""
        self.imitaciones_con_eleccion += 1
        if por_prestigio:
            self.imitaciones_por_prestigio += 1

    def eventos(self, canal: Canal) -> int:
        return sum(self.cuenta[canal].values())

    def recientes(self) -> tuple[Evento, ...]:
        """Copia de los últimos eventos, para leerlos sin tocar los agregados."""
        return tuple(self._ultimos)

    def fidelidad(self, canal: Canal) -> float:
        """Fracción de eventos en que el rasgo llegó íntegro (0.0 sin eventos).

        Sin eventos no hay denominador: `a_json` publica `None` (n/a) en vez de
        este 0.0, que solo vale para operar, no para publicar.
        """
        total = self.eventos(canal)
        return self.cuenta[canal]["integro"] / total if total else 0.0

    def perdida(self, canal: Canal) -> float:
        """Fracción de eventos en que el rasgo no llegó (0.0 sin eventos).

        Igual que `fidelidad`: sin eventos el informe publica `None`, no 0.0.
        """
        total = self.eventos(canal)
        return self.cuenta[canal]["perdido"] / total if total else 0.0

    def a_json(self) -> dict[str, Any]:
        """Agregados por canal con sus tasas, por rasgo y los últimos eventos.

        Una tasa sin denominador no se publica como 0.0: `fidelidad` y
        `perdida` salen `None` (n/a) cuando el canal no tiene eventos.
        """
        canales = {}
        for canal in CANALES:
            eventos = self.eventos(canal)
            con_denominador = eventos > 0
            canales[canal] = {
                **self.cuenta[canal],
                "eventos": eventos,
                "fidelidad": round(self.fidelidad(canal), 3) if con_denominador else None,
                "perdida": round(self.perdida(canal), 3) if con_denominador else None,
            }
        return {
            "canales": canales,
            "por_rasgo": {rasgo: dict(fila) for rasgo, fila in sorted(self.por_rasgo.items())},
            "ultimos": [evento.a_json() for evento in self._ultimos],
            "imitaciones_con_eleccion": self.imitaciones_con_eleccion,
            "imitaciones_por_prestigio": self.imitaciones_por_prestigio,
        }

    def a_contadores(self) -> dict[str, Any]:
        """Estado serializable para la partida; `a_json` deriva las tasas al leer."""
        return {
            "canales": {canal: dict(fila) for canal, fila in self.cuenta.items()},
            "por_rasgo": {rasgo: dict(fila) for rasgo, fila in self.por_rasgo.items()},
            "ultimos": [evento.a_json() for evento in self._ultimos],
            "imitaciones_con_eleccion": self.imitaciones_con_eleccion,
            "imitaciones_por_prestigio": self.imitaciones_por_prestigio,
        }

    @classmethod
    def desde_contadores(cls, datos: Any) -> Registro:
        """Reconstruye el registro de una partida guardada; sin datos, vacío.

        Usa `.get` en todo: una partida anterior a este bloque no trae la clave
        y arranca como una partida nueva, no como un error.
        """
        registro = cls()
        if not isinstance(datos, dict):
            return registro
        canales = datos.get("canales", {})
        for canal in CANALES:
            fila = canales.get(canal, {}) if isinstance(canales, dict) else {}
            for resultado in RESULTADOS:
                registro.cuenta[canal][resultado] = int(fila.get(resultado, 0))
        for rasgo, fila in datos.get("por_rasgo", {}).items():
            registro.por_rasgo[str(rasgo)] = {
                resultado: int(fila.get(resultado, 0)) for resultado in RESULTADOS
            }
        registro.imitaciones_con_eleccion = int(datos.get("imitaciones_con_eleccion", 0))
        registro.imitaciones_por_prestigio = int(datos.get("imitaciones_por_prestigio", 0))
        for bruto in datos.get("ultimos", [])[:MAX_ULTIMOS]:
            registro._ultimos.append(
                Evento(
                    tick=int(bruto.get("tick", 0)),
                    canal=bruto.get("canal", "imitacion"),
                    rasgo=str(bruto.get("rasgo", "")),
                    emisor=int(bruto.get("emisor", 0)),
                    receptor=int(bruto.get("receptor", 0)),
                    resultado=bruto.get("resultado", "perdido"),
                )
            )
        return registro
