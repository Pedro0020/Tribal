"""
Prestigio: la reputación que un individuo gana ayudando o enseñando.

No es la saliencia. La saliencia (`tribal.agents.saliencia`) es peso narrativo
—protagonismo—, y derivar de ella la reputación no discriminaba: en la medición
de SOCIAL (history, 2026-11-21) casi nunca había dos practicantes visibles y,
cuando los había, el más saliente era el observado, así que la imitación no
elegía a nadie. El prestigio es un estado propio del individuo: sube con actos
que benefician a otro —enseñar, cuidar— y decae por tick con una tasa
constante, para que una reputación vieja no compita con una reciente.

Lo usa `core.acciones._imitar`: con dos practicantes visibles de la misma
habilidad, el observador copia al de más prestigio. Sin prestigio que
diferencie, el desempate cae en la cercanía y luego en el id, así que la
conducta sigue siendo determinista.
"""

from __future__ import annotations

from tribal.core.modelos import Individuo

#: Cuánto sube el prestigio por cada acto. Enseñar pesa más que acompañar a un
#: herido: es transmisión de una técnica, no solo compañía.
SUBIDA: dict[str, float] = {
    "ensenanza": 0.5,
    "rescate": 0.3,
}
#: Factor de decaimiento por tick: una reputación de 1.0 tarda ~693 ticks en
#: valer 0.5. Determinista, sin azar: dos corridas con la misma semilla miden
#: el mismo prestigio.
DECAIMIENTO = 0.999
#: Techo: el prestigio separa a unos de otros y no crece sin límite.
PRESTIGIO_MAX = 10.0


def subir(individuo: Individuo, motivo: str) -> None:
    """Suma el prestigio de un acto, con techo. Un motivo desconocido es un error."""
    if motivo not in SUBIDA:
        raise ValueError(f"motivo de prestigio desconocido: {motivo!r}")
    individuo.prestigio = min(PRESTIGIO_MAX, individuo.prestigio + SUBIDA[motivo])


def decaer(individuo: Individuo) -> None:
    """Un tick de olvido: la reputación se gana, pero no se conserva sola."""
    individuo.prestigio *= DECAIMIENTO
