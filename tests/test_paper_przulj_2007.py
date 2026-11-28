"""PAPER-014: Pržulj (2007) — graphlets tipados contra un nulo de grados.

El paper compara redes por la distribución de subgrafos pequeños (graphlets)
en vez de por una foto global. En Tribal la adaptación es explícita: los
motivos de 2-5 nodos se clasifican por el clúster de cada nodo y por si la
arista cruza clústeres, se normalizan por los subconjuntos posibles `C(N,k)` y
se comparan con el árbol inicial y con nulos que conservan tamaño, tipos y
grados.

Estos tests fijan:

- los metadatos se leen en la copia (año y DOI no están: se declaran `false`);
- misma cuenta de nodos con distinta estructura da distribución distinta;
- cambiar el tipo de un nodo o de una arista cambia el motivo;
- el nulo conserva grados y tipos, y no reproduce la estructura real;
- `report culture` publica la comparación y el veredicto vive en `vault/` y en
  el manifiesto.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from tribal.cli import main
from tribal.config import SimConfig
from tribal.culture import graphlets
from tribal.culture.arbol import ARBOL
from tribal.culture.grafo import Grafo
from tribal.sim import run as run_sim

RAIZ = Path(__file__).resolve().parents[1]


def _estructura(nodos: dict[str, str], aristas: list[tuple[str, str]]) -> graphlets.Estructura:
    return graphlets.Estructura(tuple(sorted(nodos.items())), tuple(sorted(aristas)))


def _ciclo() -> graphlets.Estructura:
    """Cuatro nodos, cuatro aristas: un único motivo conexo de tamaño 4."""
    return _estructura(
        {"a": "A", "b": "A", "c": "A", "d": "A"},
        [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a")],
    )


def _grados(est: graphlets.Estructura) -> list[tuple[int, int]]:
    return sorted(
        (
            sum(1 for origen, _ in est.aristas if origen == nodo_id),
            sum(1 for _, destino in est.aristas if destino == nodo_id),
        )
        for nodo_id, _ in est.nodos
    )


def _grafo_completo() -> Grafo:
    """El árbol del catálogo: la misma referencia que usa `graphlets.informe`."""
    grafo = Grafo(tuple(sorted(nodo.id for nodo in ARBOL.values() if nodo.nivel == 0)))
    for nodo_id in ARBOL:
        grafo.descubrir(nodo_id, autor=0, tick=0)
    return grafo


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: lo que la copia permite verificar, y lo que no."""
    lineas = (RAIZ / "docs/papers/md/przulj-2007.md").read_text(encoding="utf-8").splitlines()

    assert "Biological Network Comparison Using Graphlet Degree" in lineas[7]
    assert "Distribution" in lineas[8]
    assert "Nataša Pržulj" in lineas[9]
    # La copia es un preprint: no trae año ni DOI.
    texto = "\n".join(lineas)
    assert "2007" not in texto
    assert "10.1093/bioinformatics/btl301" not in texto

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "przulj-2007")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is False
    assert verificados["doi"] is False
    assert "L7-9" in verificados["fuente"]
    assert "veredicto_graphlets" in entrada
    assert entrada["status"] == "descargado"
    assert (RAIZ / entrada["path"]).is_file()

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-przulj-2007.md").read_text(encoding="utf-8")
    assert "Pržulj (2007)" in veredicto
    assert "graphlets" in veredicto
    assert "nulo" in veredicto


def test_misma_cuenta_de_nodos_con_distinta_estructura_da_otra_distribucion() -> None:
    """Criterio 2: crecer no es lo mismo que cambiar de forma."""
    ciclo = _ciclo()
    pares = _estructura(
        {"a": "A", "b": "A", "c": "A", "d": "A"},
        [("a", "b"), ("c", "d")],
    )

    assert len(ciclo.nodos) == len(pares.nodos) == 4
    assert graphlets.distribuciones(ciclo)[4] != graphlets.distribuciones(pares)[4]
    assert sum(graphlets.motivos(ciclo, 4)[0].values()) == 1
    assert sum(graphlets.motivos(pares, 4)[0].values()) == 0


def test_normaliza_por_los_subconjuntos_posibles() -> None:
    """Criterio 2: el denominador es `C(N,k)`, no N ni 1.

    Un camino de 4 nodos tiene 2 triples conexos de 4 posibles: 0.5. Un camino
    de 6 tiene 4 triples conexos de 20: 0.2. Con denominador N saldría 0.667 y
    con denominador 1 saldría 4.0, así que la cifra exacta mata las dos
    mutaciones.
    """
    camino4 = _estructura(
        {"a": "A", "b": "A", "c": "A", "d": "A"},
        [("a", "b"), ("b", "c"), ("c", "d")],
    )
    camino6 = _estructura(
        {"a": "A", "b": "A", "c": "A", "d": "A", "e": "A", "f": "A"},
        [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "f")],
    )

    assert sum(graphlets.distribucion(camino4, 3).values()) == pytest.approx(0.5)
    assert sum(graphlets.distribucion(camino6, 3).values()) == pytest.approx(0.2)


def test_aba_y_abc_no_son_el_mismo_motivo() -> None:
    """Criterio 2: ignorar el tipo de nodo colapsaría estos dos caminos."""
    aba = _estructura(
        {"a": "A", "b": "B", "c": "A"},
        [("a", "b"), ("b", "c")],
    )
    abc = _estructura(
        {"a": "A", "b": "B", "c": "C"},
        [("a", "b"), ("b", "c")],
    )

    firmas_aba = set(graphlets.motivos(aba, 3)[0])
    firmas_abc = set(graphlets.motivos(abc, 3)[0])
    assert firmas_aba != firmas_abc
    assert "A|A|B" in next(iter(firmas_aba))
    assert "A|B|C" in next(iter(firmas_abc))


def test_el_tipo_de_nodo_y_de_arista_cambia_el_motivo() -> None:
    """Criterio 2: el clúster del nodo y la arista entre clústeres importan."""
    camino_interno = _estructura(
        {"a": "A", "b": "A", "c": "A"},
        [("a", "b"), ("b", "c")],
    )
    camino_cruzado = _estructura(
        {"a": "A", "b": "B", "c": "A"},
        [("a", "b"), ("b", "c")],
    )

    internos, _ = graphlets.motivos(camino_interno, 3)
    cruzados, _ = graphlets.motivos(camino_cruzado, 3)
    assert len(internos) == 1
    assert len(cruzados) == 1
    # Misma forma (camino de tres), distinta composición de tipos.
    assert next(iter(internos)) != next(iter(cruzados))
    assert "x" not in next(iter(internos)).split(":")[1]
    assert "x" in next(iter(cruzados)).split(":")[1]


def test_el_nulo_conserva_tamano_tipos_y_grados() -> None:
    """Criterio 3: el nulo descuenta el tamaño, no lo cambia."""
    real = _ciclo()
    replica = graphlets.nulo(real, random.Random(7))

    assert replica.nodos == real.nodos
    assert len(replica.aristas) == len(real.aristas)
    assert _grados(replica) == _grados(real)


def test_el_nulo_no_reproduce_la_estructura_real() -> None:
    """Criterio 3: la forma real se separa del nulo que conserva sus grados."""
    real = _ciclo()
    rng = random.Random(graphlets.SEMILLA_NULO)
    replicas = [graphlets.nulo(real, rng) for _ in range(graphlets.REPLICAS_NULO)]
    real_dist = graphlets.distribuciones(real)
    replicas_dist = [graphlets.distribuciones(replica) for replica in replicas]

    # El nulo puede acertar en alguna réplica; lo que no puede es reproducir la
    # media de la distribución real, porque el ciclo de 4 no es la única forma
    # con esos grados.
    for tamano in (3, 4):
        media = graphlets._media_distribucion(replicas_dist, tamano)
        assert graphlets._distancia(real_dist[tamano], media) > 0.0
        assert any(replica[tamano] != real_dist[tamano] for replica in replicas_dist)


def test_compara_con_el_arbol_inicial_y_publica_el_nulo() -> None:
    """Criterio 3: la referencia inicial es el catálogo, y el nulo lleva semilla."""
    datos = graphlets.informe(_grafo_completo(), replicas=5)

    assert datos["nodos"] == datos["nodos_totales"] == 23
    assert datos["acotado"] is False
    assert datos["comparacion"]["inicial"]["nodos"] == 23
    # El grafo ES el árbol inicial: la distancia al catálogo es cero.
    assert set(datos["comparacion"]["inicial"]["distancia"].values()) == {0.0}
    assert datos["comparacion"]["nulo"]["replicas"] == 5
    assert datos["comparacion"]["nulo"]["semilla"] == graphlets.SEMILLA_NULO
    assert set(datos["comparacion"]["nulo"]["distancia"]) == {"2", "3", "4", "5"}
    assert set(datos["comparacion"]["nulo"]["z"]) == {"2", "3", "4", "5"}
    assert set(datos["comparacion"]["nulo"]["z_loo"]) == {"2", "3", "4", "5"}


def test_las_cifras_publicadas_se_reproducen_y_la_banda_loo_decide() -> None:
    """Criterio 3: la corrida exacta del informe y la lectura leave-one-out.

    Los números quedan fijados aquí porque son los que publican el vault, el
    manifiesto y el README. La banda LOO compara cada grafo con la media de los
    otros 20; `rango` 1 es el más extremo de los 21.
    """
    config = SimConfig(seed=42, crisis=True)
    sim = run_sim(1200, 42, headless=True, individuos=config.individuos, config=config)
    datos = graphlets.informe(sim.grafo)

    assert datos["nodos"] == 33
    assert {clave: valor["conectados"] for clave, valor in datos["por_tamano"].items()} == {
        "2": 35,
        "3": 50,
        "4": 77,
        "5": 110,
    }
    assert datos["comparacion"]["nulo"]["distancia"] == {
        "2": 0.082576,
        "3": 0.014819,
        "4": 0.003793,
        "5": 0.001109,
    }
    assert datos["comparacion"]["nulo"]["z"] == {
        "2": 5.2389,
        "3": 36.4771,
        "4": 27.3005,
        "5": 27.3005,
    }
    assert datos["comparacion"]["nulo"]["z_loo"] == {
        "2": 9.05,
        "3": 6.7071,
        "4": 3.0131,
        "5": -0.6484,
    }
    # El nulo no conserva la proporción interna/cruzada: se declara como límite.
    assert datos["comparacion"]["nulo"]["rango_loo"]["4"] == 2
    assert datos["comparacion"]["nulo"]["fuera_banda"] == {
        "2": True,
        "3": True,
        "4": True,
        "5": False,
    }


def test_report_culture_publica_los_graphlets(capsys: pytest.CaptureFixture[str]) -> None:
    """Criterio 3: el informe de cultura enseña la comparación, no solo el grafo."""
    assert main(["report", "culture", "--json", "--ticks", "120"]) == 0
    datos = json.loads(capsys.readouterr().out)

    graphlets_json = datos["graphlets"]
    assert set(graphlets_json) == {
        "tamanos",
        "nodos",
        "nodos_totales",
        "acotado",
        "normalizacion",
        "distribucion",
        "por_tamano",
        "comparacion",
    }
    assert graphlets_json["tamanos"] == [2, 3, 4, 5]
    assert "C(N, k)" in graphlets_json["normalizacion"]
    assert graphlets_json["comparacion"]["nulo"]["replicas"] == graphlets.REPLICAS_NULO

    assert main(["report", "culture", "--ticks", "120"]) == 0
    texto = capsys.readouterr().out
    assert "graphlets  nodos" in texto
