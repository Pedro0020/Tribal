"""
Contenido simbólico: el relato del mito y del rito lo pone el modelo (E3).

`ARBOL` trae una descripción de cada nodo, pero un mito no es su descripción:
es el relato que la tribu cuenta. Hasta E3 ese texto era fijo; ahora, cuando
nace un nodo simbólico, el motor pide el relato al modelo con la historia de la
partida en el prompt y lo escribe en el mismo `Nodo`, que es lo que viaja al
informe, a SQLite, al volcado markdown y a la memoria.

El modelo pone el texto y el motor valida: el nodo tiene que ser simbólico
(`NODOS`), estar activo y seguir con la descripción del árbol —un nodo ya
contado no se reescribe—, y el texto se recorta a `MAX_TEXTO`. Si no pasa, el
nodo se queda como estaba: el motor no inventa contenido por su cuenta.

Como el texto sale del modelo, dos partidas con la misma semilla solo coinciden
si el modelo es determinista (`--llm stub --llm-sincrono`). El prompt no lleva
azar, lleva lo que ocurrió —hitos, población, tick—, así que dos historias
distintas piden relatos distintos.
"""

from __future__ import annotations

from tribal.culture.arbol import ARBOL, Nodo
from tribal.culture.grafo import Grafo

#: Nodos cuyo contenido es un relato y no la descripción del árbol.
NODOS: tuple[str, ...] = ("ritual", "mito")
#: Tope de texto: un mito es un párrafo corto, no un capítulo.
MAX_TEXTO = 240


class RelatoInvalido(ValueError):
    """El texto no se puede escribir en ese nodo; el grafo no cambia."""

    def __init__(self, motivo: str) -> None:
        self.motivo = motivo
        super().__init__(motivo)


def pendiente(grafo: Grafo, nodo_id: str) -> bool:
    """¿El nodo es simbólico, está activo y todavía tiene la descripción del árbol?"""
    nodo = grafo.nodos.get(nodo_id)
    return (
        nodo is not None
        and nodo_id in NODOS
        and nodo.estado == "activo"
        and nodo.contenido == ARBOL[nodo_id].contenido
    )


def validar(grafo: Grafo, nodo_id: str, texto: str) -> Nodo:
    """Escribe `texto` en el nodo simbólico; `RelatoInvalido` si no se puede."""
    if nodo_id not in NODOS:
        raise RelatoInvalido(f"nodo: {nodo_id!r} no es simbólico")
    if not pendiente(grafo, nodo_id):
        raise RelatoInvalido(f"duplicado: {nodo_id!r} ya tiene relato o no está activo")
    limpio = " ".join(texto.split())
    if not limpio:
        raise RelatoInvalido("formato: el relato está vacío")
    return grafo.anotar_contenido(nodo_id, limpio[:MAX_TEXTO].rstrip())
