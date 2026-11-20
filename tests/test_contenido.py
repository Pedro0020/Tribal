"""Contenido simbólico (E3): el mito y el rito los cuenta el modelo.

El árbol trae una descripción de cada nodo; el relato del mito lo pone el
modelo y el motor lo valida y lo escribe en el `Nodo`. Criterios de CONTENIDO:
el texto queda en el grafo y es recuperable, y dos partidas con historia
distinta acaban con relatos distintos porque el prompt lleva lo que ocurrió,
no una plantilla ni azar.
"""

from __future__ import annotations

import json
import random
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tribal.config import SimConfig
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.culture import relato
from tribal.culture.arbol import ARBOL
from tribal.culture.grafo import Grafo
from tribal.llm.cliente import ClienteLLM, backend_falso
from tribal.llm.cola import ColaLLM, PeticionRelato
from tribal.sim import Simulacion
from tribal.store.repositorio import Repositorio

#: Lo que hay que tener activo para que `pintar` descubra el mito.
ANTES_DEL_MITO = ("gestos", "proto_palabras", "arte_rupestre", "ritual")


def _mundo(*individuos: Individuo, seed: int = 0) -> Mundo:
    """Seis por seis de hierba, sin recursos: un mundo mínimo para un tick."""
    tiles = [[TipoTile.HIERBA for _ in range(6)] for _ in range(6)]
    return Mundo(
        ancho=6,
        alto=6,
        tiles=tiles,
        recursos=[],
        individuos=list(individuos),
        azar=random.Random(seed),
    )


def _individuo(id_: int, x: float = 1.0) -> Individuo:
    return Individuo(
        id=id_,
        sexo="m",
        genoma=Genoma(divergencia=0.5),
        necesidades=Necesidades(energia=100.0, sed=0.0, salud=100.0),
        x=x,
        y=1.0,
        habilidades=Habilidades.iniciales(),
    )


def _ollama(contenido: object) -> tuple[int, bytes]:
    sobre = {"message": {"role": "assistant", "content": json.dumps(contenido)}}
    return 200, json.dumps(sobre).encode()


def _grabada(*respuestas: Any) -> tuple[ColaLLM, list[dict[str, Any]]]:
    """Cola síncrona que guarda los cuerpos enviados al transporte."""
    cuerpos: list[dict[str, Any]] = []
    falso = backend_falso(respuestas)

    def transporte(
        metodo: str,
        url: str,
        cuerpo: dict[str, Any] | None,
        timeout: float,
    ) -> tuple[int, bytes]:
        if cuerpo is not None:
            cuerpos.append(cuerpo)
        return falso(metodo, url, cuerpo, timeout)

    return ColaLLM(ClienteLLM(transporte=transporte), sincrona=True), cuerpos


def _pintar(simulacion: Simulacion, individuo: Individuo, tick: int = 1) -> None:
    """La práctica simbólica: descubre el siguiente escalón y pide su relato."""
    simulacion.mundo.tick = tick
    assert simulacion._practicar(individuo, "pintar", descubrir=True)
    simulacion._drenar()


def _mito_con(*respuestas: Any) -> tuple[Simulacion, list[dict[str, Any]]]:
    """Un individuo con la rama `simbolico` a un paso del mito."""
    individuo = _individuo(1)
    cola, cuerpos = _grabada(*respuestas)
    simulacion = Simulacion(
        _mundo(individuo),
        SimConfig(seed=0, individuos=1, depredadores=0),
        cola=cola,
    )
    for nodo in ANTES_DEL_MITO:
        simulacion.grafo.descubrir(nodo, autor=individuo.id, tick=0)
    return simulacion, cuerpos


def test_el_mito_queda_en_el_grafo_con_el_texto_del_modelo() -> None:
    """Criterio 1: el relato del LLM acaba en el nodo, no la descripción del árbol."""
    texto = "Cuando el fuego se apagó, la banda pintó sus manos y contó el primer rito."
    simulacion, _ = _mito_con(_ollama({"texto": texto}))

    _pintar(simulacion, simulacion.mundo.individuos[0])

    nodo = simulacion.grafo.nodos["mito"]
    assert (nodo.contenido, nodo.estado, nodo.origen) == (texto, "activo", "arbol")
    assert nodo.contenido != ARBOL["mito"].contenido
    # El nacimiento no se reescribe al anotar el contenido.
    assert (nodo.autor, nodo.tick, nodo.requisitos) == (1, 1, ARBOL["mito"].requisitos)


def test_el_mito_del_modelo_es_recuperable_en_la_memoria_y_en_sqlite(tmp_path: Path) -> None:
    """Criterio 1: el texto sale de la memoria de la tribu y del volcado."""
    texto = "El grupo entierra a sus muertos mirando al río desde que el viejo se fue."
    simulacion, _ = _mito_con(_ollama({"texto": texto}))
    _pintar(simulacion, simulacion.mundo.individuos[0])

    indice = simulacion.recuerdos
    assert indice is not None
    recuperados = indice.recuperar("muertos rio viejo", 2, k=5)
    relatos = [recuerdo for recuerdo in recuperados if recuerdo.id == "relato_mito"]
    assert [(recuerdo.texto, recuerdo.tipo) for recuerdo in relatos] == [(texto, "relato")]
    assert relatos[0].individuo_id is None  # memoria tribal: lo sabe cualquiera

    # El volcado guarda el `contenido` del nodo: reanudar no lo pierde.
    simulacion._repositorio = Repositorio(tmp_path / "partida.db")
    simulacion._guardar()
    estado = Repositorio(tmp_path / "partida.db").cargar()
    assert estado.grafo.nodos["mito"].contenido == texto


def test_el_rito_tambien_se_cuenta_con_texto_del_modelo() -> None:
    """Criterio 1 por el otro nodo simbólico: el rito nace con su relato."""
    texto = "Los mismos gestos, en el mismo orden, repetidos cada luna nueva."
    individuo = _individuo(1)
    cola, _ = _grabada(_ollama({"texto": texto}))
    simulacion = Simulacion(
        _mundo(individuo),
        SimConfig(seed=0, individuos=1, depredadores=0),
        cola=cola,
    )
    simulacion.grafo.descubrir("arte_rupestre", autor=individuo.id, tick=0)
    # El hito del primer rito ya está contado: aquí solo se pide el relato.
    simulacion._hitos_vistos = {"primer_rito"}

    _pintar(simulacion, individuo)

    assert simulacion.grafo.nodos["ritual"].contenido == texto
    assert simulacion.relatos_llm == {"solicitados": 1, "aplicados": 1, "rechazados": 0}


def test_dos_partidas_con_historia_distinta_escriben_relatos_distintos() -> None:
    """Criterio 2: el relato no es una plantilla; sale del prompt con la historia."""
    prompts: list[str] = []

    def transporte_que_lee(
        _metodo: str, _url: str, cuerpo: dict[str, Any] | None, _timeout: float
    ) -> tuple[int, bytes]:
        assert cuerpo is not None
        prompt = cuerpo["messages"][-1]["content"]
        prompts.append(prompt)
        estado = json.loads(prompt.split("Estado: ", 1)[1].split("\n")[0])
        return _ollama(
            {
                "texto": f"Tras {', '.join(estado['hitos'])} y con {estado['poblacion']} "
                f"vivos nació el {estado['nodo']['id']}."
            }
        )

    def partida(*, hitos: tuple[str, ...], poblacion: int) -> str:
        individuos = [_individuo(numero) for numero in range(1, poblacion + 1)]
        cola = ColaLLM(ClienteLLM(transporte=transporte_que_lee), sincrona=True)
        simulacion = Simulacion(
            _mundo(*individuos),
            SimConfig(seed=0, individuos=poblacion, depredadores=0),
            cola=cola,
        )
        simulacion._hitos_vistos = set(hitos)
        for nodo in ANTES_DEL_MITO:
            simulacion.grafo.descubrir(nodo, autor=1, tick=0)
        _pintar(simulacion, individuos[0])
        return simulacion.grafo.nodos["mito"].contenido

    primero = partida(hitos=("primer_fuego",), poblacion=2)
    segundo = partida(hitos=("primera_palabra", "primera_tradicion"), poblacion=3)

    assert prompts[0] != prompts[1]  # el prompt lleva lo que ocurrió, no una plantilla
    assert primero != segundo
    assert "primer_fuego" in primero
    assert "primera_tradicion" in segundo


def test_un_texto_vacio_no_toca_el_nodo() -> None:
    simulacion, _ = _mito_con(_ollama({"texto": "   "}))

    _pintar(simulacion, simulacion.mundo.individuos[0])

    assert simulacion.grafo.nodos["mito"].contenido == ARBOL["mito"].contenido


def test_el_relato_no_se_escribe_dos_veces() -> None:
    """Un segundo texto no reescribe el mito: el que queda es el primero."""
    simulacion, _ = _mito_con(_ollama({"texto": "el primer relato"}))

    _pintar(simulacion, simulacion.mundo.individuos[0])
    with pytest.raises(relato.RelatoInvalido):
        relato.validar(simulacion.grafo, "mito", "el segundo relato")

    assert simulacion.grafo.nodos["mito"].contenido == "el primer relato"


def test_solo_los_nodos_simbolicos_admiten_relato() -> None:
    grafo = Grafo()
    grafo.descubrir("guijarro", autor=1, tick=1)

    with pytest.raises(relato.RelatoInvalido):
        relato.validar(grafo, "guijarro", "un relato cualquiera")
    assert grafo.nodos["guijarro"].contenido == ARBOL["guijarro"].contenido


def test_el_relato_se_recorta_al_tope_y_respeta_el_texto_del_modelo() -> None:
    grafo = Grafo()
    grafo.descubrir("arte_rupestre", autor=1, tick=1)
    grafo.descubrir("ritual", autor=1, tick=1)

    nodo = relato.validar(grafo, "ritual", "  el  mismo\tgesto  " + "x" * relato.MAX_TEXTO)

    assert nodo.contenido.startswith("el mismo gesto x")
    assert len(nodo.contenido) == relato.MAX_TEXTO


def test_sin_llm_el_mito_se_queda_con_la_descripcion_del_arbol() -> None:
    individuos = [_individuo(1)]
    simulacion = Simulacion(
        _mundo(*individuos),
        SimConfig(seed=0, individuos=1, depredadores=0),
    )
    for nodo in ANTES_DEL_MITO:
        simulacion.grafo.descubrir(nodo, autor=1, tick=0)

    _pintar(simulacion, individuos[0])

    assert simulacion.grafo.nodos["mito"].contenido == ARBOL["mito"].contenido


def test_el_relato_del_hilo_se_entrega_al_drenar_sin_caducar() -> None:
    """El relato no decide nada: llega tarde y sigue describiendo el nodo."""
    cola = ColaLLM(ClienteLLM(transporte=backend_falso([_ollama({"texto": "el fuego"})])))
    peticion = PeticionRelato(
        id=1, tick=1, individuo_id=1, nodo_id="mito", contexto={"nodo": "mito"}
    )
    assert cola.solicitar_relato(peticion)
    _esperar(lambda: cola.estadisticas["en_vuelo"] == 0)

    relatos = cola.drenar_relatos()
    assert cola.cerrar()

    assert [(item.tick, item.nodo_id, item.texto) for item in relatos] == [(1, "mito", "el fuego")]
    assert cola.drenar_relatos() == []  # drenar consume: no se repite el relato


def _esperar(condicion: Callable[[], bool], timeout: float = 2.0) -> None:
    fin = time.perf_counter() + timeout
    while time.perf_counter() < fin:
        if condicion():
            return
        time.sleep(0.005)
    raise AssertionError("la condición no se cumplió a tiempo")
