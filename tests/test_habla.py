"""Habla: diálogo de dos turnos y registro impuesto por la rama `lenguaje`.

El motor no pide una primera frase: el turno 1 es el `dialogo` que ya traía la
decisión. La réplica es una petición más de la cola y el registro lo impone
`culture.lenguaje`, no el prompt: el modelo pone el contenido y el motor lo
recorta al nivel del grafo.
"""

from __future__ import annotations

import json
import random
import threading
import time
from collections.abc import Callable
from typing import Any

from tribal.config import SimConfig
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.culture.grafo import Grafo
from tribal.culture.lenguaje import (
    GESTOS,
    PROTO_PALABRAS,
    VOCABULARIO,
    formatear,
    intercambio,
    nivel,
)
from tribal.llm.cliente import ClienteLLM, backend_falso
from tribal.llm.cola import ColaLLM, Peticion, PeticionDialogo, TextoDialogo
from tribal.sim import Simulacion

#: Nodos que hay que descubrir para llegar a cada nivel de la rama `lenguaje`.
NODOS_POR_NIVEL: dict[int, tuple[str, ...]] = {
    GESTOS: (),
    PROTO_PALABRAS: ("gestos", "proto_palabras"),
    VOCABULARIO: ("gestos", "proto_palabras", "vocabulario"),
}


def _grafo(*nodos: str) -> Grafo:
    grafo = Grafo()
    for nodo in nodos:
        grafo.descubrir(nodo, autor=1, tick=1)
    return grafo


def _mundo(*individuos: Individuo) -> Mundo:
    """Seis por seis de hierba, sin recursos: un mundo mínimo para un tick."""
    tiles = [[TipoTile.HIERBA for _ in range(6)] for _ in range(6)]
    return Mundo(
        ancho=6,
        alto=6,
        tiles=tiles,
        recursos=[],
        individuos=list(individuos),
        azar=random.Random(0),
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


def _decision(accion: str, dialogo: str) -> dict[str, Any]:
    return {"accion": accion, "objetivo": "", "razon": "", "dialogo": dialogo}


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


def _interlocutores(nivel_lenguaje: int, *respuestas: Any) -> tuple[Simulacion, list[Any]]:
    """A y B a un paso, con la rama `lenguaje` en `nivel_lenguaje`."""
    a, b = _individuo(1), _individuo(2, x=2.0)
    cola, cuerpos = _grabada(*respuestas)
    simulacion = Simulacion(
        _mundo(a, b),
        SimConfig(seed=0, individuos=2, depredadores=0),
        cola=cola,
    )
    for nodo in NODOS_POR_NIVEL[nivel_lenguaje]:
        simulacion.grafo.descubrir(nodo, autor=a.id, tick=1)
    return simulacion, cuerpos


def _hablar(
    simulacion: Simulacion,
    individuo: Individuo,
    tick: int = 1,
    candidatas: tuple[str, ...] = ("hablar", "descansar"),
) -> None:
    """Encola una decisión y la drena en el mismo tick."""
    assert simulacion.cola is not None
    simulacion.mundo.tick = tick
    assert simulacion.cola.encolar(
        Peticion(
            id=1,
            tick=tick,
            individuo_id=individuo.id,
            contexto={},
            candidatas=candidatas,
            valida_hasta=tick + 100,
        )
    )
    simulacion._drenar()


def _peticion_dialogo(id_: int, entrada: int = 0) -> PeticionDialogo:
    return PeticionDialogo(
        id=id_,
        tick=1,
        hablante_id=1,
        oyente_id=2,
        entrada=entrada,
        previo="1: no cruces",
        nivel=PROTO_PALABRAS,
        contexto={},
    )


def _esperar(condicion: Callable[[], bool], timeout: float = 2.0) -> None:
    fin = time.perf_counter() + timeout
    while time.perf_counter() < fin:
        if condicion():
            return
        time.sleep(0.005)
    raise AssertionError("la condición no se cumplió a tiempo")


def test_nivel_sin_nodos_es_gestos() -> None:
    assert nivel(Grafo()) == GESTOS


def test_nivel_con_proto_palabras_es_telegrafico() -> None:
    assert nivel(_grafo("gestos", "proto_palabras")) == PROTO_PALABRAS


def test_nivel_con_vocabulario_es_frase_completa() -> None:
    assert nivel(_grafo("gestos", "proto_palabras", "vocabulario")) == VOCABULARIO


def test_el_nivel_0_no_usa_las_palabras_del_modelo() -> None:
    texto = "no cruces el rio sin fuego"

    primera = formatear(GESTOS, texto, 1, 2)
    replica = formatear(GESTOS, texto, 2, 1, replica=True)

    assert primera == "1 señala a 2 y gruñe"
    assert replica == "2 responde con un gesto"
    for palabra in texto.split():
        assert palabra not in primera


def test_el_nivel_1_deja_como_mucho_tres_palabras() -> None:
    texto = "no cruces el rio sin fuego"

    recortado = formatear(PROTO_PALABRAS, texto, 1, 2)

    assert recortado == "no cruces el"
    assert len(recortado.split()) == 3


def test_el_nivel_2_conserva_la_frase() -> None:
    texto = "no cruces el rio sin fuego"

    assert formatear(VOCABULARIO, texto, 1, 2) == "no cruces el rio sin fuego"
    assert formatear(VOCABULARIO, "  no   cruces  ", 1, 2) == "no cruces"


def test_el_mismo_texto_da_un_registro_distinto_en_cada_nivel() -> None:
    texto = "no cruces el rio sin fuego"

    textos = {formatear(escalon, texto, 1, 2) for escalon in (GESTOS, PROTO_PALABRAS, VOCABULARIO)}

    assert textos == {
        "1 señala a 2 y gruñe",
        "no cruces el",
        "no cruces el rio sin fuego",
    }


def test_un_dialogo_de_dos_turnos_queda_en_el_diario_y_en_la_memoria_de_los_dos() -> None:
    """Criterio 1: dos turnos, dos individuos y recuperable por cada uno."""
    simulacion, _ = _interlocutores(
        VOCABULARIO,
        _ollama(_decision("hablar", "no cruces el rio sin fuego")),
        _ollama({"texto": "el fuego espanta"}),
    )
    a, b = simulacion.mundo.individuos
    _hablar(simulacion, a)

    entradas = [entrada for entrada in simulacion.diario.entradas if entrada.tipo == "dialogo"]
    assert len(entradas) == 1
    assert entradas[0].texto == ("1: no cruces el rio sin fuego\n2: el fuego espanta")
    assert entradas[0].individuo_id == a.id
    assert entradas[0].tick == 1

    indice = simulacion.recuerdos
    assert indice is not None
    propios_a = indice.recuperar("cruces rio fuego", a.id, k=5)
    propios_b = indice.recuperar("cruces rio fuego", b.id, k=5)
    assert [recuerdo.id for recuerdo in propios_a] == ["dialogo_0"]
    assert [recuerdo.id for recuerdo in propios_b] == ["dialogo_0_b"]
    assert propios_a[0].texto == propios_b[0].texto == entradas[0].texto
    assert propios_a[0].tipo == propios_b[0].tipo == "dialogo"


def test_el_nivel_0_cierra_el_intercambio_sin_pedir_nada_a_la_cola() -> None:
    simulacion, cuerpos = _interlocutores(
        GESTOS,
        _ollama(_decision("hablar", "no cruces el rio sin fuego")),
    )
    a = simulacion.mundo.individuos[0]
    _hablar(simulacion, a)

    assert len(cuerpos) == 1  # solo la decisión: los gestos los pone el motor
    entrada = simulacion.diario.ultimas(1)[0]
    assert entrada.texto == "1: 1 señala a 2 y gruñe\n2: 2 responde con un gesto"
    assert entrada.individuo_id == a.id


def test_el_registro_del_intercambio_depende_de_la_rama_lenguaje() -> None:
    """Criterio 2: misma decisión y misma réplica, texto distinto por nivel."""
    textos: dict[int, str] = {}
    for escalon in (PROTO_PALABRAS, VOCABULARIO):
        simulacion, cuerpos = _interlocutores(
            escalon,
            _ollama(_decision("hablar", "no cruces el rio sin fuego")),
            _ollama({"texto": "el fuego espanta a los lobos"}),
        )
        _hablar(simulacion, simulacion.mundo.individuos[0])
        textos[escalon] = simulacion.diario.ultimas(1)[0].texto
        # La réplica es una inferencia más y su prompt declara el registro.
        assert len(cuerpos) == 2
        ultimo = cuerpos[-1]["messages"][-1]["content"]
        assert f"Registro: {'proto_palabras' if escalon == PROTO_PALABRAS else 'vocabulario'}" in (
            ultimo
        )

    assert textos[PROTO_PALABRAS] == "1: no cruces el\n2: el fuego espanta"
    assert textos[VOCABULARIO] == ("1: no cruces el rio sin fuego\n2: el fuego espanta a los lobos")
    assert textos[PROTO_PALABRAS] != textos[VOCABULARIO]


def test_el_intercambio_nombra_a_los_dos_y_sus_turnos() -> None:
    assert intercambio(4, 7, "hola", "gesto") == "4: hola\n7: gesto"


def test_sin_presupuesto_para_la_replica_el_turno_1_respeta_el_registro() -> None:
    """Criterio 2 sin suerte del modelo: sin réplica, el recorte sigue aplicándose."""
    simulacion, cuerpos = _interlocutores(
        PROTO_PALABRAS,
        _ollama(_decision("hablar", "no cruces el rio sin fuego")),
    )
    a = simulacion.mundo.individuos[0]
    simulacion._dialogo_pedido_tick = 1  # la cadencia aún no permite réplica
    _hablar(simulacion, a)

    assert len(cuerpos) == 1  # solo la decisión: no hubo turno 2 que pedir
    entrada = simulacion.diario.ultimas(1)[0]
    assert (entrada.tipo, entrada.texto, entrada.individuo_id) == (
        "dialogo",
        "1: no cruces el",
        a.id,
    )


def test_la_replica_del_hilo_se_entrega_al_drenar_y_no_caduca() -> None:
    """La réplica no caduca: completa un turno 1 que el diario ya anotó."""
    cola = ColaLLM(ClienteLLM(transporte=backend_falso([_ollama({"texto": "el fuego"})])))
    peticion = _peticion_dialogo(1, entrada=3)
    assert cola.solicitar_dialogo(peticion)

    fin = time.perf_counter() + 2.0
    dialogos: list[TextoDialogo] = []
    while not dialogos and time.perf_counter() < fin:
        dialogos = cola.drenar_dialogos()
        time.sleep(0.005)
    assert cola.cerrar()

    assert [(item.tick, item.entrada, item.texto) for item in dialogos] == [(1, 3, "el fuego")]
    assert cola.drenar_dialogos() == []  # drenar consume: no se repite el turno


def test_sin_vecino_el_dialogo_sigue_siendo_un_monologo() -> None:
    """Sin segundo participante no hay intercambio: el texto va tal cual."""
    a = _individuo(1)
    cola, cuerpos = _grabada(_ollama(_decision("hablar", "hablo solo")))
    simulacion = Simulacion(
        _mundo(a),
        SimConfig(seed=0, individuos=1, depredadores=0),
        cola=cola,
    )
    _hablar(simulacion, a)

    assert len(cuerpos) == 1
    entrada = simulacion.diario.ultimas(1)[0]
    assert (entrada.tipo, entrada.texto, entrada.individuo_id) == ("dialogo", "hablo solo", a.id)


def test_el_turno_1_sobrevive_a_un_cierre_sin_replica() -> None:
    """La réplica en vuelo no puede llevarse por delante lo que ya se dijo."""
    evento = threading.Event()
    decision = backend_falso([_ollama(_decision("hablar", "no cruces el rio sin fuego"))])

    def transporte(
        metodo: str, url: str, cuerpo: dict[str, Any] | None, timeout: float
    ) -> tuple[int, bytes]:
        if cuerpo is not None and "texto" in cuerpo["format"]["properties"]:
            evento.wait(5.0)  # la réplica no llega mientras dure el test
            return _ollama({"texto": "el fuego espanta"})
        return decision(metodo, url, cuerpo, timeout)

    a, b = _individuo(1), _individuo(2, x=2.0)
    cola = ColaLLM(ClienteLLM(transporte=transporte))
    simulacion = Simulacion(
        _mundo(a, b),
        SimConfig(seed=0, individuos=2, depredadores=0),
        cola=cola,
    )
    for nodo in NODOS_POR_NIVEL[VOCABULARIO]:
        simulacion.grafo.descubrir(nodo, autor=a.id, tick=1)
    simulacion.mundo.tick = 1
    assert cola.encolar(
        Peticion(
            id=1,
            tick=1,
            individuo_id=a.id,
            contexto={},
            candidatas=("hablar", "descansar"),
            valida_hasta=100,
        )
    )
    fin = time.perf_counter() + 2.0
    while not simulacion.diario.entradas and time.perf_counter() < fin:
        simulacion._drenar()
        time.sleep(0.005)

    entrada = simulacion.diario.entradas[0]
    assert (entrada.texto, entrada.individuo_id) == ("1: no cruces el rio sin fuego", a.id)
    assert cola.estadisticas["en_vuelo"] == 1  # la réplica sigue en vuelo

    evento.set()
    assert cola.cerrar()

    assert [item.texto for item in simulacion.diario.entradas] == ["1: no cruces el rio sin fuego"]
    indice = simulacion.recuerdos
    assert indice is not None
    assert [recuerdo.id for recuerdo in indice.recuperar("cruces rio", b.id, k=5)] == []


def test_una_replica_fallida_no_inventa_el_segundo_turno() -> None:
    """Una inferencia caída no pone en boca del oyente un gesto que no hizo."""
    simulacion, cuerpos = _interlocutores(
        VOCABULARIO,
        _ollama(_decision("hablar", "no cruces el rio sin fuego")),
        (500, b'{"error": "sin servicio"}'),
    )
    a, b = simulacion.mundo.individuos
    _hablar(simulacion, a)

    assert len(cuerpos) == 2  # la réplica se pidió y falló
    entrada = simulacion.diario.ultimas(1)[0]
    assert (entrada.texto, entrada.individuo_id) == ("1: no cruces el rio sin fuego", a.id)
    indice = simulacion.recuerdos
    assert indice is not None
    assert [recuerdo.id for recuerdo in indice.recuperar("cruces rio", a.id, k=5)] == ["dialogo_0"]
    assert [recuerdo.id for recuerdo in indice.recuperar("cruces rio", b.id, k=5)] == []


def test_la_replica_respeta_el_presupuesto_en_vuelo_y_lo_libera() -> None:
    """Con `max_en_vuelo` lleno no se acepta otra réplica; al drenar, sí."""
    empezada = threading.Event()
    evento = threading.Event()

    def transporte(
        _metodo: str, _url: str, _cuerpo: dict[str, Any] | None, _timeout: float
    ) -> tuple[int, bytes]:
        empezada.set()
        evento.wait(5.0)
        return _ollama({"texto": "el fuego"})

    cola = ColaLLM(ClienteLLM(transporte=transporte), max_en_vuelo=1)
    assert cola.solicitar_dialogo(_peticion_dialogo(1))
    _esperar(empezada.is_set)  # la primera ya está en el worker
    assert not cola.solicitar_dialogo(_peticion_dialogo(2))  # sin hueco no se acepta

    evento.set()
    _esperar(lambda: cola.estadisticas["en_vuelo"] == 0)
    assert [dialogo.id for dialogo in cola.drenar_dialogos()] == [1]
    assert cola.solicitar_dialogo(_peticion_dialogo(2))  # el hueco se liberó
    assert cola.cerrar()


def test_el_hablante_muerto_tambien_respeta_el_registro() -> None:
    """Habló y murió antes de drenar: el registro lo impone el motor igual."""
    vivo_a, vivo_b = _individuo(2), _individuo(3, x=2.0)
    cola, cuerpos = _grabada(_ollama(_decision("hablar", "no cruces el rio sin fuego")))
    simulacion = Simulacion(
        _mundo(vivo_a, vivo_b),
        SimConfig(seed=0, individuos=2, depredadores=0),
        cola=cola,
    )
    for nodo in NODOS_POR_NIVEL[PROTO_PALABRAS]:
        simulacion.grafo.descubrir(nodo, autor=1, tick=1)
    simulacion.mundo.tick = 5
    assert cola.encolar(
        Peticion(
            id=1,
            tick=5,
            individuo_id=1,  # ya no está entre los vivos
            contexto={},
            candidatas=("hablar", "descansar"),
            valida_hasta=100,
        )
    )
    simulacion._drenar()

    assert len(cuerpos) == 1  # sin hablante vivo no hay réplica que pedir
    entrada = simulacion.diario.ultimas(1)[0]
    assert (entrada.tipo, entrada.texto, entrada.individuo_id) == ("dialogo", "no cruces el", 1)


def test_una_accion_que_no_es_hablar_no_abre_intercambio() -> None:
    """Solo `hablar` practica la rama: el texto de `beber` va de monólogo."""
    simulacion, cuerpos = _interlocutores(
        VOCABULARIO,
        _ollama(_decision("beber", "bebo yo primero")),
    )
    a = simulacion.mundo.individuos[0]
    _hablar(simulacion, a, candidatas=("hablar", "beber"))

    assert len(cuerpos) == 1
    entrada = simulacion.diario.ultimas(1)[0]
    assert entrada.texto == "bebo yo primero"
    assert entrada.individuo_id == a.id
