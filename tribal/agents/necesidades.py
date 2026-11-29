"""
Necesidades: evolución por tick y umbrales de urgencia.

La sed sube más rápido que la energía, y la salud solo cae cuando alguna de
las dos llega al límite. Cuando la salud llega a 0 el individuo muere; de eso
se encarga `tribal.sim`, no este módulo.
"""

from __future__ import annotations

from tribal.core.modelos import Genoma, Necesidades

#: Puntos de sed por tick (y de energía, que se gasta más despacio).
SED_POR_TICK = 0.16
ENERGIA_POR_TICK = 0.15
#: Carencia social por tick: más lenta que la sed, para que agruparse sea una
#: decisión periódica y no un tic que tape la búsqueda de comida.
SOCIAL_POR_TICK = 0.08
#: Salud que se pierde por tick mientras sed o energía están al límite.
DANO_SALUD = 0.6
#: Recuperación de salud por tick cuando las necesidades están cubiertas.
RECUPERACION_SALUD = 0.02
#: Simetría de la resistencia: 1.5 reduce la sed un 20 % y 0.5 la aumenta un 20 %.
SENSIBILIDAD_RESISTENCIA = 0.4
#: Umbrales de la política por defecto.
UMBRAL_SED = 60.0
UMBRAL_ENERGIA = 45.0
UMBRAL_AGOTAMIENTO = 10.0
UMBRAL_SALUD = 20.0
#: Carencia social a partir de la cual se busca al grupo.
UMBRAL_SOCIAL = 60.0
#: Puntos que quita tener un congénere a distancia social.
SACIADO_SOCIAL = 60.0


def evolucionar(
    necesidades: Necesidades,
    genoma: Genoma,
    tasa_sed: float = SED_POR_TICK,
    tasa_energia: float = ENERGIA_POR_TICK,
    tasa_salud: float = DANO_SALUD,
    tasa_social: float = SOCIAL_POR_TICK,
) -> None:
    """Un tick de homeostasis. El metabolismo escala el desgaste y la resistencia la sed.

    Las tasas llegan de `SimConfig`; los defaults son los de Fase 0 para quien
    llame a este módulo sin configuración. Con el genoma por defecto el
    resultado es exactamente el de Fase 0.
    """
    necesidades.sed = min(
        100.0, necesidades.sed + tasa_sed * genoma.metabolismo * factor_resistencia(genoma)
    )
    necesidades.energia = max(0.0, necesidades.energia - tasa_energia * genoma.metabolismo)
    necesidades.social = min(100.0, necesidades.social + tasa_social)
    if necesidades.sed >= 100.0 or necesidades.energia <= 0.0:
        necesidades.salud = max(0.0, necesidades.salud - tasa_salud * genoma.metabolismo)
    else:
        necesidades.salud = min(100.0, necesidades.salud + RECUPERACION_SALUD)


def saciar_social(necesidades: Necesidades, congenere_cerca: bool) -> None:
    """Baja la carencia social si hay alguien a distancia social.

    La proximidad la resuelve el motor, que es quien conoce las posiciones; aquí
    solo se aplica la regla: un congénere cerca sacia, uno lejos no.
    """
    if congenere_cerca:
        necesidades.social = max(0.0, necesidades.social - SACIADO_SOCIAL)


def factor_resistencia(genoma: Genoma) -> float:
    """Multiplicador de la sed: 1.0 con resistencia neutra, de 0.8 a 1.2 en los extremos."""
    return 1.0 + (1.0 - genoma.resistencia) * SENSIBILIDAD_RESISTENCIA


def sed_critica(necesidades: Necesidades) -> bool:
    return necesidades.sed >= UMBRAL_SED


def energia_baja(necesidades: Necesidades) -> bool:
    return necesidades.energia <= UMBRAL_ENERGIA


def agotado(necesidades: Necesidades) -> bool:
    """Sin energía para seguir caminando: toca parar, aunque haya hambre."""
    return necesidades.energia <= UMBRAL_AGOTAMIENTO


def salud_critica(necesidades: Necesidades) -> bool:
    return necesidades.salud <= UMBRAL_SALUD


def social_critica(necesidades: Necesidades) -> bool:
    """True si lleva demasiado tiempo sin un congénere cerca."""
    return necesidades.social >= UMBRAL_SOCIAL
