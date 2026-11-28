"""
Calibración por ABC contra **varios patrones simultáneos** (De Visscher et al.,
2024).

De Visscher, De Baets y Baetens revisan cómo se aplica ABC a los ABM y advierten
de que reducir la inferencia a una sola estadística resumen es una práctica
habitual y arriesgada: la distancia se calcula sobre un vector de estadísticas
(`L202-205` de la copia), no sobre un número, y elegir pocas y poco informativas
introduce sesgo (`L423-429`). En Tribal no hay datos empíricos de una tribu
paleolítica, así que aquí no se infiere el mundo real: se demuestra el método
sobre un **conjunto pseudo-observado generado por el propio motor**. La
referencia es sintética y se dice en cada informe.

Qué se implementa y qué no:

- **Sí**: ABC por rechazo. Se muestrea un prior discreto y acotado sobre los ejes
  que aceptan las puertas (`individuos`, `movilidad`, `familias`), se corre cada
  candidata y se calcula una **distancia conjunta** sobre seis patrones con su
  tolerancia. La candidata se acepta si la distancia media normalizada no supera
  1 y cumple el mínimo de patrones.
- **No**: no hay posterior, ni muestreo secuencial, ni regresión, ni verificación
  predictiva. Llamarlo «ABC» a secas sería mentira; es la versión de rechazo y
  así se publica.

Los seis patrones son los que las dos puertas ya publican: población final,
muertes, `div%`, nodos activos, `pct_fuera_seed` y `pct_emergentes`. Cada uno
tiene una tolerancia: relativa para los tamaños (población y nodos) y absoluta
para porcentajes y muertes, porque un mismo margen en puntos no significa lo
mismo en un censo de 12 que en un porcentaje.

**La prohibición de la puerta** (criterio 3): una candidata que solo reproduce
el porcentaje final de nodos no previstos no se acepta aunque su distancia salga
buena. El ajuste necesita al menos un patrón **estructural** —población, muertes
o `div%`— dentro de tolerancia. Así, subir `pct_fuera_seed` a costa de vaciar la
población o disparar la mortalidad se rechaza con su motivo, no se celebra como
un buen ajuste.

Todo es determinista: el muestreo usa su propia semilla y las corridas usan las
semillas de la puerta. El tiempo real es lo único que cambia entre ejecuciones;
el número de corridas se cuenta, no se estima.
"""

from __future__ import annotations

import random
import statistics
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from tribal.config import MIN_INDIVIDUOS
from tribal.gate_f1 import medir_barrido
from tribal.gate_f2 import medir_puerta

#: El porcentaje cuya reproducción aislada está prohibida como único ajuste.
PCT_FUERA_SEED = "pct_fuera_seed"
#: Patrones que no son porcentajes de procedencia: si ninguno entra, el ajuste
#: se apoya solo en el número final de nodos y no vale.
PATRONES_ESTRUCTURALES: tuple[str, ...] = ("poblacion_final", "muertes", "div_pct")
#: Mínimo de patrones dentro de tolerancia. Tres de seis, pero con la regla
#: estructural de arriba: sin población, muertes o `div%` no hay aceptación.
MIN_PATRONES_ACEPTADOS = 3


@dataclass(frozen=True, slots=True)
class Patron:
    """Un patrón observable con su tolerancia y su escala."""

    nombre: str
    descripcion: str
    tolerancia: float
    relativa: bool

    def distancia(self, valor: float, observado: float) -> float:
        """Desviación normalizada: <= 1 significa «dentro de tolerancia»."""
        escala = max(abs(observado), 1.0) * self.tolerancia if self.relativa else self.tolerancia
        return abs(valor - observado) / escala

    def a_json(self) -> dict[str, Any]:
        return {
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "tolerancia": self.tolerancia,
            "relativa": self.relativa,
        }


PATRONES: tuple[Patron, ...] = (
    Patron("poblacion_final", "vivos al terminar la corrida (media)", 0.15, True),
    Patron("muertes", "muertes de la corrida, todas las causas (media)", 1.0, False),
    Patron(PCT_FUERA_SEED, "porcentaje de nodos activos fuera del seed", 8.0, False),
    Patron("pct_emergentes", "porcentaje de nodos con origen no-arbol", 8.0, False),
    Patron("div_pct", "proporcion de divergentes entre los vivos (media)", 8.0, False),
    Patron("nodos_activos", "nodos activos al terminar (media)", 0.20, True),
)

#: Prior acotado: el rango de la escala del juego, no el barrido máximo de la
#: puerta (que llega a 100 para estudiar deriva genetica).
MAX_INDIVIDUOS_CALIBRACION = 15
MOVILIDAD_MINIMA = 0.5
MOVILIDAD_MAXIMA = 2.0
FAMILIAS_MAXIMAS = 3

#: Configuracion que genera los patrones pseudo-observados. No es una verdad
#: empirica: es la referencia sintetica del metodo.
REFERENCIA_PARAMETROS: dict[str, int | float] = {
    "individuos": 12,
    "movilidad": 1.0,
    "familias": 0,
}

#: Presupuesto por defecto del informe publicado. No es el barrido oficial de
#: las puertas: es lo que cabe en una sesion y se publica con la corrida.
SEMILLAS_CALIBRACION: tuple[int, ...] = (1, 2)
CANDIDATAS_CALIBRACION = 16
MUESTREO_SEMILLA = 2024
TICKS_F1_CALIBRACION = 200
TICKS_F2_CALIBRACION = 120

NOTA_METODO = (
    "ABC por rechazo contra varios patrones simultaneos. NO es ABC completo: "
    "no hay posterior, ni muestreo secuencial, ni regresion, ni verificacion "
    "predictiva. La referencia es pseudo-observada: la genera el propio motor "
    "en la configuracion nominal, no son datos empiricos."
)


@dataclass(frozen=True, slots=True)
class Evaluacion:
    """El ajuste de una candidata contra los seis patrones."""

    valores: Mapping[str, float]
    distancias: Mapping[str, float]
    cumplidos: Mapping[str, bool]
    distancia: float
    motivo: str | None

    @property
    def aceptada(self) -> bool:
        return self.motivo is None

    @property
    def cumplidos_n(self) -> int:
        return sum(1 for valor in self.cumplidos.values() if valor)

    def a_json(self) -> dict[str, Any]:
        return {
            "valores": {nombre: round(valor, 2) for nombre, valor in self.valores.items()},
            "distancias": {
                nombre: round(distancia, 3) for nombre, distancia in self.distancias.items()
            },
            "cumplidos": dict(self.cumplidos),
            "cumplidos_n": self.cumplidos_n,
            "distancia": round(self.distancia, 3),
            "aceptada": self.aceptada,
            "motivo": self.motivo,
        }


@dataclass(frozen=True, slots=True)
class Candidata:
    """Una muestra del prior con sus parametros y su evaluacion."""

    parametros: Mapping[str, int | float]
    evaluacion: Evaluacion

    def a_json(self) -> dict[str, Any]:
        return {"parametros": dict(self.parametros), **self.evaluacion.a_json()}


@dataclass(frozen=True, slots=True)
class Calibracion:
    """La corrida ABC completa: referencia, candidatas y coste real."""

    observado: Mapping[str, float]
    candidatas: tuple[Candidata, ...]
    semillas: tuple[int, ...]
    ticks_f1: int
    ticks_f2: int
    corridas: int
    segundos: float
    muestreo_semilla: int

    @property
    def aceptadas(self) -> tuple[Candidata, ...]:
        return tuple(candidata for candidata in self.candidatas if candidata.evaluacion.aceptada)

    def a_json(self) -> dict[str, Any]:
        return {
            "metodo": NOTA_METODO,
            "patrones": [patron.a_json() for patron in PATRONES],
            "min_patrones_aceptados": MIN_PATRONES_ACEPTADOS,
            "patrones_estructurales": list(PATRONES_ESTRUCTURALES),
            "observado": {nombre: round(valor, 2) for nombre, valor in self.observado.items()},
            "candidatas": [candidata.a_json() for candidata in self.candidatas],
            "aceptadas": [candidata.a_json() for candidata in self.aceptadas],
            "aceptadas_n": len(self.aceptadas),
            "alcance": {
                "semillas": list(self.semillas),
                "ticks_f1": self.ticks_f1,
                "ticks_f2": self.ticks_f2,
                "candidatas": len(self.candidatas),
                "muestreo_semilla": self.muestreo_semilla,
                "corridas": self.corridas,
            },
        }

    def texto(self) -> str:
        lineas = [
            NOTA_METODO,
            "",
            "referencia: "
            + ", ".join(f"{nombre}={valor:g}" for nombre, valor in REFERENCIA_PARAMETROS.items()),
            "patrones y tolerancias:",
        ]
        for patron in PATRONES:
            escala = "rel" if patron.relativa else "abs"
            lineas.append(
                f"  {patron.nombre:<16} {escala} {patron.tolerancia:g}  {patron.descripcion}"
            )
        lineas.extend(
            [
                "",
                "N  | mov  | fam | distancia | cumplidos | aceptada | motivo",
            ]
        )
        for candidata in self.candidatas:
            parametros = candidata.parametros
            evaluacion = candidata.evaluacion
            motivo = evaluacion.motivo or "-"
            lineas.append(
                f"{int(parametros['individuos']):2d} | {float(parametros['movilidad']):4.2f} | "
                f"{int(parametros['familias']):3d} | "
                f"{evaluacion.distancia:9.3f} | {evaluacion.cumplidos_n}/{len(PATRONES):<8} | "
                f"{str(evaluacion.aceptada):8} | {motivo}"
            )
        lineas.extend(
            [
                "",
                f"aceptadas: {len(self.aceptadas)}/{len(self.candidatas)}",
                f"alcance: {len(self.semillas)} semilla(s) {list(self.semillas)}, "
                f"F1 {self.ticks_f1} ticks, F2 {self.ticks_f2} ticks, "
                f"{self.corridas} corridas, {self.segundos:.1f} s.",
            ]
        )
        return "\n".join(lineas)


def motivo_rechazo(
    cumplidos: Mapping[str, bool],
    distancia: float,
    min_patrones: int = MIN_PATRONES_ACEPTADOS,
) -> str | None:
    """La puerta de aceptación, con la prohibición del ajuste de un solo número.

    Devuelve `None` solo si la candidata cumple el mínimo de patrones, no se
    apoya únicamente en `pct_fuera_seed` y su distancia conjunta no supera 1.
    """
    if sum(1 for valor in cumplidos.values() if valor) < min_patrones:
        return f"solo {sum(1 for valor in cumplidos.values() if valor)}/{len(PATRONES)} patrones"
    estructural = any(cumplidos.get(nombre, False) for nombre in PATRONES_ESTRUCTURALES)
    if cumplidos.get(PCT_FUERA_SEED, False) and not estructural:
        return (
            "prohibido: el porcentaje final de nodos no previstos no puede ser el unico "
            "ajuste; poblacion, muertes y div% siguen fuera de tolerancia"
        )
    if distancia > 1.0:
        return f"distancia conjunta {distancia:.3f} > 1.000"
    return None


def evaluar(
    observado: Mapping[str, float],
    valores: Mapping[str, float],
    *,
    min_patrones: int = MIN_PATRONES_ACEPTADOS,
) -> Evaluacion:
    """Puntúa una candidata contra **todos** los patrones, no contra uno."""
    distancias: dict[str, float] = {}
    cumplidos: dict[str, bool] = {}
    for patron in PATRONES:
        if patron.nombre not in observado:
            raise ValueError(f"falta el patron observado {patron.nombre!r}")
        if patron.nombre not in valores:
            raise ValueError(f"falta el patron medido {patron.nombre!r}")
        distancia = patron.distancia(valores[patron.nombre], observado[patron.nombre])
        distancias[patron.nombre] = distancia
        cumplidos[patron.nombre] = distancia <= 1.0
    distancia_conjunta = statistics.fmean(distancias.values())
    return Evaluacion(
        valores=dict(valores),
        distancias=distancias,
        cumplidos=cumplidos,
        distancia=distancia_conjunta,
        motivo=motivo_rechazo(cumplidos, distancia_conjunta, min_patrones),
    )


def muestrear_candidatos(
    cantidad: int,
    *,
    semilla: int = MUESTREO_SEMILLA,
) -> tuple[dict[str, int | float], ...]:
    """Prior discreto y determinista; incluye el nominal como ancla."""
    if cantidad < 1:
        raise ValueError("la calibracion necesita al menos una candidata")
    if cantidad > 100:
        raise ValueError(f"demasiadas candidatas para el presupuesto: {cantidad}")
    azar = random.Random(semilla)
    candidatos: list[dict[str, int | float]] = [dict(REFERENCIA_PARAMETROS)]
    vistas = {_clave(candidatos[0])}
    while len(candidatos) < cantidad:
        individuos = azar.randint(MIN_INDIVIDUOS, MAX_INDIVIDUOS_CALIBRACION)
        candidato: dict[str, int | float] = {
            "individuos": individuos,
            "movilidad": round(azar.uniform(MOVILIDAD_MINIMA, MOVILIDAD_MAXIMA), 2),
            "familias": azar.randint(0, min(FAMILIAS_MAXIMAS, individuos)),
        }
        clave = _clave(candidato)
        if clave in vistas:
            continue
        vistas.add(clave)
        candidatos.append(candidato)
    return tuple(candidatos)


def _clave(parametros: Mapping[str, int | float]) -> tuple[tuple[str, int | float], ...]:
    return tuple((nombre, parametros[nombre]) for nombre in sorted(parametros))


def _medir(
    parametros: Mapping[str, int | float],
    semillas: tuple[int, ...],
    ticks_f1: int,
    ticks_f2: int,
    llm: str,
) -> tuple[dict[str, float], int]:
    """Corre las dos puertas y devuelve los seis patrones y las corridas gastadas."""
    barrido = medir_barrido(
        semillas,
        ticks=ticks_f1,
        individuos=int(parametros["individuos"]),
        movilidad=float(parametros["movilidad"]),
        familias=int(parametros["familias"]),
    )
    puerta = medir_puerta(
        semillas,
        ticks=ticks_f2,
        crisis=True,
        llm=llm,
        individuos=int(parametros["individuos"]),
        movilidad=float(parametros["movilidad"]),
        familias=int(parametros["familias"]),
    )
    brazos = [brazo for fila in barrido.filas for brazo in (fila.calma, fila.crisis)]
    valores = {
        "poblacion_final": statistics.fmean(brazo.poblacion for brazo in brazos),
        "muertes": statistics.fmean(brazo.muertes for brazo in brazos),
        "div_pct": statistics.fmean(brazo.div_pct for brazo in brazos),
        "nodos_activos": statistics.fmean(fila.nodos_totales for fila in puerta.filas),
        PCT_FUERA_SEED: statistics.fmean(fila.pct_fuera_seed for fila in puerta.filas),
        "pct_emergentes": statistics.fmean(fila.pct_emergentes for fila in puerta.filas),
    }
    return valores, len(barrido.filas) * 2 + len(puerta.filas)


def _validar(semillas: Sequence[int], ticks_f1: int, ticks_f2: int) -> tuple[int, ...]:
    if not semillas:
        raise ValueError("la calibracion necesita al menos una semilla")
    if len(semillas) != len(set(semillas)):
        raise ValueError("hay semillas repetidas")
    if ticks_f1 <= 0 or ticks_f2 <= 0:
        raise ValueError("ticks_f1 y ticks_f2 deben ser mayores que 0")
    return tuple(semillas)


def calibrar(
    semillas: Sequence[int] = SEMILLAS_CALIBRACION,
    *,
    candidatas: int = CANDIDATAS_CALIBRACION,
    muestreo_semilla: int = MUESTREO_SEMILLA,
    ticks_f1: int = TICKS_F1_CALIBRACION,
    ticks_f2: int = TICKS_F2_CALIBRACION,
    llm: str = "script",
) -> Calibracion:
    """ABC por rechazo: muestrea, mide contra los seis patrones y acepta o no."""
    inicio = time.perf_counter()
    tuplas = _validar(semillas, ticks_f1, ticks_f2)
    observado, corridas = _medir(REFERENCIA_PARAMETROS, tuplas, ticks_f1, ticks_f2, llm)
    medidas: list[Candidata] = []
    for parametros in muestrear_candidatos(candidatas, semilla=muestreo_semilla):
        valores, gastadas = _medir(parametros, tuplas, ticks_f1, ticks_f2, llm)
        corridas += gastadas
        medidas.append(Candidata(parametros=parametros, evaluacion=evaluar(observado, valores)))
    medidas.sort(
        key=lambda candidata: (
            not candidata.evaluacion.aceptada,
            candidata.evaluacion.distancia,
            _clave(candidata.parametros),
        )
    )
    return Calibracion(
        observado=observado,
        candidatas=tuple(medidas),
        semillas=tuplas,
        ticks_f1=ticks_f1,
        ticks_f2=ticks_f2,
        corridas=corridas,
        segundos=time.perf_counter() - inicio,
        muestreo_semilla=muestreo_semilla,
    )
