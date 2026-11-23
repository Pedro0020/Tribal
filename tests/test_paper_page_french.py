"""PAPER-009: Page & French (2020) — el censo es un escenario, no una constante.

El paper no trae un modelo que copiar: advierte de que aplicar la mediana
etnográfica de 25-30 personas a cualquier grupo paleolítico es «desaconsejable
y poco informativo» porque el tamaño depende de la movilidad, la dieta y el
entorno, y porque la variabilidad entre poblaciones es el dato (L993-1004). Su
hipótesis nula es que los grupos prehistóricos fueran igual o más variables que
los actuales (L902-907).

Estos tests fijan cuatro cosas:

- los metadatos se leen en la copia antes de citarla;
- el motor acepta los ejes del censo: `movilidad` escala el paso y `familias`
  reparte a los fundadores en zonas de residencia, sin tocar el genoma;
- las dos puertas aceptan N, movilidad y familias y los publican;
- `report sensibilidad` barre N × movilidad × familias desde el arnés, sin
  script ad hoc, y publica veredicto y estabilidad.
"""

from __future__ import annotations

import itertools
import json
import random
import statistics
from pathlib import Path
from typing import Any

import pytest

from tribal.agents import instinto
from tribal.cli import main
from tribal.config import SimConfig
from tribal.core import acciones
from tribal.core import mundo as modulo_mundo
from tribal.core.genoma import Genoma
from tribal.core.modelos import Individuo, Mundo, Necesidades, TipoTile
from tribal.gate_f1 import medir_barrido
from tribal.gate_f2 import medir_puerta
from tribal.sensibilidad import Sensibilidad, parsear_enteros, parsear_reales, tabla
from tribal.sim import Simulacion, run

RAIZ = Path(__file__).resolve().parents[1]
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


def _individuo(id_: int, *, x: float = 1.0, y: float = 1.0) -> Individuo:
    return Individuo(
        id=id_,
        sexo="m" if id_ % 2 else "f",
        genoma=Genoma(),
        necesidades=Necesidades(energia=90.0),
        x=x,
        y=y,
        edad=300,
    )


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autoras, año, revista, páginas y DOI leídos en la copia."""
    lineas = (RAIZ / "docs/papers/md/page-french-2020.md").read_text(encoding="utf-8").splitlines()

    assert "DOI: 10.1002/evan.21869" in lineas[6]  # L7
    assert "Reconstructing prehistoric demography: What role for extant" in lineas[10]  # L11
    assert "hunter-gatherers?" in lineas[11]  # L12
    assert "Abigail E. Page" in lineas[13]  # L14
    assert "Jennifer C. French" in lineas[17]  # L18
    assert "Evolutionary Anthropology. 2020;29:332" in lineas[129]  # L130
    assert "345" in lineas[129]  # L130

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "page-french-2020")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L7" in verificados["fuente"]
    assert "L130" in verificados["fuente"]
    assert entrada["status"] == "descargado"
    assert entrada["veredicto_grupo"]["veredicto"] == "encaja_parcial"

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-page-french-2020.md").read_text(
        encoding="utf-8"
    )
    assert "Page & French (2020)" in veredicto
    assert "25-30" in veredicto
    assert "escenario" in veredicto


def test_el_veredicto_no_presenta_doce_como_universal() -> None:
    """Criterio 2: N=12 es el escenario del juego, no una constante antropológica."""
    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-page-french-2020.md").read_text(
        encoding="utf-8"
    )
    assert "constante antropológica" in veredicto
    assert "escenario de grupo pequeño" in veredicto
    assert "no encaja" not in veredicto.split("## 2.")[0]  # el veredicto no es un descarte


def test_la_movilidad_escala_el_paso_sin_tocar_el_genoma() -> None:
    """Criterio 3: `movilidad` multiplica el paso; el genoma queda igual."""
    lento = _individuo(1)
    rapido = _individuo(2)
    mundo = _mundo([lento, rapido])

    assert acciones.moverse(lento, mundo, (7.0, 1.0)) is True
    assert acciones.moverse(rapido, mundo, (7.0, 1.0), movilidad=2.0) is True

    assert lento.x == pytest.approx(1.0 + acciones.PASO)
    assert rapido.x == pytest.approx(1.0 + 2 * acciones.PASO)
    assert lento.genoma == rapido.genoma == Genoma()


def test_las_familias_comparten_zona_y_el_default_no_cambia() -> None:
    """Criterio 3: `familias` agrupa el nacimiento; sin él, el mapa es el de siempre."""
    base = modulo_mundo.crear(42, 12, config=SimConfig(seed=42, individuos=12))
    explicito = modulo_mundo.crear(42, 12, config=SimConfig(seed=42, individuos=12, familias=0))
    assert [(i.x, i.y) for i in base.individuos] == [(i.x, i.y) for i in explicito.individuos]

    primera = modulo_mundo.crear(42, 12, config=SimConfig(seed=42, individuos=12, familias=3))
    segunda = modulo_mundo.crear(42, 12, config=SimConfig(seed=42, individuos=12, familias=3))
    assert [(i.x, i.y) for i in primera.individuos] == [(i.x, i.y) for i in segunda.individuos]
    assert [(i.x, i.y) for i in primera.individuos] != [(i.x, i.y) for i in base.individuos]

    posiciones = [(individuo.id, individuo.x, individuo.y) for individuo in primera.individuos]
    dentro: list[float] = []
    fuera: list[float] = []
    for (id_a, xa, ya), (id_b, xb, yb) in itertools.combinations(posiciones, 2):
        distancia = abs(xa - xb) + abs(ya - yb)
        if (id_a - 1) % 3 == (id_b - 1) % 3:
            dentro.append(distancia)
        else:
            fuera.append(distancia)
    assert statistics.fmean(dentro) < statistics.fmean(fuera)


def test_las_puertas_aceptan_censo_movilidad_y_familias() -> None:
    """Criterio 3: F1 y F2 reciben y publican N, movilidad y familias."""
    barrido = medir_barrido((1,), ticks=60, individuos=25, movilidad=1.5, familias=5)
    assert (barrido.individuos, barrido.movilidad, barrido.familias) == (25, 1.5, 5)
    datos = barrido.a_json()
    assert (datos["individuos"], datos["movilidad"], datos["familias"]) == (25, 1.5, 5)
    assert datos["filas"][0]["calma"]["muertes"] >= 0

    puerta = medir_puerta((1,), ticks=120, llm="script", individuos=20, movilidad=0.5, familias=2)
    assert (puerta.individuos, puerta.movilidad, puerta.familias) == (20, 0.5, 2)
    datos_f2 = puerta.a_json()
    assert (datos_f2["individuos"], datos_f2["movilidad"], datos_f2["familias"]) == (20, 0.5, 2)

    with pytest.raises(ValueError):
        medir_barrido((1,), ticks=10, individuos=12, movilidad=0)
    with pytest.raises(ValueError):
        medir_barrido((1,), ticks=10, individuos=12, familias=13)
    with pytest.raises(ValueError):
        medir_puerta((1,), ticks=10, individuos=101)


def test_el_motor_mueve_con_la_movilidad_de_la_config() -> None:
    """Criterio 3: `SimConfig.movilidad` llega al paso principal del tick.

    El tick usa `movilidad` en dos sitios: `_aplicar_accion` (el de siempre, que
    cubre este test) y el fallback de «ensenar falla → deambula» (cubierto por
    `test_el_fallback_de_ensenar_fallida_tambien_usa_la_movilidad`). Aquí se
    aísla el primero: si `sim` dejara de pasar `movilidad` ahí, las dos partidas
    serían idénticas. La tercera corrida fija que la semilla sola no separa nada.
    """

    def posiciones(simulacion: Simulacion) -> list[tuple[int, float, float]]:
        return [
            (individuo.id, individuo.x, individuo.y) for individuo in simulacion.mundo.individuos
        ]

    lenta = run(60, 3, headless=True, config=SimConfig(seed=3, individuos=12, movilidad=0.5))
    normal = run(60, 3, headless=True, config=SimConfig(seed=3, individuos=12))
    otra = run(60, 3, headless=True, config=SimConfig(seed=3, individuos=12))

    assert posiciones(normal) == posiciones(otra)
    assert posiciones(lenta) != posiciones(normal)


def test_el_fallback_de_ensenar_fallida_tambien_usa_la_movilidad(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Criterio 3: el segundo uso de `movilidad` del tick, el del fallback.

    Cuando `ensenar` no se puede aplicar, `step` deambula al individuo y ese
    `acciones.aplicar` también recibe `movilidad`. Se fuerza la rama con
    `elegir` devolviendo `ensenar` y `deambular` un destino fijo; si la línea
    del fallback pierde `movilidad`, los dos desplazamientos son iguales.
    """
    monkeypatch.setattr(
        instinto, "elegir", lambda individuo, mundo: acciones.Accion("ensenar", objetivo=2)
    )
    monkeypatch.setattr(
        instinto,
        "deambular",
        lambda individuo, mundo: acciones.Accion("moverse", destino=(7.0, 1.0)),
    )

    def desplazamiento(movilidad: float) -> float:
        primero = _individuo(1, x=1.0, y=1.0)
        segundo = _individuo(2, x=1.0, y=1.0)
        simulacion = Simulacion(
            _mundo([primero, segundo]),
            SimConfig(seed=0, individuos=2, depredadores=0, movilidad=movilidad),
        )
        simulacion.step()
        return primero.x - 1.0

    assert desplazamiento(1.0) == pytest.approx(acciones.PASO)
    assert desplazamiento(2.0) == pytest.approx(2 * acciones.PASO)


def test_la_puerta_f1_mide_con_la_movilidad_y_las_familias_pedidas() -> None:
    """Criterio 3: el barrido no solo guarda el parámetro, lo usa en el brazo.

    Revertir el paso de `movilidad`/`familias` de `medir_barrido` a `medir_brazo`
    deja las tres filas idénticas y este test cae: la fila publicada no incluye
    el eco de la config, así que la diferencia es del motor.
    """
    base = medir_barrido((1,), ticks=150, individuos=12)
    movil = medir_barrido((1,), ticks=150, individuos=12, movilidad=0.5)
    familias = medir_barrido((1,), ticks=150, individuos=12, familias=3)

    assert movil.filas[0].a_json() != base.filas[0].a_json()
    assert familias.filas[0].a_json() != base.filas[0].a_json()


def test_la_puerta_f2_mide_con_el_censo_pedido() -> None:
    """Criterio 3: la puerta F2 pasa el censo a la partida, no solo lo publica.

    Revertir el paso de `movilidad`/`familias` de `medir_puerta` a `medir_semilla`
    deja la fila idéntica a la del default y este test cae.
    """
    base = medir_puerta((1,), ticks=150, llm="script")
    movil = medir_puerta((1,), ticks=150, llm="script", movilidad=2.0)
    familias = medir_puerta((1,), ticks=150, llm="script", familias=3)

    assert movil.filas[0].a_json() != base.filas[0].a_json()
    assert familias.filas[0].a_json() != base.filas[0].a_json()


def test_la_sensibilidad_barre_las_tres_axis_y_publica_estabilidad() -> None:
    """Criterio 3: la tabla cubre N × movilidad × familias con su veredicto."""
    barrido = tabla(
        (1,),
        ns=(8, 12),
        movilidades=(0.5, 2.0),
        familias=(0, 2),
        ticks_f1=60,
        ticks_f2=60,
    )

    assert len(barrido.celdas) == 8
    assert {(celda.individuos, celda.movilidad, celda.familias) for celda in barrido.celdas} == {
        (n, m, f) for n in (8, 12) for m in (0.5, 2.0) for f in (0, 2)
    }
    for celda in barrido.celdas:
        assert celda.poblacion_sigma >= 0.0
        assert celda.muertes_sigma >= 0.0
        assert 0 <= celda.f1_s_crisis <= 1
        assert 0 <= celda.f2_semillas_ok <= 1
        assert (
            celda.f1_exceso_extinciones == celda.f1_extinciones_crisis - celda.f1_extinciones_calma
        )

    datos = barrido.a_json()
    assert set(datos["celdas"][0]) >= {"individuos", "movilidad", "familias", "f1", "f2"}
    texto = barrido.texto()
    assert texto.startswith("N  | mov  | fam | F1 primaria")
    assert "alcance: 1 semilla(s)" in texto


def test_la_sensibilidad_rechaza_ejes_imposibles() -> None:
    with pytest.raises(ValueError):
        tabla((1,), ns=(7,), ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        tabla((1,), ns=(12,), movilidades=(0.0,), ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        tabla((1,), ns=(12,), familias=(13,), ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        tabla((), ticks_f1=10, ticks_f2=10)
    assert parsear_enteros("8,12") == (8, 12)
    assert parsear_reales("0.5,1") == (0.5, 1.0)
    with pytest.raises(ValueError):
        parsear_enteros("ocho")


def test_el_cli_publica_la_tabla_de_sensibilidad_y_es_reproducible(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Criterio 3: reproducible desde el arnés, no desde un script ad hoc."""
    argv = [
        "report",
        "sensibilidad",
        "--seeds",
        "1",
        "--ns",
        "8,12",
        "--ticks-f1",
        "60",
        "--ticks-f2",
        "60",
        "--json",
    ]

    assert main(argv) == 0
    primera = capsys.readouterr().out
    assert main(argv) == 0
    segunda = capsys.readouterr().out

    assert primera == segunda
    datos: dict[str, Any] = json.loads(primera)
    assert [celda["individuos"] for celda in datos["celdas"]] == [8, 12]
    assert datos["celdas"][0]["semillas"] == [1]


def test_la_sensibilidad_es_una_tabla_de_la_puerta_no_otra_simulacion() -> None:
    """La celda publica los mismos recuentos que `medir_barrido` para sus parámetros.

    Con una sola semilla el umbral de 6/10 no se puede alcanzar, así que
    `f1_primaria` sale `None`: el veredicto no es medible y no se inventa.
    """
    barrido = tabla((2,), ns=(12,), ticks_f1=80, ticks_f2=80)
    directo = medir_barrido((2,), ticks=80, individuos=12)

    celda = barrido.celdas[0]
    assert isinstance(barrido, Sensibilidad)
    assert celda.f1_primaria is None
    assert celda.f1_s_crisis == directo.veredicto()["S_crisis_positivo"]
    assert celda.f1_s_calma == directo.veredicto()["S_calma_negativo"]
    assert barrido.a_json()["celdas"][0]["f1"]["primaria"] is None
