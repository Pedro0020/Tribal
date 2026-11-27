"""
Efecto conductual de la cultura, separado de su novedad estructural.

Pugh, Soros y Stanley (2016) describen los algoritmos *quality-diversity* como
dos ejes que se reportan a la vez y **no se funden**: la diversidad dice qué
región del espacio de posibilidades ocupa una solución y la calidad, cómo de
bien lo hace dentro de la suya. Una cultura puede ser novedosa y no servir para
nada, o útil y vieja. Por eso este módulo no calcula ninguna puntuación: publica
el otro eje, el efecto, y deja la novedad donde vive (`tribal.culture.novedad`).

El efecto se mide sobre lo que ya ocurrió en la partida, no sobre la tabla de
diseño de `beneficios`: la utilidad media realmente aplicada a cada nodo (que
varía con la escasez y con los portadores) y la energía media de quienes saben
su habilidad al terminar. Son cifras **asociadas** a portar la técnica, sin
contrafactual: no se atribuyen al nodo ni se convierten en un índice. `atribucion`
lo dice en el propio informe para que nadie lea el número como causalidad.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tribal.culture import beneficios

if TYPE_CHECKING:
    from tribal.core.modelos import Mundo
    from tribal.culture.grafo import Grafo

#: Advertencia que viaja con el informe: es asociación medida, no atribución.
ATRIBUCION = (
    "asociacion medida en la partida (portadores y su energia); sin contrafactual "
    "no se atribuye al nodo ni se funde con la novedad en una puntuacion"
)


def reporte(grafo: Grafo, mundo: Mundo, utilidad_media: dict[str, float]) -> dict[str, Any]:
    """Efecto medido de cada nodo activo con efecto, sin índice combinado.

    Solo entran los nodos con `beneficios.perfil_de` (catálogo y combinaciones
    dinámicas): las tradiciones cambian el peso narrativo, no los recursos, y
    su efecto es otra cosa que aquí no se mezcla. `utilidad_media` es el mapa
    que acumula la simulación; si un nodo nunca estuvo activo en un tick, su
    media es `None`, no `0.0`. Sin portadores, la energía media es `None`.
    """
    por_nodo: dict[str, Any] = {}
    for nodo in sorted(grafo.nodos.values(), key=lambda nodo: nodo.id):
        if nodo.estado != "activo":
            continue
        perfil = beneficios.perfil_de(nodo, grafo)
        if perfil is None:
            continue
        portadores = [
            individuo
            for individuo in mundo.individuos
            if individuo.habilidades.sabe(perfil.habilidad)
        ]
        por_nodo[nodo.id] = {
            "utilidad_media": utilidad_media.get(nodo.id),
            "portadores": len(portadores),
            "energia_media_portadores": (
                round(
                    sum(individuo.necesidades.energia for individuo in portadores)
                    / len(portadores),
                    2,
                )
                if portadores
                else None
            ),
        }
    return {"por_nodo": por_nodo, "atribucion": ATRIBUCION}
