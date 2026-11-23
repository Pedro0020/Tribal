"""
Novedad estructural por distancia a un archivo de estados (Lehman & Stanley, 2011).

Novelty search sustituye la pregunta «¿esto se acerca al objetivo?» por
«¿esto se parece a algo que ya se haya visto?»: un estado se valora por su
distancia al **archivo** de estados anteriores, no por un contador de piezas
nuevas. El paper lo usa para búsqueda evolutiva; aquí se traslada la idea de
medida —la distancia a lo ya archivado— al grafo de cultura, sabiendo que no es
una métrica validada sobre evolución cultural humana.

El **descriptor de estado** no enumera nodos: eso haría que cada nodo nuevo
fuera, por definición, un estado nuevo y confundiría crecer con innovar. Se
describe la estructura a la granularidad de los **clústeres** que ya derivan
`tribal.culture.ramas` con `EmbedderHashing` (etiquetas por coseno entre textos
y co-transmisión), y se compone de dos clases de huella:

- `rama:<etiqueta>` por cada clúster con al menos un nodo activo;
- `arista:<rama_origen>-><rama_destino>` por cada prerrequisito **entre
  clústeres distintos** (las aristas internas de un clúster no cambian su
  forma: son el mismo tipo de relación).

Así, sumar un nodo redundante a una rama existente no modifica la huella; abrir
un clúster o tender una relación nueva entre ramas sí. La distancia es Jaccard
sobre conjuntos de características (`1 - |A∩B| / |A∪B|`), un cálculo exacto y
determinista que no depende de un embedder en tiempo de consulta: las etiquetas
ya se fijaron al nacer cada nodo.

El archivo guarda **estructuras distintas**, no ticks: solo crece cuando la
huella cambia. Tiene un tope (`TOPE_ARCHIVO`) y descarta la más antigua al
desbordar —ventana deslizante documentada—, porque el grafo de una partida
larga no puede hacer crecer el archivo sin límite. La novedad es la distancia
mínima a cualquier estructura archivada: recuperar una forma que sigue en la
ventana no es novedad; una que ya se cayó del archivo puede volver a contarla,
y eso es un límite declarado, no un olvido. Sin archivo no hay denominador y la
novedad es `None`, no `0.0`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from tribal.culture.grafo import Grafo

#: Estructuras distintas que caben en el archivo. Una partida de miles de
#: ticks no puede hacerlo crecer sin tope; al desbordar se descarta la más
#: antigua (FIFO). Con los grafos de Tribal (decenas de nodos y una decena de
#: clústeres) 200 huellas ocupan unos pocos KB en los contadores de la partida.
TOPE_ARCHIVO = 200


def descriptor(grafo: Grafo) -> frozenset[str]:
    """Huella estructural del estado activo del grafo.

    Solo cuentan los nodos activos: una técnica apagada no forma parte de la
    estructura viva. Las etiquetas de `Nodo.rama` son las que fijó
    `tribal.culture.ramas.etiquetar` al nacer el nodo (clúster derivado de
    `EmbedderHashing`), no una categoría recalculada al consultar.
    """
    activos = {nodo.id: nodo.rama for nodo in grafo.nodos.values() if nodo.estado == "activo"}
    huella = {f"rama:{rama}" for rama in activos.values()}
    for arista in grafo.aristas:
        origen = activos.get(arista.origen)
        destino = activos.get(arista.destino)
        if origen is None or destino is None or origen == destino:
            continue
        huella.add(f"arista:{origen}->{destino}")
    return frozenset(huella)


def distancia(a: frozenset[str], b: frozenset[str]) -> float:
    """Distancia de Jaccard entre dos huellas: 0.0 = misma estructura.

    Dos estados sin estructura son el mismo estado (0.0); un estado vacío
    frente a uno con estructura es distancia máxima (1.0).
    """
    union = a | b
    if not union:
        return 0.0
    return 1.0 - len(a & b) / len(union)


class ArchivoNovedad:
    """Archivo acotado de estructuras distintas vistas, y su distancia mínima."""

    def __init__(self, descriptores: list[frozenset[str]] | None = None) -> None:
        self.descriptores: list[frozenset[str]] = list(descriptores or ())

    def __len__(self) -> int:
        return len(self.descriptores)

    def novedad(self, actual: frozenset[str]) -> float | None:
        """Distancia mínima de `actual` a lo archivado; `None` si no hay archivo."""
        if not self.descriptores:
            return None
        return min(distancia(actual, guardado) for guardado in self.descriptores)

    def registrar(self, actual: frozenset[str]) -> bool:
        """Guarda `actual` si es una estructura nueva; True si el archivo creció.

        Se deduplica contra todo el archivo, no solo contra la última entrada:
        una forma que reaparece ya está representada y no necesita otra copia.
        Al pasar de `TOPE_ARCHIVO` se descarta la más antigua.
        """
        if actual in self.descriptores:
            return False
        self.descriptores.append(actual)
        if len(self.descriptores) > TOPE_ARCHIVO:
            del self.descriptores[0]
        return True

    def a_contadores(self) -> list[list[str]]:
        """Forma serializable y determinista: listas de características ordenadas."""
        return [sorted(huella) for huella in self.descriptores]

    @classmethod
    def desde_contadores(cls, datos: list[list[str]] | None) -> ArchivoNovedad:
        """Reconstruye el archivo guardado con la partida; sin datos, vacío."""
        return cls([frozenset(huella) for huella in datos or ()])


def a_json(
    archivo: ArchivoNovedad,
    actual: frozenset[str],
    *,
    ultima: float | None,
    aporta: bool | None,
) -> dict[str, Any]:
    """Vista publicable del archivo para `resumen()["novedad"]`.

    `distancia_min` es la novedad del último tick medido (None si el archivo
    estaba vacío); `aporta_estructura` dice si esa distancia era mayor que
    cero, es decir, si el último tick cambió la forma del grafo. `estructura`
    es la huella del estado actual, no la última archivada.
    """
    return {
        "distancia_min": None if ultima is None else round(ultima, 4),
        "aporta_estructura": aporta,
        "archivo": len(archivo),
        "estructura": sorted(actual),
    }
