"""SOCIAL-2: necesidad social, prestigio propio e imitación con elección.

La necesidad social vive en `Necesidades` y cambia la conducta (buscar al
grupo). El prestigio es un estado propio —no la saliencia— que sube enseñando o
cuidando y decae por tick; con dos practicantes visibles de una habilidad, el
observador copia al de más prestigio. Nada de esto toca la invariante de crisis
de `test_divergencia`, que se ejecuta aparte.
"""

from __future__ import annotations

import random
from pathlib import Path

import pytest

from tribal.agents import instinto, prestigio
from tribal.core import acciones
from tribal.core.acciones import Accion
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.culture import transmision
from tribal.culture.grafo import Grafo
from tribal.sim import SimConfig, Simulacion


def _individuo(
    id_: int,
    *,
    x: float = 2.0,
    y: float = 2.0,
    energia: float = 100.0,
    sed: float = 0.0,
    social: float = 0.0,
    habilidades: Habilidades | None = None,
    edad: int = 400,
) -> Individuo:
    return Individuo(
        id=id_,
        sexo="m",
        genoma=Genoma(),
        necesidades=Necesidades(energia=energia, sed=sed, social=social),
        x=x,
        y=y,
        edad=edad,
        habilidades=habilidades or Habilidades({"recolectar"}),
    )


def _mundo(individuos: list[Individuo], seed: int = 1) -> Mundo:
    tiles = [[TipoTile.HIERBA for _ in range(12)] for _ in range(12)]
    return Mundo(
        ancho=12,
        alto=12,
        tiles=tiles,
        recursos=[],
        individuos=individuos,
        azar=random.Random(seed),
    )


def _simulacion(individuos: list[Individuo], seed: int = 1) -> Simulacion:
    return Simulacion(
        _mundo(individuos, seed=seed),
        SimConfig(seed=seed, individuos=len(individuos), depredadores=0),
    )


def test_la_necesidad_social_se_sacia_solo_con_un_congenere_cerca() -> None:
    cerca = _individuo(1, x=2.0, y=2.0, social=50.0)
    vecino = _individuo(2, x=2.5, y=2.0, social=50.0)
    lejos = _individuo(3, x=10.0, y=10.0, social=50.0)
    simulacion = _simulacion([cerca, vecino, lejos])

    simulacion._saciar_social()

    assert cerca.necesidades.social == 0.0
    assert lejos.necesidades.social == 50.0


def test_la_carencia_social_cambia_la_conducta_hacia_el_grupo() -> None:
    solo = _individuo(1, x=2.0, y=2.0, social=100.0)
    vecino = _individuo(2, x=8.0, y=2.0)
    mundo = _mundo([solo, vecino])

    con_carencia = instinto.elegir_con_grupo(solo, mundo)
    assert con_carencia == Accion("moverse", destino=(8.0, 2.0))

    # Apagada (default), la carencia no cambia la política: deambula.
    apagada = instinto.elegir(solo, mundo)
    assert apagada.destino != (8.0, 2.0)

    saciado = _individuo(1, x=2.0, y=2.0, social=0.0)
    mundo = _mundo([saciado, vecino])
    sin_carencia = instinto.elegir_con_grupo(saciado, mundo)
    assert sin_carencia.nombre == "moverse"
    assert sin_carencia.destino != (8.0, 2.0)


def test_el_prestigio_sube_por_ensenar_o_cuidar_y_decae() -> None:
    maestro = _individuo(1)
    aprendiz = _individuo(2, habilidades=Habilidades({"recolectar", "fabricar"}))
    mundo = _mundo([maestro, aprendiz])
    maestro.habilidades = Habilidades({"recolectar", "fabricar"})
    aprendiz.habilidades = Habilidades({"recolectar"})

    assert acciones.candidato_a_ensenar(maestro, mundo) is aprendiz
    prestigio.subir(maestro, "ensenanza")
    assert maestro.prestigio == pytest.approx(0.5)

    antes = maestro.prestigio
    prestigio.decaer(maestro)
    assert maestro.prestigio == pytest.approx(antes * 0.999)
    assert maestro.saliencia == 0.0

    cuidador = _individuo(3)
    prestigio.subir(cuidador, "rescate")
    assert cuidador.prestigio == pytest.approx(0.3)


def test_el_prestigio_no_es_la_saliencia_al_elegir_modelo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """El más saliente pero con poco prestigio no gana la elección."""
    observador = _individuo(1, x=2.0, y=2.0)
    saliente = _individuo(2, x=2.4, y=2.0, habilidades=Habilidades({"recolectar", "cazar"}))
    prestigioso = _individuo(3, x=3.5, y=2.0, habilidades=Habilidades({"recolectar", "cazar"}))
    saliente.saliencia = 10.0
    saliente.prestigio = 0.1
    prestigioso.prestigio = 5.0
    mundo = _mundo([observador, saliente, prestigioso])
    registro = transmision.Registro()
    monkeypatch.setattr(acciones, "PROB_IMITACION", 10.0)

    acciones._imitar(saliente, "cazar", mundo, registro)

    assert registro.imitaciones_con_eleccion == 1
    assert registro.imitaciones_por_prestigio == 1
    assert registro.recientes()[-1].emisor == prestigioso.id
    assert "cazar" in observador.habilidades.conocidas


def test_con_un_solo_practicante_visible_no_hay_eleccion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observador = _individuo(1, x=2.0, y=2.0)
    modelo = _individuo(2, x=2.4, y=2.0, habilidades=Habilidades({"recolectar", "cazar"}))
    lejano = _individuo(3, x=10.0, y=10.0, habilidades=Habilidades({"recolectar", "cazar"}))
    mundo = _mundo([observador, modelo, lejano])
    registro = transmision.Registro()
    monkeypatch.setattr(acciones, "PROB_IMITACION", 10.0)

    acciones._imitar(modelo, "cazar", mundo, registro)

    assert registro.imitaciones_con_eleccion == 0
    assert registro.imitaciones_por_prestigio == 0
    assert registro.recientes()[-1].emisor == modelo.id
    assert "cazar" in observador.habilidades.conocidas


def test_practicar_elige_al_practicante_de_mas_prestigio() -> None:
    """El canal de nodos elige y cuenta con la misma regla que `_imitar`."""
    imitador = _individuo(1, x=2.0, y=2.0)
    imitador.genoma = Genoma(divergencia=0.0)  # conformista
    bajo = _individuo(2, x=2.4, y=2.0)
    alto = _individuo(3, x=3.0, y=2.0)
    bajo.prestigio = 0.1
    alto.prestigio = 5.0
    simulacion = _simulacion([imitador, bajo, alto])
    simulacion.grafo.descubrir("guijarro", autor=9, tick=0)

    simulacion._practicar(imitador, "tallar", descubrir=False)

    assert simulacion.transmision.imitaciones_con_eleccion == 1
    assert simulacion.transmision.imitaciones_por_prestigio == 1
    assert simulacion.transmision.recientes()[-1].emisor == alto.id


def test_practicar_con_un_solo_practicante_visible_no_hay_eleccion() -> None:
    imitador = _individuo(1, x=2.0, y=2.0)
    imitador.genoma = Genoma(divergencia=0.0)  # conformista
    unico = _individuo(2, x=2.4, y=2.0)
    unico.prestigio = 5.0
    simulacion = _simulacion([imitador, unico])
    simulacion.grafo.descubrir("guijarro", autor=9, tick=0)

    simulacion._practicar(imitador, "tallar", descubrir=False)

    assert simulacion.transmision.imitaciones_con_eleccion == 0
    assert simulacion.transmision.imitaciones_por_prestigio == 0
    assert simulacion.transmision.recientes()[-1].emisor == 9


def test_el_prestigio_y_la_carencia_social_sobreviven_a_guardar(tmp_path: Path) -> None:
    mundo = _mundo([_individuo(1, social=37.5)])
    simulacion = Simulacion(
        mundo,
        SimConfig(seed=0, individuos=1, depredadores=0),
        db=tmp_path / "world.db",
    )
    simulacion.mundo.individuos[0].prestigio = 2.5
    simulacion.cerrar()

    reanudada = Simulacion.reanudar(tmp_path / "world.db")
    try:
        individuo = reanudada.mundo.individuos[0]
        assert individuo.prestigio == pytest.approx(2.5)
        assert individuo.necesidades.social == pytest.approx(37.5)
    finally:
        reanudada.cerrar()


def test_la_muerte_del_ultimo_portador_apaga_el_nodo_con_su_motivo() -> None:
    grafo = Grafo()
    grafo.descubrir("guijarro", autor=1, tick=0)
    grafo.descubrir("lasca", autor=1, tick=1)
    grafo.descubrir("bifaz", autor=1, tick=2)
    grafo.descubrir("raedera", autor=1, tick=3)
    portador = _individuo(1, habilidades=Habilidades({"recolectar", "fabricar"}))
    mundo = _mundo([portador])
    desde: dict[str, int] = {}

    assert transmision.portadores(mundo, "raedera") == 1
    muere = 10
    mundo.individuos = []  # el último portador muere
    assert transmision.sostener(grafo, mundo, desde, tick=muere) == []
    assert (
        transmision.sostener(grafo, mundo, desde, tick=muere + transmision.TICKS_SIN_PORTADOR - 1)
        == []
    )

    apagados = transmision.sostener(
        grafo, mundo, desde, tick=muere + transmision.TICKS_SIN_PORTADOR
    )
    assert ("raedera", muere + transmision.TICKS_SIN_PORTADOR) in apagados
    nodo = grafo.nodos["raedera"]
    assert nodo.estado == "apagado"
    assert nodo.motivo_apagado == "sin portadores"
