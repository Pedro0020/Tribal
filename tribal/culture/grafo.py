"""
El grafo de cultura: nodos descubiertos, aristas y el KPI de procedencia.

`Grafo` es el guardián del árbol (concepto §8): un nodo solo nace si todos sus
requisitos están activos, y nace ya con su `origen` (concepto §8b), que es un
dato de nacimiento. `Nodo` es `frozen`, así que no hay setter que lo reescriba
después; volver a descubrir el mismo nodo es idempotente y devuelve el que ya
existía, con su autor y su tick originales. La única escritura posterior es
`anotar_contenido`: el relato que el modelo pone al mito o al rito (E3), que no
toca `origen`, `autor` ni `tick`.

`pct_fuera_seed` es el KPI de `objetivo.md` §3.2: porcentaje de nodos activos que
**no estaban en el seed inicial** —el arranque mínimo que se persiste con la
partida (`ramas.nodos_semilla`)—. Mide lo que la tribu ganó jugando, no lo que
una tabla fija decía que era «árbol»: los escalones del catálogo que se descubren
durante la partida cuentan como cultura aprendida. En Fase 1 el motor recorre el
árbol entero y, en crisis, descubre combinaciones y acepta cruces nuevos del
modelo como `combinacion` (nivel 1). Las tradiciones añaden nodos de interacción
acotados: uno por rama, con efecto propio y apagado si dejan de imitarse.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

from tribal.culture.arbol import (
    ARBOL,
    CLASES_CREATIVAS,
    NIVEL_ORIGEN,
    ORIGENES,
    ORIGENES_EMERGENTES,
    Nodo,
    Origen,
    clase_creativa,
)
from tribal.culture.combinaciones import COMBINACIONES


class PrerequisitoFaltante(ValueError):
    """Se intentó descubrir un nodo cuyos requisitos no están activos."""

    def __init__(self, nodo_id: str, faltan: tuple[str, ...]) -> None:
        self.nodo_id = nodo_id
        self.faltan = faltan
        super().__init__(f"{nodo_id}: faltan prerrequisitos {', '.join(faltan)}")


@dataclass(frozen=True, slots=True)
class Arista:
    """Prerrequisito → nodo descubierto."""

    origen: str
    destino: str


class Grafo:
    """Lo que la tribu ha descubierto, en RAM. La persistencia es de `store`."""

    def __init__(self, semilla: Sequence[str] = ()) -> None:
        self.nodos: dict[str, Nodo] = {}
        self.aristas: list[Arista] = []
        #: Ids que la tribu ya tenía al empezar (`ramas.nodos_semilla`): el
        #: denominador de referencia del KPI. Viaja con la partida guardada, no
        #: se recalcula, para que una base vieja no se mida contra otra tabla.
        self.semilla: tuple[str, ...] = tuple(semilla)
        #: Cuántas veces se ha practicado cada nodo del árbol.
        self.veces_usado: dict[str, int] = {}
        #: Cuántas de esas veces las usó un conformista que no lo descubrió.
        self.imitado: dict[str, int] = {}
        #: Quiénes imitaron cada nodo y cuándo; de aquí salen las tradiciones.
        self.imitadores: dict[str, set[int]] = {}
        self.ultimo_imitador: dict[str, int] = {}
        self.imitaciones_tick: dict[str, list[int]] = {}

    def activo(self, nodo_id: str) -> bool:
        nodo = self.nodos.get(nodo_id)
        return nodo is not None and nodo.estado == "activo"

    def activos_en_rama(self, rama: str) -> list[Nodo]:
        """Nodos activos de `rama`, del más básico al más avanzado.

        Una práctica ejercita la rama entera —la técnica que está funcionando y
        lo que la sostiene—, así que la imitación se anota en todos. Con solo la
        punta, cada escalón dejaba de imitarse en cuanto la rama avanzaba y las
        tradiciones quedaban limitadas a una por rama.
        """
        return sorted(
            (nodo for nodo in self.nodos.values() if nodo.rama == rama and nodo.estado == "activo"),
            key=lambda nodo: (nodo.nivel, nodo.id),
        )

    def registrar_uso(
        self, nodo_id: str, usuario: int, es_conformista: bool, tick: int = 0
    ) -> bool:
        """Suma un uso del nodo. True si además cuenta como imitación.

        La cultura es colectiva y no se guarda por individuo: la transmisión se
        mide con el contador `imitado` del nodo. Un conformista que usa una
        técnica que no descubrió está copiando lo que vio funcionar (§9b).
        `imitadores` y `imitaciones_tick` guardan quién y cuándo porque de ahí
        nace una tradición (nivel 2 de §8b).
        """
        nodo = self.nodos.get(nodo_id)
        if nodo is None:
            return False
        self.veces_usado[nodo_id] = self.veces_usado.get(nodo_id, 0) + 1
        if not es_conformista or nodo.autor == usuario:
            return False
        self.imitado[nodo_id] = self.imitado.get(nodo_id, 0) + 1
        self.imitadores.setdefault(nodo_id, set()).add(usuario)
        self.ultimo_imitador[nodo_id] = usuario
        self.imitaciones_tick.setdefault(nodo_id, []).append(tick)
        return True

    def imitaciones_en_ventana(self, nodo_id: str, tick: int, ventana: int) -> int:
        """Imitaciones del nodo en los últimos `ventana` ticks (incluye el actual)."""
        return sum(
            1 for momento in self.imitaciones_tick.get(nodo_id, ()) if tick - momento <= ventana
        )

    def descubrir(self, nodo_id: str, autor: int, tick: int, origen: Origen = "arbol") -> Nodo:
        """Crea el nodo si se puede; `PrerequisitoFaltante` si le falta alguno.

        Idempotente: si el nodo ya existe se devuelve tal cual, sin tocar su
        origen, su autor ni su tick.
        """
        existente = self.nodos.get(nodo_id)
        if existente is not None:
            return existente
        plantilla = ARBOL.get(nodo_id) or COMBINACIONES.get(nodo_id)
        if plantilla is None:
            raise ValueError(f"nodo desconocido: {nodo_id!r}")
        faltan = tuple(
            requisito for requisito in plantilla.requisitos if not self.activo(requisito)
        )
        if faltan:
            raise PrerequisitoFaltante(nodo_id, faltan)

        if nodo_id in COMBINACIONES:
            origen = "combinacion"
        nodo = replace(plantilla, autor=autor, tick=tick, origen=origen)
        self.nodos[nodo_id] = nodo
        self.aristas.extend(Arista(requisito, nodo_id) for requisito in plantilla.requisitos)
        return nodo

    def agregar(self, nodo: Nodo) -> Nodo:
        """Inserta un nodo ya construido (tradiciones) validando sus requisitos.

        `descubrir` solo conoce el árbol y las combinaciones; una tradición no
        está en ninguno de los dos catálogos porque su plantilla nace de la
        dinámica social. Idempotente, como el resto de descubrimientos.
        """
        existente = self.nodos.get(nodo.id)
        if existente is not None:
            return existente
        faltan = tuple(requisito for requisito in nodo.requisitos if not self.activo(requisito))
        if faltan:
            raise PrerequisitoFaltante(nodo.id, faltan)
        self.nodos[nodo.id] = nodo
        self.aristas.extend(Arista(requisito, nodo.id) for requisito in nodo.requisitos)
        return nodo

    def anotar_contenido(self, nodo_id: str, contenido: str) -> Nodo:
        """Sustituye el `contenido` del nodo por el relato del modelo (E3).

        Solo el texto: `origen`, `autor` y `tick` siguen siendo de nacimiento,
        que es el dato de **procedencia**; la emergencia se mide aparte
        (`vault/01_PROYECTO/kpi-emergencia.md`). Quién puede escribir qué lo
        decide `tribal.culture.relato`; aquí solo se cambia la frase.
        """
        nodo = self.nodos.get(nodo_id)
        if nodo is None:
            raise ValueError(f"nodo desconocido: {nodo_id!r}")
        anotado = replace(nodo, contenido=contenido)
        self.nodos[nodo_id] = anotado
        return anotado

    def avanzar(self, rama: str, autor: int, tick: int) -> Nodo | None:
        """Descubre el primer nodo no descubierto de `rama` cuyos requisitos se cumplen.

        `None` si la rama ya está entera o su siguiente escalón aún no tiene base.
        """
        for nodo_id in ARBOL:
            plantilla = ARBOL[nodo_id]
            if plantilla.rama != rama or nodo_id in self.nodos:
                continue
            if all(self.activo(requisito) for requisito in plantilla.requisitos):
                return self.descubrir(nodo_id, autor=autor, tick=tick)
        return None

    def apagar(self, nodo_id: str, tick: int, motivo: str) -> Nodo | None:
        """Marca el nodo `apagado`: no se borra y su origen, autor y tick no cambian.

        La técnica perdida es parte del experimento (concepto §9), así que el
        nodo se queda en el grafo con la fecha y la causa del apagado. Es
        idempotente: apagar un nodo ya apagado no reescribe su motivo.
        """
        nodo = self.nodos.get(nodo_id)
        if nodo is None or nodo.estado == "apagado":
            return None
        apagado = replace(nodo, estado="apagado", tick_apagado=tick, motivo_apagado=motivo)
        self.nodos[nodo_id] = apagado
        return apagado

    def contar(self) -> dict[str, int]:
        """Nodos por estado. Los apagados siguen contando en el total."""
        activos = sum(1 for nodo in self.nodos.values() if nodo.estado == "activo")
        return {"activos": activos, "apagados": len(self.nodos) - activos}

    def cuenta_kpi(self) -> tuple[int, int, int]:
        """`(fuera del seed, procedencia por origen, activos)`: la cuenta del KPI.

        El seed es el arranque mínimo persistido con la partida
        (`ramas.nodos_semilla`), no un árbol fijo: lo que la tribu descubrió
        jugando —incluidos los escalones del catálogo— cuenta como ganado.
        `emergentes` es la procedencia por origen con la fórmula anterior, que
        `objetivo.md` §3.2 exige además del seed.
        """
        activos = [nodo for nodo in self.nodos.values() if nodo.estado == "activo"]
        fuera = sum(1 for nodo in activos if nodo.id not in self.semilla)
        emergentes = sum(1 for nodo in activos if nodo.origen in ORIGENES_EMERGENTES)
        return fuera, emergentes, len(activos)

    def pct_fuera_seed(self) -> float:
        """KPI de `objetivo.md` §3.2: % de nodos activos que no estaban al empezar.

        El porcentaje sale de `cuenta_kpi`, que es la única cuenta: `kpi`
        publica el mismo numerador y denominador. Un grafo sin seed (los que
        construyen los tests) mide todo como aprendido, que es lo que dice su
        lista vacía; las partidas anteriores al cambio reciben el seed del
        catálogo al abrirse, en la migración.
        """
        fuera, _, activos = self.cuenta_kpi()
        return round(100.0 * fuera / activos, 1) if activos else 0.0

    def pct_emergentes(self) -> float:
        """% de nodos activos con origen `combinacion`, `interaccion` o `llm`."""
        _, emergentes, activos = self.cuenta_kpi()
        return round(100.0 * emergentes / activos, 1) if activos else 0.0

    def nodos_por_origen(self) -> dict[str, int]:
        """Cuántos nodos activos hay de cada nivel de procedencia (los cuatro, con ceros)."""
        activos = [nodo for nodo in self.nodos.values() if nodo.estado == "activo"]
        return {origen: sum(1 for nodo in activos if nodo.origen == origen) for origen in ORIGENES}

    def genealogia(self) -> dict[str, Any]:
        """Nodos activos por clase creativa y de qué padres nace cada combinación.

        Lewis & Laland (2012) separan invención, modificación y combinación
        porque la acumulación depende más de combinar que de inventar. La clase
        sale de `arbol.clase_creativa` y los padres son `Nodo.requisitos`, que
        ya se guardan con la partida: el linaje de una combinación sobrevive a
        guardar y reanudar sin una columna nueva que mantener.
        """
        clases = {clase: 0 for clase in CLASES_CREATIVAS}
        combinaciones = []
        for nodo in sorted(self.nodos.values(), key=lambda nodo: nodo.id):
            if nodo.estado != "activo":
                continue
            clase = clase_creativa(nodo)
            clases[clase] += 1
            if clase == "combinacion":
                combinaciones.append(
                    {
                        "id": nodo.id,
                        "padres": list(nodo.requisitos),
                        "origen": nodo.origen,
                        "tick": nodo.tick,
                    }
                )
        return {"clases": clases, "combinaciones": combinaciones}

    def a_json(self) -> dict[str, Any]:
        """Dict serializable y determinista: nodos, aristas y KPI."""
        nodos = sorted(self.nodos.values(), key=lambda nodo: (nodo.rama, nodo.nivel, nodo.id))
        return {
            "nodos": [_nodo_a_json(nodo) for nodo in nodos],
            "aristas": [
                {"origen": arista.origen, "destino": arista.destino} for arista in self.aristas
            ],
            "pct_fuera_seed": self.pct_fuera_seed(),
            "nodos_semilla": list(self.semilla),
            "nodos_por_origen": self.nodos_por_origen(),
            "nivel_max": max((NIVEL_ORIGEN[nodo.origen] for nodo in nodos), default=0),
        }


def _nodo_a_json(nodo: Nodo) -> dict[str, Any]:
    return {
        "id": nodo.id,
        "rama": nodo.rama,
        "nivel": nodo.nivel,
        "titulo": nodo.titulo,
        "origen": nodo.origen,
        "autor": nodo.autor,
        "tick": nodo.tick,
        "estado": nodo.estado,
        "tick_apagado": nodo.tick_apagado,
        "motivo_apagado": nodo.motivo_apagado,
    }
