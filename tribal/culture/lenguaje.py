"""
El registro del habla lo impone el motor, no el modelo.

La rama `lenguaje` del árbol fija qué clase de intercambio puede haber: sin
`proto_palabras` solo quedan gestos, con `proto_palabras` el habla es
telegráfica y con `vocabulario` hay frases completas. El modelo aporta el
contenido y `formatear` lo recorta al registro que el grafo permite: un modelo
elocuente no puede adelantar el lenguaje de la tribu.
"""

from __future__ import annotations

from tribal.culture.grafo import Grafo

#: Los registros que cambian lo que se puede decir. `transmision_eficaz` habla
#: como `vocabulario`: no añade sintaxis, añade alcance.
REGISTROS: tuple[str, ...] = ("gestos", "proto_palabras", "vocabulario")
GESTOS = 0
PROTO_PALABRAS = 1
VOCABULARIO = 2
#: Palabras que como mucho caben en una frase telegráfica.
MAX_PALABRAS_TELEGRAFICO = 3


def nivel(grafo: Grafo) -> int:
    """Registro que permite el grafo: 0 gestos, 1 proto-palabras, 2 vocabulario."""
    if grafo.activo("vocabulario"):
        return VOCABULARIO
    if grafo.activo("proto_palabras"):
        return PROTO_PALABRAS
    return GESTOS


def registro(nivel: int) -> str:
    """Nombre del registro para el prompt; un nivel mayor habla como vocabulario."""
    return REGISTROS[max(0, min(nivel, VOCABULARIO))]


def formatear(
    nivel: int,
    texto: str,
    hablante: int,
    oyente: int | None = None,
    *,
    replica: bool = False,
) -> str:
    """Ajusta al registro `nivel` el texto que devolvió el modelo.

    Nivel 0: no hay palabras, así que el motor las cambia por el gesto del
    momento («A señala a B y gruñe»; la réplica responde con un gesto, y sin
    oyente conocido —un hablante que ya murió— el gesto es «A gruñe»). Nivel 1:
    como mucho `MAX_PALABRAS_TELEGRAFICO` palabras. Nivel 2: la frase entera,
    con los espacios normalizados. Con texto vacío no hay nada que recortar: el
    registro no inventa palabras, y quien llama decide si la voz existe.
    """
    if nivel <= GESTOS:
        if replica:
            return f"{hablante} responde con un gesto"
        if oyente is None:
            return f"{hablante} gruñe"
        return f"{hablante} señala a {oyente} y gruñe"
    palabras = texto.split()
    if nivel == PROTO_PALABRAS:
        return " ".join(palabras[:MAX_PALABRAS_TELEGRAFICO])
    return " ".join(palabras)


def turno(quien: int, texto: str) -> str:
    """Un turno con su voz delante, que es como queda anotado en el diario."""
    return f"{quien}: {texto}"


def intercambio(hablante: int, oyente: int, turno1: str, turno2: str) -> str:
    """El intercambio entero, con los dos participantes nombrados."""
    return f"{turno(hablante, turno1)}\n{turno(oyente, turno2)}"
