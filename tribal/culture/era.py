"""
La era: el resumen narrativo de lo que la tribu ya vivió (auditoría F3).

Una era **no** es una etapa que imponga el rumbo ni un estado que el motor
consulte para decidir: es una frase que el modelo escribe mirando lo que ya
pasó —los clústeres que dominan el grafo, los hitos, la población— y que se
publica junto al resto del resumen. Cambia la cultura, cambia la era; no al
revés.

El canal es el de `relato.py`: el motor pide, el modelo contesta, y al aplicar
se valida aquí. Un texto vacío o demasiado largo se recorta o se rechaza y el
grafo no cambia: el motor no se inventa la era por su cuenta, igual que no se
inventa un mito.
"""

from __future__ import annotations

from typing import Any

from tribal.culture.grafo import Grafo

#: Tope de texto: una era es una frase, no un capítulo.
MAX_TEXTO = 240


class EraInvalida(ValueError):
    """El texto no sirve como era; el motor no cambia nada."""

    def __init__(self, motivo: str) -> None:
        self.motivo = motivo
        super().__init__(motivo)


def validar(texto: str) -> str:
    """Normaliza y acota la frase del modelo; `EraInvalida` si está vacía."""
    limpio = " ".join(texto.split())
    if not limpio:
        raise EraInvalida("formato: la era está vacía")
    return limpio[:MAX_TEXTO].rstrip()


def clusters(grafo: Grafo) -> list[dict[str, Any]]:
    """Clústeres del grafo por tamaño: qué ramas dominan la cultura ahora.

    Es lo que viaja al prompt y lo que el informe puede enseñar sin depender del
    modelo. Orden estable: más nodos primero y, a igualdad, etiqueta ascendente.
    """
    cuenta: dict[str, dict[str, Any]] = {}
    for nodo in grafo.nodos.values():
        if nodo.estado != "activo":
            continue
        actual = cuenta.setdefault(nodo.rama, {"rama": nodo.rama, "nodos": 0, "nivel_max": 0})
        actual["nodos"] += 1
        actual["nivel_max"] = max(actual["nivel_max"], nodo.nivel)
    return sorted(cuenta.values(), key=lambda fila: (-fila["nodos"], fila["rama"]))
