"""Persona: el prompt del decididor deja de ser igual para todos (auditoría C1).

C1 de `vault/01_PROYECTO/auditoria-llm.md`: el prompt no llevaba el genoma, las
habilidades, la saliencia ni la historia personal, así que dos individuos en la
misma situación recibían el mismo texto. Aquí se comprueba que la persona viaja
en el estado y que los hitos son de cada individuo, no de la tribu.
"""

from __future__ import annotations

import json
import random
from typing import Any

from tribal.config import SimConfig
from tribal.core.genoma import Genoma
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import Individuo, Mundo, Necesidades, Recurso, TipoRecurso, TipoTile
from tribal.llm.candidatas import estado_para
from tribal.llm.cliente import ClienteLLM, backend_stub
from tribal.llm.cola import ColaLLM, Peticion
from tribal.llm.esquema import construir_prompt
from tribal.llm.persona import MAX_HITOS_PERSONA, describir
from tribal.sim import Simulacion

CANDIDATAS = ("beber", "descansar")


def _situacion(genoma: Genoma) -> tuple[Individuo, Mundo]:
    """Un individuo sediento junto al agua; el mundo es idéntico en cada llamada.

    El `id` es el mismo a propósito: si los prompts difieren, es por la persona
    y no porque el contexto lleve otro número.
    """
    individuo = Individuo(
        id=1,
        sexo="m",
        genoma=genoma,
        necesidades=Necesidades(energia=40.0, sed=80.0, salud=100.0),
        x=10.0,
        y=10.0,
    )
    mundo = Mundo(
        ancho=24,
        alto=24,
        tiles=[[TipoTile.HIERBA for _ in range(24)] for _ in range(24)],
        recursos=[Recurso(1, TipoRecurso.AGUA, 10, 10, 40, 40, 10, 1.5)],
        individuos=[individuo],
        azar=random.Random(0),
    )
    return individuo, mundo


def _dilema(genoma: Genoma) -> tuple[Individuo, Mundo]:
    """Seis por seis de hierba, sin recursos: hay dilema y dos candidatas."""
    individuo = Individuo(
        id=1,
        sexo="m",
        genoma=genoma,
        necesidades=Necesidades(energia=40.0, sed=70.0, salud=10.0),
        x=1.0,
        y=1.0,
    )
    mundo = Mundo(
        ancho=6,
        alto=6,
        tiles=[[TipoTile.HIERBA for _ in range(6)] for _ in range(6)],
        recursos=[],
        individuos=[individuo],
        azar=random.Random(0),
    )
    return individuo, mundo


def _estado_del_prompt(mensajes: list[dict[str, str]]) -> dict[str, Any]:
    linea = mensajes[-1]["content"].splitlines()[0]
    datos = json.loads(linea.removeprefix("Estado: "))
    assert isinstance(datos, dict)
    return datos


class ColaGrabada(ColaLLM):
    """Cola síncrona que guarda las peticiones para inspeccionar su contexto."""

    def __init__(self, cliente: ClienteLLM) -> None:
        super().__init__(cliente, sincrona=True)
        self.peticiones: list[Peticion] = []

    def encolar(self, peticion: Peticion) -> bool:
        self.peticiones.append(peticion)
        return super().encolar(peticion)


def test_dos_genomas_distintos_mismo_estado_dan_prompts_distintos() -> None:
    cauto, mundo_cauto = _situacion(Genoma(inteligencia=0.7, divergencia=0.1))
    curioso, mundo_curioso = _situacion(Genoma(inteligencia=1.4, divergencia=0.9))

    contexto_cauto = estado_para(cauto, mundo_cauto)
    contexto_curioso = estado_para(curioso, mundo_curioso)

    # La situación es la misma; la diferencia está exactamente en `persona`.
    sin_persona = {clave: valor for clave, valor in contexto_cauto.items() if clave != "persona"}
    assert sin_persona == {
        clave: valor for clave, valor in contexto_curioso.items() if clave != "persona"
    }
    assert contexto_cauto["persona"]["genoma"] != contexto_curioso["persona"]["genoma"]
    assert contexto_cauto["persona"]["temperamento"] == "conformista"
    assert contexto_curioso["persona"]["temperamento"] == "divergente"

    prompt_cauto = construir_prompt(contexto_cauto, CANDIDATAS)
    prompt_curioso = construir_prompt(contexto_curioso, CANDIDATAS)
    assert prompt_cauto != prompt_curioso


def test_el_prompt_lleva_genoma_habilidades_saliencia_e_hitos() -> None:
    individuo, mundo = _situacion(Genoma(inteligencia=1.35, divergencia=0.7, fuerza=1.2))
    individuo.habilidades = Habilidades({"cazar", "recolectar"})
    individuo.saliencia = 2.25

    estado = estado_para(individuo, mundo, hitos=["combinacion"])
    assert estado["persona"] == {
        "genoma": {"inteligencia": 1.35, "divergencia": 0.7, "fuerza": 1.2},
        "temperamento": "divergente",
        "habilidades": ["cazar", "recolectar"],
        "saliencia": 2.25,
        "hitos": ["combinacion"],
    }

    mensajes = construir_prompt(estado, CANDIDATAS)
    texto = mensajes[-1]["content"]
    for esperado in (
        '"inteligencia": 1.35',
        '"divergencia": 0.7',
        '"fuerza": 1.2',
        '"temperamento": "divergente"',
        '"habilidades": ["cazar", "recolectar"]',
        '"saliencia": 2.25',
        '"hitos": ["combinacion"]',
    ):
        assert esperado in texto, esperado

    # Y el estado del dilema se lee como JSON: la persona va dentro del estado.
    assert _estado_del_prompt(mensajes)["persona"] == describir(individuo, ["combinacion"])


def test_los_hitos_propios_son_de_cada_individuo_y_no_se_repiten() -> None:
    """Ancla de mutación: si `_premiar` deja de anotar, el contexto de A cae."""
    a, mundo = _dilema(Genoma())
    b = Individuo(
        id=2,
        sexo="f",
        genoma=Genoma(),
        necesidades=Necesidades(energia=40.0, sed=70.0, salud=10.0),
        x=1.0,
        y=1.0,
    )
    mundo.individuos.append(b)
    cola = ColaGrabada(ClienteLLM(transporte=backend_stub()))
    simulacion = Simulacion(mundo, SimConfig(seed=0, individuos=2, depredadores=0), cola=cola)

    simulacion._premiar(a, "combinacion")
    simulacion._premiar(a, "combinacion")  # el motivo no se duplica en la persona
    simulacion._encolar_dilema()

    contextos = {peticion.individuo_id: peticion.contexto for peticion in cola.peticiones}
    contexto_a = contextos[a.id]
    contexto_b = contextos[b.id]
    assert isinstance(contexto_a, dict) and isinstance(contexto_b, dict)
    assert contexto_a["persona"]["hitos"] == ["combinacion"]
    assert contexto_b["persona"]["hitos"] == []
    # La saliencia sí suma las dos veces: el hito es uno, el peso es doble.
    assert a.saliencia == 3.0
    assert b.saliencia == 0.0


def test_los_hitos_propios_sobreviven_a_reanudar() -> None:
    a, mundo = _dilema(Genoma())
    simulacion = Simulacion(mundo, SimConfig(seed=0, individuos=1, depredadores=0))
    simulacion._premiar(a, "combinacion")

    datos = simulacion._contadores_a_json()
    assert datos["hitos_individuo"] == {"1": ["combinacion"]}

    reanudada = Simulacion(_dilema(Genoma())[1], SimConfig(seed=0, individuos=1))
    reanudada._aplicar_contadores(datos)
    assert reanudada._hitos_individuo == {1: ["combinacion"]}

    # Un save viejo sin la clave no rompe: el diccionario arranca vacío.
    datos.pop("hitos_individuo")
    vieja = Simulacion(_dilema(Genoma())[1], SimConfig(seed=0, individuos=1))
    vieja._aplicar_contadores(datos)
    assert vieja._hitos_individuo == {}


def test_la_persona_acota_los_hitos_a_los_ultimos_sin_duplicados() -> None:
    individuo, _ = _situacion(Genoma())
    repetidos = ["crisis", "rescate", "crisis", "ensenanza", "tradicion", "combinacion"]

    assert describir(individuo, repetidos)["hitos"] == [
        "rescate",
        "ensenanza",
        "tradicion",
        "combinacion",
    ]

    largos = ["crisis", "rescate", "ensenanza", "tradicion", "combinacion"]
    recortados = describir(individuo, largos)["hitos"]
    assert len(recortados) == MAX_HITOS_PERSONA
    assert recortados == ["rescate", "ensenanza", "tradicion", "combinacion"]
