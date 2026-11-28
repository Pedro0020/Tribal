"""PAPER-013: Dolson et al. (2019) — trayectorias de dinámica abierta (MODES).

MODES no pregunta cuánta cultura hay, sino si el sistema **sigue produciendo**
cultura distinta o se quedó quieto. Una foto del último tick no lo dice: un
grafo grande puede llevar cientos de ticks sin abrir un clúster. Estos tests
fijan cuatro cosas:

- los metadatos se leen en la copia correcta (la anterior era otro paper);
- el motor guarda una serie temporal de novedad, complejidad y nichos
  ocupados, acotada y persistente;
- la pendiente del acumulado de patrones no redundantes distingue un sistema
  estancado (0) de uno que sigue produciendo (> 0), en las dos direcciones;
- `report culture` publica la trayectoria, no solo la foto.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from tribal.cli import main
from tribal.config import SimConfig
from tribal.core import mundo as modulo_mundo
from tribal.culture import trayectoria
from tribal.culture.arbol import Nodo
from tribal.culture.grafo import Grafo
from tribal.culture.novedad import descriptor
from tribal.culture.trayectoria import TOPE_MUESTRAS, Trayectoria
from tribal.sim import Simulacion

RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 42


def _grafo() -> Grafo:
    """Lítica y fuego: dos clústeres mínimos, sin nada con efecto."""
    grafo = Grafo()
    grafo.descubrir("guijarro", autor=1, tick=0)
    grafo.descubrir("observar_rayo", autor=1, tick=0)
    return grafo


def _con_efecto(grafo: Grafo) -> Grafo:
    """Añade la raedera (catálogo, sabe `fabricar`) colgando del guijarro."""
    grafo.agregar(
        Nodo("raedera", "litica", 2, "Raedera", "Raspa la piel.", ("guijarro",), autor=1, tick=1)
    )
    return grafo


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI leídos en la copia correcta."""
    texto = (RAIZ / "docs/papers/md/dolson-2019.md").read_text(encoding="utf-8")

    assert "The MODES" in texto
    assert "Toolbox:" in texto
    assert "Measurements" in texto
    assert "of Open-Ended" in texto
    assert "in Evolving" in texto
    assert "Emily L." in texto
    assert "Dolson*" in texto
    assert "Anya E." in texto
    assert "Vostinar" in texto
    assert "Michael J. Wiser" in texto
    assert "Charles Ofria" in texto
    assert "25:50–73" in texto
    assert "Artificial Life (2019) doi:10.1162/artl_a_00280" in texto

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "dolson-2019")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L1-65" in verificados["fuente"]
    assert entrada["status"] == "descargado"
    assert entrada["path"].endswith("dolson-2019-modes.pdf")
    assert (RAIZ / entrada["path"]).is_file()
    # La copia equivocada no se borra: queda con su motivo.
    assert "descartados/dolson-2019.pdf" in entrada["motivo"]
    assert (RAIZ / "docs/papers/descartados/dolson-2019.pdf").is_file()

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-dolson-2019.md").read_text(encoding="utf-8")
    assert "MODES" in veredicto
    assert "pendiente" in veredicto
    assert "trayectoria" in veredicto


def _recorrer(aporta: Callable[[int], bool], ticks: int = 400) -> Trayectoria:
    """Simula el tick: cuenta cada aporte y anota una muestra cada intervalo."""
    serie = Trayectoria()
    for tick in range(1, ticks + 1):
        serie.contar(aporta(tick))
        if serie.toca(tick):
            serie.observar(tick, novedad=None, complejidad=0, potencial_ecologico=0)
    return serie


def test_un_sistema_estancado_tiene_pendiente_cero() -> None:
    """Criterio 3 (una dirección): deja de añadir formas y la pendiente se apaga."""
    serie = _recorrer(lambda tick: tick <= 100)
    datos = serie.a_json()

    # Produjo sus formas en el primer tramo y ninguna después.
    assert datos["primera"]["tasa_por_100"] == 90.0
    assert datos["ultima"]["tasa_por_100"] == 0.0
    assert datos["pendiente"] == 0.0
    assert datos["cambio"] < 0.0
    assert datos["veredicto"] == "estanca"


def test_un_sistema_que_sigue_produciendo_tiene_pendiente_positiva() -> None:
    """Criterio 3 (otra dirección): una forma nueva por tick mantiene la curva."""
    serie = _recorrer(lambda _tick: True)
    datos = serie.a_json()

    assert datos["ultima"]["tasa_por_100"] == 100.0
    assert datos["pendiente"] > 0.0
    assert datos["veredicto"] == "crece"


def test_sin_dos_ventanas_la_pendiente_es_none() -> None:
    """Sin denominador no se inventa un cero: no hay serie que medir."""
    datos = Trayectoria().a_json()

    assert datos["pendiente"] is None
    assert datos["primera"] is None
    assert datos["ultima"] is None
    assert datos["ventana"] is None
    assert datos["veredicto"] == "sin_datos"

    # Con una sola muestra tampoco hay tramo.
    corta = Trayectoria()
    corta.observar(10, novedad=None, complejidad=0, potencial_ecologico=0)
    assert corta.a_json()["pendiente"] is None


def test_la_serie_esta_acotada_y_sobrevive_a_guardar() -> None:
    """Criterio 2: tope FIFO, acumulado intacto y persistencia determinista."""
    serie = Trayectoria()
    serie.contar(True)
    for tick in range(0, (TOPE_MUESTRAS + 5) * trayectoria.TICKS_MUESTREO, 10):
        serie.observar(tick, novedad=None, complejidad=1, potencial_ecologico=1)

    assert len(serie.muestras) == TOPE_MUESTRAS
    assert serie.muestras[0].tick > 0
    assert serie.estructuras == 1

    guardado = serie.a_contadores()
    reabierta = Trayectoria.desde_contadores(guardado)
    assert reabierta.a_contadores() == guardado
    assert reabierta.estructuras == 1
    assert Trayectoria.desde_contadores(None).muestras == []


def test_la_complejidad_y_los_nichos_se_miden_sobre_lo_que_hay() -> None:
    """Criterio 2: complejidad = tamaño de la huella; nichos = roles en uso."""
    grafo = _con_efecto(_grafo())
    mundo = modulo_mundo.crear(SEMILLA, 3)

    # La complejidad es la huella, no el número de nodos.
    assert len(descriptor(grafo)) == 2  # dos clústeres aunque haya tres nodos

    # La raedera es un nicho solo si alguien vivo sabe fabricar.
    assert trayectoria.potencial_ecologico(grafo, mundo) == 0
    mundo.individuos[0].habilidades.aprender("fabricar")
    assert trayectoria.potencial_ecologico(grafo, mundo) == 1

    # Una técnica apagada ya no ocupa nicho aunque alguien sepa su habilidad.
    grafo.apagar("raedera", tick=5, motivo="sin portadores")
    assert trayectoria.potencial_ecologico(grafo, mundo) == 0


def test_la_complejidad_del_motor_es_la_huella_no_el_numero_de_nodos() -> None:
    """Criterio 2: un nodo redundante agranda el grafo pero no la complejidad."""
    config = SimConfig(seed=SEMILLA, individuos=3, depredadores=0)
    sim = Simulacion(modulo_mundo.crear(SEMILLA, 3, config=config), config)
    sim.grafo.descubrir("guijarro", autor=1, tick=0)
    sim.grafo.descubrir("observar_rayo", autor=1, tick=0)

    sim.mundo.tick = 10
    sim._medir_novedad()
    assert sim.resumen()["trayectoria"]["complejidad"]["final"] == 2

    # La lasca es de lítica: agranda el grafo, no abre ninguna forma.
    sim.grafo.descubrir("lasca", autor=1, tick=10)
    sim.mundo.tick = 20
    sim._medir_novedad()
    datos = sim.resumen()["trayectoria"]
    assert len(sim.grafo.nodos) == 3
    assert datos["complejidad"]["final"] == 2


def test_el_acumulado_solo_cuenta_formas_nuevas() -> None:
    """Criterio 3: la primera forma cuenta; repetirla en 40 ticks más no."""
    config = SimConfig(seed=SEMILLA, individuos=3, depredadores=0)
    sim = Simulacion(modulo_mundo.crear(SEMILLA, 3, config=config), config)
    sim.grafo.descubrir("guijarro", autor=1, tick=0)

    for tick in (10, 20, 30, 40):
        sim.mundo.tick = tick
        sim._medir_novedad()  # la misma huella en los cuatro: solo la primera suma

    assert sim.trayectoria.estructuras == 1
    assert sim.resumen()["trayectoria"]["estructuras"] == 1


def test_un_volcado_viejo_sin_trayectoria_reanuda_con_defecto() -> None:
    """Criterio 2: una partida guardada antes de esta feature no revienta."""
    config = SimConfig(seed=SEMILLA, individuos=3, depredadores=0)
    sim = Simulacion(modulo_mundo.crear(SEMILLA, 3, config=config), config)
    for _ in range(30):
        sim.step()

    guardado = sim._contadores_a_json()
    guardado.pop("trayectoria")
    otra = Simulacion(modulo_mundo.crear(SEMILLA, 3, config=config), config)
    otra._aplicar_contadores(guardado)

    datos = otra.resumen()["trayectoria"]
    assert datos["muestras"] == 0
    assert datos["estructuras"] == 0
    assert datos["pendiente"] is None


def test_una_sola_muestra_no_da_tasa() -> None:
    """Criterio 3: sin dos muestras separadas no hay pendiente que calcular."""
    muestra = trayectoria.Muestra(10, None, 0, 0, 0)

    assert trayectoria._tasa([]) is None
    assert trayectoria._tasa([muestra]) is None
    assert trayectoria._tasa([muestra, muestra]) is None  # mismo tick: sin recorrido


def test_el_motor_guarda_la_trayectoria_y_la_publica() -> None:
    """Criterio 2: serie determinista, con muestreo documentado y persistente."""
    config = SimConfig(seed=SEMILLA, individuos=12, crisis=True)
    primera = Simulacion(modulo_mundo.crear(SEMILLA, 12, config=config), config)
    segunda = Simulacion(modulo_mundo.crear(SEMILLA, 12, config=config), config)
    for _ in range(120):
        primera.step()
        segunda.step()

    datos = primera.resumen()["trayectoria"]
    assert datos["intervalo"] == trayectoria.TICKS_MUESTREO
    assert datos["muestras"] == len(datos["serie"]) == 12  # ticks 10..120
    assert all(fila[0] % trayectoria.TICKS_MUESTREO == 0 for fila in datos["serie"])
    assert datos["serie"][-1][4] == datos["estructuras"]
    assert datos["estructuras"] >= 1
    assert datos["pendiente"] is not None

    # Misma semilla y mismos ticks → misma serie.
    assert datos == segunda.resumen()["trayectoria"]

    # Reanudar conserva la serie entera y el acumulado.
    otra = Simulacion(
        modulo_mundo.crear(SEMILLA, 12, config=config),
        config,
    )
    otra._aplicar_contadores(primera._contadores_a_json())
    assert otra.resumen()["trayectoria"] == datos


def test_report_culture_publica_la_trayectoria(capsys: pytest.CaptureFixture[str]) -> None:
    """Criterio 2: el informe permite ver la curva, no solo el último tick."""
    assert main(["report", "culture", "--json", "--ticks", "120"]) == 0
    datos = json.loads(capsys.readouterr().out)

    assert set(datos["trayectoria"]) == {
        "muestras",
        "intervalo",
        "tope",
        "ventana",
        "estructuras",
        "primera",
        "ultima",
        "pendiente",
        "cambio",
        "veredicto",
        "complejidad",
        "potencial_ecologico",
        "serie",
    }
    assert datos["trayectoria"]["muestras"] >= 2
    assert datos["trayectoria"]["veredicto"] in {"crece", "estanca", "sin_datos"}
