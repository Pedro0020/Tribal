"""
Persona del decididor: quién es el individuo que viaja al prompt (auditoría C1).

El prompt era idéntico para todos: el estado decía qué pasa, pero no a quién.
Aquí se destila lo que cambia *cómo* decide alguien —genoma, temperamento,
habilidades, saliencia e hitos propios— en un diccionario compacto y
serializable. No decide nada ni cambia ninguna regla: solo describe.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from tribal.core import genoma as modulo_genoma
from tribal.core.genoma import Genoma
from tribal.core.modelos import Individuo

#: Tope de hitos propios en el prompt: los últimos, que son los más recientes.
MAX_HITOS_PERSONA = 4


def describir(individuo: Individuo, hitos: Iterable[str] = ()) -> dict[str, Any]:
    """La persona de este individuo: genoma, temperamento, saber, peso e historia.

    `hitos` son los motivos ganados por el individuo (no por la tribu); se
    acotan a los últimos `MAX_HITOS_PERSONA` y se deduplican para que el texto
    no repita la misma crisis. Todo es serializable a JSON.
    """
    return {
        "genoma": _rasgos(individuo.genoma),
        "temperamento": modulo_genoma.temperamento(individuo.genoma),
        "habilidades": sorted(individuo.habilidades.conocidas),
        "saliencia": round(individuo.saliencia, 2),
        "hitos": _ultimos_sin_repetir(hitos),
    }


def _rasgos(genoma: Genoma) -> dict[str, float]:
    """Los rasgos que el prompt necesita redondeados: cómo decide esta persona."""
    return {
        "inteligencia": round(genoma.inteligencia, 2),
        "divergencia": round(genoma.divergencia, 2),
        "fuerza": round(genoma.fuerza, 2),
    }


def _ultimos_sin_repetir(hitos: Iterable[str]) -> list[str]:
    """Los últimos `MAX_HITOS_PERSONA`, sin duplicados y en orden de llegada."""
    unicos: list[str] = []
    for hito in hitos:
        if hito not in unicos:
            unicos.append(hito)
    return unicos[-MAX_HITOS_PERSONA:]
