"""PAPER-008: Winterhalder (1986) — el reparto como reducción de varianza.

El paper modela el reparto de comida como un seguro: agrupar y dividir las
capturas de foragers independientes reduce la varianza del consumo per cápita
y, con ella, la probabilidad de inanición. No hay premio para el que comparte:
la energía sale de su reserva y entra en la del otro, así que la media del
grupo no sube por dar.

Estos tests fijan cinco cosas:

- los metadatos se leen en la copia antes de citarla;
- `compartir` mueve energía exactamente y no toca saliencia ni habilidades;
- el motor lo usa sin premiar al dador, y la abstención (`reparto=false`) lo
  apaga para poder medir el contraste;
- con capturas estocásticas idénticas, el reparto baja el CV del consumo y
  los ticks de riesgo sin ser una bonificación;
- la telemetría y el estado guardado son deterministas.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import pytest

from tribal.config import SimConfig
from tribal.core import acciones
from tribal.core.genoma import Genoma
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.sim import Simulacion, run

RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 42
ANCHO = 8
ALTO = 8


def _mundo(individuos: list[Individuo], *, seed: int = 0) -> Mundo:
    return Mundo(
        ancho=ANCHO,
        alto=ALTO,
        tiles=[[TipoTile.HIERBA for _ in range(ANCHO)] for _ in range(ALTO)],
        recursos=[],
        individuos=individuos,
        azar=random.Random(seed),
    )


def _individuo(id_: int, *, energia: float = 100.0, x: float = 3.0, y: float = 3.0) -> Individuo:
    return Individuo(
        id=id_,
        sexo="m" if id_ % 2 else "f",
        genoma=Genoma(),
        necesidades=Necesidades(energia=energia),
        x=x,
        y=y,
        edad=300,
    )


def _cv(valores: list[float]) -> float:
    media = sum(valores) / len(valores)
    varianza = sum((valor - media) ** 2 for valor in valores) / len(valores)
    return (varianza**0.5) / media if media else 0.0


def _repartir_todo(mundo: Mundo, consumo: dict[int, float]) -> None:
    """Reparte hasta que nadie tenga excedente y un vecino con hambre."""
    for _ in range(len(mundo.individuos)):
        cambio = False
        for dador in sorted(mundo.individuos, key=lambda uno: (-uno.necesidades.energia, uno.id)):
            receptor = acciones.candidato_a_recibir(dador, mundo)
            if receptor is None:
                continue
            antes_dador = dador.necesidades.energia
            antes_receptor = receptor.necesidades.energia
            if acciones.compartir(dador, mundo, receptor):
                dado = antes_dador - dador.necesidades.energia
                recibido = receptor.necesidades.energia - antes_receptor
                consumo[dador.id] -= dado
                consumo[receptor.id] += recibido
                cambio = True
        if not cambio:
            break


def _banda(seed: int, *, reparto: bool, n: int = 8, ticks: int = 1200) -> tuple[float, float, int]:
    """Capturas independientes y estocásticas con y sin reparto.

    La matriz de capturas se genera una vez con la semilla y se usa igual en
    los dos brazos: la única diferencia es el reparto. El riesgo es el número
    de ticks en que la energía toca cero, que es la inanición del paper.
    """
    azar = random.Random(seed)
    capturas = [[azar.choice([0.0, 40.0]) for _ in range(n)] for _ in range(ticks)]
    mundo = _mundo([_individuo(indice + 1) for indice in range(n)], seed=seed)
    consumo = {individuo.id: 0.0 for individuo in mundo.individuos}
    riesgo = 0
    for tick in range(ticks):
        for posicion, individuo in enumerate(mundo.individuos):
            individuo.necesidades.energia = max(0.0, individuo.necesidades.energia - 15.0)
            if individuo.necesidades.energia <= 0.0:
                riesgo += 1
            antes = individuo.necesidades.energia
            individuo.necesidades.energia = min(100.0, antes + capturas[tick][posicion])
            # Consumo realizado: la energía que de verdad entra, sin el tope.
            consumo[individuo.id] += individuo.necesidades.energia - antes
        if reparto:
            _repartir_todo(mundo, consumo)
    media = sum(consumo.values()) / n
    return media, _cv(list(consumo.values())), riesgo


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autor, año, revista y DOI leídos en la copia."""
    lineas = (RAIZ / "docs/papers/md/winterhalder-1986.md").read_text(encoding="utf-8").splitlines()

    assert "Diet choice, risk, and food sharing in a stochastic environment" in lineas[4]  # L5
    assert "Journal of Anthropological Archaeology, 5(4)" in lineas[10]  # L11
    assert "Winterhalder, Bruce" in lineas[16]  # L17
    assert "1986-12-01" in lineas[19]  # L20
    assert "10.1016/0278-4165(86)90017-6" in lineas[22]  # L23
    assert "369-392" in lineas[38]  # L39

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "winterhalder-1986")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L5" in verificados["fuente"]
    assert "L23" in verificados["fuente"]
    assert entrada["veredicto_reparto"]["veredicto"] == "encaja"
    assert entrada["status"] == "descargado"

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-winterhalder-1986.md").read_text(
        encoding="utf-8"
    )
    assert "Winterhalder (1986)" in veredicto
    assert "varianza" in veredicto


def test_compartir_no_crea_energia_ni_bonificacion() -> None:
    """Criterio 3: la energía se mueve, no se crea; el dador no gana nada."""
    dador = _individuo(1, energia=90.0)
    receptor = _individuo(2, energia=20.0, x=3.5)
    mundo = _mundo([dador, receptor])
    antes = dador.necesidades.energia + receptor.necesidades.energia

    assert acciones.candidato_a_recibir(dador, mundo) is receptor
    assert acciones.compartir(dador, mundo, receptor) is True

    assert dador.necesidades.energia == pytest.approx(80.0)
    assert receptor.necesidades.energia == pytest.approx(30.0)
    assert dador.necesidades.energia + receptor.necesidades.energia == pytest.approx(antes)
    assert dador.saliencia == 0.0 and receptor.saliencia == 0.0
    assert not dador.habilidades.conocidas and not receptor.habilidades.conocidas

    # Sin excedente no hay reparto, y un vecino saciado no es receptor.
    pobre = _individuo(3, energia=40.0)
    assert acciones.compartir(pobre, mundo, receptor) is False
    saciado = _individuo(4, energia=90.0)
    assert acciones.candidato_a_recibir(dador, _mundo([dador, saciado])) is None


def test_el_motor_reparte_sin_premiar_al_que_comparte() -> None:
    """Criterio 3: el tick usa el reparto y no le da saliencia ni hito al dador."""
    dador = _individuo(1, energia=90.0)
    receptor = _individuo(2, energia=20.0, x=3.5)
    simulacion = Simulacion(
        _mundo([dador, receptor]),
        SimConfig(seed=SEMILLA, individuos=2, depredadores=0, reparto=True),
    )

    simulacion.step()

    datos = simulacion.resumen()["reparto"]
    assert datos["eventos"] == 1
    assert datos["activo"] is True
    assert datos["energia_transferida"] == pytest.approx(10.0)
    assert dador.necesidades.energia == pytest.approx(79.85)
    assert receptor.necesidades.energia == pytest.approx(29.85)
    # Lo único que gasta cada uno es el metabolismo del tick: no hay premio.
    total = dador.necesidades.energia + receptor.necesidades.energia
    assert total == pytest.approx(109.7)
    assert dador.saliencia == 0.0 and receptor.saliencia == 0.0
    assert simulacion.resumen()["saliencia"]["top"] == []
    assert not simulacion._hitos_individuo


def test_sin_reparto_la_ablacion_no_transfiere() -> None:
    """Criterio 2: `reparto=false` mide el mismo mundo sin el mecanismo."""
    dador = _individuo(1, energia=90.0)
    receptor = _individuo(2, energia=20.0, x=3.5)
    simulacion = Simulacion(
        _mundo([dador, receptor]),
        SimConfig(seed=SEMILLA, individuos=2, depredadores=0, reparto=False),
    )

    simulacion.step()

    datos = simulacion.resumen()["reparto"]
    assert datos["activo"] is False
    assert datos["eventos"] == 0
    assert dador.necesidades.energia == pytest.approx(89.85)
    assert receptor.necesidades.energia == pytest.approx(19.85)


def test_la_ventaja_es_menos_varianza_y_menos_riesgo() -> None:
    """Criterio 4: con las mismas capturas, el reparto baja CV y riesgo.

    La media no es el premio: la energía que uno da la recibe el otro. Puede
    subir algo porque sin reparto la reserva llena desperdicia captura en el
    tope de 100; no por una bonificación al que comparte.
    """
    media_sin, cv_sin, riesgo_sin = _banda(1, reparto=False)
    media_con, cv_con, riesgo_con = _banda(1, reparto=True)

    assert cv_con < cv_sin / 2
    assert riesgo_con < riesgo_sin / 10
    assert media_con == pytest.approx(media_sin, rel=0.05)


def test_reparto_determinista_y_sin_denominador() -> None:
    """Criterio 7: misma semilla, mismo reparto; sin dos vivos, `None`."""
    config = SimConfig(seed=7, individuos=12, reparto=True)
    primera = run(300, 7, headless=True, config=config).resumen()["reparto"]
    segunda = run(300, 7, headless=True, config=config).resumen()["reparto"]
    assert primera == segunda

    solo = Simulacion(
        _mundo([_individuo(1)]),
        SimConfig(seed=7, individuos=1, depredadores=0, reparto=True),
    )
    datos = solo.resumen()["reparto"]
    assert datos["energia_varianza"] is None
    assert datos["energia_cv"] is None
    assert datos["consumo_medio"] is None

    # Los contadores nuevos viajan con la partida y las claves viejas no fallan.
    guardado = solo._contadores_a_json()
    otra = Simulacion(
        _mundo([_individuo(1)]),
        SimConfig(seed=7, individuos=1, depredadores=0, reparto=True),
    )
    otra._aplicar_contadores(guardado)
    assert otra.repartos == solo.repartos
    assert otra.energia_repartida == solo.energia_repartida
    assert otra.muertes_inanicion == solo.muertes_inanicion
    assert otra._consumo == solo._consumo
    assert otra._ticks_vivo == solo._ticks_vivo


def test_el_resumen_publica_el_reparto_con_sus_medidas() -> None:
    """Criterio 2: el resumen expone transferencias, CV y muertes por inanición."""
    datos: dict[str, Any] = run(
        600, SEMILLA, headless=True, config=SimConfig(seed=SEMILLA, individuos=12, reparto=True)
    ).resumen()["reparto"]
    assert set(datos) == {
        "activo",
        "eventos",
        "energia_transferida",
        "consumo_medio",
        "consumo_varianza",
        "consumo_cv",
        "energia_varianza",
        "energia_cv",
        "muertes_inanicion",
    }
    assert datos["activo"] is True
    assert datos["eventos"] > 0
    assert datos["consumo_cv"] is not None
    assert datos["energia_cv"] is not None
    assert datos["muertes_inanicion"] >= 0
