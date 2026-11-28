"""PAPER-017: ten Broeke et al. (2016) — método de sensibilidad en dos etapas.

El paper compara OFAT extendido, regresión y Sobol sobre un ABM y recomienda
empezar por OFAT, completándolo con un método global para ver interacciones
(L988-1005 de la copia). Sobol no sale gratis: 17 000 corridas e intervalos
anchos, algunos negativos (L1028-1040).

Estos tests fijan cuatro cosas:

- los metadatos se leen en la copia antes de citarla;
- el cribado mueve un parámetro cada vez y descarta los que no mueven nada;
- el factorial 2³ mide interacciones sobre `div%`, no se presenta como Sobol;
- `report cribado` publica las dos etapas desde el arnés y es reproducible.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import tribal.gate_f2 as gate_f2
import tribal.sensibilidad_metodo as metodo
from tribal.cli import main
from tribal.gate_f2 import medir_puerta, medir_semilla
from tribal.sensibilidad_metodo import (
    PARAMETROS_BASE,
    VARIANTES_CRIBADO,
    CeldaFactorial,
    Cribado,
    Medicion,
    cribado,
    dos_etapas,
    efectos_factorial,
    factorial,
    seleccionar_factores,
)

RAIZ = Path(__file__).resolve().parents[1]


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI leídos en la copia."""
    lineas = [
        linea.replace("\t", " ")
        for linea in (RAIZ / "docs/papers/md/ten-broeke-2016.md")
        .read_text(encoding="utf-8")
        .splitlines()
    ]

    assert "Guus ten Broekea, George van Voorna and Arend Ligtenbergb (2016)" in lineas[2]  # L3
    assert "Which Sensitivity Analysis Method Should I Use" in lineas[6]  # L7
    assert "Journal of Artificial Societies and Social Simulation 19 (1) 5" in lineas[8]  # L9
    assert "DOI: 10.18564/jasss.2857" in lineas[10]  # L11
    assert "Published: 31-Jan-2016" in lineas[12]  # L13

    manifest = json.loads((RAIZ / "docs/papers/manifest.json").read_text(encoding="utf-8"))
    entrada = next(item for item in manifest if item["id"] == "ten-broeke-2016")
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert "L3" in verificados["fuente"]
    assert "L7" in verificados["fuente"]
    assert "L11" in verificados["fuente"]
    assert entrada["status"] == "descargado"
    assert entrada["veredicto_sensibilidad"]["veredicto"] == "encaja"

    veredicto = (RAIZ / "vault/01_PROYECTO/veredicto-ten-broeke-2016.md").read_text(
        encoding="utf-8"
    )
    assert "OFAT" in veredicto
    assert "Sobol" in veredicto
    assert "factorial" in veredicto
    assert "N × crisis × movilidad" in veredicto


def test_el_cribado_mueve_un_parametro_cada_vez_y_marca_supervivientes() -> None:
    """Criterio 2: etapa 1, OFAT sobre los ejes que aceptan las puertas."""
    resultado = cribado((1, 2), ticks_f1=60, ticks_f2=60)

    assert isinstance(resultado, Cribado)
    assert len(resultado.filas) == len(VARIANTES_CRIBADO)
    assert {(fila.parametro, fila.variante) for fila in resultado.filas} == {
        variante for variante in VARIANTES_CRIBADO
    }
    nominal = dict(PARAMETROS_BASE)
    for fila in resultado.filas:
        assert fila.base == nominal[fila.parametro]
        assert fila.medicion.f2_semillas == 2
        assert fila.sobrevive == (fila.cambia_veredicto or fila.efecto >= 0.05)

    orden = sorted(
        resultado.filas,
        key=lambda fila: (
            0 if fila.cambia_veredicto else 1,
            -fila.efecto,
            fila.parametro,
            str(fila.variante),
        ),
    )
    assert list(resultado.filas) == orden
    assert resultado.supervivientes == tuple(
        dict.fromkeys(fila.parametro for fila in resultado.filas if fila.sobrevive)
    )

    datos = resultado.a_json()
    assert set(datos) >= {"base", "filas", "supervivientes", "alcance"}
    assert datos["alcance"]["semillas"] == [1, 2]
    assert datos["alcance"]["corridas"] == len(VARIANTES_CRIBADO) * 2 * 3 + 2 * 3
    assert "CRIBADO OFAT" in resultado.texto()
    assert "No es Sobol" in resultado.texto()


def test_la_puerta_f2_pasa_reparto_a_la_partida(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """El cribado mide `reparto` en las dos puertas, no solo en F1."""
    real = gate_f2.run
    visto: dict[str, Any] = {}

    def espiado(*args: Any, **kwargs: Any) -> Any:
        visto["reparto"] = kwargs["config"].reparto
        return real(*args, **kwargs)

    monkeypatch.setattr(gate_f2, "run", espiado)
    medir_semilla(1, ticks=30, llm="off", reparto=True)

    assert visto["reparto"] is True
    assert medir_puerta((1,), ticks=30, llm="off", reparto=True).a_json()["reparto"] is True


def test_el_factorial_es_2x2x2_y_publica_sus_efectos() -> None:
    """Criterio 2: etapa 2, factorial acotado con sus siete contrastes.

    A 500 ticks la interacción N x movilidad no es cero; el `assert` evita que
    un diseño degenerado (todas las celdas colapsadas) vuelva a pasar el test.
    """
    resultado = factorial((1, 2), ticks=500)

    assert len(resultado.celdas) == 8
    assert resultado.factores == ("individuos", "movilidad", "crisis")
    assert {(celda.individuos, celda.movilidad, celda.crisis) for celda in resultado.celdas} == {
        (n, movilidad, crisis)
        for n in (8, 15)
        for movilidad in (0.5, 2.0)
        for crisis in (False, True)
    }
    assert resultado.corridas == 8 * 2
    assert len(resultado.resumenes) == 4
    assert all(resumen.f1_primaria is None for resumen in resultado.resumenes)

    nombres = {efecto.nombre for efecto in resultado.efectos}
    assert nombres == {
        "N",
        "movilidad",
        "crisis",
        "N x movilidad",
        "N x crisis",
        "movilidad x crisis",
        "N x movilidad x crisis",
    }
    interaccion = next(efecto for efecto in resultado.efectos if efecto.nombre == "N x movilidad")
    assert abs(interaccion.div_pct) > 0.0

    datos = resultado.a_json()
    assert set(datos) >= {"factores", "celdas", "efectos", "resumenes", "alcance"}
    assert datos["alcance"]["corridas"] == 16
    assert "no indices de Sobol" in resultado.texto()


def test_los_efectos_usan_medio_contraste_y_respetan_el_signo() -> None:
    """El efecto es medio contraste (no Yates) y una interacción negativa resta.

    Las celdas se construyen con un modelo `10 + 2A + 3B + 5C + 4AB - 1.5AC +
    2.5BC + 1ABC` sobre niveles ±1. El efecto estándar de cada término es
    `2 * coeficiente`; el contraste completo de Yates daría el doble y un signo
    invertido daría el negativo. Este test cae en los dos casos.
    """

    def valor(n: int, movilidad: float, crisis: bool) -> float:
        a = 1.0 if n == 15 else -1.0
        b = 1.0 if movilidad == 2.0 else -1.0
        c = 1.0 if crisis else -1.0
        return 10 + 2 * a + 3 * b + 5 * c + 4 * a * b - 1.5 * a * c + 2.5 * b * c + a * b * c

    celdas = tuple(
        CeldaFactorial(
            individuos=n,
            movilidad=movilidad,
            crisis=crisis,
            semillas=(1,),
            div_pct=valor(n, movilidad, crisis),
            poblacion=20 + 3 * (1.0 if n == 15 else -1.0),
            muertes=5 + 2 * (1.0 if movilidad == 2.0 else -1.0),
            s_en_direccion=0,
        )
        for n in (8, 15)
        for movilidad in (0.5, 2.0)
        for crisis in (False, True)
    )
    efectos = {
        efecto.nombre: efecto
        for efecto in efectos_factorial(celdas, ("individuos", "movilidad", "crisis"))
    }

    # medio contraste: 2 * coeficiente. N x movilidad es +8.0, no +16.0 (Yates).
    assert efectos["N"].div_pct == pytest.approx(4.0)
    assert efectos["movilidad"].div_pct == pytest.approx(6.0)
    assert efectos["crisis"].div_pct == pytest.approx(10.0)
    assert efectos["N x movilidad"].div_pct == pytest.approx(8.0)
    # Una interacción negativa no se convierte en positiva por el valor absoluto.
    assert efectos["N x crisis"].div_pct == pytest.approx(-3.0)
    assert efectos["movilidad x crisis"].div_pct == pytest.approx(5.0)
    assert efectos["N x movilidad x crisis"].div_pct == pytest.approx(2.0)
    # El mismo contraste se aplica a población y muertes.
    assert efectos["N"].poblacion == pytest.approx(6.0)
    assert efectos["movilidad"].muertes == pytest.approx(4.0)


def test_la_seleccion_factorial_sale_de_los_supervivientes() -> None:
    """Criterio 2: solo N y movilidad tienen eje; el resto se declara."""
    vacia = seleccionar_factores(())
    assert vacia.factores == ()
    assert not vacia.corre
    assert "sin supervivientes factorizables" in vacia.motivo

    solo_n = seleccionar_factores(("individuos",))
    assert solo_n.factores == ("individuos", "crisis")
    assert solo_n.no_sobrevivientes == ("movilidad",)

    completa = seleccionar_factores(("individuos", "familias", "movilidad"))
    assert completa.factores == ("individuos", "movilidad", "crisis")
    assert completa.no_sobrevivientes == ()
    assert "factorial 2^3 acotado" in dict(completa.no_factorizados)["familias"]
    assert dict(completa.fijos)["crisis"] == metodo.MOTIVO_CRISIS

    solo_n_y_familias = seleccionar_factores(("individuos", "familias"))
    assert solo_n_y_familias.factores == ("individuos", "crisis")
    assert "factorial 2^2 acotado" in dict(solo_n_y_familias.no_factorizados)["familias"]

    sin_ejes = seleccionar_factores(("familias",))
    assert sin_ejes.factores == ()
    assert sin_ejes.no_factorizados == (
        ("familias", "sobreviviente sin eje; no hay factorial que correr."),
    )


def test_dos_etapas_factoriza_solo_los_supervivientes() -> None:
    """Criterio 2: con solo N superviviente, el factorial no incluye movilidad."""
    resultado = dos_etapas((1, 2), ticks_f1=40, ticks_f2=40, ticks_factorial=40)

    assert resultado.cribado.supervivientes == ("individuos",)
    assert resultado.factorial is not None
    assert resultado.factorial.factores == ("individuos", "crisis")
    assert resultado.seleccion.no_sobrevivientes == ("movilidad",)
    assert "SELECCION FACTORIAL" in resultado.texto()
    assert "no entra movilidad" in resultado.texto()
    assert resultado.a_json()["seleccion"]["factores"] == ["individuos", "crisis"]


def test_sin_supervivientes_el_factorial_no_corre(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Criterio 2: si no sobrevive ningún eje, no se inventa un factorial."""
    vacio = Cribado(
        base=Medicion(
            div_pct=0.0,
            poblacion=0.0,
            muertes=0.0,
            s_crisis=0,
            s_calma=0,
            f1_primaria=None,
            f2_semillas_ok=0,
            f2_semillas=0,
        ),
        filas=(),
        semillas=(1,),
        ticks_f1=1,
        ticks_f2=1,
        corridas=0,
        segundos=0.0,
    )
    monkeypatch.setattr(metodo, "cribado", lambda *args, **kwargs: vacio)

    resultado = dos_etapas((1,), ticks_f1=1, ticks_f2=1, ticks_factorial=1)

    assert resultado.factorial is None
    assert resultado.seleccion.factores == ()
    assert resultado.a_json()["factorial"] is None
    assert "no se corre factorial" in resultado.texto()


def test_el_cli_publica_las_dos_etapas_y_es_reproducible(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Criterios 2 y 3: la herramienta vive en el arnés y no en un script ad hoc."""
    argv = [
        "report",
        "cribado",
        "--seeds",
        "1,2",
        "--ticks-f1",
        "50",
        "--ticks-f2",
        "50",
        "--ticks-factorial",
        "50",
        "--json",
    ]

    assert main(argv) == 0
    primera = capsys.readouterr().out
    assert main(argv) == 0
    segunda = capsys.readouterr().out

    assert primera == segunda
    datos: dict[str, Any] = json.loads(primera)
    assert set(datos) >= {"supervivientes", "seleccion", "cribado", "factorial", "corridas"}
    assert datos["cribado"]["alcance"]["semillas"] == [1, 2]
    assert datos["factorial"]["alcance"]["semillas"] == [1, 2]
    esperados = [
        parametro
        for parametro in ("individuos", "movilidad")
        if parametro in datos["supervivientes"]
    ] + ["crisis"]
    assert datos["seleccion"]["factores"] == esperados
    assert datos["factorial"]["factores"] == esperados
    assert datos["seleccion"]["no_sobrevivientes"] == [
        parametro
        for parametro in ("individuos", "movilidad")
        if parametro not in datos["supervivientes"]
    ]


def test_el_metodo_rechaza_alcances_imposibles() -> None:
    with pytest.raises(ValueError):
        cribado((), ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        cribado((1, 1), ticks_f1=10, ticks_f2=10)
    with pytest.raises(ValueError):
        cribado((1,), ticks_f1=0, ticks_f2=10)
    with pytest.raises(ValueError):
        factorial((1,), ticks=0)
    with pytest.raises(ValueError):
        factorial((1,), ticks=10, factores=("individuos",))
    with pytest.raises(ValueError):
        factorial((1,), ticks=10, factores=("individuos", "familias", "crisis"))
    with pytest.raises(ValueError):
        factorial((1,), ticks=10, factores=("individuos", "individuos", "crisis"))
    with pytest.raises(ValueError):
        dos_etapas((1,), ticks_f1=10, ticks_f2=10, ticks_factorial=0)
