"""
Las ramas, derivadas del grafo en vez de una tabla fija (auditoría F1).

`arbol.py` ya no tiene `RAMAS`. Una rama es un **clúster**: el conjunto de nodos
que comparten etiqueta. El catálogo (`ARBOL` y `COMBINACIONES`) es el clúster
inicial —sus cinco nombres son los que la tribu ya tenía cuando se escribió el
catálogo— y a partir de ahí cada nodo que nace fuera de él recibe su etiqueta de
`etiquetar`:

1. se miran los clústers de sus **requisitos** y los de los nodos con los que
   comparte **imitadores** (co-transmisión): un nodo no cae lejos de lo que lo
   sostiene;
2. entre esos candidatos gana el de mayor **similitud coseno** entre el texto
   del nodo nuevo y el de los nodos del clúster (`EmbedderHashing`, el backend
   determinista: misma entrada → mismo vector en cualquier proceso);
3. si el mejor candidato no llega a `UMBRAL`, el nodo **funda un clúster** y la
   etiqueta es su propio id: nadie había abierto esa rama todavía.

La etiqueta es un dato **de nacimiento**. `Nodo` es `frozen` y la rama se escribe
al descubrir el nodo; recalcularla al leer cambiaría etiquetas históricas, ids
`tradicion_<rama>_<n>`, el frontmatter del volcado y la reproducibilidad de una
partida guardada. Por eso el clúster se computa aquí, una vez, y no se deriva
del grafo actual cada vez que alguien pregunta.

No hay azar: ni `set` en el camino de decisión (se ordena por etiqueta), ni RNG.
Dos partidas con la misma semilla dan el mismo clustering.

`familia` es la otra cara: para decidir un **efecto** (qué habilidad, qué
variante social) hace falta una de las cinco ramas del catálogo, y un clúster
derivado no la tiene. `familia` la resuelve por vecino conocido —el requisito
más cercano con etiqueta de catálogo— y, si no hay ninguno, por prototipo: el
texto del clúster del catálogo más parecido. Nunca lanza `KeyError`.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING

from tribal.culture.arbol import ARBOL, Nodo
from tribal.llm.embeddings import Embedder, EmbedderHashing

if TYPE_CHECKING:
    from tribal.culture.grafo import Grafo

#: Backend del clúster. `EmbedderHashing` es el default de producto y de la
#: suite: 256 dims, bag-of-words con hash estable y L2 normalizado. Un fallo del
#: backend real (Ollama) daría vectores nulos y todo coseno 0; por eso el
#: clúster no depende del servicio.
_EMBEDDER: Embedder = EmbedderHashing()

#: Coseno mínimo para sumarse a un clúster que ya existe. Los textos de los
#: nodos son frases cortas y comparten palabras vacías, así que los cosenos son
#: bajos: por debajo de este umbral el nodo abre su propia rama. El umbral es el
#: radio del clúster, no una categoría: no dice *cuál* es la rama, solo si el
#: nodo cabe en alguna de las que toca.
UMBRAL = 0.25

#: Ramas del catálogo, en el orden en que se leen los informes: el de primera
#: aparición en `ARBOL`. No es una tabla de categorías —son las familias que ya
#: tienen efecto conocido— pero sí un orden estable, para que el barrido de
#: tradiciones no dependa del orden de un dict.
FAMILIAS: tuple[str, ...] = tuple(dict.fromkeys(nodo.rama for nodo in ARBOL.values()))


def nodos_semilla() -> tuple[str, ...]:
    """Ids del arranque mínimo de la tribu: los nodos sin prerrequisitos.

    Es lo que el KPI de `objetivo.md` §3.2 mide contra: lo que la tribu puede
    saber sin que nadie le enseñe nada. Todo lo demás —incluidos los escalones
    del catálogo que se descubren durante la partida— se ganó jugando.
    """
    return tuple(sorted(nodo.id for nodo in ARBOL.values() if nodo.nivel == 0))


def ramas_del_grafo(grafo: Grafo) -> tuple[str, ...]:
    """Etiquetas presentes en el grafo, en orden estable. Sin tabla de ramas.

    Primero las familias del catálogo que aparecen —en su orden de catálogo— y
    después los clústeres derivados, por etiqueta. Es un orden, no una
    categorización: un clúster que no es familia entra igual.
    """
    presentes = dict.fromkeys(nodo.rama for nodo in grafo.nodos.values())
    conocidas = [rama for rama in FAMILIAS if rama in presentes]
    derivadas = sorted(rama for rama in presentes if rama not in FAMILIAS)
    return tuple(conocidas + derivadas)


def etiquetar(
    grafo: Grafo,
    *,
    nodo_id: str,
    titulo: str,
    contenido: str,
    requisitos: Sequence[str],
) -> str:
    """Etiqueta de nacimiento de un nodo nuevo: el clúster al que se suma o el suyo.

    Solo compiten los clústers que el nodo toca —los de sus requisitos y los de
    sus co-imitadores—, así que la decisión es local: no depende de un catálogo
    de categorías sino de lo que había alrededor del nodo cuando nació. Gana el
    más parecido; si ninguno llega a `UMBRAL`, el nodo funda el suyo.
    """
    clusters = _clusters(grafo)
    if not clusters or not requisitos:
        return nodo_id

    vector = _EMBEDDER.emb(f"{titulo} {contenido}")
    mejor = ""
    mejor_similitud = 0.0
    for etiqueta in sorted(clusters):
        nodos = clusters[etiqueta]
        if not any(_rama_de(grafo, requisito) == etiqueta for requisito in requisitos) and not (
            _co_transmite(grafo, requisitos, nodos)
        ):
            continue
        similitud = max(_coseno(vector, _vector(nodo)) for nodo in nodos)
        # Recorrido por etiqueta ascendente y comparación estricta: a igual
        # similitud gana la primera etiqueta. Sin azar y sin depender del dict.
        if similitud > mejor_similitud:
            mejor, mejor_similitud = etiqueta, similitud

    return mejor if mejor_similitud >= UMBRAL else nodo_id


def familia(grafo: Grafo, nodo: Nodo) -> str:
    """Rama del catálogo que gobierna el efecto de `nodo`; nunca lanza.

    Si la etiqueta del propio nodo ya es una familia, es esa: `mito` es
    `simbolico` aunque el primero de sus requisitos (`proto_palabras`) sea de
    `lenguaje`. Solo cuando la etiqueta es un clúster derivado se resuelve por
    vecino conocido —el requisito más cercano con etiqueta de catálogo— y, si no
    hay ninguno, por prototipo: la familia cuyo texto se parece más al suyo. Las
    tres reglas son deterministas y no dependen del orden del dict.
    """
    if nodo.rama in FAMILIAS:
        return nodo.rama
    for vecino in _vecinos(grafo, nodo):
        if vecino.rama in FAMILIAS:
            return vecino.rama
    vector = _EMBEDDER.emb(f"{nodo.titulo} {nodo.contenido}")
    return min(FAMILIAS, key=lambda rama: (-_similitud_con_familia(vector, rama), rama))


def _clusters(grafo: Grafo) -> dict[str, list[Nodo]]:
    """Nodos existentes agrupados por etiqueta; dentro, ordenados por id."""
    clusters: dict[str, list[Nodo]] = {}
    for nodo in sorted(grafo.nodos.values(), key=lambda item: item.id):
        clusters.setdefault(nodo.rama, []).append(nodo)
    return clusters


def _rama_de(grafo: Grafo, nodo_id: str) -> str:
    nodo = grafo.nodos.get(nodo_id)
    return "" if nodo is None else nodo.rama


def _co_transmite(grafo: Grafo, requisitos: Sequence[str], nodos: Iterable[Nodo]) -> bool:
    """¿Algún nodo del clúster comparte imitadores con algún requisito?"""
    for nodo in nodos:
        propios = grafo.imitadores.get(nodo.id)
        if not propios:
            continue
        for requisito in requisitos:
            ajenos = grafo.imitadores.get(requisito)
            if ajenos and not propios.isdisjoint(ajenos):
                return True
    return False


def _vecinos(grafo: Grafo, nodo: Nodo) -> list[Nodo]:
    """Requisitos del nodo y los de sus requisitos, en anchura y por id.

    Basta con el vecindario: quien resuelve un efecto es la técnica de la que
    cuelga el nodo, no una rama que comparta texto con la suya.
    """
    vistos = {nodo.id}
    cola: deque[str] = deque(sorted(nodo.requisitos))
    vecinos: list[Nodo] = []
    while cola:
        actual = cola.popleft()
        if actual in vistos:
            continue
        vistos.add(actual)
        encontrado = grafo.nodos.get(actual)
        if encontrado is None:
            continue
        vecinos.append(encontrado)
        cola.extend(sorted(encontrado.requisitos))
    return vecinos


def _vector(nodo: Nodo) -> tuple[float, ...]:
    return _EMBEDDER.emb(f"{nodo.titulo} {nodo.contenido}")


def _coseno(a: Sequence[float], b: Sequence[float]) -> float:
    """Coseno de dos vectores ya normalizados; nunca negativo."""
    return max(0.0, sum(x * y for x, y in zip(a, b, strict=True)))


def _similitud_con_familia(vector: Sequence[float], rama: str) -> float:
    """Coseno contra el miembro más parecido de la familia, no contra su media.

    Con textos cortos la media de una familia se queda en las palabras vacías
    compartidas; el nodo más parecido dice mucho mejor a qué rama del catálogo
    se parece el texto nuevo.
    """
    return max(_coseno(vector, otro) for otro in _vectores_familia(rama))


_VECTORES: dict[str, tuple[tuple[float, ...], ...]] = {}


def _vectores_familia(rama: str) -> tuple[tuple[float, ...], ...]:
    """Vectores de los nodos de una familia, memoizados por proceso."""
    guardados = _VECTORES.get(rama)
    if guardados is None:
        guardados = tuple(
            _EMBEDDER.emb(f"{nodo.titulo} {nodo.contenido}")
            for nodo in ARBOL.values()
            if nodo.rama == rama
        )
        _VECTORES[rama] = guardados
    return guardados
