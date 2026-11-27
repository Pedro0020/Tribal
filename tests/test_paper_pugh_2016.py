"""PAPER-012: Pugh, Soros & Stanley (2016) — novedad y calidad, dos ejes.

Los algoritmos *quality-diversity* reportan dos cosas a la vez: la diversidad
(qué región del espacio se ocupa) y la calidad (cómo de bien se hace dentro de
ella). Una cultura puede ser novedosa y no servir para nada, o útil y vieja. Por
eso el informe publica `novedad` y `efecto` en secciones separadas, sin índice
combinado, y el motor no premia ni por ser nuevo ni por servir.

Estos tests fijan:

- los metadatos se citan solo si están en la copia;
- una cultura útil no gana novedad por ser útil y una novedosa no gana efecto
  por serlo (las dos direcciones de la separación);
- el estado del archivo de novedad no cambia premios ni conducta;
- la utilidad se cobra en energía, no en saliencia;
- `report culture` publica los dos ejes y el veredicto vive en `vault/` y en el
  manifiesto.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tribal.agents import saliencia
from tribal.cli import main
from tribal.config import SimConfig
from tribal.core import mundo as modulo_mundo
from tribal.core.modelos import TipoRecurso
from tribal.culture import beneficios
from tribal.culture.arbol import Nodo
from tribal.culture.efecto import reporte
from tribal.culture.grafo import Grafo
from tribal.culture.novedad import ArchivoNovedad, descriptor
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
    """Añade la raedera (catálogo, efecto bayas) colgando del guijarro."""
    grafo.agregar(
        Nodo("raedera", "litica", 2, "Raedera", "Raspa la piel.", ("guijarro",), autor=1, tick=1)
    )
    return grafo


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI leídos en la copia."""
    lineas = (RAIZ / "docs/papers/md/pugh-2016.md").read_text(encoding="utf-8").splitlines()

    assert "published: 12 July 2016" in lineas[1]  # L2
    assert "10.3389/frobt.2016.00040" in lineas[2]  # L3
    assert "Quality Diversity: a new Frontier for" in lineas[4]  # L5
    assert "evolutionary computation" in lineas[5]  # L6
    assert "Justin K. Pugh, Lisa B. Soros and Kenneth O. Stanley" in lineas[7]  # L8

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "pugh-2016")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L2-8" in verificados["fuente"]
    assert entrada["status"] == "descargado"
    assert (RAIZ / entrada["path"]).is_file()

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-pugh-2016.md").read_text(encoding="utf-8")
    assert "Pugh, Soros & Stanley (2016)" in veredicto
    assert "novedad" in veredicto
    assert "efecto" in veredicto


def test_una_cultura_util_no_gana_novedad() -> None:
    """Criterio 3 (una dirección): ser útil no cuenta como estructura nueva."""
    archivo = ArchivoNovedad([descriptor(_grafo())])

    util = _con_efecto(_grafo())
    inutil = _grafo()
    inutil.agregar(
        Nodo(
            "lasca_extra", "litica", 9, "Lasca extra", "Otra talla.", ("guijarro",), autor=1, tick=2
        )
    )

    # La huella es la misma: las dos añaden un nodo a la rama de lítica.
    assert descriptor(util) == descriptor(inutil)
    assert archivo.novedad(descriptor(util)) == archivo.novedad(descriptor(inutil)) == 0.0

    # El efecto sí distingue: solo la raedera cambia el mundo.
    mundo = modulo_mundo.crear(SEMILLA, 3)
    efecto_util = reporte(util, mundo, {"raedera": 1.25})
    efecto_inutil = reporte(inutil, mundo, {})
    assert set(efecto_util["por_nodo"]) == {"raedera"}
    assert efecto_inutil["por_nodo"] == {}


def test_una_cultura_novedosa_no_gana_efecto() -> None:
    """Criterio 3 (otra dirección): ser nueva no mejora la calidad medida."""
    archivo = ArchivoNovedad([descriptor(_con_efecto(_grafo()))])

    vieja = _con_efecto(_grafo())
    vieja.agregar(
        Nodo("lasca", "litica", 9, "Lasca", "Misma rama.", ("guijarro",), autor=1, tick=2)
    )
    nueva = _con_efecto(_grafo())
    nueva.agregar(Nodo("ritual_nuevo", "simbolico_nuevo", 0, "Ritual nuevo", "Nace aparte."))

    assert archivo.novedad(descriptor(vieja)) == 0.0
    novedad_nueva = archivo.novedad(descriptor(nueva))
    assert novedad_nueva is not None
    assert novedad_nueva > 0.0

    # Mismo nodo con efecto y mismos portadores: el efecto no cambia por ser
    # estructuralmente nueva.
    mundo = modulo_mundo.crear(SEMILLA, 3)
    mundo.individuos[0].habilidades.aprender("fabricar")
    efecto_vieja = reporte(vieja, mundo, {"raedera": 1.2})
    efecto_nueva = reporte(nueva, mundo, {"raedera": 1.2})
    assert efecto_vieja == efecto_nueva
    assert efecto_vieja["por_nodo"]["raedera"]["portadores"] == 1


def test_el_motor_no_premia_la_novedad() -> None:
    """Criterio 3: cambiar el archivo cambia la novedad, no premios ni conducta."""
    config = SimConfig(seed=SEMILLA, individuos=3, depredadores=0)
    sin_archivo = Simulacion(modulo_mundo.crear(SEMILLA, 3, config=config), config)
    con_archivo = Simulacion(modulo_mundo.crear(SEMILLA, 3, config=config), config)
    con_archivo.novedad = ArchivoNovedad([frozenset({"rama:ficticia"})])

    for _ in range(60):
        sin_archivo.step()
        con_archivo.step()

    primera = sin_archivo.resumen()
    segunda = con_archivo.resumen()

    # La novedad sí cambia: es la variable manipulada.
    assert primera["novedad"] != segunda["novedad"]
    # Nada más cambia: ni saliencia, ni efecto, ni población, ni energía.
    for clave in ("saliencia", "efecto", "poblacion_final", "nacimientos", "media_energia"):
        assert primera[clave] == segunda[clave]


def test_lo_util_no_sube_la_saliencia() -> None:
    """Criterio 3: la ventaja de una técnica se cobra en energía, no en premio."""
    sim = Simulacion(
        modulo_mundo.crear(SEMILLA, 3), SimConfig(seed=SEMILLA, individuos=3, depredadores=0)
    )
    sim.grafo.descubrir("guijarro", autor=1, tick=0)
    _con_efecto(sim.grafo)
    portador = sim.mundo.individuos[0]
    portador.habilidades.aprender("fabricar")
    ajeno = sim.mundo.individuos[1]

    situacion = beneficios.Situacion(escasez={TipoRecurso.BAYAS: 1.0})
    assert beneficios.utilidad_de(sim.grafo.nodos["raedera"], sim.grafo, situacion, 1) > 1.0
    assert sim.resumen()["efecto"]["por_nodo"]["raedera"]["portadores"] == 1

    # A 200 ticks la escasez de bayas ya está activa (t≈99), así que el portador
    # cobra la utilidad. Si el motor premiara por servir, su saliencia subiría;
    # portar una técnica útil no da peso narrativo: los dos siguen a cero.
    for _ in range(200):
        sim.step()

    assert portador.saliencia == ajeno.saliencia == 0.0
    # La tabla de premios no tiene motivo por novedad ni por utilidad.
    assert "novedad" not in saliencia.SUBIDA
    assert "utilidad" not in saliencia.SUBIDA


def test_el_reporte_publica_los_dos_ejes_sin_indice() -> None:
    """Criterio 2: novedad y efecto separados, sin puntuación combinada."""
    config = SimConfig(seed=SEMILLA, individuos=3, depredadores=0)
    sim = Simulacion(modulo_mundo.crear(SEMILLA, 3, config=config), config)
    sim.grafo.descubrir("guijarro", autor=1, tick=1)
    sim._medir_novedad()

    datos = sim.resumen()
    assert set(datos["novedad"]) == {"distancia_min", "aporta_estructura", "archivo", "estructura"}
    assert set(datos["efecto"]) == {"por_nodo", "atribucion"}
    assert not {"puntuacion", "indice", "score", "calidad_total"} & set(datos)


def test_report_culture_separa_novedad_y_efecto(capsys: pytest.CaptureFixture[str]) -> None:
    """Criterio 2: el informe de cultura enseña los dos ejes por separado."""
    assert main(["report", "culture", "--json", "--ticks", "120"]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert set(datos["novedad"]) == {"distancia_min", "aporta_estructura", "archivo", "estructura"}
    assert set(datos["efecto"]) == {"por_nodo", "atribucion"}

    assert main(["report", "culture", "--ticks", "120"]) == 0
    texto = capsys.readouterr().out
    assert "novedad  distancia_min" in texto
    assert "efecto   nodos_con_efecto" in texto
