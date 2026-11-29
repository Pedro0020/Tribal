"""
Ablación de los canales que sostienen las afirmaciones de cultura (ABLACION-001).

Una afirmación de cultura solo cuenta si se ha medido **qué pasa cuando se quita
el canal que la sostiene**. Este módulo no decide veredictos: corre A/B con la
misma semilla y la misma configuración salvo el canal apagado y publica, semilla
a semilla, los hitos, los dos porcentajes del KPI, el veredicto y los nodos por
origen. Sin promedios que oculten una semilla.

Los canales y su punto de corte están en `CANALES`. Todos nacen encendidos en
`SimConfig`; apagarlos quita el mecanismo, no un multiplicador. `llm` no es un
flag de `SimConfig`: su corte es `Simulacion.cola = None` (lo que hace
`--llm off`). `persona` y `relato` solo existen dentro del prompt, así que su
A/B necesita una capa LLM encendida en los dos brazos; el CLI lo resuelve
pasando `--llm stub` cuando el canal es uno de esos dos.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from statistics import mean
from time import monotonic
from typing import Any

from tribal.config import SimConfig
from tribal.culture.kpi import evaluar_grafo
from tribal.llm.cola import ColaLLM
from tribal.sim import Simulacion, run

#: Semillas fijas y publicadas de la tabla de `vault/01_PROYECTO/ablaciones.md`.
SEMILLAS_POR_DEFECTO: tuple[int, ...] = (1, 2, 3)
#: Ticks fijos de la tabla publicada.
TICKS_POR_DEFECTO = 1200


@dataclass(frozen=True, slots=True)
class Canal:
    """Un canal cultural, dónde se corta y si la ablación es posible."""

    nombre: str
    punto_corte: str
    flag: str | None = None
    ablacionable: bool = True
    motivo: str = ""


#: Registro de canales. El orden es el de la tabla publicada.
CANALES: dict[str, Canal] = {
    "llm": Canal(
        "llm",
        "`Simulacion.cola = None` (`--llm off`): sin cola no hay decisión, "
        "propuesta, narración, diálogo, relato ni era del modelo.",
    ),
    "ensenanza": Canal(
        "ensenanza",
        "`SimConfig.ensenanza=False`: no se elige `ensenar` y `hablar` deja de "
        "transmitir procedimientos.",
        flag="ensenanza",
    ),
    "imitacion": Canal(
        "imitacion",
        "`SimConfig.imitacion=False`: `comer` no llama a `_imitar` y "
        "`registrar_uso` no cuenta imitadores; no nacen tradiciones de ahí.",
        flag="imitacion",
    ),
    "combinacion": Canal(
        "combinacion",
        "`SimConfig.combinacion=False`: el divergente no gasta el tick probando "
        "un cruce (solo ocurre en crisis).",
        flag="combinacion",
    ),
    "interaccion": Canal(
        "interaccion",
        "`SimConfig.interaccion=False`: no se evalúan tradiciones, así que no "
        "aparecen nodos `origen=interaccion`.",
        flag="interaccion",
    ),
    "persona": Canal(
        "persona",
        "`SimConfig.persona=False`: el prompt no lleva `persona`; el estado "
        "físico y las candidatas son los mismos.",
        flag="persona",
    ),
    "relato": Canal(
        "relato",
        "`SimConfig.relato=False`: no se elige narrador, no se piden relatos ni "
        "era; el resto del canal LLM sigue encendido.",
        flag="relato",
    ),
}


@dataclass(frozen=True, slots=True)
class Lado:
    """Un brazo del A/B para una semilla, sin promedios."""

    hitos: dict[str, bool]
    pct_fuera_seed: float
    pct_emergentes: float
    veredicto: bool
    nodos_por_origen: dict[str, int]
    lineas_narradas: int
    concentracion_top3: float
    eventos_ensenanza: int
    eventos_imitacion: int
    estadisticas_llm: dict[str, int]

    def a_json(self) -> dict[str, Any]:
        return {
            "hitos": self.hitos,
            "pct_fuera_seed": self.pct_fuera_seed,
            "pct_emergentes": self.pct_emergentes,
            "veredicto": self.veredicto,
            "nodos_por_origen": self.nodos_por_origen,
            "lineas_narradas": self.lineas_narradas,
            "concentracion_top3": self.concentracion_top3,
            "eventos_ensenanza": self.eventos_ensenanza,
            "eventos_imitacion": self.eventos_imitacion,
            "estadisticas_llm": self.estadisticas_llm,
        }


@dataclass(frozen=True, slots=True)
class FilaAblacion:
    """Una semilla: KPI con el canal y KPI sin él, más el delta exacto."""

    seed: int
    antes: Lado
    despues: Lado
    segundos: float = 0.0

    @property
    def delta_pct_emergentes(self) -> float:
        """`después - antes` sobre `pct_emergentes`; 0.0 es «no cae»."""
        return round(self.despues.pct_emergentes - self.antes.pct_emergentes, 1)

    @property
    def delta_pct_fuera_seed(self) -> float:
        return round(self.despues.pct_fuera_seed - self.antes.pct_fuera_seed, 1)

    def a_json(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "segundos": self.segundos,
            "antes": self.antes.a_json(),
            "despues": self.despues.a_json(),
            "delta_pct_emergentes": self.delta_pct_emergentes,
            "delta_pct_fuera_seed": self.delta_pct_fuera_seed,
        }


@dataclass(frozen=True, slots=True)
class ResultadoAblacion:
    """La ablación de un canal: filas por semilla y su lectura agregada."""

    canal: str
    semillas: tuple[int, ...]
    ticks: int
    llm: str
    ablacionable: bool
    motivo: str
    punto_corte: str
    filas: tuple[FilaAblacion, ...]
    fps: float = 0.0
    timeout: float | None = None

    @property
    def delta_medio(self) -> float | None:
        """Media de los deltas por semilla; `None` si no hay filas."""
        if not self.filas:
            return None
        return round(mean(fila.delta_pct_emergentes for fila in self.filas), 1)

    def a_json(self) -> dict[str, Any]:
        return {
            "canal": self.canal,
            "semillas": list(self.semillas),
            "ticks": self.ticks,
            "llm": self.llm,
            "fps": self.fps,
            "timeout": self.timeout,
            "ablacionable": self.ablacionable,
            "motivo": self.motivo,
            "punto_corte": self.punto_corte,
            "delta_medio": self.delta_medio,
            "filas": [fila.a_json() for fila in self.filas],
        }

    def texto(self) -> str:
        """Tabla de texto: una fila por semilla, sin promediar el veredicto."""
        lineas = [
            f"canal {self.canal} · semillas {','.join(str(s) for s in self.semillas)} "
            f"· ticks {self.ticks} · llm {self.llm} · fps {self.fps:g} "
            f"· timeout {self.timeout if self.timeout is not None else 'default'}",
            f"corte: {self.punto_corte}",
        ]
        if not self.ablacionable:
            lineas.append(f"NO ABLACIONABLE: {self.motivo}")
            return "\n".join(lineas)
        lineas.append(
            "seed | pct_emergentes antes -> despues (delta) | pct_fuera_seed antes -> despues"
            " | veredicto antes -> despues | ens/imit despues | llm | seg"
        )
        for fila in self.filas:
            antes, despues = fila.antes, fila.despues
            env = antes.estadisticas_llm
            lineas.append(
                f"{fila.seed:4d} | {antes.pct_emergentes:5.1f} -> {despues.pct_emergentes:5.1f} "
                f"({fila.delta_pct_emergentes:+5.1f}) | {antes.pct_fuera_seed:5.1f} -> "
                f"{despues.pct_fuera_seed:5.1f} | {antes.veredicto!s:5} -> {despues.veredicto!s:5} "
                f"| {despues.eventos_ensenanza}/{despues.eventos_imitacion} "
                f"| {despues.nodos_por_origen.get('llm', 0)} | {fila.segundos:.1f}s"
            )
            if env:
                lineas.append(
                    f"     llm enviadas/aplicadas/descartadas/fallos: {env['enviadas']}/"
                    f"{env['aplicadas']}/{env['descartadas']}/{env['fallos']}"
                )
        lineas.append(f"delta medio pct_emergentes: {self.delta_medio:+.1f}")
        return "\n".join(lineas)


def _cola(llm: str, timeout: float | None = None) -> ColaLLM | None:
    """Capa LLM del brazo «encendido»: la fábrica es la de la puerta F2.

    `http` sale con la cola asíncrona (`sincrona=False`): el brazo solo se mide
    con `--fps` > 0, que es lo que da margen a que llegue la respuesta. Import
    perezoso: `gate_f2` arrastra el barrido entero.
    """
    from tribal.gate_f2 import _crear_cola

    return _crear_cola(llm, sincrono=True, timeout=timeout)


def _lado(simulacion: Simulacion) -> Lado:
    """El KPI de una corrida, más la concentración narrativa del top-3."""
    resumen = simulacion.resumen()
    kpi = evaluar_grafo(simulacion.grafo, str(resumen["era"]["texto"]))
    lineas = [
        entrada
        for entrada in simulacion.diario.entradas
        if entrada.narrada and entrada.narrador_id is not None
    ]
    por_individuo = Counter(
        entrada.narrador_id for entrada in lineas if entrada.narrador_id is not None
    )
    top3 = sorted(
        (
            (individuo, valor)
            for individuo, valor in simulacion.saliencia_acumulada.items()
            if valor > 0.0
        ),
        key=lambda par: (-par[1], par[0]),
    )[:3]
    total = len(lineas)
    concentracion = (
        sum(por_individuo.get(individuo, 0) for individuo, _ in top3) / total if total else 0.0
    )
    cola = simulacion.cola
    return Lado(
        hitos=kpi.hitos.a_json(),
        pct_fuera_seed=kpi.pct_fuera_seed,
        pct_emergentes=kpi.pct_emergentes,
        veredicto=kpi.veredicto,
        nodos_por_origen=dict(resumen["nodos_por_origen"]),
        lineas_narradas=total,
        concentracion_top3=round(concentracion, 3),
        eventos_ensenanza=simulacion.transmision.eventos("ensenanza"),
        eventos_imitacion=simulacion.transmision.eventos("imitacion"),
        #: Envíos y descartes del backend: sin esto un 0 de nodos `llm` no dice
        #: si el modelo no propuso nada o si sus respuestas llegaron tarde.
        estadisticas_llm={} if cola is None else dict(cola.estadisticas),
    )


def _correr_lado(
    seed: int, ticks: int, config: SimConfig, cola: ColaLLM | None, pausa_s: float = 0.0
) -> Lado:
    """Una corrida headless; `run` cierra la cola pero el grafo queda en memoria."""
    simulacion = run(ticks, seed, headless=True, config=config, cola=cola, pausa_s=pausa_s)
    return _lado(simulacion)


def correr(
    canal: str,
    semillas: Sequence[int] | None = None,
    ticks: int = TICKS_POR_DEFECTO,
    *,
    llm: str = "off",
    config: SimConfig | None = None,
    fps: float = 0.0,
    timeout: float | None = None,
) -> ResultadoAblacion:
    """Abla `canal` sobre `semillas` y `ticks`, con la misma config en los dos brazos.

    `llm` es la capa del brazo encendido: `off` (sin cola), `stub` o `http`.
    Para el canal `llm`, el brazo «antes» es `llm` y el «después» es `off`; para
    `persona` y `relato` el CLI pasa `stub` porque sin prompt no hay canal que
    apagar. El resto corre con `off` (la conducta sin modelo). `fps` duerme
    `1/fps` entre ticks (0 = sin pausa): con el modelo real es lo que da margen
    a que la respuesta llegue dentro de la ventana de dilema. `timeout` es el
    plazo de cada inferencia HTTP (`None` = el default del cliente).
    """
    info = CANALES.get(canal)
    if info is None:
        raise ValueError(f"canal desconocido: {canal!r} (válidos: {', '.join(CANALES)})")
    semillas = tuple(SEMILLAS_POR_DEFECTO if semillas is None else semillas)
    if not semillas:
        raise ValueError("hace falta al menos una semilla")
    if ticks <= 0:
        raise ValueError(f"ticks debe ser mayor que 0 (recibido {ticks})")
    if fps < 0:
        raise ValueError(f"fps debe ser 0 (sin pausa) o mayor que 0 (recibido {fps})")
    pausa_s = 1.0 / fps if fps > 0 else 0.0
    if not info.ablacionable:
        return ResultadoAblacion(
            canal=canal,
            semillas=semillas,
            ticks=ticks,
            llm=llm,
            ablacionable=False,
            motivo=info.motivo,
            punto_corte=info.punto_corte,
            filas=(),
            fps=fps,
            timeout=timeout,
        )
    if canal == "llm" and llm == "off":
        raise ValueError("el canal llm necesita --llm stub|script|http en el brazo encendido")
    if canal in ("persona", "relato") and llm == "off":
        raise ValueError(
            f"el canal {canal} necesita un backend con prompt (stub|script|http): "
            "sin cola no hay canal que apagar"
        )

    base = config or SimConfig()
    config_antes = base
    config_despues = base if canal == "llm" else replace(base, **{str(info.flag): False})
    filas: list[FilaAblacion] = []
    for seed in semillas:
        inicio = monotonic()
        cola_antes = _cola(llm, timeout)
        cola_despues = None if canal == "llm" else _cola(llm, timeout)
        antes = _correr_lado(seed, ticks, config_antes, cola_antes, pausa_s)
        despues = _correr_lado(seed, ticks, config_despues, cola_despues, pausa_s)
        filas.append(
            FilaAblacion(
                seed=seed, antes=antes, despues=despues, segundos=round(monotonic() - inicio, 1)
            )
        )
    return ResultadoAblacion(
        canal=canal,
        semillas=semillas,
        ticks=ticks,
        llm=llm,
        ablacionable=True,
        motivo="",
        punto_corte=info.punto_corte,
        filas=tuple(filas),
        fps=fps,
        timeout=timeout,
    )
