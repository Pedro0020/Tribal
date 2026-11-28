"""
Método de sensibilidad en dos etapas para las puertas de Tribal.

La pregunta no es «¿qué parámetro importa?» sino «¿con qué método se averigua
sin mentir sobre lo que se ha medido?». ten Broeke, van Voorn & Ligtenberg
(2016) comparan tres familias —OFAT extendido, regresión y Sobol— sobre un ABM
y recomiendan empezar por OFAT: revela la forma de la relación y los puntos de
inflexión, y es barato; sus interacciones no las ve, así que hay que
completarlo con un método global (L988-1005 de la copia). También dejan claro
que Sobol no es gratis: 17 000 corridas, intervalos anchos y algunos negativos
(L1028-1040).

Eso se traduce aquí en dos etapas, no en una:

1. **Cribado OFAT**: se parte de la configuración nominal y se mueve **un**
   parámetro cada vez (`individuos`, `movilidad`, `familias`, `reparto`), que
   son los ejes que las dos puertas aceptan. Se mide el veredicto de F1, el
   ratio de F2 y la estabilidad del censo (población y muertes). El efecto es
   `|Δdiv%|/100 + |Δpoblación|/población_base`; un parámetro sobrevive si cambia
   el veredicto o si su efecto llega a `EFECTO_MINIMO`.
2. **Factorial acotado** construido desde los supervivientes del cribado: los
   que tienen eje (`individuos` → N 8/15, `movilidad` → 0.5/2.0) más `crisis`
   (calma/crisis), que entra como fijo porque es el contraste de la puerta. El
   resto de supervivientes se declara; si no queda ninguno factorizable, el
   factorial no corre. Se estiman los contrastes principales y de interacción
   sobre `div%`, la población y las muertes. No es Sobol: es un diseño factorial
   2^k, no una descomposición de varianza, y por eso **no** se publica «varianza
   explicada por factor». Se publican tamaños de efecto y el veredicto de F1 en
   cada esquina.

Todo es determinista por semilla: el tiempo real es lo único que cambia entre
dos ejecuciones. El número de corridas se cuenta, no se estima.
"""

from __future__ import annotations

import itertools
import statistics
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from tribal.gate_f1 import S_MINIMO, Barrido, Brazo, medir_barrido
from tribal.gate_f2 import medir_puerta

#: Valores nominales del cribado: el escenario por defecto del juego.
PARAMETROS_BASE: tuple[tuple[str, int | float | bool], ...] = (
    ("individuos", 12),
    ("movilidad", 1.0),
    ("familias", 0),
    ("reparto", False),
)
#: Un valor alternativo por parámetro y lado del rango (solo uno cambia a la
#: vez). No se incluyen tasas internas porque ninguna puerta las acepta: moverlas
#: sería otro experimento, no el cribado de los ejes de la puerta.
VARIANTES_CRIBADO: tuple[tuple[str, int | float | bool], ...] = (
    ("individuos", 8),
    ("individuos", 15),
    ("movilidad", 0.5),
    ("movilidad", 2.0),
    ("familias", 3),
    ("reparto", True),
)
#: Un parámetro sobrevive con un cambio de veredicto o con un 5 % de efecto
#: combinado (5 puntos de div% o 5 % de la población base).
EFECTO_MINIMO = 0.05

#: Presupuesto por defecto del cribado: 6 semillas es el mínimo para que el
#: umbral 6/10 de F1 sea alcanzable; los ticks son los de una corrida corta.
SEMILLAS_CRIBADO: tuple[int, ...] = tuple(range(1, 7))
TICKS_CRIBADO_F1 = 500
TICKS_CRIBADO_F2 = 400
#: Factorial: 2 niveles por factor; crisis entra como fijo aunque no se cribe.
NIVELES_N_FACTORIAL: tuple[int, int] = (8, 15)
NIVELES_MOVILIDAD_FACTORIAL: tuple[float, float] = (0.5, 2.0)
TICKS_FACTORIAL = 500

#: Único mapa parámetro cribado -> eje del factorial. `familias` y `reparto`
#: no se factorizan en este diseño acotado: si sobreviven, se declaran.
PARAMETROS_FACTORIZABLES: tuple[str, ...] = ("individuos", "movilidad")
FACTORES_FIJOS: tuple[str, ...] = ("crisis",)
MOTIVO_CRISIS = "crisis no se criba: es el contraste calma/crisis que define la puerta F1."


def motivo_sin_factorizar(numero_factores: int) -> str:
    """Motivo de un superviviente sin eje, con el tamaño real del diseño."""
    return (
        f"sobreviviente sin eje en el factorial 2^{numero_factores} acotado; "
        "se declara y se deja para otra corrida."
    )


_NIVELES: dict[str, tuple[Any, Any]] = {
    "individuos": NIVELES_N_FACTORIAL,
    "movilidad": NIVELES_MOVILIDAD_FACTORIAL,
    "crisis": (False, True),
}
_ETIQUETAS = {"individuos": "N", "movilidad": "movilidad", "crisis": "crisis"}

NOTA_METODO = (
    "metodo: cribado OFAT (un parametro cada vez) y despues factorial 2^k "
    "acotado sobre los supervivientes, con crisis como contraste fijo, sobre "
    "div%. No es Sobol: no descompone la varianza ni cuantifica el porcentaje "
    "explicado por factor; mide el contraste de cada efecto y de su "
    "interaccion, y el veredicto de F1 en cada esquina."
)


def _texto_primaria(valor: bool | None) -> str:
    return "n/d" if valor is None else str(valor)


@dataclass(frozen=True, slots=True)
class Medicion:
    """Lo que deja una configuración en las dos puertas y en el censo."""

    div_pct: float
    poblacion: float
    muertes: float
    s_crisis: int
    s_calma: int
    f1_primaria: bool | None
    f2_semillas_ok: int
    f2_semillas: int

    def a_json(self) -> dict[str, Any]:
        return {
            "div_pct": round(self.div_pct, 2),
            "poblacion": round(self.poblacion, 2),
            "muertes": round(self.muertes, 2),
            "s_crisis": self.s_crisis,
            "s_calma": self.s_calma,
            "f1_primaria": self.f1_primaria,
            "f2_semillas_ok": self.f2_semillas_ok,
            "f2_semillas": self.f2_semillas,
        }


@dataclass(frozen=True, slots=True)
class FilaCribado:
    """Un parámetro movido respecto al nominal, con su efecto medido."""

    parametro: str
    base: int | float | bool
    variante: int | float | bool
    medicion: Medicion
    referencia: Medicion

    @property
    def delta_div_pct(self) -> float:
        return self.medicion.div_pct - self.referencia.div_pct

    @property
    def delta_poblacion(self) -> float:
        return self.medicion.poblacion - self.referencia.poblacion

    @property
    def delta_muertes(self) -> float:
        return self.medicion.muertes - self.referencia.muertes

    @property
    def cambia_veredicto(self) -> bool:
        return (
            self.referencia.f1_primaria is not None
            and self.medicion.f1_primaria is not None
            and self.referencia.f1_primaria != self.medicion.f1_primaria
        )

    @property
    def efecto(self) -> float:
        """Tamaño adimensional: div% en puntos y población relativa al nominal."""
        return abs(self.delta_div_pct) / 100.0 + abs(self.delta_poblacion) / max(
            1.0, self.referencia.poblacion
        )

    @property
    def sobrevive(self) -> bool:
        return self.cambia_veredicto or self.efecto >= EFECTO_MINIMO

    def a_json(self) -> dict[str, Any]:
        return {
            "parametro": self.parametro,
            "base": self.base,
            "variante": self.variante,
            "medicion": self.medicion.a_json(),
            "delta_div_pct": round(self.delta_div_pct, 2),
            "delta_poblacion": round(self.delta_poblacion, 2),
            "delta_muertes": round(self.delta_muertes, 2),
            "cambia_veredicto": self.cambia_veredicto,
            "efecto": round(self.efecto, 4),
            "sobrevive": self.sobrevive,
        }


@dataclass(frozen=True, slots=True)
class Cribado:
    """La tabla OFAT, ordenada por cambio de veredicto y tamaño de efecto."""

    base: Medicion
    filas: tuple[FilaCribado, ...]
    semillas: tuple[int, ...]
    ticks_f1: int
    ticks_f2: int
    corridas: int
    segundos: float

    @property
    def supervivientes(self) -> tuple[str, ...]:
        vistos: list[str] = []
        for fila in self.filas:
            if fila.sobrevive and fila.parametro not in vistos:
                vistos.append(fila.parametro)
        return tuple(vistos)

    def a_json(self) -> dict[str, Any]:
        return {
            "base": self.base.a_json(),
            "filas": [fila.a_json() for fila in self.filas],
            "supervivientes": list(self.supervivientes),
            "alcance": {
                "semillas": list(self.semillas),
                "ticks_f1": self.ticks_f1,
                "ticks_f2": self.ticks_f2,
                "corridas": self.corridas,
            },
        }

    def texto(self) -> str:
        lineas = [
            NOTA_METODO,
            "",
            f"CRIBADO OFAT (base N=12, movilidad=1.00, familias=0, reparto=False; "
            f"{len(self.semillas)} semillas)",
            f"base: F1 prim {_texto_primaria(self.base.f1_primaria)} | S cr/cl "
            f"{self.base.s_crisis}/{self.base.s_calma} | div% {self.base.div_pct:.1f} | "
            f"pob {self.base.poblacion:.1f} | muertes {self.base.muertes:.1f} | "
            f"F2 {self.base.f2_semillas_ok}/{self.base.f2_semillas}",
            "parametro  | base -> variante | F1 prim | S cr/cl | div% | ddiv | "
            "pob | dpob | muertes | F2 ok | efecto | sobrevive",
        ]
        for fila in self.filas:
            primaria = _texto_primaria(fila.medicion.f1_primaria)
            lineas.append(
                f"{fila.parametro:10} | {fila.base!s:>4} -> {fila.variante!s:<4} | "
                f"{primaria:5} | {fila.medicion.s_crisis}/{fila.medicion.s_calma} | "
                f"{fila.medicion.div_pct:5.1f} | {fila.delta_div_pct:+5.1f} | "
                f"{fila.medicion.poblacion:5.1f} | {fila.delta_poblacion:+5.1f} | "
                f"{fila.medicion.muertes:5.1f} | "
                f"{fila.medicion.f2_semillas_ok}/{fila.medicion.f2_semillas} | "
                f"{fila.efecto:6.3f} | {fila.sobrevive}"
            )
        lineas.extend(
            [
                "",
                f"supervivientes: {', '.join(self.supervivientes) or '(ninguno)'}",
                f"alcance: {len(self.semillas)} semilla(s) {list(self.semillas)}, "
                f"F1 {self.ticks_f1} ticks, F2 {self.ticks_f2} ticks; "
                f"{self.corridas} corridas, {self.segundos:.1f} s.",
            ]
        )
        return "\n".join(lineas)


@dataclass(frozen=True, slots=True)
class SeleccionFactorial:
    """Qué factores entran, cuáles son fijos y qué supervivientes se declaran.

    `factores` está vacío cuando no hay ningún superviviente factorizable: en
    ese caso el factorial no corre y `motivo` dice por qué.
    """

    factores: tuple[str, ...]
    fijos: tuple[tuple[str, str], ...]
    no_factorizados: tuple[tuple[str, str], ...]
    #: Ejes posibles que no sobrevivieron al cribado y por tanto no se miden.
    no_sobrevivientes: tuple[str, ...]
    motivo: str

    @property
    def corre(self) -> bool:
        return bool(self.factores)

    def a_json(self) -> dict[str, Any]:
        return {
            "factores": list(self.factores),
            "fijos": [{"factor": factor, "motivo": motivo} for factor, motivo in self.fijos],
            "no_factorizados": [
                {"parametro": parametro, "motivo": motivo}
                for parametro, motivo in self.no_factorizados
            ],
            "no_sobrevivientes": list(self.no_sobrevivientes),
            "motivo": self.motivo,
        }

    def texto(self) -> str:
        if not self.corre:
            return f"SELECCION FACTORIAL: no se corre factorial. {self.motivo}"
        lineas = [
            "SELECCION FACTORIAL",
            f"factores: {', '.join(_ETIQUETAS[factor] for factor in self.factores)}",
        ]
        for factor, motivo in self.fijos:
            lineas.append(f"fijo {_ETIQUETAS[factor]}: {motivo}")
        for parametro, motivo in self.no_factorizados:
            lineas.append(f"no factorizado {parametro}: {motivo}")
        for parametro in self.no_sobrevivientes:
            lineas.append(f"no entra {parametro}: no sobrevivio al cribado.")
        return "\n".join(lineas)


def seleccionar_factores(supervivientes: Sequence[str]) -> SeleccionFactorial:
    """Traduce supervivientes del cribado a ejes del factorial.

    Solo `individuos` y `movilidad` tienen eje en el diseño acotado. `crisis` es
    un fijo aunque no se cribe (es el contraste de la puerta). El resto de
    supervivientes se declaran en vez de desaparecer en silencio.
    """
    factorizables = tuple(
        parametro for parametro in PARAMETROS_FACTORIZABLES if parametro in supervivientes
    )
    dimension = len(factorizables) + len(FACTORES_FIJOS) if factorizables else 0
    motivo_excluido = (
        motivo_sin_factorizar(dimension)
        if dimension
        else "sobreviviente sin eje; no hay factorial que correr."
    )
    no_factorizados = tuple(
        (parametro, motivo_excluido)
        for parametro in supervivientes
        if parametro not in PARAMETROS_FACTORIZABLES
    )
    no_sobrevivientes = tuple(
        parametro for parametro in PARAMETROS_FACTORIZABLES if parametro not in supervivientes
    )
    if not factorizables:
        motivo = (
            "sin supervivientes factorizables "
            f"(supervivientes: {', '.join(supervivientes) or 'ninguno'}); "
            "individuos y movilidad no sobrevivieron, asi que no hay 2^k que correr."
        )
        return SeleccionFactorial(
            factores=(),
            fijos=(),
            no_factorizados=no_factorizados,
            no_sobrevivientes=no_sobrevivientes,
            motivo=motivo,
        )
    return SeleccionFactorial(
        factores=factorizables + FACTORES_FIJOS,
        fijos=((FACTORES_FIJOS[0], MOTIVO_CRISIS),),
        no_factorizados=no_factorizados,
        no_sobrevivientes=no_sobrevivientes,
        motivo="",
    )


@dataclass(frozen=True, slots=True)
class CeldaFactorial:
    """Una celda del factorial: valores de N, movilidad y régimen de la puerta."""

    individuos: int
    movilidad: float
    crisis: bool
    semillas: tuple[int, ...]
    div_pct: float
    poblacion: float
    muertes: float
    #: Semillas con S en la dirección que pide la puerta en este régimen.
    s_en_direccion: int

    def a_json(self) -> dict[str, Any]:
        return {
            "individuos": self.individuos,
            "movilidad": self.movilidad,
            "crisis": self.crisis,
            "div_pct": round(self.div_pct, 2),
            "poblacion": round(self.poblacion, 2),
            "muertes": round(self.muertes, 2),
            "s_en_direccion": self.s_en_direccion,
        }


@dataclass(frozen=True, slots=True)
class ResumenPar:
    """El veredicto de F1 en una esquina (N, movilidad), con sus dos brazos."""

    individuos: int
    movilidad: float
    s_crisis: int
    s_calma: int
    f1_primaria: bool | None

    def a_json(self) -> dict[str, Any]:
        return {
            "individuos": self.individuos,
            "movilidad": self.movilidad,
            "s_crisis": self.s_crisis,
            "s_calma": self.s_calma,
            "f1_primaria": self.f1_primaria,
        }


@dataclass(frozen=True, slots=True)
class EfectoFactorial:
    """Contraste `alto - bajo` de un factor o de una interacción."""

    nombre: str
    div_pct: float
    poblacion: float
    muertes: float

    @property
    def tamano(self) -> float:
        """El tamaño que ordena la tabla: la respuesta de interés es `div%`."""
        return abs(self.div_pct)

    def a_json(self) -> dict[str, Any]:
        return {
            "nombre": self.nombre,
            "div_pct": round(self.div_pct, 3),
            "poblacion": round(self.poblacion, 3),
            "muertes": round(self.muertes, 3),
            "tamano": round(self.tamano, 3),
        }


@dataclass(frozen=True, slots=True)
class Factorial:
    """El diseño 2^k, sus efectos y el veredicto en cada esquina."""

    celdas: tuple[CeldaFactorial, ...]
    efectos: tuple[EfectoFactorial, ...]
    resumenes: tuple[ResumenPar, ...]
    #: Factores efectivamente factoriales, en orden; `crisis` va al final.
    factores: tuple[str, ...]
    semillas: tuple[int, ...]
    ticks: int
    corridas: int
    segundos: float

    def a_json(self) -> dict[str, Any]:
        return {
            "factores": list(self.factores),
            "celdas": [celda.a_json() for celda in self.celdas],
            "efectos": [efecto.a_json() for efecto in self.efectos],
            "resumenes": [resumen.a_json() for resumen in self.resumenes],
            "alcance": {
                "semillas": list(self.semillas),
                "ticks": self.ticks,
                "corridas": self.corridas,
            },
        }

    def texto(self) -> str:
        cabecera = " | ".join(_ETIQUETAS[factor] for factor in self.factores)
        fijos = ", ".join(
            f"{nombre}={valor!r}"
            for nombre, valor in PARAMETROS_BASE
            if nombre not in self.factores
        )
        lineas = [
            f"FACTORIAL 2^{len(self.factores)} "
            f"({cabecera}; respuesta div%, {len(self.semillas)} semillas, "
            f"{self.ticks} ticks)",
            "contrastes de efectos, no indices de Sobol: no descompone la varianza.",
            f"fijos en el nominal: {fijos}",
            f"{cabecera} | div% | pob | muertes | S direccion",
        ]
        for celda in self.celdas:
            valores = " | ".join(f"{getattr(celda, factor)!s:>4}" for factor in self.factores)
            lineas.append(
                f"{valores} | {celda.div_pct:5.1f} | "
                f"{celda.poblacion:5.1f} | {celda.muertes:5.1f} | "
                f"{celda.s_en_direccion}/{len(self.semillas)}"
            )
        lineas.extend(["", "EFECTOS (alto - bajo; ordenados por |d div%|)"])
        for efecto in self.efectos:
            lineas.append(
                f"{efecto.nombre:28} | div% {efecto.div_pct:+7.2f} | "
                f"pob {efecto.poblacion:+7.2f} | muertes {efecto.muertes:+6.2f}"
            )
        lineas.extend(["", "VEREDICTO F1 EN LAS ESQUINAS"])
        for resumen in self.resumenes:
            primaria = _texto_primaria(resumen.f1_primaria)
            lineas.append(
                f"N={resumen.individuos:2d} mov={resumen.movilidad:4.2f} | "
                f"S crisis {resumen.s_crisis}/{len(self.semillas)} | "
                f"S calma {resumen.s_calma}/{len(self.semillas)} | primaria {primaria}"
            )
        lineas.extend(
            [
                "",
                f"alcance: {self.corridas} corridas, {self.segundos:.1f} s.",
            ]
        )
        return "\n".join(lineas)


@dataclass(frozen=True, slots=True)
class DosEtapas:
    """Cribado primero, factorial después, con la selección y el coste real."""

    cribado: Cribado
    seleccion: SeleccionFactorial
    factorial: Factorial | None
    segundos: float

    @property
    def corridas(self) -> int:
        return self.cribado.corridas + (self.factorial.corridas if self.factorial else 0)

    @property
    def supervivientes(self) -> tuple[str, ...]:
        return self.cribado.supervivientes

    def a_json(self) -> dict[str, Any]:
        return {
            "supervivientes": list(self.supervivientes),
            "seleccion": self.seleccion.a_json(),
            "cribado": self.cribado.a_json(),
            "factorial": self.factorial.a_json() if self.factorial else None,
            "corridas": self.corridas,
        }

    def texto(self) -> str:
        factorial = (
            self.factorial.texto()
            if self.factorial
            else f"FACTORIAL: no se corre. {self.seleccion.motivo}"
        )
        return "\n".join(
            [
                self.cribado.texto(),
                "",
                self.seleccion.texto(),
                "",
                factorial,
                "",
                f"TOTAL: {self.corridas} corridas, {self.segundos:.1f} s.",
            ]
        )


def _validar(semillas: Sequence[int], ticks: Sequence[int]) -> tuple[int, ...]:
    if not semillas:
        raise ValueError("la sensibilidad necesita al menos una semilla")
    if len(semillas) != len(set(semillas)):
        raise ValueError("hay semillas repetidas")
    if any(tick <= 0 for tick in ticks):
        raise ValueError("los ticks deben ser mayores que 0")
    return tuple(semillas)


def _parametros(variante: tuple[str, int | float | bool] | None) -> dict[str, Any]:
    parametros: dict[str, Any] = {nombre: valor for nombre, valor in PARAMETROS_BASE}
    if variante is not None:
        parametros[variante[0]] = variante[1]
    return parametros


def _medir(
    parametros: dict[str, Any],
    semillas: tuple[int, ...],
    ticks_f1: int,
    ticks_f2: int,
    llm: str,
) -> tuple[Medicion, int]:
    barrido = medir_barrido(semillas, ticks=ticks_f1, **parametros)
    veredicto = barrido.veredicto()
    puerta = medir_puerta(semillas, ticks=ticks_f2, crisis=True, llm=llm, **parametros)
    brazos = [brazo for fila in barrido.filas for brazo in (fila.calma, fila.crisis)]
    medicion = Medicion(
        div_pct=statistics.fmean(brazo.div_pct for brazo in brazos),
        poblacion=statistics.fmean(brazo.poblacion for brazo in brazos),
        muertes=statistics.fmean(brazo.muertes for brazo in brazos),
        s_crisis=int(veredicto["S_crisis_positivo"]),
        s_calma=int(veredicto["S_calma_negativo"]),
        f1_primaria=bool(veredicto["primaria"]) if len(semillas) >= S_MINIMO else None,
        f2_semillas_ok=sum(1 for fila in puerta.filas if fila.veredicto()["success"]),
        f2_semillas=len(puerta.filas),
    )
    return medicion, len(barrido.filas) * 2 + len(puerta.filas)


def _orden_cribado(fila: FilaCribado) -> tuple[int, float, str, str]:
    return (
        0 if fila.cambia_veredicto else 1,
        -fila.efecto,
        fila.parametro,
        str(fila.variante),
    )


def cribado(
    semillas: Sequence[int] = SEMILLAS_CRIBADO,
    *,
    ticks_f1: int = TICKS_CRIBADO_F1,
    ticks_f2: int = TICKS_CRIBADO_F2,
    llm: str = "script",
) -> Cribado:
    """Etapa 1: mueve un parámetro cada vez desde el nominal."""
    inicio = time.perf_counter()
    tuplas = _validar(semillas, (ticks_f1, ticks_f2))
    referencia, corridas = _medir(_parametros(None), tuplas, ticks_f1, ticks_f2, llm)
    base = {nombre: valor for nombre, valor in PARAMETROS_BASE}
    filas: list[FilaCribado] = []
    for variante in VARIANTES_CRIBADO:
        medicion, gastadas = _medir(_parametros(variante), tuplas, ticks_f1, ticks_f2, llm)
        corridas += gastadas
        filas.append(
            FilaCribado(
                parametro=variante[0],
                base=base[variante[0]],
                variante=variante[1],
                medicion=medicion,
                referencia=referencia,
            )
        )
    return Cribado(
        base=referencia,
        filas=tuple(sorted(filas, key=_orden_cribado)),
        semillas=tuplas,
        ticks_f1=ticks_f1,
        ticks_f2=ticks_f2,
        corridas=corridas,
        segundos=time.perf_counter() - inicio,
    )


def _signos(celda: CeldaFactorial, factores: tuple[str, ...]) -> int:
    signo = 1
    for factor in factores:
        bajo, _ = _NIVELES[factor]
        valor = getattr(celda, factor)
        signo *= -1 if valor == bajo else 1
    return signo


def efectos_factorial(
    celdas: Sequence[CeldaFactorial],
    factores: Sequence[str],
) -> tuple[EfectoFactorial, ...]:
    """Contrastes `alto - bajo` de cada factor y de cada interacción.

    El efecto de un factor es la media de las celdas con el nivel alto menos la
    media con el nivel bajo (medio contraste); una interacción usa el producto
    de signos. Cada celda ya es una media, así que no se divide otra vez por el
    número de réplicas. Es la definición estándar de un diseño 2^k, no el
    contraste completo de Yates.
    """
    tuplas = tuple(celdas)
    factores_t = tuple(factores)
    if len(factores_t) != len(set(factores_t)):
        raise ValueError("hay factores repetidos")
    for factor in factores_t:
        if factor not in _NIVELES:
            raise ValueError(f"factor desconocido: {factor!r}")
    efectos: list[EfectoFactorial] = []
    for tamano in range(1, len(factores_t) + 1):
        for subconjunto in itertools.combinations(factores_t, tamano):
            efectos.append(
                EfectoFactorial(
                    nombre=" x ".join(_ETIQUETAS[factor] for factor in subconjunto),
                    div_pct=_contraste(tuplas, subconjunto, "div_pct"),
                    poblacion=_contraste(tuplas, subconjunto, "poblacion"),
                    muertes=_contraste(tuplas, subconjunto, "muertes"),
                )
            )
    return tuple(sorted(efectos, key=lambda efecto: (-efecto.tamano, efecto.nombre)))


def _contraste(
    celdas: Sequence[CeldaFactorial],
    factores: tuple[str, ...],
    atributo: str,
) -> float:
    altos = [getattr(celda, atributo) for celda in celdas if _signos(celda, factores) > 0]
    bajos = [getattr(celda, atributo) for celda in celdas if _signos(celda, factores) < 0]
    return statistics.fmean(altos) - statistics.fmean(bajos)


def factorial(
    semillas: Sequence[int] = SEMILLAS_CRIBADO,
    *,
    ticks: int = TICKS_FACTORIAL,
    factores: Sequence[str] = ("individuos", "movilidad", "crisis"),
) -> Factorial:
    """Etapa 2: factorial 2^k sobre los ejes que recibe y el régimen de la puerta.

    `crisis` es obligatoria y va al final; los demás factores tienen que estar
    en `PARAMETROS_FACTORIZABLES`. `dos_etapas` construye esta lista a partir
    de los supervivientes del cribado, no de una constante.
    """
    inicio = time.perf_counter()
    tuplas = _validar(semillas, (ticks,))
    if len(factores) != len(set(factores)):
        raise ValueError("hay factores repetidos")
    if "crisis" not in factores:
        raise ValueError("el factorial necesita `crisis` como contraste de la puerta")
    no_crisis = tuple(factor for factor in factores if factor != "crisis")
    if not no_crisis:
        raise ValueError("el factorial necesita al menos un factor además de `crisis`")
    for factor in no_crisis:
        if factor not in PARAMETROS_FACTORIZABLES:
            raise ValueError(
                f"{factor!r} no es un eje factorial; los ejes son {PARAMETROS_FACTORIZABLES}"
            )
    factores_t = no_crisis + ("crisis",)
    base = {nombre: valor for nombre, valor in PARAMETROS_BASE}
    por_celda: dict[tuple[Any, ...], list[Brazo]] = {}
    barridos: dict[tuple[Any, ...], Barrido] = {}
    for niveles_no_crisis in itertools.product(*(_NIVELES[factor] for factor in no_crisis)):
        parametros = {**base, **dict(zip(no_crisis, niveles_no_crisis, strict=True))}
        barrido = medir_barrido(tuplas, ticks=ticks, **parametros)
        barridos[niveles_no_crisis] = barrido
        for fila in barrido.filas:
            por_celda.setdefault(niveles_no_crisis + (False,), []).append(fila.calma)
            por_celda.setdefault(niveles_no_crisis + (True,), []).append(fila.crisis)

    celdas: list[CeldaFactorial] = []
    for valores in itertools.product(*(_NIVELES[factor] for factor in factores_t)):
        asignados = dict(zip(factores_t, valores, strict=True))
        parametros = {**base, **asignados}
        brazos = por_celda[valores]
        crisis = bool(asignados["crisis"])
        barrido = barridos[valores[:-1]]
        s_en_direccion = barrido.s_crisis_positivo if crisis else barrido.s_calma_negativo
        celdas.append(
            CeldaFactorial(
                individuos=int(parametros["individuos"]),
                movilidad=float(parametros["movilidad"]),
                crisis=crisis,
                semillas=tuplas,
                div_pct=statistics.fmean(brazo.div_pct for brazo in brazos),
                poblacion=statistics.fmean(brazo.poblacion for brazo in brazos),
                muertes=statistics.fmean(brazo.muertes for brazo in brazos),
                s_en_direccion=s_en_direccion,
            )
        )
    tupla_celdas = tuple(celdas)

    resumenes: list[ResumenPar] = []
    for combinacion in itertools.product(*(_NIVELES[factor] for factor in no_crisis)):
        parametros = {**base, **dict(zip(no_crisis, combinacion, strict=True))}
        barrido = barridos[combinacion]
        resumenes.append(
            ResumenPar(
                individuos=int(parametros["individuos"]),
                movilidad=float(parametros["movilidad"]),
                s_crisis=barrido.s_crisis_positivo,
                s_calma=barrido.s_calma_negativo,
                f1_primaria=(barrido.veredicto()["primaria"] if len(tuplas) >= S_MINIMO else None),
            )
        )

    return Factorial(
        celdas=tupla_celdas,
        efectos=efectos_factorial(tupla_celdas, factores_t),
        resumenes=tuple(resumenes),
        factores=factores_t,
        semillas=tuplas,
        ticks=ticks,
        corridas=sum(len(brazos) for brazos in por_celda.values()),
        segundos=time.perf_counter() - inicio,
    )


def dos_etapas(
    semillas: Sequence[int] = SEMILLAS_CRIBADO,
    *,
    ticks_f1: int = TICKS_CRIBADO_F1,
    ticks_f2: int = TICKS_CRIBADO_F2,
    ticks_factorial: int = TICKS_FACTORIAL,
    llm: str = "script",
) -> DosEtapas:
    """Las dos etapas en una corrida: cribado y factorial sobre sus supervivientes."""
    inicio = time.perf_counter()
    tuplas = _validar(semillas, (ticks_f1, ticks_f2, ticks_factorial))
    etapa_cribado = cribado(tuplas, ticks_f1=ticks_f1, ticks_f2=ticks_f2, llm=llm)
    seleccion = seleccionar_factores(etapa_cribado.supervivientes)
    etapa_factorial = (
        factorial(tuplas, ticks=ticks_factorial, factores=seleccion.factores)
        if seleccion.corre
        else None
    )
    return DosEtapas(
        cribado=etapa_cribado,
        seleccion=seleccion,
        factorial=etapa_factorial,
        segundos=time.perf_counter() - inicio,
    )
