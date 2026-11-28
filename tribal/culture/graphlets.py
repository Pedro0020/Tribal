"""
Motivos de 2-5 nodos (graphlets) tipados y su comparación con un nulo.

Pržulj (2007) propone comparar redes por la **distribución de graphlets** —los
subgrafos conexos inducidos de 2 a 5 nodos— en vez de por una foto global. La
idea que se traslada aquí es la de contar vecindades pequeñas y comparar su
forma, no la de reimplementar sus 73 órbitas de automorfismo.

El grafo de cultura tiene dos tipos que el paper no tiene: el **clúster** de
cada nodo (`Nodo.rama`, la etiqueta que fijó `ramas.etiquetar` al nacer) y la
**arista que cruza clústeres** frente a la interna. Un motivo es, por tanto, un
subgrafo conexo inducido clasificado por su forma **y** por esos tipos: dos
caminos de tres nodos son el mismo motivo solo si sus nodos y sus aristas
tienen los mismos tipos. Las aristas se tratan como no dirigidas para la forma
(el grafo de cultura es un DAG de prerrequisitos; la dirección se conserva en
la arista, pero el motivo tipado mira si la relación cruza o no de clúster).

Cada tamaño se normaliza por el número de subconjuntos posibles de ese tamaño,
`C(N, k)`: la distribución dice qué fracción de las k-tuplas de nodos cae en
cada motivo. No se normaliza por órbitas ni por grado: la adaptación es nuestra
y se publica como tal, sin presentarla como el *graphlet degree distribution*
completo del paper.

La comparación tiene dos referencias:

- el **árbol inicial** de `arbol.ARBOL`, que dice cuánto de la forma final ya
  estaba en el catálogo;
- un **nulo** que conserva tamaño, tipos de nodo y grados de entrada/salida
  mediante intercambios de aristas con semilla fija. Así se descuenta que el
  grafo final tenga más nodos: si la forma real no se separa del nulo, la
  estructura no aporta nada que los grados no expliquen.

El nulo es caro y por eso se acota: hasta `MAX_NODOS` nodos (los primeros por
id) y `MAX_MOTIVOS` subgrafos conexos por tamaño. Si se recorta, el informe lo
dice con `acotado`/`truncado`; no se publica una cifra completa que no lo sea.
"""

from __future__ import annotations

import itertools
import math
import random
import statistics
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from tribal.culture.arbol import ARBOL
from tribal.culture.grafo import Grafo

#: Tamaños de graphlet que se cuentan, los mismos del paper.
TAMANOS: tuple[int, ...] = (2, 3, 4, 5)

#: Nodos máximos que entran en la comparación. Por encima se toman los primeros
#: por id (orden estable) y se publica `acotado=true`. Una partida de Tribal se
#: queda muy por debajo; el tope existe para que un grafo grande no convierta
#: `report culture` en una espera.
MAX_NODOS = 60

#: Subgrafos conexos máximos que se enumeran por tamaño. Al desbordar se corta
#: la enumeración y `truncado` lo declara: la distribución es parcial y no se
#: presenta como completa. 20.000 acota el peor caso de k=5 sin tocar los grafos
#: de Tribal, que se quedan en decenas o cientos de subgrafos conexos.
MAX_MOTIVOS = 20_000

#: Réplicas del nulo y semilla fija. El nulo no se sortea en cada informe: misma
#: partida → mismo nulo.
REPLICAS_NULO = 20
SEMILLA_NULO = 42

#: Intentos de intercambio por arista en cada réplica del nulo. Conservar los
#: grados no exige mezclar mucho, pero con pocos intentos el nulo se queda
#: pegado al grafo real en un grafo pequeño; 20 por arista lo separa sin coste.
INTENTOS_POR_ARISTA = 20


@dataclass(frozen=True, slots=True)
class Estructura:
    """Grafo mínimo para contar motivos: ids con su clúster y aristas."""

    nodos: tuple[tuple[str, str], ...]
    aristas: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class BandaLOO:
    """Posición del real en la banda leave-one-out de las réplicas."""

    z: float | None
    rango: int | None
    de: int
    fuera_banda: bool | None


def estructura(grafo: Grafo) -> Estructura:
    """Vista de los nodos activos y sus aristas, sin tocar el `Grafo`."""
    activos = {nodo.id: nodo.rama for nodo in grafo.nodos.values() if nodo.estado == "activo"}
    aristas = sorted(
        {
            (arista.origen, arista.destino)
            for arista in grafo.aristas
            if arista.origen in activos
            and arista.destino in activos
            and arista.origen != arista.destino
        }
    )
    return Estructura(tuple(sorted(activos.items())), tuple(aristas))


def _acotar(est: Estructura) -> tuple[Estructura, bool]:
    """Toma los primeros `MAX_NODOS` por id; las aristas que sobreviven."""
    if len(est.nodos) <= MAX_NODOS:
        return est, False
    nodos = est.nodos[:MAX_NODOS]
    ids = {nodo_id for nodo_id, _ in nodos}
    aristas = tuple(
        (origen, destino) for origen, destino in est.aristas if origen in ids and destino in ids
    )
    return Estructura(nodos, aristas), True


def _adyacencia(est: Estructura) -> tuple[list[set[int]], list[str]]:
    """Vecinos no dirigidos por índice y etiqueta de clúster por índice."""
    ids = [nodo_id for nodo_id, _ in est.nodos]
    posicion = {nodo_id: indice for indice, nodo_id in enumerate(ids)}
    etiquetas = [rama for _, rama in est.nodos]
    ady: list[set[int]] = [set() for _ in ids]
    for origen, destino in est.aristas:
        i = posicion.get(origen)
        j = posicion.get(destino)
        if i is None or j is None or i == j:
            continue
        ady[i].add(j)
        ady[j].add(i)
    return ady, etiquetas


def _conectados(ady: list[set[int]], tamano: int) -> tuple[list[tuple[int, ...]], bool]:
    """Subgrafos conexos inducidos de `tamano`, cada uno una sola vez.

    Crece desde cada nodo que sea el mínimo del subconjunto. Un conjunto
    parcial se visita una vez (misma tupla ordenada), así que la expansión no
    repite ramas. No hace falta permutar combinaciones: solo se generan los
    conjuntos que de verdad están conectados.
    """
    vistos: set[tuple[int, ...]] = set()
    salida: list[tuple[int, ...]] = []
    truncado = False

    def crecer(sub: tuple[int, ...]) -> None:
        nonlocal truncado
        if sub in vistos:
            return
        vistos.add(sub)
        if len(sub) == tamano:
            salida.append(sub)
            if len(salida) >= MAX_MOTIVOS:
                truncado = True
            return
        candidatos: set[int] = set()
        for indice in sub:
            candidatos.update(ady[indice])
        for indice in sorted(candidatos):
            if indice <= sub[0] or indice in sub:
                continue
            crecer(tuple(sorted((*sub, indice))))
            if truncado:
                return

    for raiz in range(len(ady)):
        crecer((raiz,))
        if truncado:
            break
    return salida, truncado


def _firma(
    sub: tuple[int, ...],
    etiquetas: list[str],
    tipos: dict[tuple[int, int], str],
) -> str:
    """Forma canónica del subgrafo tipado: menor permutación de etiquetas y matriz.

    La etiqueta de cada nodo es su clúster; cada par ordenado de la permutación
    lleva `=` si la arista es interna, `x` si cruza clústeres y `.` si no hay
    arista. Al tomar el mínimo sobre las permutaciones, dos subgrafos
    isomorfos con los mismos tipos dan la misma firma.
    """
    mejor: tuple[tuple[str, ...], str] | None = None
    for permutacion in itertools.permutations(sub):
        nodos = tuple(etiquetas[indice] for indice in permutacion)
        matriz = []
        for i in range(len(permutacion)):
            for j in range(i + 1, len(permutacion)):
                par = (permutacion[i], permutacion[j])
                tipo = tipos.get(par) or tipos.get((par[1], par[0])) or "."
                matriz.append(tipo)
        candidato = (nodos, "".join(matriz))
        if mejor is None or candidato < mejor:
            mejor = candidato
    assert mejor is not None
    return "|".join(mejor[0]) + ":" + mejor[1]


def motivos(est: Estructura, tamano: int) -> tuple[dict[str, int], bool]:
    """Cuenta los subgrafos conexos de `tamano` por firma tipada."""
    if tamano < 2 or tamano > len(est.nodos):
        return {}, False
    ady, etiquetas = _adyacencia(est)
    tipos: dict[tuple[int, int], str] = {}
    for i in range(len(etiquetas)):
        for j in ady[i]:
            if i < j:
                tipos[(i, j)] = "=" if etiquetas[i] == etiquetas[j] else "x"
    subconjuntos, truncado = _conectados(ady, tamano)
    conteo: dict[str, int] = {}
    for sub in subconjuntos:
        firma = _firma(sub, etiquetas, tipos)
        conteo[firma] = conteo.get(firma, 0) + 1
    return conteo, truncado


def _normalizar(conteo: dict[str, int], nodos: int, tamano: int) -> dict[str, float]:
    """Cuenta / `C(N, k)`; el denominador son los subconjuntos posibles."""
    posibles = math.comb(nodos, tamano) if nodos >= tamano else 0
    if not posibles:
        return {}
    return {firma: cuenta / posibles for firma, cuenta in conteo.items()}


def distribucion(est: Estructura, tamano: int) -> dict[str, float]:
    """Distribución normalizada por `C(N, tamano)`, no por conectados."""
    conteo, _ = motivos(est, tamano)
    return _normalizar(conteo, len(est.nodos), tamano)


def distribuciones(est: Estructura) -> dict[int, dict[str, float]]:
    """Las cuatro distribuciones (2-5 nodos) de una estructura acotada."""
    acotada, _ = _acotar(est)
    return {tamano: distribucion(acotada, tamano) for tamano in TAMANOS}


def nulo(est: Estructura, rng: random.Random) -> Estructura:
    """Réplica que conserva nodos, tipos y grados de entrada/salida.

    Intercambia el destino de dos aristas (`a→b`, `c→d` por `a→d`, `c→b`) y
    rechaza self-loops y aristas repetidas. Los nodos no se mueven, así que los
    tipos se conservan; el número de aristas y el grado de cada nodo también.
    """
    aristas = list(est.aristas)
    if len(aristas) < 2:
        return est
    conjunto = set(aristas)
    intentos = max(100, INTENTOS_POR_ARISTA * len(aristas))
    for _ in range(intentos):
        i = rng.randrange(len(aristas))
        j = rng.randrange(len(aristas))
        if i == j:
            continue
        a, b = aristas[i]
        c, d = aristas[j]
        if a == d or c == b:
            continue
        nuevas = ((a, d), (c, b))
        if nuevas[0] in conjunto or nuevas[1] in conjunto:
            continue
        conjunto.discard((a, b))
        conjunto.discard((c, d))
        conjunto.update(nuevas)
        aristas[i] = (a, d)
        aristas[j] = (c, b)
    return Estructura(est.nodos, tuple(sorted(conjunto)))


@lru_cache(maxsize=1)
def _estructura_inicial() -> Estructura:
    """El árbol del catálogo completo (`ARBOL`), no el seed de cuatro raíces."""
    semilla = tuple(sorted(nodo.id for nodo in ARBOL.values() if nodo.nivel == 0))
    grafo = Grafo(semilla)
    for nodo_id in ARBOL:
        grafo.descubrir(nodo_id, autor=0, tick=0)
    return estructura(grafo)


def _distancia(a: dict[str, float], b: dict[str, float]) -> float:
    """L1 entre dos distribuciones normalizadas por el mismo tipo de denominador."""
    claves = set(a) | set(b)
    return sum(abs(a.get(clave, 0.0) - b.get(clave, 0.0)) for clave in claves)


def _z(valor: float, muestra: list[float]) -> float | None:
    """z-score de `valor` frente a la muestra; `None` si la muestra no varía."""
    if not muestra:
        return None
    desviacion = statistics.pstdev(muestra)
    if desviacion == 0.0:
        return None
    return (valor - statistics.fmean(muestra)) / desviacion


def _media_distribucion(
    replicas: list[dict[int, dict[str, float]]], tamano: int
) -> dict[str, float]:
    """Media por firma de las réplicas; las firmas ausentes cuentan 0.0."""
    claves = {clave for replica in replicas for clave in replica[tamano]}
    if not claves:
        return {}
    return {
        clave: statistics.fmean(replica[tamano].get(clave, 0.0) for replica in replicas)
        for clave in claves
    }


def _z_motivos(
    real: dict[str, float], replicas: list[dict[int, dict[str, float]]], tamano: int
) -> tuple[float | None, int]:
    """Mayor |z| por firma y cuántos motivos se separan más de dos sigmas."""
    valores: list[float] = []
    for clave in set(real) | {clave for replica in replicas for clave in replica[tamano]}:
        muestra = [replica[tamano].get(clave, 0.0) for replica in replicas]
        z = _z(real.get(clave, 0.0), muestra)
        if z is not None:
            valores.append(abs(z))
    if not valores:
        return None, 0
    return max(valores), sum(1 for valor in valores if valor > 2.0)


def _banda_loo(
    real: dict[str, float], replicas: list[dict[int, dict[str, float]]], tamano: int
) -> BandaLOO:
    """Distancia real frente a la banda que dejan las réplicas al quitarse una.

    Para cada uno de los 21 grafos (20 nulos + real) se calcula su distancia a
    la media de los otros 20 y la media y desviación de las distancias de esos
    otros a la misma media. Así el nulo no se compara consigo mismo y no se
    repite el sesgo por convexidad de comparar `d(real, media)` con
    `d(real, réplica)`, que siempre deja el estadístico en la parte baja.
    """
    todos = [replica[tamano] for replica in replicas] + [real]
    zetas: list[float | None] = []
    for indice, item in enumerate(todos):
        otros = todos[:indice] + todos[indice + 1 :]
        claves = {clave for otro in otros for clave in otro}
        media = {
            clave: statistics.fmean(otro.get(clave, 0.0) for otro in otros) for clave in claves
        }
        distancia = _distancia(item, media)
        distancias = [_distancia(otro, media) for otro in otros]
        z = _z(distancia, distancias)
        zetas.append(z)
    real_z = zetas[-1]
    if real_z is None:
        return BandaLOO(z=None, rango=None, de=len(todos), fuera_banda=None)
    rango = 1 + sum(1 for z in zetas[:-1] if z is not None and abs(z) > abs(real_z))
    return BandaLOO(
        z=round(real_z, 4),
        rango=rango,
        de=len(todos),
        fuera_banda=abs(real_z) > 2.0,
    )


def informe(
    grafo: Grafo,
    *,
    semilla: int = SEMILLA_NULO,
    replicas: int = REPLICAS_NULO,
) -> dict[str, Any]:
    """Distribuciones reales, distancia al árbol inicial y z frente al nulo.

    El nulo se genera siempre con `random.Random(semilla)` y en el mismo orden,
    así que dos informes de la misma partida son iguales. Las réplicas no
    cambian el grafo: solo producen estructuras con sus mismos grados. El
    cálculo se memoiza por estructura y parámetros: pedir dos veces el informe
    de la misma partida no repite las 20 réplicas.
    """
    return _informe_estructura(estructura(grafo), semilla, max(1, replicas))


@lru_cache(maxsize=16)
def _informe_estructura(
    completo: Estructura,
    semilla: int,
    replicas: int,
) -> dict[str, Any]:
    """Cuerpo memoizable de `informe`; recibe la estructura ya extraída."""
    acotada, acotado = _acotar(completo)
    nodos = len(acotada.nodos)
    real: dict[int, dict[str, float]] = {}
    detalle: dict[str, dict[str, Any]] = {}
    for tamano in TAMANOS:
        conteo, truncado = motivos(acotada, tamano)
        real[tamano] = _normalizar(conteo, nodos, tamano)
        detalle[str(tamano)] = {
            "posibles": math.comb(nodos, tamano) if nodos >= tamano else 0,
            "conectados": sum(conteo.values()),
            "tipos": len(conteo),
            "truncado": truncado,
        }

    inicial_est = _estructura_inicial()
    inicial = {tamano: distribucion(inicial_est, tamano) for tamano in TAMANOS}
    rng = random.Random(semilla)
    replicas_dist = [
        {tamano: distribucion(nulo(acotada, rng), tamano) for tamano in TAMANOS}
        for _ in range(replicas)
    ]

    comparacion: dict[str, Any] = {
        "inicial": {
            "nodos": len(inicial_est.nodos),
            "distancia": {
                str(tamano): round(_distancia(real[tamano], inicial[tamano]), 6)
                for tamano in TAMANOS
            },
        },
        "nulo": {
            "replicas": len(replicas_dist),
            "semilla": semilla,
            "distancia": {},
            #: Mayor |z| entre los motivos del tamaño: dice cuál se separa más
            #: del nulo, no solo cuánto se aleja la distribución en conjunto.
            "z": {},
            #: Banda leave-one-out: distancia real frente a lo que se separan
            #: las réplicas entre sí. `rango` 1 = la más extrema de las 21;
            #: `fuera_banda` cuando |z| > 2 en esa banda.
            "z_loo": {},
            "rango_loo": {},
            "fuera_banda": {},
            "motivos_separados": {},
        },
    }
    for tamano in TAMANOS:
        media = _media_distribucion(replicas_dist, tamano)
        distancia = _distancia(real[tamano], media)
        banda = _banda_loo(real[tamano], replicas_dist, tamano)
        z_max, separados = _z_motivos(real[tamano], replicas_dist, tamano)
        comparacion["nulo"]["distancia"][str(tamano)] = round(distancia, 6)
        comparacion["nulo"]["z"][str(tamano)] = None if z_max is None else round(z_max, 4)
        comparacion["nulo"]["z_loo"][str(tamano)] = banda.z
        comparacion["nulo"]["rango_loo"][str(tamano)] = banda.rango
        comparacion["nulo"]["fuera_banda"][str(tamano)] = banda.fuera_banda
        comparacion["nulo"]["motivos_separados"][str(tamano)] = separados

    for tamano in TAMANOS:
        detalle[str(tamano)]["distancia_inicial"] = comparacion["inicial"]["distancia"][str(tamano)]
        detalle[str(tamano)]["distancia_nulo"] = comparacion["nulo"]["distancia"][str(tamano)]
        detalle[str(tamano)]["z"] = comparacion["nulo"]["z"][str(tamano)]
        detalle[str(tamano)]["z_loo"] = comparacion["nulo"]["z_loo"][str(tamano)]
        detalle[str(tamano)]["rango_loo"] = comparacion["nulo"]["rango_loo"][str(tamano)]

    return {
        "tamanos": list(TAMANOS),
        "nodos": nodos,
        "nodos_totales": len(completo.nodos),
        "acotado": acotado,
        "normalizacion": (
            "subgrafos conexos inducidos por firma tipada / C(N, k); "
            "tipo = clúster del nodo y arista interna (=) o entre clústeres (x)"
        ),
        "distribucion": {
            str(tamano): {firma: round(valor, 6) for firma, valor in sorted(real[tamano].items())}
            for tamano in TAMANOS
        },
        "por_tamano": detalle,
        "comparacion": comparacion,
    }
