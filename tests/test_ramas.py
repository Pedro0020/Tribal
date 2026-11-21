"""Ramas derivadas (RAMAS-EMERGENTES, F1): clústeres, co-transmisión y familia.

La tabla `RAMAS` desapareció: una rama es un clúster que se computa al descubrir
el nodo —similitud coseno sobre el embedding de su texto entre los clústeres que
toca, con la co-transmisión como ampliación de candidatos— y la etiqueta queda
inmutable. Los tests tienen que caer al volver a una lista fija:

- `test_el_catalogo_es_el_unico_origen_de_familias` cae si alguien reintroduce
  una tabla de ramas paralela;
- `test_un_nodo_nuevo_hereda_el_cluster_mas_parecido_de_sus_padres` cae si la
  etiqueta se toma de los padres sin mirar el texto (o del modelo);
- `test_la_co_transmision_amplia_los_candidatos` cae si solo se miran los
  requisitos;
- `test_un_texto_sin_contacto_funda_su_rama` cae si no hay umbral.
"""

from __future__ import annotations

import pytest

from tribal.core.habilidades import CATALOGO
from tribal.culture import arbol as modulo_arbol
from tribal.culture import beneficios, ramas, tradiciones
from tribal.culture.arbol import Nodo
from tribal.culture.grafo import Grafo
from tribal.sim import run


def _grafo(*nodos: str) -> Grafo:
    grafo = Grafo()
    for tick, nodo_id in enumerate(nodos, start=1):
        grafo.descubrir(nodo_id, autor=1, tick=tick)
    return grafo


def test_el_catalogo_es_el_unico_origen_de_familias() -> None:
    # La tabla fija no existe; las familias salen de las etiquetas del catálogo.
    assert not hasattr(modulo_arbol, "RAMAS")
    assert set(ramas.FAMILIAS) == {nodo.rama for nodo in modulo_arbol.ARBOL.values()}


def test_nodos_semilla_son_los_del_nivel_cero() -> None:
    semilla = ramas.nodos_semilla()

    assert semilla == tuple(sorted(semilla))
    assert set(semilla) == {nodo.id for nodo in modulo_arbol.ARBOL.values() if nodo.nivel == 0}
    assert "guijarro" in semilla and "mito" not in semilla


def test_un_nodo_nuevo_hereda_el_cluster_mas_parecido_de_sus_padres() -> None:
    grafo = _grafo("guijarro", "lasca", "arte_rupestre")

    de_piedra = ramas.etiquetar(
        grafo,
        nodo_id="raedera_nueva",
        titulo="Raedera",
        contenido="La lasca ancha raspada con el filo del bifaz limpia la piel.",
        requisitos=("lasca", "arte_rupestre"),
    )
    de_pintura = ramas.etiquetar(
        grafo,
        nodo_id="pintura_nueva",
        titulo="Pintura corporal",
        contenido="Los mismos gestos pintados en el cuerpo repiten el gesto de la pared.",
        requisitos=("lasca", "arte_rupestre"),
    )

    assert de_piedra == "litica"
    assert de_pintura == "simbolico"
    assert de_piedra != de_pintura, "dos textos distintos no pueden caer en el mismo clúster"


def test_la_co_transmision_amplia_los_candidatos() -> None:
    """Un clúster con el que se comparten imitadores compite aunque no sea padre."""
    grafo = _grafo("guijarro", "gestos")
    grafo.agregar(
        Nodo(
            "canturreo",
            "canturreo",  # etiqueta derivada: no es una de las cinco del catálogo
            1,
            "Canturreo",
            "Un tarareo sin palabras que el grupo repite al trabajar la piedra.",
            requisitos=("gestos",),
            origen="interaccion",
            autor=1,
            tick=3,
        )
    )
    # El mismo conformista imita la talla y el canturreo: co-transmisión.
    for _ in range(2):
        grafo.registrar_uso("guijarro", usuario=5, es_conformista=True, tick=4)
        grafo.registrar_uso("canturreo", usuario=5, es_conformista=True, tick=4)

    etiqueta = ramas.etiquetar(
        grafo,
        nodo_id="canto_taller",
        titulo="Canto de taller",
        contenido="Un tarareo sin palabras que el grupo repite al trabajar la piedra.",
        requisitos=("guijarro", "gestos"),
    )

    assert etiqueta == "canturreo", "la co-transmisión tiene que ampliar los candidatos"


def test_un_texto_sin_contacto_funda_su_rama() -> None:
    grafo = _grafo("guijarro", "observar_rayo")

    etiqueta = ramas.etiquetar(
        grafo,
        nodo_id="motor_de_vapor",
        titulo="Motor de vapor",
        contenido="Zqxj vrom blorf gnarr wixl.",
        requisitos=("guijarro", "observar_rayo"),
    )

    assert etiqueta == "motor_de_vapor", "sin contacto con lo que toca, abre su rama"
    # El clúster fundado entra en el informe detrás de las familias del catálogo.
    grafo.agregar(
        Nodo(
            etiqueta,
            etiqueta,
            1,
            "Motor de vapor",
            "Zqxj vrom blorf gnarr wixl.",
            requisitos=("guijarro", "observar_rayo"),
            origen="llm",
            autor=1,
            tick=3,
        )
    )
    assert ramas.ramas_del_grafo(grafo) == ("litica", "fuego", "motor_de_vapor")
    assert "motor_de_vapor" not in ramas.FAMILIAS


def test_un_nodo_sin_padres_funda_su_rama() -> None:
    grafo = _grafo("guijarro")

    etiqueta = ramas.etiquetar(
        grafo,
        nodo_id="raiz_nueva",
        titulo="Raíz",
        contenido="Lo que no cuelga de nada.",
        requisitos=(),
    )

    assert etiqueta == "raiz_nueva"


def test_ramas_del_grafo_ordena_y_no_depende_del_dict() -> None:
    grafo = _grafo("guijarro", "gestos", "observar_rayo")
    grafo.agregar(
        Nodo(
            "canturreo",
            "canturreo",
            2,
            "Canturreo",
            "Un tarareo sin palabras.",
            requisitos=("gestos",),
            origen="llm",
            autor=1,
            tick=4,
        )
    )

    # Primero las familias en su orden de catálogo; después los derivados.
    assert ramas.ramas_del_grafo(grafo) == ("litica", "fuego", "lenguaje", "canturreo")


def test_familia_prefiere_la_etiqueta_propia_del_nodo() -> None:
    """`mito` es `simbolico` aunque su primer requisito sea de `lenguaje`.

    Sin mirar la etiqueta propia, el vecino más cercano por id (`proto_palabras`)
    decidía y una tradición del mito salía con el texto de lenguaje.
    """
    grafo = _grafo("gestos", "proto_palabras", "arte_rupestre", "ritual", "mito")

    assert grafo.nodos["mito"].rama == "simbolico"
    assert ramas.familia(grafo, grafo.nodos["mito"]) == "simbolico"

    for usuario in (2, 3, 4):
        grafo.registrar_uso("mito", usuario=usuario, es_conformista=True, tick=10)
    nodo = tradiciones.evaluar(grafo, tick=20)

    assert nodo is not None
    assert nodo.rama == "simbolico"
    assert nodo.titulo == tradiciones._VARIANTES["simbolico"][0][0]
    assert nodo.titulo != tradiciones._VARIANTES["lenguaje"][0][0]


def test_familia_resuelve_por_vecino_conocido() -> None:
    grafo = _grafo("guijarro", "lasca")
    grafo.agregar(
        Nodo(
            "canturreo",
            "canturreo",
            2,
            "Canturreo",
            "Un tarareo sin palabras.",
            requisitos=("lasca",),
            origen="llm",
            autor=1,
            tick=3,
        )
    )

    assert ramas.familia(grafo, grafo.nodos["canturreo"]) == "litica"


def test_familia_cae_al_prototipo_y_nunca_lanza() -> None:
    """Un clúster derivado de otro derivado no tiene familia: se resuelve por texto."""
    grafo = Grafo()
    grafo.agregar(
        Nodo(
            "raiz_rara",
            "raiz_rara",
            0,
            "Raíz rara",
            "Algo que no cuelga de ninguna familia.",
            origen="llm",
            autor=1,
            tick=1,
        )
    )
    grafo.agregar(
        Nodo(
            "derivado_dos",
            "derivado_dos",
            1,
            "Derivado dos",
            "El fuego que nace del cielo se deja ver, pero todavía no se toca.",
            requisitos=("raiz_rara",),
            origen="llm",
            autor=1,
            tick=2,
        )
    )

    familia = ramas.familia(grafo, grafo.nodos["derivado_dos"])

    assert familia in ramas.FAMILIAS
    assert familia == "fuego", "sin vecino de catálogo, decide el texto, no el id"


def test_beneficios_resuelve_la_habilidad_de_un_cluster_derivado() -> None:
    """Antes, `HABILIDAD_POR_RAMA[nodo.rama]` lanzaba `KeyError` con un clúster nuevo."""
    grafo = _grafo("guijarro", "lasca")
    grafo.agregar(
        Nodo(
            "canturreo",
            "canturreo",
            2,
            "Canturreo",
            "Un tarareo sin palabras que acompaña a la talla.",
            requisitos=("guijarro", "lasca"),
            origen="combinacion",
            autor=1,
            tick=3,
        )
    )

    perfil = beneficios.perfil_de(grafo.nodos["canturreo"], grafo)

    assert perfil is not None
    assert perfil.habilidad in CATALOGO


def test_una_tradicion_en_un_cluster_derivado_usa_su_familia() -> None:
    grafo = _grafo("guijarro", "lasca")
    grafo.agregar(
        Nodo(
            "canturreo",
            "canturreo",
            2,
            "Canturreo",
            "Un tarareo sin palabras que acompaña a la talla de la piedra.",
            requisitos=("guijarro",),
            origen="combinacion",
            autor=1,
            tick=3,
        )
    )
    for usuario in (2, 3, 4):
        grafo.registrar_uso("canturreo", usuario=usuario, es_conformista=True, tick=10)

    nodo = tradiciones.evaluar(grafo, tick=20)

    assert nodo is not None
    assert nodo.id == "tradicion_canturreo_1", "el id lleva la etiqueta derivada"
    assert nodo.rama == "canturreo"
    assert nodo.titulo == tradiciones._VARIANTES["litica"][0][0], "el texto sale de su familia"


@pytest.mark.parametrize("seed", (1, 7))
def test_misma_semilla_mismo_clustering(seed: int) -> None:
    def corrida() -> dict[str, str]:
        simulacion = run(600, seed, headless=True)
        return {nodo.id: nodo.rama for nodo in simulacion.grafo.nodos.values()}

    assert corrida() == corrida()
