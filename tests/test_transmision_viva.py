"""Transmisión en calma (TRANSMISION-VIVA): nace apagada, mide y no toca la crisis.

Hasta PAPER-001 la fidelidad se medía sobre un canal casi muerto: sin crisis no
había habilidad que enseñar (todo vivo nace solo con `recolectar` y las
combinaciones exigen sequía) y la imitación de habilidad solo se disparaba al
comer, así que en calma el canal de enseñanza daba 0 eventos y el de imitación
solo copiaba nodos situacionales.

La feature se enciende con `SimConfig.transmision_viva` (o `--transmision-viva`)
y añade dos piezas, solo en calma:

- `Simulacion._practicar` da el oficio de la rama a quien descubre su nodo: es
  la fuente de heterogeneidad en calma;
- quien ve practicar un oficio (tallar, frotar madera, hablar, cuidar, pintar)
  lo puede imitar, no solo quien ve comer.

Los tests fijan las cuatro cosas que puede romper un cambio así: que apagada no
mueve nada, que encendida hay volumen, que la imitación de habilidad **aparece**
(no que su fidelidad cambie) y que la semilla sigue mandando. El bloque de crisis
de `test_transmision_fidelidad` y la puerta de extinciones de `test_divergencia`
son la otra mitad del contrato: el guard `_en_crisis()` los deja intactos con el
flag encendido.
"""

from __future__ import annotations

from typing import Any

import pytest

from tribal.config import SimConfig
from tribal.sim import run

#: Semilla y tamaño de la corrida medida. La misma que publica el veredicto.
SEED = 1
TICKS = 1200


def _calma(seed: int = SEED, ticks: int = TICKS, *, viva: bool) -> dict[str, Any]:
    return run(
        ticks,
        seed,
        headless=True,
        config=SimConfig(seed=seed, crisis=False, transmision_viva=viva),
    ).resumen()


def test_la_feature_nace_apagada_y_la_calma_no_se_mueve() -> None:
    """El default es `False`: sin el flag no hay canal nuevo ni cifra que cambie."""
    assert SimConfig().transmision_viva is False

    resumen = _calma(viva=False)
    canales = resumen["transmision"]["canales"]
    assert canales["ensenanza"]["eventos"] == 0
    # Sin denominador no se publica 0.0: el informe dice n/a (`None`).
    assert canales["ensenanza"]["fidelidad"] is None
    assert canales["ensenanza"]["perdida"] is None
    assert canales["imitacion"] == {
        "integro": 12206,
        "degradado": 0,
        "perdido": 0,
        "eventos": 12206,
        "fidelidad": 1.0,
        "perdida": 0.0,
    }
    # Cero eventos de habilidad: el canal de imitación coincide con las copias
    # de nodo que ya contaba `imitaciones`.
    assert resumen["imitaciones"] == canales["imitacion"]["eventos"]


def test_con_el_flag_la_ensenanza_tiene_volumen_y_fidelidad() -> None:
    """Bloque anclado (seed 1, 1200 ticks): antes 0 eventos; ahora 106 / 0.368."""
    canales = _calma(viva=True)["transmision"]["canales"]

    assert canales["ensenanza"] == {
        "integro": 39,
        "degradado": 0,
        "perdido": 67,
        "eventos": 106,
        "fidelidad": 0.368,
        "perdida": 0.632,
    }
    assert canales["imitacion"]["fidelidad"] == 0.999


@pytest.mark.parametrize(("seed", "eventos"), [(1, 22), (2, 15), (3, 6)])
def test_con_el_flag_aparece_el_canal_de_habilidad(seed: int, eventos: int) -> None:
    """La imitación de habilidad pasa de 0 eventos: eso es que aparece el canal.

    No es que la fidelidad de la imitación cambie: el canal completo sigue en
    ~1.0 porque el grueso son copias de nodo. Lo nuevo son los eventos que no
    cuentan como `imitaciones` (copias de nodo).
    """
    resumen = _calma(seed=seed, viva=True)
    canal = resumen["transmision"]["canales"]["imitacion"]

    assert canal["eventos"] - resumen["imitaciones"] == eventos
    assert canal["fidelidad"] >= 0.999


def test_el_guard_de_crisis_deja_el_bloque_anclado_con_el_flag_encendido() -> None:
    """En crisis el mecanismo no se aplica: 8 eventos / 0.375 siguen intactos."""
    canales = run(
        900,
        1,
        headless=True,
        config=SimConfig(seed=1, crisis=True, transmision_viva=True),
    ).resumen()["transmision"]["canales"]

    assert canales["ensenanza"] == {
        "integro": 3,
        "degradado": 0,
        "perdido": 5,
        "eventos": 8,
        "fidelidad": 0.375,
        "perdida": 0.625,
    }


def test_la_calma_no_rompe_el_determinismo_por_semilla() -> None:
    """Misma semilla y mismo flag, mismos eventos: todo sale de `Mundo.azar`."""
    primera = _calma(ticks=600, viva=True)["transmision"]
    segunda = _calma(ticks=600, viva=True)["transmision"]

    assert primera == segunda
