"""
Las tres dimensiones de emergencia, medidas sobre una partida.

`vault/01_PROYECTO/kpi-emergencia.md` separa la procedencia (el 50 %) de las
tres dimensiones que permiten hablar de emergencia: novedad estructural,
retención y efecto conductual. Este módulo las mide sin fundirlas en una nota y
con la definición escrita al lado del número.

- **Novedad estructural** (`novedad_estructural`): distribución de graphlets
  2-5 tipados del grafo final frente al grafo del **seed persistido**
  (`Grafo.semilla`). El seed son los ids de nivel 0 que viajan con la partida;
  su topología se reconstruye desde `arbol.ARBOL` y, como ningún nivel 0 tiene
  prerrequisitos, no tiene aristas. La distancia es L1 entre distribuciones
  normalizadas por `C(N, k)`. Para separar «hay estructura» de «el grado la
  explica», se generan `nulos` réplicas que conservan tamaño, tipos y grados
  (intercambios de aristas con `random.Random(rng_semilla)`, sin tocar el RNG
  de la partida). Se publica la distancia media al seed, su z frente a los
  nulos y el porcentaje de nulos superados.

- **Retención** (`retencion`): cuántos nodos siguen activos, la vida activa
  media (ticks entre el nacimiento y el apagado o el tick de referencia) y el
  porcentaje retenido. Solo los nodos con habilidad (`HABILIDAD_POR_NODO`)
  tienen portador verificable: `transmision.portadores` devuelve la población
  entera para el resto, así que un nodo sin habilidad no se puede medir y se
  publica aparte con su motivo. Los nodos sin habilidad nunca pierden portador,
  luego su 100 % y su vida media son por construcción; la retención medida es
  `pct_retenidos_verificable` y, si la corrida no descubre ningún nodo con
  habilidad, vale `n/a`, no un 100 %.

- **Efecto conductual** (`efecto_conductual`): energía media de portadores
  frente a no portadores del mismo nodo en el tick final, bajo la misma
  escasez. Es una **asociación** transversal: sin contrafactual no se atribuye
  al nodo ni se lee como causalidad. Si ningún nodo con efecto tiene a la vez
  portadores y no portadores, no hay nada que publicar y se devuelve
  `medible=False` con el motivo.
"""

from __future__ import annotations

import hashlib
import json
import random
import statistics
from typing import TYPE_CHECKING, Any

from tribal.culture import beneficios, efecto, graphlets
from tribal.culture.arbol import ARBOL
from tribal.culture.transmision import HABILIDAD_POR_NODO, portadores

if TYPE_CHECKING:
    from collections.abc import Sequence

    from tribal.core.modelos import Mundo
    from tribal.culture.grafo import Grafo
    from tribal.sim import Simulacion

#: Réplicas del nulo y semilla fija. Sin argumentos, el informe es el mismo que
#: publica `report culture`: misma partida y misma semilla, mismo número.
NULOS_POR_DEFECTO = graphlets.REPLICAS_NULO
SEMILLA_NULO = graphlets.SEMILLA_NULO

#: Definiciones que viajan con cada dimensión; el número sin ellas no se lee.
DEFINICION_NOVEDAD = (
    "L1 entre distribuciones de graphlets 2-5 (subgrafos conexos inducidos por "
    "firma tipada / C(N, k)) del grafo final y del grafo del seed persistido; "
    "media = media de las cuatro k; z y % de nulos superados frente a réplicas "
    "que conservan tamaño, tipos y grados"
)
DEFINICION_RETENCION = (
    "nodos_totales = nodos que alguna vez existieron; vivos = estado activo; "
    "vida_media = ticks entre nacimiento y apagado (o el tick de referencia); "
    "pct_retenidos = 100 * vivos / nodos_totales, que incluye los nodos sin "
    "habilidad y por eso es trivial; nodos_con_habilidad = nodos que alguna vez "
    "existieron con HABILIDAD_POR_NODO; portadores_verificables = vivos de esos; "
    "con_portador_verificable = los que tienen transmision.portadores > 0; "
    "pct_retenidos_verificable = 100 * con_portador_verificable / nodos_con_habilidad"
)
DEFINICION_EFECTO = (
    "energia media al terminar de los vivos que saben la habilidad del nodo "
    "frente a los vivos que no la saben, bajo la escasez del tick final; es una "
    "asociacion transversal, no una atribucion causal"
)

LIMITE_PORTADORES = (
    "transmision.portadores devuelve la poblacion entera para los nodos sin "
    "HABILIDAD_POR_NODO; esos nodos no cuentan como portadores verificables y "
    "se publican aparte con su motivo"
)

#: Motivo del grupo que no se puede medir, tal cual viaja en el informe.
MOTIVO_SIN_HABILIDAD = "sin HABILIDAD_POR_NODO"

NOTA_RETENCION = (
    "los nodos sin HABILIDAD_POR_NODO nunca pueden quedarse sin portador "
    "(portadores devuelve la poblacion entera), asi que su 100 % y su vida "
    "media son por construccion; la retencion medida es pct_retenidos_verificable"
)

#: Claves que no entran en la huella: la ruta de la base y la huella misma no
#: son medidas y la primera cambia entre dos copias de la misma partida.
CLAVES_VOLATILES = frozenset({"db", "huella"})


def _l1(a: dict[str, float], b: dict[str, float]) -> float:
    """L1 entre dos distribuciones; las firmas ausentes cuentan 0.0."""
    claves = set(a) | set(b)
    return sum(abs(a.get(clave, 0.0) - b.get(clave, 0.0)) for clave in claves)


def _estructura_semilla(seed_ids: Sequence[str]) -> graphlets.Estructura:
    """Grafo del seed persistido: ids con su clúster y aristas desde `ARBOL`.

    El seed se guarda como lista de ids. Sus aristas se reconstruyen desde el
    catálogo: una arista existe si el prerrequisito también está en el seed. En
    el arranque mínimo (nivel 0) no hay ninguna, así que el seed no tiene
    motivos conexos: la distancia mide exactamente la estructura que el seed no
    tenía.
    """
    ids = tuple(sorted({str(nodo_id) for nodo_id in seed_ids}))
    presentes = set(ids)
    nodos = tuple((nodo_id, ARBOL[nodo_id].rama) for nodo_id in ids if nodo_id in ARBOL)
    aristas = tuple(
        sorted(
            (requisito, nodo_id)
            for nodo_id in ids
            if nodo_id in ARBOL
            for requisito in ARBOL[nodo_id].requisitos
            if requisito in presentes
        )
    )
    return graphlets.Estructura(nodos, aristas)


def _acotar(est: graphlets.Estructura) -> graphlets.Estructura:
    """Tope de nodos de `graphlets.MAX_NODOS`, con las aristas que sobreviven."""
    if len(est.nodos) <= graphlets.MAX_NODOS:
        return est
    nodos = est.nodos[: graphlets.MAX_NODOS]
    ids = {nodo_id for nodo_id, _ in nodos}
    aristas = tuple(
        (origen, destino) for origen, destino in est.aristas if origen in ids and destino in ids
    )
    return graphlets.Estructura(nodos, aristas)


def _z(valor: float, muestra: list[float]) -> float | None:
    """z de `valor` frente a la muestra; `None` si la muestra no varía."""
    if not muestra:
        return None
    desviacion = statistics.pstdev(muestra)
    if desviacion == 0.0:
        return None
    return (valor - statistics.fmean(muestra)) / desviacion


def _pct_superados(real: float, nulos: list[float]) -> float | None:
    """Porcentaje de réplicas cuya distancia al seed es menor que la real."""
    if not nulos:
        return None
    return round(100.0 * sum(1 for valor in nulos if valor < real) / len(nulos), 1)


def novedad_estructural(
    grafo: Grafo,
    seed_ids: Sequence[str],
    *,
    nulos: int = NULOS_POR_DEFECTO,
    rng_semilla: int = SEMILLA_NULO,
) -> dict[str, Any]:
    """Graphlets 2-5 del grafo final contra el seed persistido y sus nulos.

    `media` es la distancia media (cuatro tamaños) al seed; `media_nulos` la de
    las réplicas; `z` y `pct_nulos_superados` dicen si el grafo real se separa
    de lo que producen grafos con los mismos grados. Los nulos usan su propio
    `random.Random(rng_semilla)`: no consumen el azar de la partida y repetir la
    llamada con la misma semilla da el mismo número.
    """
    completo = graphlets.estructura(grafo)
    real = _acotar(completo)
    semilla = _estructura_semilla(seed_ids)
    real_dist = {tamano: graphlets.distribucion(real, tamano) for tamano in graphlets.TAMANOS}
    seed_dist = {tamano: graphlets.distribucion(semilla, tamano) for tamano in graphlets.TAMANOS}

    rng = random.Random(rng_semilla)
    nulos_totales: list[float] = []
    nulos_por_tamano: dict[int, list[float]] = {tamano: [] for tamano in graphlets.TAMANOS}
    for _ in range(max(0, nulos)):
        replica = graphlets.nulo(real, rng)
        dist = {tamano: graphlets.distribucion(replica, tamano) for tamano in graphlets.TAMANOS}
        nulos_totales.append(
            sum(_l1(dist[tamano], seed_dist[tamano]) for tamano in graphlets.TAMANOS)
        )
        for tamano in graphlets.TAMANOS:
            nulos_por_tamano[tamano].append(_l1(dist[tamano], seed_dist[tamano]))

    real_por_tamano = {
        tamano: _l1(real_dist[tamano], seed_dist[tamano]) for tamano in graphlets.TAMANOS
    }
    real_total = sum(real_por_tamano.values())
    tamano = len(graphlets.TAMANOS)

    return {
        "definicion": DEFINICION_NOVEDAD,
        "tamanos": list(graphlets.TAMANOS),
        "nulos": len(nulos_totales),
        "rng_semilla": rng_semilla,
        "nodos": len(real.nodos),
        "nodos_totales": len(completo.nodos),
        "acotado": len(real.nodos) < len(completo.nodos),
        "seed": {"nodos": len(semilla.nodos), "aristas": len(semilla.aristas)},
        "media": round(real_total / tamano, 6),
        "media_nulos": (
            round(statistics.fmean(nulos_totales) / tamano, 6) if nulos_totales else None
        ),
        "z": None if (z := _z(real_total, nulos_totales)) is None else round(z, 4),
        "pct_nulos_superados": _pct_superados(real_total, nulos_totales),
        "por_tamano": {
            str(k): {
                "distancia_seed": round(real_por_tamano[k], 6),
                "media_nulos": (
                    round(statistics.fmean(nulos_por_tamano[k]), 6) if nulos_por_tamano[k] else None
                ),
                "z": (
                    None
                    if (z := _z(real_por_tamano[k], nulos_por_tamano[k])) is None
                    else round(z, 4)
                ),
                "pct_nulos_superados": _pct_superados(real_por_tamano[k], nulos_por_tamano[k]),
            }
            for k in graphlets.TAMANOS
        },
    }


def huella(informe: dict[str, Any]) -> str:
    """SHA-256 del contenido estable del informe, con claves ordenadas.

    Serializa con `sort_keys` y separadores fijos para que el mismo informe dé
    los mismos bytes pase por donde pase. `db` queda fuera: es la ruta del
    fichero leído, no una medida, y cambia entre dos copias de la misma partida.
    """
    estable = {clave: valor for clave, valor in informe.items() if clave not in CLAVES_VOLATILES}
    cuerpo = json.dumps(estable, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(cuerpo.encode("ascii")).hexdigest().upper()


def _con_portador_desde_poblacion(poblacion: Sequence[Any], habilidad: str) -> bool:
    """Portador a partir de filas guardadas: vivos que saben la habilidad."""
    return any(
        getattr(fila, "estado", "vivo") == "vivo" and habilidad in fila.habilidades
        for fila in poblacion
    )


def retencion(
    grafo: Grafo,
    tick_ref: int,
    *,
    mundo: Mundo | None = None,
    poblacion: Sequence[Any] | None = None,
) -> dict[str, Any]:
    """Nodos vivos, retención verificable, vida activa media y porcentaje.

    `mundo` y `poblacion` son dos fuentes del mismo dato: el primero usa
    `transmision.portadores`; la segunda, filas de individuos ya guardadas (una
    base leída sin volcar el mundo). Solo se cuenta portador en los nodos con
    `HABILIDAD_POR_NODO`; los demás se publican como grupo no medible con su
    motivo, porque `portadores` les devuelve la población entera. Sin ninguna
    de las dos fuentes, la retención verificable es `None` con el motivo.
    """
    nodos = list(grafo.nodos.values())
    vivos = [nodo for nodo in nodos if nodo.estado == "activo"]
    vidas = [
        max(0, (nodo.tick_apagado if nodo.estado == "apagado" else tick_ref) - nodo.tick)
        for nodo in nodos
    ]

    con_habilidad = [nodo for nodo in nodos if nodo.id in HABILIDAD_POR_NODO]
    verificables = [nodo for nodo in vivos if nodo.id in HABILIDAD_POR_NODO]
    sin_habilidad = [nodo for nodo in vivos if nodo.id not in HABILIDAD_POR_NODO]

    con_verificable: int | None
    if mundo is not None:
        con_verificable = sum(1 for nodo in verificables if portadores(mundo, nodo.id) > 0)
        fuente = "mundo"
    elif poblacion is not None:
        con_verificable = sum(
            1
            for nodo in verificables
            if _con_portador_desde_poblacion(poblacion, HABILIDAD_POR_NODO[nodo.id])
        )
        fuente = "poblacion"
    else:
        con_verificable = None
        fuente = None

    informe: dict[str, Any] = {
        "definicion": DEFINICION_RETENCION,
        "nodos_totales": len(nodos),
        "vivos": len(vivos),
        "vida_media": round(statistics.fmean(vidas), 1) if vidas else None,
        "pct_retenidos": round(100.0 * len(vivos) / len(nodos), 1) if nodos else 0.0,
        "nodos_con_habilidad": len(con_habilidad),
        "portadores_verificables": len(verificables),
        "con_portador_verificable": con_verificable,
        "pct_retenidos_verificable": (
            round(100.0 * con_verificable / len(con_habilidad), 1)
            if con_verificable is not None and con_habilidad
            else None
        ),
        "sin_habilidad": {
            "nodos": len(sin_habilidad),
            "pct_retenidos": None,
            "motivo": MOTIVO_SIN_HABILIDAD,
        },
        "fuente_portadores": fuente,
        "limite": LIMITE_PORTADORES,
        "nota_retencion": NOTA_RETENCION,
    }
    if con_verificable is None:
        informe["motivo"] = (
            "sin mundo ni poblacion guardada no se sabe quien porta cada nodo; "
            "el grafo por si solo no tiene esa informacion"
        )
    if not con_habilidad:
        informe["motivo_sin_habilidad"] = (
            "la corrida no descubre ningun nodo con HABILIDAD_POR_NODO: no hay "
            "retencion verificable que medir y pct_retenidos_verificable es n/a"
        )
    return informe


def asociacion(
    grafo: Grafo,
    mundo: Mundo,
    utilidad_media: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Energía de portadores frente a no portadores, nodo a nodo, al terminar.

    Reutiliza `efecto.reporte` para la utilidad media y los portadores, y añade
    la energía media de los vivos que **no** saben la habilidad del nodo. Ambos
    grupos viven en el mismo mundo y en el mismo tick, así que comparten la
    escasez; aun así es una foto: no hay asignación aleatoria ni contrafactual y
    la diferencia no se atribuye al nodo.
    """
    reporte = efecto.reporte(grafo, mundo, utilidad_media or {})
    por_nodo: dict[str, Any] = {}
    for nodo_id, fila in reporte["por_nodo"].items():
        nodo = grafo.nodos.get(nodo_id)
        if nodo is None:
            continue
        perfil = beneficios.perfil_de(nodo, grafo)
        if perfil is None:
            continue
        no_portadores = [
            individuo
            for individuo in mundo.individuos
            if individuo.vivo and not individuo.habilidades.sabe(perfil.habilidad)
        ]
        energia_no = (
            round(
                sum(individuo.necesidades.energia for individuo in no_portadores)
                / len(no_portadores),
                2,
            )
            if no_portadores
            else None
        )
        energia_si = fila["energia_media_portadores"]
        por_nodo[nodo_id] = {
            "habilidad": perfil.habilidad,
            "utilidad_media": fila["utilidad_media"],
            "portadores": fila["portadores"],
            "energia_media_portadores": energia_si,
            "energia_media_no_portadores": energia_no,
            "diferencia_energia": (
                round(energia_si - energia_no, 2)
                if energia_si is not None and energia_no is not None
                else None
            ),
        }

    medible = any(
        fila["portadores"] > 0 and fila["energia_media_no_portadores"] is not None
        for fila in por_nodo.values()
    )
    informe: dict[str, Any] = {
        "definicion": DEFINICION_EFECTO,
        "tipo": "asociacion",
        "causal": False,
        "atribucion": efecto.ATRIBUCION,
        "medible": medible,
        "por_nodo": por_nodo,
    }
    if not medible:
        if not por_nodo:
            informe["motivo"] = (
                "la corrida no termina con ningun nodo con efecto activo; no hay "
                "portadores ni no portadores que comparar"
            )
        else:
            informe["motivo"] = (
                "ningun nodo con efecto tiene a la vez portadores y no portadores "
                "vivos al terminar; sin contraparte no hay asociacion que publicar"
            )
    return informe


def efecto_conductual(simulacion: Simulacion) -> dict[str, Any]:
    """Asociación portadores/no portadores sobre una `Simulacion` terminada."""
    return asociacion(simulacion.grafo, simulacion.mundo, simulacion._utilidad_media())
