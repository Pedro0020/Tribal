"""PAPER-011: Lehman & Stanley (2011) — novedad por distancia a un archivo.

Novelty search valora un estado por lo distinto que es de los estados ya vistos,
no por cuántas piezas acumula. Trasladado al grafo de cultura, la pregunta deja
de ser «¿cuántos nodos hay?» y pasa a ser «¿esta forma del grafo se parece a
alguna de las anteriores?».

Estos tests fijan cuatro cosas:

- los metadatos se citan solo si están en la copia; el DOI publicado no está y
  se marca como no verificado;
- el descriptor se construye con los clústeres que ya deriva `ramas`: añadir un
  nodo redundante a una rama existente no cambia la huella;
- abrir un clúster nuevo o tender una arista entre ramas sí sube la novedad;
- `resumen()["novedad"]` publica la distancia mínima y el archivo está acotado
  y viaja con la partida.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tribal.cli import main
from tribal.config import SimConfig
from tribal.core import mundo as modulo_mundo
from tribal.culture.arbol import Nodo
from tribal.culture.grafo import Grafo
from tribal.culture.novedad import (
    TOPE_ARCHIVO,
    ArchivoNovedad,
    descriptor,
    distancia,
)
from tribal.sim import Simulacion

RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 42


def _grafo_base() -> Grafo:
    """Lítica y fuego, una estructura mínima con dos clústeres."""
    grafo = Grafo()
    grafo.descubrir("guijarro", autor=1, tick=0)
    grafo.descubrir("observar_rayo", autor=1, tick=0)
    return grafo


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y revista leídos en la copia."""
    lineas = (
        (RAIZ / "docs/papers/md/lehman-stanley-2011.md").read_text(encoding="utf-8").splitlines()
    )

    assert "Abandoning Objectives: Evolution Through the Search for Novelty" in lineas[11]  # L12
    assert "Alone" in lineas[14]  # L15
    assert "Joel Lehman" in lineas[17]  # L18
    assert "Kenneth O. Stanley" in lineas[20]  # L21
    assert "1-1-2011" in lineas[9]  # L10
    assert "2011" in lineas[36]  # L37: cita recomendada (año)
    assert "Evolutionary Computation 19(2): 189" in lineas[95]  # L96

    # La copia es el depósito institucional (STARS): el DOI publicado no está.
    texto = "\n".join(lineas)
    assert "10.1162/EVCO_a_00025" not in texto
    assert "10.1162" not in texto

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "lehman-stanley-2011")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is False
    assert "L12" in verificados["fuente"]
    assert entrada["status"] == "descargado"
    assert (RAIZ / entrada["path"]).is_file()

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-lehman-stanley-2011.md").read_text(
        encoding="utf-8"
    )
    assert "Lehman & Stanley (2011)" in veredicto
    assert "Jaccard" in veredicto
    assert "archivo" in veredicto


def test_anadir_un_nodo_redundante_no_sube_la_novedad() -> None:
    """Criterio 3 (una dirección): más de lo mismo no es estructura nueva."""
    grafo = _grafo_base()
    archivo = ArchivoNovedad()
    inicial = descriptor(grafo)
    archivo.registrar(inicial)

    grafo.descubrir("lasca", autor=1, tick=1)  # litica, requisito guijarro: mismo clúster
    despues = descriptor(grafo)

    assert despues == inicial
    assert archivo.novedad(despues) == 0.0
    assert archivo.registrar(despues) is False  # deduplicado: el archivo no crece

    # Un nodo de la misma rama colgado de otro nodo de su misma rama tampoco
    # añade estructura entre clústeres.
    grafo.agregar(
        Nodo("bifaz_extra", "litica", 9, "Bifaz extra", "Otra talla.", ("lasca",), autor=1, tick=2)
    )
    assert descriptor(grafo) == inicial


def test_estructura_nueva_si_sube_la_novedad() -> None:
    """Criterio 3 (otra dirección): un clúster o una arista entre ramas cuentan."""
    base = descriptor(_grafo_base())
    archivo = ArchivoNovedad([base])

    # Clúster nuevo: una etiqueta que no existía en el estado archivado.
    con_cluster_grafo = _grafo_base()
    con_cluster_grafo.agregar(
        Nodo("ritual_nuevo", "simbolico_nuevo", 0, "Ritual nuevo", "Nace aparte.")
    )
    con_cluster = descriptor(con_cluster_grafo)
    assert "rama:simbolico_nuevo" in con_cluster
    nov_cluster = archivo.novedad(con_cluster)
    assert nov_cluster is not None
    assert nov_cluster > 0.0

    # Arista entre ramas: el nodo es de lítica pero cuelga del fuego.
    con_arista_grafo = _grafo_base()
    con_arista_grafo.agregar(
        Nodo(
            "puente",
            "litica",
            9,
            "Puente",
            "La talla que usa el fuego.",
            ("observar_rayo",),
            autor=1,
            tick=3,
        )
    )
    con_arista = descriptor(con_arista_grafo)
    assert "arista:fuego->litica" in con_arista
    nov_arista = archivo.novedad(con_arista)
    assert nov_arista is not None
    assert nov_arista > 0.0

    # La distancia es simétrica y vale 0 solo con la misma huella.
    assert distancia(con_arista, con_cluster) == distancia(con_cluster, con_arista)
    assert distancia(base, base) == 0.0


def test_el_archivo_esta_acotado_y_sobrevive_a_guardar() -> None:
    """Criterio 2: tope documentado, deduplicación y persistencia determinista."""
    archivo = ArchivoNovedad()
    assert archivo.novedad(frozenset({"rama:x"})) is None

    for indice in range(TOPE_ARCHIVO + 5):
        archivo.registrar(frozenset({f"rama:{indice}"}))

    assert len(archivo) == TOPE_ARCHIVO
    assert frozenset({"rama:0"}) not in archivo.descriptores
    assert frozenset({f"rama:{TOPE_ARCHIVO + 4}"}) in archivo.descriptores

    guardado = archivo.a_contadores()
    reabierto = ArchivoNovedad.desde_contadores(guardado)
    assert reabierto.descriptores == archivo.descriptores
    assert reabierto.a_contadores() == guardado
    assert ArchivoNovedad.desde_contadores(None).descriptores == []


def test_el_resumen_publica_la_novedad_y_el_motor_la_mide() -> None:
    """Criterio 2: `resumen()["novedad"]` y la medida del tick, sin inventar 0."""
    simulacion = Simulacion(
        modulo_mundo.crear(SEMILLA, 3),
        SimConfig(seed=SEMILLA, individuos=3, depredadores=0),
    )

    # Sin archivo previo no hay denominador: la primera medida es None.
    simulacion._medir_novedad()
    assert simulacion.resumen()["novedad"]["distancia_min"] is None
    assert simulacion.resumen()["novedad"]["aporta_estructura"] is None

    simulacion.grafo.descubrir("guijarro", autor=1, tick=1)
    simulacion._medir_novedad()
    datos = simulacion.resumen()["novedad"]
    assert set(datos) == {"distancia_min", "aporta_estructura", "archivo", "estructura"}
    assert datos["distancia_min"] == 1.0  # el archivo solo tenía el grafo vacío
    assert datos["aporta_estructura"] is True
    assert datos["estructura"] == ["rama:litica"]

    # Mientras no cambie la forma, el tick no aporta estructura.
    simulacion.grafo.descubrir("lasca", autor=1, tick=2)
    simulacion._medir_novedad()
    datos = simulacion.resumen()["novedad"]
    assert datos["distancia_min"] == 0.0
    assert datos["aporta_estructura"] is False
    assert datos["archivo"] == 2  # vacío y lítica; lasca no añadió forma

    # Reanudar conserva archivo y última medida.
    guardado = simulacion._contadores_a_json()
    otra = Simulacion(
        modulo_mundo.crear(SEMILLA, 3),
        SimConfig(seed=SEMILLA, individuos=3, depredadores=0),
    )
    otra._aplicar_contadores(guardado)
    assert otra.novedad.descriptores == simulacion.novedad.descriptores
    for clave in ("distancia_min", "aporta_estructura", "archivo"):
        assert otra.resumen()["novedad"][clave] == simulacion.resumen()["novedad"][clave]


def test_la_novedad_es_determinista_entre_corridas() -> None:
    """Criterio 2: misma semilla y mismos ticks, misma huella y misma medida."""
    config = SimConfig(seed=SEMILLA, individuos=12, crisis=True)
    primera = Simulacion(modulo_mundo.crear(SEMILLA, 12, config=config), config)
    segunda = Simulacion(modulo_mundo.crear(SEMILLA, 12, config=config), config)
    for _ in range(120):
        primera.step()
        segunda.step()

    assert primera.resumen()["novedad"] == segunda.resumen()["novedad"]
    assert primera.novedad.a_contadores() == segunda.novedad.a_contadores()
    assert primera.resumen()["novedad"]["distancia_min"] is not None


def test_report_culture_publica_la_novedad(capsys: pytest.CaptureFixture[str]) -> None:
    """Criterio 2: el informe de cultura permite consultar el archivo y la medida."""
    assert main(["report", "culture", "--json", "--ticks", "120"]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert set(datos["novedad"]) == {"distancia_min", "aporta_estructura", "archivo", "estructura"}
    assert datos["novedad"]["archivo"] >= 1
    assert isinstance(datos["novedad"]["estructura"], list)
