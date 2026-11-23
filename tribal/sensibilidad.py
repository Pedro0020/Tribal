"""
Sensibilidad de las puertas al censo, la movilidad y la composición del grupo.

Page & French (2020) advierten de que aplicar la mediana etnográfica de 25-30
personas a cualquier grupo paleolítico «es desaconsejable y poco informativo»
(L993-1004 de la copia): el tamaño del grupo depende de la movilidad, la dieta
y el entorno (L1014-1015), y la hipótesis nula razonable es que los grupos
prehistóricos fueran «igual o más variables» que los actuales (L902-907). Tribal
vive en 8-15 individuos por defecto, así que el censo es un **escenario**, no una
constante antropológica: este módulo lo barre y publica lo que las puertas hacen
con él.

Qué se mide en cada celda (N, movilidad, familias):

- el veredicto de la puerta F1→F2 (`primaria`: S > 0 en crisis y S < 0 en calma)
  con sus recuentos y el exceso de extinciones crisis − calma;
- el veredicto de la puerta F2→F3 (K nodos fuera del árbol y concentración);
- la estabilidad del censo: población final y muertes, media y desviación típica
  entre las corridas (dos brazos × semillas). `None` no aparece: con al menos
  una corrida hay media; con una sola, la desviación es 0.0.

El veredicto de F1 exige 6 de 10 semillas. Una celda con menos semillas que
esas no puede alcanzarlo, así que `f1_primaria` sale `None` (no medible) y solo
se publican los recuentos; un `False` ahí sería un artefacto del tamaño de la
muestra, no un resultado.

No hay umbral importado del paper: su 25-30 no se usa como frontera entre
«encaja» y «no encaja», solo como el punto donde mirar.
"""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from tribal.config import MIN_INDIVIDUOS
from tribal.gate_f1 import MAX_INDIVIDUOS_BARRIDO, S_MINIMO, medir_barrido
from tribal.gate_f2 import medir_puerta

#: Ejes por defecto: el censo del paper como escenario pequeño (8), el del
#: juego (12 y 15) y dos tamaños de banda que Tribal no usa por defecto (25 y
#: 50), para ver si el veredicto se sostiene o se rompe al crecer.
NS_SENSIBILIDAD: tuple[int, ...] = (8, 12, 15, 25, 50)
#: Presupuesto por defecto: una corrida completa del barrido oficial (10×8000)
#: por cada celda no cabe en una sesión, así que la tabla se publica con este
#: alcance y se dice cuál es. Subirlo es un flag, no un cambio de código.
TICKS_F1_SENSIBILIDAD = 2000
TICKS_F2_SENSIBILIDAD = 1000
#: Las mismas diez semillas que la puerta: con menos, el umbral de 6/10 no se
#: puede alcanzar y el veredicto se publica como `None` (sin denominador).
SEMILLAS_SENSIBILIDAD: tuple[int, ...] = tuple(range(1, 11))


@dataclass(frozen=True, slots=True)
class Celda:
    """Una combinación del barrido: censo, movilidad y familias."""

    individuos: int
    movilidad: float
    familias: int
    ticks_f1: int
    ticks_f2: int
    semillas: tuple[int, ...]
    #: Veredicto de la puerta F1→F2 y sus recuentos. `None` cuando la celda
    #: corre menos semillas que las que pide el umbral (6/10): entonces el
    #: veredicto no es medible y se publican los recuentos, no un False falso.
    f1_primaria: bool | None
    f1_s_crisis: int
    f1_s_calma: int
    f1_sube: int
    f1_baja: int
    f1_extinciones_calma: int
    f1_extinciones_crisis: int
    #: Veredicto de la puerta F2→F3.
    f2_success: bool
    f2_semillas_ok: int
    #: Estabilidad del censo entre las corridas de la celda.
    poblacion_media: float
    poblacion_sigma: float
    muertes_media: float
    muertes_sigma: float

    @property
    def f1_exceso_extinciones(self) -> int:
        return self.f1_extinciones_crisis - self.f1_extinciones_calma

    def a_json(self) -> dict[str, Any]:
        return {
            "individuos": self.individuos,
            "movilidad": self.movilidad,
            "familias": self.familias,
            "ticks_f1": self.ticks_f1,
            "ticks_f2": self.ticks_f2,
            "semillas": list(self.semillas),
            "f1": {
                "primaria": self.f1_primaria,
                "S_crisis_positivo": self.f1_s_crisis,
                "S_calma_negativo": self.f1_s_calma,
                "sube": self.f1_sube,
                "baja": self.f1_baja,
                "extinciones_calma": self.f1_extinciones_calma,
                "extinciones_crisis": self.f1_extinciones_crisis,
            },
            "f2": {
                "success": self.f2_success,
                "semillas_ok": self.f2_semillas_ok,
            },
            "poblacion_media": round(self.poblacion_media, 2),
            "poblacion_sigma": round(self.poblacion_sigma, 2),
            "muertes_media": round(self.muertes_media, 2),
            "muertes_sigma": round(self.muertes_sigma, 2),
        }


@dataclass(frozen=True, slots=True)
class Sensibilidad:
    """La tabla del barrido de censo y su serialización."""

    celdas: tuple[Celda, ...]

    def a_json(self) -> dict[str, Any]:
        return {"celdas": [celda.a_json() for celda in self.celdas]}

    def texto(self) -> str:
        """Una fila por celda; la cabecera dice con cuántas semillas se midió."""
        lineas = [
            "N  | mov  | fam | F1 primaria | S cr/cl | sube/baja | ext cr-cl | "
            "poblacion mu+-sd | muertes mu+-sd | F2 ok"
        ]
        for celda in self.celdas:
            semillas = len(celda.semillas)
            primaria = "n/d" if celda.f1_primaria is None else str(celda.f1_primaria)
            lineas.append(
                f"{celda.individuos:2d} | {celda.movilidad:4.2f} | {celda.familias:3d} | "
                f"{primaria:11} | "
                f"{celda.f1_s_crisis}/{celda.f1_s_calma} | "
                f"{celda.f1_sube}/{celda.f1_baja} | "
                f"{celda.f1_exceso_extinciones:+d} | "
                f"{celda.poblacion_media:6.1f}+-{celda.poblacion_sigma:4.1f} | "
                f"{celda.muertes_media:6.1f}+-{celda.muertes_sigma:4.1f} | "
                f"{celda.f2_semillas_ok}/{semillas}"
            )
        if self.celdas:
            primera = self.celdas[0]
            lineas.extend(
                [
                    "",
                    f"alcance: {len(primera.semillas)} semilla(s) {list(primera.semillas)}, "
                    f"F1 {primera.ticks_f1} ticks (calma y crisis), "
                    f"F2 {primera.ticks_f2} ticks; "
                    "poblacion y muertes son media +- desviación de las corridas de la celda.",
                ]
            )
        return "\n".join(lineas)


def tabla(
    semillas: Sequence[int] = SEMILLAS_SENSIBILIDAD,
    *,
    ns: Sequence[int] = NS_SENSIBILIDAD,
    movilidades: Sequence[float] = (1.0,),
    familias: Sequence[int] = (0,),
    ticks_f1: int = TICKS_F1_SENSIBILIDAD,
    ticks_f2: int = TICKS_F2_SENSIBILIDAD,
    llm: str = "script",
) -> Sensibilidad:
    """Corre las puertas en el producto cartesiano de N × movilidad × familias.

    Cada celda corre el barrido F1 (los dos brazos) y la puerta F2 con el mismo
    backend guionizado de la puerta. Es la herramienta del arnés: no hay script
    aparte ni números pegados a mano.
    """
    if not semillas:
        raise ValueError("la sensibilidad necesita al menos una semilla")
    if len(semillas) != len(set(semillas)):
        raise ValueError("hay semillas repetidas")
    if not ns:
        raise ValueError("la sensibilidad necesita al menos un valor de N")
    for individuos in ns:
        if not MIN_INDIVIDUOS <= individuos <= MAX_INDIVIDUOS_BARRIDO:
            raise ValueError(
                f"N debe estar entre {MIN_INDIVIDUOS} y {MAX_INDIVIDUOS_BARRIDO} "
                f"(recibido {individuos})"
            )
    if not movilidades or any(movilidad <= 0 for movilidad in movilidades):
        raise ValueError("movilidad debe ser mayor que 0")
    for familias_ in familias:
        if familias_ < 0 or any(familias_ > individuos for individuos in ns):
            raise ValueError(
                f"familias debe estar entre 0 e individuos en todas las celdas (recibido {familias_})"
            )
    if ticks_f1 <= 0 or ticks_f2 <= 0:
        raise ValueError("ticks_f1 y ticks_f2 deben ser mayores que 0")

    celdas: list[Celda] = []
    for individuos in ns:
        for movilidad in movilidades:
            for familias_ in familias:
                barrido = medir_barrido(
                    tuple(semillas),
                    ticks=ticks_f1,
                    individuos=individuos,
                    movilidad=movilidad,
                    familias=familias_,
                )
                veredicto = barrido.veredicto()
                puerta = medir_puerta(
                    tuple(semillas),
                    ticks=ticks_f2,
                    crisis=True,
                    llm=llm,
                    individuos=individuos,
                    movilidad=movilidad,
                    familias=familias_,
                )
                poblaciones = [
                    brazo.poblacion for fila in barrido.filas for brazo in (fila.calma, fila.crisis)
                ]
                muertes = [
                    brazo.muertes for fila in barrido.filas for brazo in (fila.calma, fila.crisis)
                ]
                celdas.append(
                    Celda(
                        individuos=individuos,
                        movilidad=movilidad,
                        familias=familias_,
                        ticks_f1=ticks_f1,
                        ticks_f2=ticks_f2,
                        semillas=tuple(semillas),
                        f1_primaria=(
                            bool(veredicto["primaria"]) if len(semillas) >= S_MINIMO else None
                        ),
                        f1_s_crisis=int(veredicto["S_crisis_positivo"]),
                        f1_s_calma=int(veredicto["S_calma_negativo"]),
                        f1_sube=int(veredicto["sube"]),
                        f1_baja=int(veredicto["baja"]),
                        f1_extinciones_calma=int(veredicto["extinciones_calma"]),
                        f1_extinciones_crisis=int(veredicto["extinciones_crisis"]),
                        f2_success=puerta.success,
                        f2_semillas_ok=sum(
                            1 for fila in puerta.filas if fila.veredicto()["success"]
                        ),
                        poblacion_media=statistics.fmean(poblaciones),
                        poblacion_sigma=statistics.pstdev(poblaciones),
                        muertes_media=statistics.fmean(muertes),
                        muertes_sigma=statistics.pstdev(muertes),
                    )
                )
    return Sensibilidad(celdas=tuple(celdas))


def parsear_enteros(texto: str) -> tuple[int, ...]:
    """`8,12,15,25,50` -> tupla de enteros; error con el texto recibido."""
    trozos = [trozo.strip() for trozo in texto.split(",") if trozo.strip()]
    try:
        valores = tuple(int(trozo) for trozo in trozos)
    except ValueError:
        raise ValueError(f"lista de enteros inválida: {texto!r}") from None
    if not valores:
        raise ValueError("la lista de enteros está vacía")
    return valores


def parsear_reales(texto: str) -> tuple[float, ...]:
    """`0.5,1,2` -> tupla de números; error con el texto recibido."""
    trozos = [trozo.strip() for trozo in texto.split(",") if trozo.strip()]
    try:
        valores = tuple(float(trozo) for trozo in trozos)
    except ValueError:
        raise ValueError(f"lista de números inválida: {texto!r}") from None
    if not valores:
        raise ValueError("la lista de números está vacía")
    return valores
