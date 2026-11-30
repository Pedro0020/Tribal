"""Inventor sin prioridad de catálogo (E2): el modelo propone, el motor valida.

Criterios de INVENTOR: con un backend falso aparecen nodos `origen="llm"` sin
que el catálogo se haya agotado, y el catálogo deja de ser la primera opción
para pasar a ser un caso particular de la validación: los padres activos se
comprueban igual para toda propuesta y la plantilla curada solo añade que el
cruce sea el suyo. El catálogo tampoco viaja ya en el prompt del inventor.

Los tests tienen que caer al revertir el cambio, así que no bastan las fotos de
comportamiento preexistente:

- el backend falso del criterio 1 copia el catálogo **si el prompt se lo da**;
  con el `catalogo` en el contexto (código viejo) propone curados y no hay
  `llm`, sin él (código nuevo) inventa sobre los nodos activos;
- el test del divergente usa azar `(0.0, 0.0)` para que el mismo experimento
  complete también el cruce curado; lo que fija es el prompt: el código nuevo
  pide antes de que ese cruce entre en el grafo y `HEAD` pedía después, así que
  solo el nuevo deja `cuchillo_al_fuego` fuera de los `nodos` del inventor;
- el motivo del rechazo discrimina la mitad `validar`: un id del catálogo con
  un padre inexistente falla por `prerrequisito` (nuevo) y no por `catalogo`
  (viejo), que es la guardia que antes contestaba primero.
"""

from __future__ import annotations

import json
import random
from collections.abc import Mapping, Sequence
from typing import Any, cast

import pytest

from tribal.config import SimConfig
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.culture.arbol import ARBOL
from tribal.culture.combinaciones import COMBINACIONES
from tribal.culture.grafo import Grafo
from tribal.culture.propuestas import Propuesta, PropuestaInvalida, validar
from tribal.gate_f2 import backend_guionizado
from tribal.llm.cliente import ClienteLLM
from tribal.llm.cola import ColaLLM
from tribal.llm.esquema import SISTEMA_PROPUESTA
from tribal.sim import Simulacion, run

#: La propuesta del invento: dos padres activos (`lasca` y `conservar_brasas`)
#: y un id que no está ni en el árbol ni en el catálogo. No trae rama: el modelo
#: ya no elige categoría.
PROPUESTA_NUEVA: dict[str, Any] = {
    "id": "llm_canto",
    "requisitos": ["lasca", "conservar_brasas"],
    "titulo": "Canto al fuego",
    "contenido": "La lasca golpea la brasa y el grupo canta lo que ve arder.",
}


class _AzarFijo:
    """Azar de guion: `random()` gasta los valores dados, `choice` toma el primero."""

    def __init__(self, *valores: float) -> None:
        self._valores = list(valores)

    def random(self) -> float:
        return self._valores.pop(0) if self._valores else 1.0

    def choice(self, secuencia: Sequence[Any]) -> Any:
        return secuencia[0]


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


def _individuo(id_: int, divergencia: float) -> Individuo:
    return Individuo(
        id=id_,
        sexo="m",
        genoma=Genoma(divergencia=divergencia),
        necesidades=Necesidades(energia=100.0, sed=0.0, salud=100.0),
        x=1.0,
        y=1.0,
        habilidades=Habilidades.iniciales(),
    )


def _grafo_con(*nodo_ids: str) -> Grafo:
    """Grafo con esos nodos activos y todos sus prerrequisitos."""
    grafo = Grafo()

    def activar(nodo_id: str) -> None:
        if grafo.activo(nodo_id):
            return
        plantilla = ARBOL.get(nodo_id) or COMBINACIONES[nodo_id]
        for requisito in plantilla.requisitos:
            activar(requisito)
        grafo.descubrir(nodo_id, autor=1, tick=1)

    for nodo_id in nodo_ids:
        activar(nodo_id)
    return grafo


def _catalogo_disponible(grafo: Grafo) -> list[str]:
    """Cruces del catálogo sin descubrir cuyos dos padres ya están activos."""
    return [
        combinacion.id
        for combinacion in COMBINACIONES.values()
        if combinacion.id not in grafo.nodos
        and all(grafo.activo(requisito) for requisito in combinacion.requisitos)
    ]


def _ollama(contenido: object) -> tuple[int, bytes]:
    sobre = {"message": {"role": "assistant", "content": json.dumps(contenido)}}
    return 200, json.dumps(sobre).encode()


def _propiedades(cuerpo: Mapping[str, Any]) -> Mapping[str, Any]:
    formato = cuerpo.get("format")
    return formato.get("properties", {}) if isinstance(formato, Mapping) else {}


def _estado_del_prompt(prompt: str) -> dict[str, Any]:
    """El JSON que `construir_prompt_propuesta` pone tras `Estado: `."""
    return cast(dict[str, Any], json.loads(prompt.split("Estado: ", 1)[1].split("\n")[0]))


def _propuesta_del_prompt(prompt: str) -> dict[str, Any]:
    """Imita al modelo real: si el prompt trae la lista curada, copia; si no, inventa.

    Es el discriminante del criterio 1. El código viejo mete `catalogo` en el
    contexto, así que este backend siempre devuelve un cruce curado y el canal
    `llm` no se ejerce mientras quede catálogo. El nuevo no lo trae: el modelo
    tiene que componer un nodo con los `nodos_activos` que sí recibe.
    """
    estado = _estado_del_prompt(prompt)
    catalogo = estado.get("catalogo")
    if isinstance(catalogo, list) and catalogo:
        plantilla = COMBINACIONES[catalogo[0]]
        return {
            "id": plantilla.id,
            "requisitos": list(plantilla.requisitos),
            "titulo": plantilla.titulo,
            "contenido": plantilla.contenido,
        }

    activos = [
        nodo
        for nodo in estado.get("nodos_activos", [])
        if isinstance(nodo, Mapping) and isinstance(nodo.get("id"), str)
    ]
    ids = sorted(cast(str, nodo["id"]) for nodo in activos)
    if len(ids) >= 2:
        primero, segundo = ids[0], ids[1]
        return {
            "id": f"llm_{primero}_{segundo}",
            "requisitos": [primero, segundo],
            "titulo": f"Cruce de {primero} y {segundo}"[:80],
            "contenido": f"{primero} y {segundo} juntos hacen algo nuevo."[:240],
        }
    # Sin dos nodos activos no hay cruce: el motor lo rechaza.
    plantilla = next(iter(COMBINACIONES.values()))
    return {
        "id": "llm_sin_padres",
        "requisitos": list(plantilla.requisitos),
        "titulo": "Sin padres",
        "contenido": "La tribu todavía no tiene con qué cruzarlo.",
    }


def _candidatas_del_prompt(prompt: str) -> tuple[str, ...]:
    for linea in prompt.splitlines():
        if linea.startswith("Acciones candidatas:"):
            return tuple(
                parte.strip() for parte in linea.split(":", 1)[1].split(",") if parte.strip()
            )
    return ()


def _modelo_que_lee(cuerpos: list[dict[str, Any]]) -> Any:
    """Backend falso que responde a lo que hay en el prompt, como el modelo real."""

    def transporte(
        _metodo: str, _url: str, cuerpo: dict[str, Any] | None, _timeout: float
    ) -> tuple[int, bytes]:
        assert cuerpo is not None
        cuerpos.append(cuerpo)
        propiedades = _propiedades(cuerpo)
        prompt = cast(str, cuerpo["messages"][-1]["content"])
        if "requisitos" in propiedades:
            return _ollama(_propuesta_del_prompt(prompt))
        if "texto" in propiedades:
            return _ollama({"texto": "El grupo repite lo que vio arder."})
        candidatas = _candidatas_del_prompt(prompt)
        if not candidatas:
            return 500, b'{"error": "sin candidatas"}'
        return _ollama({"accion": candidatas[0], "objetivo": "", "razon": "guion", "dialogo": ""})

    return transporte


def _inventor(cuerpos: list[dict[str, Any]]) -> Any:
    """Transporte falso mínimo: guarda el prompt y siempre propone un cruce nuevo."""

    def transporte(
        _metodo: str, _url: str, cuerpo: dict[str, Any] | None, _timeout: float
    ) -> tuple[int, bytes]:
        assert cuerpo is not None
        cuerpos.append(cuerpo)
        return _ollama(PROPUESTA_NUEVA)

    return transporte


def _simulacion_con_catalogo(*, divergencia: float = 1.0) -> tuple[Simulacion, list[Any]]:
    """Un divergente sano con `cuchillo_al_fuego` pendiente y sus padres activos."""
    cuerpos: list[dict[str, Any]] = []
    simulacion = Simulacion(
        _mundo(_individuo(1, divergencia)),
        SimConfig(seed=0, individuos=1, depredadores=0, crisis=True),
        cola=ColaLLM(ClienteLLM(transporte=_inventor(cuerpos)), sincrona=True),
    )
    simulacion.grafo = _grafo_con("lasca", "conservar_brasas")
    return simulacion, cuerpos


def test_un_cruce_nuevo_entra_aunque_el_catalogo_tenga_candidatos() -> None:
    """Criterio 1 en la validación: el catálogo no le cierra la puerta al modelo."""
    grafo = _grafo_con("lasca", "conservar_brasas")
    assert _catalogo_disponible(grafo) == ["cuchillo_al_fuego"]

    nodo = validar(
        Propuesta(
            id="llm_canto",
            requisitos=("lasca", "conservar_brasas"),
            titulo="Canto al fuego",
            contenido="La lasca golpea la brasa y el grupo canta lo que ve arder.",
        ),
        grafo,
        autor=1,
        tick=2,
    )

    assert nodo.origen == "llm"
    # El catálogo sigue sin agotarse: su candidato no se ha tocado.
    assert "cuchillo_al_fuego" not in grafo.nodos
    assert _catalogo_disponible(grafo) == ["cuchillo_al_fuego"]


def test_el_catalogo_es_un_caso_mas_de_la_validacion_de_padres() -> None:
    """Criterio 2: la plantilla del catálogo no contesta antes que los padres.

    El motivo es lo que discrimina: con los padres validados primero, un id del
    catálogo con un requisito inexistente falla por `prerrequisito`; con la
    guardia del catálogo por delante, contestaría `catalogo` (los requisitos no
    son los de la plantilla) sin llegar a mirar el grafo.
    """
    grafo = _grafo_con("lasca", "bifaz")

    with pytest.raises(PropuestaInvalida, match="prerrequisito"):
        validar(
            Propuesta(
                id="raedera",
                requisitos=("lasca", "no_existe"),
                titulo="Raedera",
                contenido="La lasca raspada con el filo del bifaz limpia la piel.",
            ),
            grafo,
            autor=1,
            tick=2,
        )
    assert "raedera" not in grafo.nodos

    # Con los padres de su plantilla sí entra, y como `combinacion`.
    nodo = validar(
        Propuesta(
            id="raedera",
            requisitos=("lasca", "bifaz"),
            titulo="Raedera",
            contenido="La lasca raspada con el filo del bifaz limpia la piel.",
        ),
        grafo,
        autor=1,
        tick=3,
    )
    assert nodo.origen == "combinacion"


def test_el_divergente_pregunta_al_inventor_aunque_el_catalogo_tenga_candidatos() -> None:
    """Criterio 2: el experimento se ofrece al inventor, no al catálogo primero.

    Con azar `(0.0, 0.0)` el mismo experimento completa `cuchillo_al_fuego`. El
    número de peticiones no distingue los dos órdenes —`HEAD` también llamaba
    al inventor, solo que después del catálogo—: lo que cambia es **qué ve el
    modelo**. Pedir antes de completar el cruce deja fuera del prompt un nodo
    que la tribu no tenía al empezar el experimento; con el orden de `HEAD` el
    prompt ya incluía el cruce recién descubierto.
    """
    simulacion, cuerpos = _simulacion_con_catalogo()
    individuo = simulacion.mundo.individuos[0]
    assert _catalogo_disponible(simulacion.grafo) == ["cuchillo_al_fuego"]

    simulacion.mundo.azar = cast(Any, _AzarFijo(0.0, 0.0))
    assert simulacion._intentar_combinacion(individuo)

    assert simulacion.propuestas_solicitadas == 1
    estado = _estado_del_prompt(cuerpos[0]["messages"][-1]["content"])
    assert "cuchillo_al_fuego" not in estado["nodos"], (
        "el inventor pide antes de que el cruce curado entre en el grafo"
    )
    assert "conservar_brasas" in estado["nodos"]

    simulacion._drenar()

    assert simulacion.grafo.nodos["llm_canto"].origen == "llm"
    # El mismo experimento completó el cruce curado; el resto del catálogo sigue
    # pendiente, así que el nodo `llm` nace sin que el catálogo se haya agotado.
    assert "cuchillo_al_fuego" in simulacion.grafo.nodos
    assert set(COMBINACIONES) - set(simulacion.grafo.nodos)
    assert simulacion.propuestas_llm["por_origen"] == {"combinacion": 0, "llm": 1}


def test_con_backend_falso_aparecen_nodos_llm_sin_agotar_el_catalogo() -> None:
    """Criterio 1 de punta a punta: el backend copia el catálogo solo si se lo dan.

    Con el contexto viejo (`catalogo` en el prompt) el falso propone curados y
    no nace ningún `llm`; sin él, inventa sobre los nodos activos.
    """
    cuerpos: list[dict[str, Any]] = []
    simulacion = run(
        600,
        1,
        headless=True,
        config=SimConfig(seed=1, individuos=12, crisis=True),
        cola=ColaLLM(ClienteLLM(transporte=_modelo_que_lee(cuerpos)), sincrona=True),
    )

    prompts_inventor = [cuerpo for cuerpo in cuerpos if "requisitos" in _propiedades(cuerpo)]
    assert prompts_inventor, "la partida tiene que llegar a pedir propuestas al inventor"

    nodos = simulacion.grafo.nodos
    inventados = [nodo for nodo in nodos.values() if nodo.origen == "llm"]
    assert inventados, "el inventor compone nodos `origen=llm` sin copiar el catálogo"
    # El mecanismo: el contexto del inventor no lleva la lista curada. Con el
    # prompt viejo el backend falso la copiaría y no habría ningún `llm`.
    assert all(
        "catalogo" not in _estado_del_prompt(cast(str, cuerpo["messages"][-1]["content"]))
        for cuerpo in prompts_inventor
    )
    primero = min(inventados, key=lambda nodo: (nodo.tick, nodo.id))
    vivos_al_nacer = {nodo.id for nodo in nodos.values() if nodo.tick <= primero.tick}
    pendientes = set(COMBINACIONES) - vivos_al_nacer
    assert pendientes, "el primer nodo `llm` nace antes de que el catálogo se agote"
    assert simulacion.propuestas_llm["por_origen"]["llm"] == len(inventados)


def test_el_canal_del_inventor_es_determinista() -> None:
    """Misma semilla y mismo backend falso: mismo grafo, con el modelo delante."""

    def corrida() -> dict[str, Any]:
        simulacion = run(
            300,
            1,
            headless=True,
            config=SimConfig(seed=1, individuos=12, crisis=True),
            cola=ColaLLM(ClienteLLM(transporte=backend_guionizado()), sincrona=True),
        )
        return simulacion.grafo.a_json()

    assert corrida() == corrida()


def test_el_contexto_del_inventor_no_manda_rama_ni_nivel() -> None:
    """Criterio 1 estructural: el prompt no etiqueta cada nodo con su clúster.

    `nodos_activos` conserva el `id` (es lo que necesita el inventor y lo que
    leen los backends falsos) pero deja de viajar con `rama` y `nivel`: la
    etiqueta la deriva `ramas.etiquetar` al nacer y no es una categoría que el
    modelo use para sesgar el cruce.
    """
    simulacion, cuerpos = _simulacion_con_catalogo()
    simulacion.mundo.azar = cast(Any, _AzarFijo(0.0, 0.0))
    assert simulacion._intentar_combinacion(simulacion.mundo.individuos[0])

    estado = _estado_del_prompt(cast(str, cuerpos[0]["messages"][-1]["content"]))
    activos = estado["nodos_activos"]
    assert activos, "el inventor recibe los nodos activos por id"
    assert all(set(nodo) == {"id"} for nodo in activos)


def _pedir_propuesta(transporte: Any, estado: dict[str, Any]) -> dict[str, Any]:
    """Pide una propuesta al backend guionizado con ese contexto."""
    cuerpo = {
        "format": {"properties": {"requisitos": {}}},
        "messages": [{"role": "user", "content": "Estado: " + json.dumps(estado) + "\n"}],
    }
    codigo, respuesta = transporte("POST", "http://llm", cuerpo, 1.0)
    assert codigo == 200
    return cast(dict[str, Any], json.loads(json.loads(respuesta)["message"]["content"]))


def test_el_backend_guionizado_no_lee_rama_ni_nivel() -> None:
    """Criterio 3: el reparto es no-op por construcción, no una igualdad medida.

    `gate_f2._propuesta` filtra los activos por `id` (`gate_f2.py:530-535`) y
    compone el par solo con ids: ni `script` ni `diverse` miran `rama`/`nivel`.
    Mismo contexto con y sin esos campos → misma propuesta en cada turno.
    """
    ricos = [
        {"id": "lasca", "rama": "litica", "nivel": 0},
        {"id": "bifaz", "rama": "litica", "nivel": 0},
        {"id": "observar_rayo", "rama": "fuego", "nivel": 0},
        {"id": "conservar_brasas", "rama": "fuego", "nivel": 0},
    ]
    pobres = [{"id": nodo["id"]} for nodo in ricos]

    for diverso in (False, True):
        uno = backend_guionizado(diverso=diverso)
        otro = backend_guionizado(diverso=diverso)
        for _ in range(8):
            estado_uno = {"nodos_activos": [dict(nodo) for nodo in pobres], "nodos": []}
            estado_otro = {"nodos_activos": [dict(nodo) for nodo in ricos], "nodos": []}
            assert _pedir_propuesta(uno, estado_uno) == _pedir_propuesta(otro, estado_otro)


def test_el_prompt_de_propuesta_no_restringe_rama_ni_adyacencia() -> None:
    """Criterio 1 de SESGO-PROPUESTA: la restricción de rama no está en el prompt.

    La puerta es local (`propuestas.validar`); el prompt no filtra por rama,
    adyacencia ni nivel. Mutación: añadir «solo de la misma rama» a
    `SISTEMA_PROPUESTA` pone este test en rojo.
    """
    prompt = SISTEMA_PROPUESTA.lower()
    for restriccion in ("rama", "adyac", "nivel"):
        assert restriccion not in prompt, f"el prompt vuelve a restringir por {restriccion!r}"


def test_la_validacion_local_acepta_padres_de_ramas_distintas() -> None:
    """Criterio 2: ni la misma rama ni la adyacencia son puerta.

    `validar` solo exige dos padres activos; la rama resultante la deriva
    `ramas.etiquetar` del texto, no se compara con la de los padres.
    """
    grafo = _grafo_con("lasca", "observar_rayo")
    assert grafo.nodos["lasca"].rama == "litica"
    assert grafo.nodos["observar_rayo"].rama == "fuego"

    nodo = validar(
        Propuesta(
            id="llm_canto_piedra",
            requisitos=("lasca", "observar_rayo"),
            titulo="Canto a la piedra que arde",
            contenido="La lasca golpea la brasa y el grupo canta lo que ve arder.",
        ),
        grafo,
        autor=1,
        tick=2,
    )

    assert nodo.origen == "llm"
    assert nodo.requisitos == ("lasca", "observar_rayo")
