"""Fidelidad de transmisión y genealogía (PAPER-001, Lewis & Laland, 2012).

El paper separa la **enseñanza** de la **imitación** y mide la pérdida de rasgos
por evento: en su modelo la tasa de pérdida explica el 75 % de la varianza de la
cultura acumulada y la invención apenas pesa frente a la combinación. Los tests
discriminan qué parte de esa lectura está en el motor:

- `test_el_registro_separa_canales_y_mide_la_perdida`: un contador agregado no
  distingue los canales ni mide la pérdida;
- `test_el_registro_sobrevive_a_serializar`: la fidelidad viaja con la partida;
- `test_las_tres_vias_creativas_salen_de_la_forma_del_nacimiento`: invención,
  modificación y combinación no son una etiqueta suelta;
- `test_la_genealogia_guarda_los_padres_de_cada_combinacion`: el cruce conserva
  de qué nodos nace;
- `test_la_perdida_y_la_supervivencia_estan_ancladas_a_la_semilla`: misma
  semilla, mismos números, no solo «hay contadores»;
- `test_la_genealogia_de_una_combinacion_sobrevive_a_reanudar`: los padres
  siguen ahí tras guardar y reanudar.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import pytest

from tribal.config import SimConfig
from tribal.core import acciones
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.culture import transmision
from tribal.culture.arbol import ARBOL, clase_creativa
from tribal.culture.combinaciones import COMBINACIONES
from tribal.culture.grafo import Grafo
from tribal.sim import run


def _individuo(
    id_: int,
    *,
    x: float = 2.0,
    genoma: Genoma | None = None,
    habilidades: Habilidades | None = None,
) -> Individuo:
    return Individuo(
        id=id_,
        sexo="m" if id_ % 2 else "f",
        genoma=genoma or Genoma(),
        necesidades=Necesidades(energia=10.0),
        x=x,
        y=2.0,
        edad=300,
        habilidades=habilidades or Habilidades(),
    )


def _mundo(individuos: list[Individuo], seed: int) -> Mundo:
    tiles = [[TipoTile.HIERBA for _ in range(12)] for _ in range(12)]
    return Mundo(
        ancho=12,
        alto=12,
        tiles=tiles,
        recursos=[],
        individuos=individuos,
        azar=random.Random(seed),
    )


def test_el_registro_separa_canales_y_mide_la_perdida() -> None:
    registro = transmision.Registro()
    registro.anotar("ensenanza", "cazar", 1, 2, "integro", tick=10)
    registro.anotar("ensenanza", "cazar", 1, 3, "integro", tick=11)
    registro.anotar("ensenanza", "cazar", 1, 4, "perdido", tick=12)
    registro.anotar("imitacion", "cazar", 1, 5, "degradado", tick=13)
    registro.anotar("imitacion", "cazar", 1, 6, "perdido", tick=14)

    assert registro.eventos("ensenanza") == 3
    assert registro.fidelidad("ensenanza") == pytest.approx(2 / 3)
    assert registro.perdida("ensenanza") == pytest.approx(1 / 3)
    assert registro.eventos("imitacion") == 2
    assert registro.fidelidad("imitacion") == 0.0
    assert registro.perdida("imitacion") == pytest.approx(0.5)

    datos = registro.a_json()
    assert datos["por_rasgo"]["cazar"] == {"integro": 2, "degradado": 1, "perdido": 2}
    assert datos["canales"]["ensenanza"]["eventos"] == 3
    assert datos["canales"]["imitacion"]["eventos"] == 2
    assert [evento["resultado"] for evento in datos["ultimos"]] == [
        "integro",
        "integro",
        "perdido",
        "degradado",
        "perdido",
    ]


def test_el_registro_sobrevive_a_serializar() -> None:
    registro = transmision.Registro()
    registro.anotar("ensenanza", "fuego", 3, 4, "integro", tick=20)
    registro.anotar("imitacion", "fuego", 3, 5, "perdido", tick=21)

    copia = transmision.Registro.desde_contadores(registro.a_contadores())

    assert copia.a_json() == registro.a_json()
    # Una partida anterior al bloque no trae la clave: arranca vacía, no falla.
    vacio = transmision.Registro.desde_contadores(None).a_json()
    assert vacio["canales"]["ensenanza"]["eventos"] == 0
    assert vacio["ultimos"] == []


def test_ensenar_sin_lenguaje_deja_la_perdida_anotada() -> None:
    """El canal existe y el procedimiento no pasó: es una pérdida, no un no-evento."""
    maestro = _individuo(1, habilidades=Habilidades({"recolectar", "cazar"}))
    aprendiz = _individuo(2, habilidades=Habilidades({"recolectar"}))
    mundo = _mundo([maestro, aprendiz], seed=1)
    registro = transmision.Registro()

    assert acciones.ensenar(maestro, mundo, aprendiz, lenguaje=False, anotar=registro) is False

    assert not aprendiz.habilidades.sabe("cazar")
    assert registro.eventos("ensenanza") == 1
    assert registro.cuenta["ensenanza"] == {"integro": 0, "degradado": 0, "perdido": 1}
    assert registro.a_json()["ultimos"] == [
        {
            "tick": mundo.tick,
            "canal": "ensenanza",
            "rasgo": "cazar",
            "emisor": 1,
            "receptor": 2,
            "resultado": "perdido",
        }
    ]


def test_la_imitacion_que_no_prende_deja_la_perdida_anotada() -> None:
    """La copia pasiva fallida también cuenta: solo los éxitos esconde la pérdida."""
    modelo = _individuo(1, habilidades=Habilidades({"recolectar", "cazar"}))
    # A 2 tiles justo del modelo: probabilidad 0.4 * 1.0 * 0.5 = 0.2. La primera
    # tirada de `random.Random(0)` es 0.844, así que la copia no prende.
    observador = _individuo(
        2,
        x=4.0,
        genoma=Genoma(inteligencia=1.0),
        habilidades=Habilidades({"recolectar"}),
    )
    mundo = _mundo([modelo, observador], seed=0)
    registro = transmision.Registro()

    acciones._imitar(modelo, "cazar", mundo, registro)

    assert not observador.habilidades.sabe("cazar")
    assert registro.eventos("imitacion") == 1
    assert registro.cuenta["imitacion"] == {"integro": 0, "degradado": 0, "perdido": 1}


def test_las_tres_vias_creativas_salen_de_la_forma_del_nacimiento() -> None:
    # Sin padres el rasgo se inventa; con uno se refina; con dos o más se combina.
    assert clase_creativa(ARBOL["guijarro"]) == "invencion"
    assert clase_creativa(ARBOL["lasca"]) == "modificacion"
    assert clase_creativa(COMBINACIONES["raedera"]) == "combinacion"


def test_la_genealogia_guarda_los_padres_de_cada_combinacion() -> None:
    grafo = Grafo()
    grafo.descubrir("guijarro", autor=1, tick=1)
    grafo.descubrir("lasca", autor=1, tick=2)
    grafo.descubrir("bifaz", autor=1, tick=3)
    grafo.descubrir("raedera", autor=2, tick=4)

    genealogia = grafo.genealogia()
    filas = {fila["id"]: fila for fila in genealogia["combinaciones"]}

    assert filas["raedera"]["padres"] == ["lasca", "bifaz"]
    assert filas["raedera"]["tick"] == 4
    assert genealogia["clases"] == {"invencion": 1, "modificacion": 2, "combinacion": 1}
    # El nodo ya nacía con sus requisitos; lo nuevo es publicarlos como linaje.
    assert grafo.nodos["raedera"].requisitos == ("lasca", "bifaz")


def _correr(seed: int, ticks: int = 900) -> dict[str, Any]:
    return run(ticks, seed, headless=True, config=SimConfig(seed=seed, crisis=True)).resumen()


def test_la_perdida_y_la_supervivencia_estan_ancladas_a_la_semilla() -> None:
    primera = _correr(1)
    segunda = _correr(1)

    assert primera["transmision"] == segunda["transmision"]
    canales = primera["transmision"]["canales"]
    # Cifras ancladas: la misma semilla da los mismos eventos, la misma
    # pérdida y la misma degradación. Si el canal cambia, este test lo dice.
    # Actualizadas en PAPER-007: la copia por mayoría (Morgan et al., 2022)
    # cambia a quién enseña y en qué orden; el canal no cambia.
    assert canales["ensenanza"] == {
        "integro": 3,
        "degradado": 0,
        "perdido": 5,
        "eventos": 8,
        "fidelidad": 0.375,
        "perdida": 0.625,
    }
    assert canales["imitacion"]["degradado"] > 0
    assert canales["imitacion"]["fidelidad"] < 1.0
    # La pérdida no es un agregado: se señala el rasgo concreto que no llegó.
    assert primera["transmision"]["por_rasgo"]["fabricar"] == {
        "integro": 3,
        "degradado": 0,
        "perdido": 5,
    }
    # La combinación que sobrevive es distinguible de una invención o un
    # refinamiento, y conserva a sus padres.
    genealogia = primera["transmision"]["genealogia"]
    assert genealogia["clases"]["combinacion"] > 0
    assert genealogia["clases"]["modificacion"] > 0
    assert all(len(fila["padres"]) >= 2 for fila in genealogia["combinaciones"])


def test_la_genealogia_de_una_combinacion_sobrevive_a_reanudar(tmp_path: Path) -> None:
    db = tmp_path / "world.db"
    inicial = run(
        600,
        1,
        headless=True,
        config=SimConfig(seed=1, crisis=True),
        db=db,
    )
    nacidas = {
        fila["id"]: fila for fila in inicial.resumen()["transmision"]["genealogia"]["combinaciones"]
    }
    assert nacidas, "sin combinaciones no habría linaje que conservar"

    reanudada = run(300, 1, headless=True, db=db, resume=True)
    despues = reanudada.resumen()["transmision"]["genealogia"]["combinaciones"]

    for nodo_id, fila in nacidas.items():
        # Los padres son `requisitos`, que viajan en la tabla `nodos`: el linaje
        # se conserva aunque el nodo se haya apagado después.
        assert list(reanudada.grafo.nodos[nodo_id].requisitos) == fila["padres"]
    # La combinación que sigue activa aparece en la genealogía reanudada con los
    # mismos padres: la supervivencia es medible, no una promesa.
    vivas = {fila["id"]: fila for fila in despues}
    supervivientes = set(vivas) & set(nacidas)
    assert supervivientes
    assert all(vivas[nodo_id]["padres"] == nacidas[nodo_id]["padres"] for nodo_id in supervivientes)
