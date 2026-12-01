"""
Esquema de la respuesta del LLM y validación de la decisión.

El contrato de Fase 2 no es «el modelo genera la acción» sino «elige entre 2–4
candidatas» (`vault/01_PROYECTO/viabilidad-modelo.md`). Por eso el esquema fija
el esqueleto —`accion` dentro del vocabulario real de `core.acciones`— y deja
libres los textos (`objetivo`, `razon`, `dialogo`): constriñe coherencia, no
dirección (stack §8). El modelo es un **selector heurístico acotado**, no un
homínido simulado ni un sustituto de una persona (`PAPER-020`).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast, get_args

from tribal.core.acciones import NombreAccion
from tribal.culture.lenguaje import registro

#: Vocabulario real del motor; no se duplican los strings a mano.
ACCIONES: tuple[str, ...] = get_args(NombreAccion)

#: Campos de texto libre, en el orden en que se validan.
CAMPOS_TEXTO = ("objetivo", "razon", "dialogo")

#: JSON schema que viaja en `format` a Ollama. Fija los nombres de los campos y
#: la acción; los textos quedan libres para que el modelo pueda sorprender.
ESQUEMA_RESPUESTA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "accion": {"type": "string", "enum": list(ACCIONES)},
        "objetivo": {"type": "string"},
        "razon": {"type": "string"},
        "dialogo": {"type": "string"},
    },
    "required": ["accion", *CAMPOS_TEXTO],
    "additionalProperties": False,
}


def esquema_para(candidatas: Sequence[str], *, enum: bool = True) -> dict[str, Any]:
    """Mismo esqueleto que `ESQUEMA_RESPUESTA`, con el `enum` de las candidatas.

    El modelo no puede inventar una acción fuera de las que las reglas
    consideran viables en este estado (contrato F2-CONTRATO). Con `enum=False`
    el tipo y el resto del contrato se mantienen y solo se omite la lista: es
    el brazo de comparación para medir cuánto constriñe el decodificador.
    """
    esquema = dict(ESQUEMA_RESPUESTA)
    propiedades = dict(esquema["properties"])
    propiedades["accion"] = (
        {"type": "string", "enum": list(candidatas)} if enum else {"type": "string"}
    )
    esquema["properties"] = propiedades
    return esquema


SISTEMA = (
    "Eres un selector heurístico acotado entre las acciones candidatas de una "
    "simulación de una tribu paleolítica. No eres un homínido ni un sustituto "
    "de una persona: no simulas experiencia ni intención humana. El estado trae "
    "`persona` con el genoma, las habilidades, la saliencia y los hitos de un "
    "individuo; úsala como contexto de la heurística. No inventes una acción: "
    "elige exactamente una de las acciones candidatas, que son las únicas que "
    "el motor considera viables, y el motor valida la elección. Devuelve solo "
    "un objeto JSON con los campos accion, objetivo, razon y dialogo. `razon` "
    "explica la elección en una frase; `dialogo` es lo que dice (cadena vacía "
    "si no habla)."
)

#: Cronista de concepto §10: no decide nada, solo pone una frase al hito.
SISTEMA_NARRACION = (
    "Redactas la crónica de una tribu paleolítica: escribes una sola frase en "
    "español sobre el hito que se te describe, sin diálogo. No decides ni "
    "interpretas el mecanismo, solo pones la frase. Devuelve solo un objeto "
    "JSON con el campo texto."
)
#: JSON schema de la narración. El campo es libre; el esqueleto no.
ESQUEMA_NARRACION: dict[str, Any] = {
    "type": "object",
    "properties": {"texto": {"type": "string"}},
    "required": ["texto"],
    "additionalProperties": False,
}

#: Conversador (concepto §6): la réplica a lo que acaba de decir otro.
SISTEMA_DIALOGO = (
    "Redactas la réplica de un homínido de una tribu paleolítica a lo que acaba "
    "de decirle alguien del grupo: escribes el texto, no simulas su mente ni "
    "sus intenciones. Obedece el registro que se te indica: `gestos` es un "
    "gesto sin palabras, `proto_palabras` son dos o tres palabras y "
    "`vocabulario` es una frase completa. Devuelve solo un objeto JSON con el "
    "campo texto."
)
#: JSON schema de la réplica. Solo `texto`: el motor impone después el registro,
#: y el sobre `{texto}` es el mismo que ya despachan los backends de test.
ESQUEMA_DIALOGO: dict[str, Any] = {
    "type": "object",
    "properties": {"texto": {"type": "string"}},
    "required": ["texto"],
    "additionalProperties": False,
}

#: El que cuenta el mito (E3): el motor le da el nodo y lo que ha pasado.
SISTEMA_RELATO = (
    "Redactas el relato que cuenta una tribu paleolítica sobre un nodo de su "
    "cultura recién nacido —un rito o un mito— y lo que la tribu ha vivido: "
    "escríbelo en tercera persona, en dos o tres frases, atado a esos hechos. "
    "No expliques el encargo. Devuelve solo un objeto JSON con el campo texto."
)
#: JSON schema del relato. Como el del cronista, solo `texto`: el motor valida.
ESQUEMA_RELATO: dict[str, Any] = {
    "type": "object",
    "properties": {"texto": {"type": "string"}},
    "required": ["texto"],
    "additionalProperties": False,
}

#: El que nombra la era (auditoría F3): un resumen, no una etapa que se imponga.
SISTEMA_ERA = (
    "Redactas la crónica de una tribu paleolítica. Te doy lo que la tribu ha "
    "vivido hasta ahora —sus clústeres de cultura, sus hitos, su población— y "
    "escribes en una sola frase en qué era está: un resumen de lo que ya pasó, "
    "no un plan. No expliques el encargo. Devuelve solo un objeto JSON con el "
    "campo era."
)
#: JSON schema de la era. Campo propio (`era`) para que el backend distinga el
#: canal de la narración y del relato.
ESQUEMA_ERA: dict[str, Any] = {
    "type": "object",
    "properties": {"era": {"type": "string"}},
    "required": ["era"],
    "additionalProperties": False,
}

#: Inventor de concepto §10: propone un cruce, no escribe en el grafo. No lleva
#: `rama`: el modelo no elige categoría, la deriva `culture.ramas` al nacer.
SISTEMA_PROPUESTA = (
    "Redactas la propuesta de una técnica nueva de una tribu paleolítica: "
    "combina exactamente dos técnicas que ya están activas. No propongas una "
    "técnica que ya exista. Devuelve solo un objeto JSON con los campos id, "
    "requisitos, titulo y contenido."
)
#: JSON schema de la propuesta. El motor valida la plausibilidad después.
ESQUEMA_PROPUESTA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "requisitos": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 2,
            "maxItems": 2,
        },
        "titulo": {"type": "string"},
        "contenido": {"type": "string"},
    },
    "required": ["id", "requisitos", "titulo", "contenido"],
    "additionalProperties": False,
}

#: Few-shot del prompt: dos dilemas resueltos para que el modelo copie el
#: formato de elección, no el contenido.
EJEMPLOS: tuple[dict[str, Any], ...] = (
    {
        "estado": {"energia": 30, "sed": 80, "cerca": ["agua"]},
        "candidatas": ("beber", "descansar", "comer"),
        "accion": "beber",
        "objetivo": "la orilla",
        "razon": "la sed aprieta más que el cansancio",
        "dialogo": "",
    },
    {
        "estado": {"energia": 70, "sed": 20, "vecino": "herido"},
        "candidatas": ("cuidar", "hablar", "comer"),
        "accion": "cuidar",
        "objetivo": "el vecino herido",
        "razon": "está a un paso y perderlo debilita al grupo",
        "dialogo": "aguanta, que ya pasa",
    },
)


@dataclass(frozen=True, slots=True)
class Decision:
    """Lo que el motor puede aplicar: una acción del vocabulario y su relato."""

    accion: NombreAccion
    objetivo: str
    razon: str
    dialogo: str


@dataclass(frozen=True, slots=True)
class ErrorValidacion:
    """Respuesta que no cumple el esquema. Se devuelve, no se lanza."""

    motivo: str


def validar(datos: object) -> Decision | ErrorValidacion:
    """Comprueba el esqueleto y devuelve la decisión o el motivo del fallo."""
    if not isinstance(datos, Mapping):
        return ErrorValidacion("la respuesta no es un objeto JSON")

    extra = set(datos) - {"accion", *CAMPOS_TEXTO}
    if extra:
        return ErrorValidacion(f"campos no permitidos: {', '.join(sorted(map(str, extra)))}")

    accion = datos.get("accion")
    if not isinstance(accion, str):
        return ErrorValidacion("falta 'accion' o no es texto")
    if accion not in ACCIONES:
        return ErrorValidacion(f"accion fuera del vocabulario: {accion!r}")

    textos: dict[str, str] = {}
    for campo in CAMPOS_TEXTO:
        valor = datos.get(campo)
        if not isinstance(valor, str):
            return ErrorValidacion(f"falta '{campo}' o no es texto")
        textos[campo] = valor

    return Decision(
        accion=cast(NombreAccion, accion),
        objetivo=textos["objetivo"],
        razon=textos["razon"],
        dialogo=textos["dialogo"],
    )


def construir_prompt(
    estado: Mapping[str, Any] | str,
    candidatas: Sequence[str],
    ejemplos: Sequence[Mapping[str, Any]] = EJEMPLOS,
) -> list[dict[str, str]]:
    """Mensajes de `/api/chat`: sistema + few-shot + el dilema de este tick.

    `estado` es un diccionario plano o una frase ya redactada. Las candidatas
    son las únicas acciones que el motor considera viables ahora; el modelo
    elige una, no las inventa.
    """
    mensajes: list[dict[str, str]] = [{"role": "system", "content": SISTEMA}]
    for ejemplo in ejemplos:
        mensajes.append(
            {"role": "user", "content": _texto(ejemplo["estado"], ejemplo["candidatas"])}
        )
        mensajes.append(
            {
                "role": "assistant",
                "content": json.dumps(
                    {
                        "accion": ejemplo["accion"],
                        "objetivo": ejemplo["objetivo"],
                        "razon": ejemplo["razon"],
                        "dialogo": ejemplo["dialogo"],
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                ),
            }
        )
    mensajes.append({"role": "user", "content": _texto(estado, candidatas)})
    return mensajes


def _texto(estado: Mapping[str, Any] | str, candidatas: Sequence[str]) -> str:
    cuerpo = (
        estado
        if isinstance(estado, str)
        else json.dumps(estado, ensure_ascii=False, sort_keys=True)
    )
    return (
        f"Estado: {cuerpo}\n"
        f"Acciones candidatas: {', '.join(candidatas)}\n"
        "Elige exactamente una candidata y responde con el JSON del esquema."
    )


def construir_prompt_narracion(
    hito: str, contexto: Mapping[str, Any] | str
) -> list[dict[str, str]]:
    """Mensajes de `/api/chat` para el cronista: el hito y el estado del tick.

    No lleva candidatas: aquí el modelo no elige, solo redacta lo que el motor
    ya decidió que pasó.
    """
    estado = (
        contexto
        if isinstance(contexto, str)
        else json.dumps(contexto, ensure_ascii=False, sort_keys=True)
    )
    return [
        {"role": "system", "content": SISTEMA_NARRACION},
        {
            "role": "user",
            "content": f"Hito: {hito}\nEstado: {estado}\nEscribe una sola frase y responde "
            "con el JSON del esquema.",
        },
    ]


def construir_prompt_dialogo(
    hablante: int,
    oyente: int,
    nivel_lenguaje: int,
    previo: str,
    contexto: Mapping[str, Any] | str,
) -> list[dict[str, str]]:
    """Mensajes de `/api/chat` para la réplica de un diálogo.

    El registro viaja en el prompt para que el modelo no gaste palabras de más,
    pero quien manda es el motor: `culture.lenguaje.formatear` recorta la
    respuesta al mismo nivel, así que el prompt no puede ampliarlo.
    """
    estado = (
        contexto
        if isinstance(contexto, str)
        else json.dumps(contexto, ensure_ascii=False, sort_keys=True)
    )
    return [
        {"role": "system", "content": SISTEMA_DIALOGO},
        {
            "role": "user",
            "content": f"Hablante: {hablante}\nOyente: {oyente}\n"
            f"Registro: {registro(nivel_lenguaje)}\nTurno previo: {previo}\n"
            f"Estado: {estado}\nResponde con el JSON del esquema.",
        },
    ]


def construir_prompt_relato(contexto: Mapping[str, Any] | str) -> list[dict[str, str]]:
    """Mensajes de `/api/chat` para el que cuenta el mito o el rito (E3).

    El contexto es plano —el nodo y la historia de la partida—, nunca objetos
    vivos del mundo: el modelo pone el texto y el motor lo valida con el grafo
    de este tick.
    """
    estado = (
        contexto
        if isinstance(contexto, str)
        else json.dumps(contexto, ensure_ascii=False, sort_keys=True)
    )
    return [
        {"role": "system", "content": SISTEMA_RELATO},
        {
            "role": "user",
            "content": f"Estado: {estado}\nCuenta el relato y responde con el JSON del esquema.",
        },
    ]


def construir_prompt_era(contexto: Mapping[str, Any] | str) -> list[dict[str, str]]:
    """Mensajes de `/api/chat` para el cronista de la era (auditoría F3).

    El contexto es plano —clústeres, hitos, población, tick—: lo que ya ocurrió.
    El motor valida después; la era no decide nada.
    """
    estado = (
        contexto
        if isinstance(contexto, str)
        else json.dumps(contexto, ensure_ascii=False, sort_keys=True)
    )
    return [
        {"role": "system", "content": SISTEMA_ERA},
        {
            "role": "user",
            "content": f"Estado: {estado}\nNombra la era y responde con el JSON del esquema.",
        },
    ]


def construir_prompt_propuesta(contexto: Mapping[str, Any] | str) -> list[dict[str, str]]:
    """Mensajes de `/api/chat` para el inventor: nodos activos y qué ya existe.

    El contexto es plano y serializable (ids y ramas), nunca objetos vivos del
    mundo: el modelo propone y el motor valida con el grafo de este tick.
    """
    estado = (
        contexto
        if isinstance(contexto, str)
        else json.dumps(contexto, ensure_ascii=False, sort_keys=True)
    )
    return [
        {"role": "system", "content": SISTEMA_PROPUESTA},
        {
            "role": "user",
            "content": f"Estado: {estado}\nPropón un nodo nuevo y responde con el JSON del "
            "esquema.",
        },
    ]
