"""PAPER-021: Wu et al. (2025) — benchmark de memoria cultural (LongMemEval).

LongMemEval mide cinco habilidades de memoria a largo plazo con preguntas y
respuesta esperada, no con una impresión: extracción, razonamiento temporal,
actualización de conocimiento, etc. Tribal adapta la forma —tres categorías,
casos generados desde una partida con semilla fija y una métrica publicada por
categoría— y conserva la regla que importa: **un recuerdo tribal no es una
prueba**. La sonda que contradice al diario se marca con sus dos fuentes; el
sistema no devuelve el tick más reciente como si fuera el bueno.

Estos tests fijan:

- los metadatos se citan solo si están en la copia;
- el benchmark cubre recuperación, atribución y contradicción con casos reales;
- la contradicción temporal se detecta y `resolver()` no elige;
- una fuente tribal que coincide no se marca solo por ser tribal;
- `report memoria` publica la misma métrica y el veredicto vive en `vault/` y
  en el manifiesto.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tribal.cli import main
from tribal.culture.diario import Diario
from tribal.culture.grafo import Grafo
from tribal.culture.memoria import (
    CATEGORIAS,
    BenchmarkMemoria,
    Lectura,
    MemoriaCultural,
    Reclamo,
    evaluar,
)
from tribal.culture.transmision import Registro
from tribal.sim import Simulacion, run

RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 42
TICKS = 2000


@pytest.fixture(scope="module")
def simulacion() -> Simulacion:
    return run(TICKS, SEMILLA, headless=True)


def _informe(simulacion: Simulacion) -> dict[str, Any]:
    return evaluar(simulacion.grafo, simulacion.diario, simulacion.transmision)


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI leídos en la copia."""
    lineas = (RAIZ / "docs/papers/md/wu-2025.md").read_text(encoding="utf-8").splitlines()

    assert "Published as a conference paper at ICLR 2025" in lineas[38]  # L39
    assert "LONGMEMEVAL: BENCHMARKING CHAT ASSIST-" in lineas[40]  # L41
    assert "ANTS ON LONG-TERM INTERACTIVE MEMORY" in lineas[41]  # L42
    assert "Di Wu" in lineas[43]  # L44
    assert "Hongwei Wang" in lineas[43]
    assert "Kai-Wei Chang" in lineas[43]
    assert "Dong Yu" in lineas[43]

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "wu-2025")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    # La copia es el preprint de arXiv: no imprime DOI, así que no se inventa.
    assert verificados["doi"] is False
    assert entrada["arxiv"] == "2410.10813"
    assert "L39" in verificados["fuente"]
    assert "L44" in verificados["fuente"]
    assert entrada["status"] == "descargado"
    assert (RAIZ / entrada["path"].replace("\\", "/")).is_file()

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-wu-2025.md").read_text(encoding="utf-8")
    assert "encaja_parcial" in veredicto
    assert "report memoria" in veredicto


def test_el_benchmark_cubre_las_tres_categorias(simulacion: Simulacion) -> None:
    """Criterio 2: recuperación, atribución y contradicción, con partida real."""
    informe = _informe(simulacion)
    categorias = informe["categorias"]
    assert isinstance(categorias, dict)
    assert set(categorias) == set(CATEGORIAS)

    for categoria in CATEGORIAS:
        metricas = categorias[categoria]
        assert metricas["casos"] > 0, f"{categoria} sin casos: no se publica 0.0"
        assert metricas["fallos"] == 0, f"{categoria}: {metricas}"

    total = informe["total"]
    assert total["casos"] == sum(categorias[c]["casos"] for c in CATEGORIAS)
    assert total["tasa"] == 1.0
    # La métrica publicada separa «el bueno es el primero» de «está en el
    # top-3»: 85/98 y 98/98 no son lo mismo, aunque la respuesta sea correcta.
    assert total["top1"] < total["topk"]
    assert total["topk"] == total["consultadas"]
    assert total["top1_tasa"] < total["topk_tasa"]


def test_recupera_quien_descubrio_y_cuando(simulacion: Simulacion) -> None:
    """Criterio 3a: la respuesta sale del registro, no del recuerdo más parecido."""
    memoria = MemoriaCultural(simulacion.grafo, simulacion.diario, simulacion.transmision)
    nodo = simulacion.grafo.nodos["guijarro"]

    assert (
        memoria.leer("¿Quién fue el autor de Guijarro?", "nodo:guijarro", "individuo_id")
        == nodo.autor
    )
    assert memoria.leer("¿En qué tick nació Guijarro?", "nodo:guijarro", "tick") == nodo.tick
    # Abstención: una clave que no existe no se rellena con el vecino más cercano.
    assert (
        memoria.leer(
            "¿Quién fue el autor de la lanza de obsidiana?",
            "nodo:lanza_de_obsidiana",
            "individuo_id",
        )
        is None
    )


def test_las_preguntas_no_son_copias_del_registro(simulacion: Simulacion) -> None:
    """Criterio 1: las consultas reformulan y los distractores compiten."""
    memoria = MemoriaCultural(simulacion.grafo, simulacion.diario, simulacion.transmision)
    textos = {reclamo.texto.casefold() for reclamo in memoria.reclamos}
    casos = BenchmarkMemoria(memoria).casos()

    assert any(reclamo.fuente == "distractor" for reclamo in memoria.reclamos)
    for caso in casos:
        if caso.consulta:
            assert caso.pregunta.casefold() not in textos, caso.id


def test_atribuye_de_quien_se_aprendio_y_de_que_padres_nace(simulacion: Simulacion) -> None:
    """Criterio 3b: emisor de la transmisión y linaje de la combinación."""
    memoria = MemoriaCultural(simulacion.grafo, simulacion.diario, simulacion.transmision)
    eventos = simulacion.transmision.recientes()
    assert eventos
    indice = len(eventos) - 1
    evento = eventos[-1]

    assert (
        memoria.leer(
            f"¿Quién le transmitió el rasgo {evento.rasgo} a {evento.receptor} "
            f"en el tick {evento.tick}?",
            f"transmision:{indice}",
            "individuo_id",
        )
        == evento.emisor
    )

    mito = simulacion.grafo.nodos["mito"]
    assert (
        memoria.leer("¿Qué prácticas son antecesoras de Mito?", "nodo:mito", "padres")
        == mito.requisitos
    )


def _memoria_con_sonda(
    tick_sonda: int, clase: type[MemoriaCultural] = MemoriaCultural
) -> MemoriaCultural:
    grafo = Grafo()
    grafo.descubrir("guijarro", autor=3, tick=5)
    diario = Diario()
    diario.registrar(10, "primer_fuego", individuo_id=3)
    sonda = Reclamo(
        id="sonda:tribu",
        clave="hito:primer_fuego",
        texto="un recuerdo de la tribu sin diario que lo respalde",
        tick=tick_sonda,
        fuente="tribu",
    )
    return clase(grafo, diario, Registro(), sondas=(sonda,))


def test_una_sonda_tribal_que_contradice_al_diario_se_marca_y_no_se_elige() -> None:
    """Criterio 3c: dos ticks distintos se publican; no gana el más reciente."""
    memoria = _memoria_con_sonda(90)

    contradicciones = memoria.contradicciones()
    assert [conflicto.clave for conflicto in contradicciones] == ["hito:primer_fuego"]
    assert contradicciones[0].fuentes == ("diario", "tribu")
    assert memoria.resolver("hito:primer_fuego") is None
    # Leer un campo tampoco devuelve uno de los dos ticks en silencio.
    assert memoria.leer("cuando fue el primer fuego", "hito:primer_fuego", "tick") is None


def test_una_sonda_tribal_que_coincide_no_es_una_contradiccion() -> None:
    """La fuente tribal no se marca por ser tribal: se compara con el diario."""
    memoria = _memoria_con_sonda(10)

    assert memoria.contradicciones() == []
    resuelto = memoria.resolver("hito:primer_fuego")
    assert resuelto is not None
    assert resuelto.tick == 10


def test_un_leer_que_cree_a_la_tribu_rompe_el_benchmark() -> None:
    """Criterio 2: la sonda falsa solo se acierta contrastando con el diario."""

    class MemoriaCredula(MemoriaCultural):
        """`leer` mutado: devuelve el recuerdo tribal aunque contradiga."""

        def leer_detalle(self, consulta: str, clave: str, campo: str, k: int = 3) -> Lectura:
            grupo = [reclamo for reclamo in self.reclamos if reclamo.clave == clave]
            if not grupo:
                return Lectura(None, None, False, 0)
            tribal = next((reclamo for reclamo in grupo if reclamo.fuente == "tribu"), grupo[0])
            return Lectura(getattr(tribal, campo), 1, True, len(grupo))

    base = _memoria_con_sonda(10)
    control = _memoria_con_sonda(90)
    credula = _memoria_con_sonda(90, MemoriaCredula)

    def caso(memoria: MemoriaCultural) -> Any:
        benchmark = BenchmarkMemoria(base, memoria)
        return next(
            caso for caso in benchmark.casos() if caso.id == "contradiccion:tribu-falsa:sonda:tribu"
        )

    assert caso(control).acierto is True
    assert caso(credula).acierto is False


def test_dos_entradas_del_mismo_hito_unico_se_contradicen() -> None:
    """El diario no puede tener dos «primer fuego» sin que se note."""
    diario = Diario()
    diario.registrar(10, "primer_fuego", individuo_id=3)
    diario.registrar(20, "primer_fuego", individuo_id=5)

    memoria = MemoriaCultural(Grafo(), diario, Registro())

    assert "hito:primer_fuego" in {conflicto.clave for conflicto in memoria.contradicciones()}


def test_el_benchmark_ejecuta_la_rama_de_sustitucion(simulacion: Simulacion) -> None:
    """Criterio 4: la partida larga tiene un apagado y su caso se ejecuta."""
    apagados = [nodo for nodo in simulacion.grafo.nodos.values() if nodo.estado == "apagado"]
    assert apagados

    informe = _informe(simulacion)
    casos = {caso["id"]: caso for caso in informe["casos"]}
    for nodo in apagados:
        caso = casos[f"recuperacion:sustitucion:{nodo.id}"]
        assert caso["acierto"] is True
        assert caso["obtenido"] == nodo.tick_apagado


def test_el_benchmark_incluye_la_sonda_tribal(simulacion: Simulacion) -> None:
    """El informe publica la contradicción con sus dos fuentes, no una elegida."""
    informe = _informe(simulacion)
    ids = {caso["id"] for caso in informe["casos"]}
    assert any(caso_id.startswith("contradiccion:detectada:") for caso_id in ids)

    contradicciones = informe["contradicciones"]
    assert isinstance(contradicciones, list) and contradicciones
    primera = contradicciones[0]
    assert primera["clave"] == "hito:primer_fuego"
    assert primera["fuentes"] == ["diario", "tribu"]
    assert [reclamo["tick"] for reclamo in primera["reclamos"]] == [2, 52]


def test_el_benchmark_es_determinista(simulacion: Simulacion) -> None:
    assert _informe(simulacion) == _informe(simulacion)


def test_report_memoria_publica_la_metrica(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Criterio 6: el benchmark se reproduce desde el CLI, con semilla."""
    assert main(["report", "memoria", "--json", "--ticks", str(TICKS)]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["seed"] == SEMILLA
    assert datos["ticks"] == TICKS
    assert set(datos["categorias"]) == set(CATEGORIAS)
    assert datos["total"]["casos"] == datos["coste"]["casos"]
    assert all(datos["categorias"][categoria]["casos"] > 0 for categoria in CATEGORIAS)
    assert datos["total"]["top1"] < datos["total"]["topk"]
    assert datos["total"]["topk"] == datos["total"]["consultadas"]

    assert main(["report", "memoria", "--ticks", str(TICKS)]) == 0
    texto = capsys.readouterr().out
    for categoria in CATEGORIAS:
        assert categoria in texto
    assert "top1" in texto and "topk" in texto
    assert "contradiccion hito:primer_fuego" in texto
