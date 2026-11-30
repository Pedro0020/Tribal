"""
La puerta F2→F3 de concepto §15, medida en vez de discutida.

La puerta pide dos cosas: que el LLM proponga nodos **fuera del árbol** (nivel 1
de §8b) que pasen la validación de plausibilidad a un ritmo no trivial, y que la
saliencia concentre la narración en pocos individuos (§10b). Este módulo corre
una partida por semilla con un **backend guionizado** —determinista, sin red— y
publica la tabla completa, los nodos fuera del árbol con su autor y su tick, y
el veredicto.

El backend guionizado hace tres cosas a la vez:

- propone combinaciones del catálogo (`combinaciones.py`) cuando sus dos
  requisitos ya están activos;
- propone cruces nuevos que el motor debe aceptar como `origen="combinacion"`
  (nivel 1 de §8b) si los dos padres están activos: la puerta es local, ya no
  hay adyacencia de ramas que comprobar (RAMAS-EMERGENTES, F2);
- intercala propuestas imposibles (prerrequisitos inexistentes o un id ya
  descubierto) para demostrar que el motor **rechaza**, no que todo lo que llega
  entra.

La narración se mide contra el **área bajo la curva de saliencia** (cuánto
protagonismo acumuló cada individuo en toda la partida), no contra un top
instantáneo: con `SALIENCIA_MAX = 10` muchos individuos empatan al final y el
top-3 por id sería un empate arbitrario. El cronista es el sujeto del hito si
está en el top-3 vivo; si no, el más saliente. Solo se narra cuando alguien
tiene saliencia positiva, y esa decisión no toca el rasgo ni el genoma.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from tribal.config import MIN_INDIVIDUOS, SimConfig
from tribal.culture.arbol import ARBOL, ORIGENES_EMERGENTES
from tribal.culture.combinaciones import COMBINACIONES
from tribal.culture.kpi import UMBRAL_PCT, evaluar_grafo
from tribal.gate_f1 import MAX_INDIVIDUOS_BARRIDO
from tribal.llm.cliente import ClienteLLM, Transporte, backend_stub
from tribal.llm.cola import ColaLLM
from tribal.sim import Simulacion, run

#: K de la puerta: las cinco combinaciones del catálogo, el nivel 1 completo de
#: §8b. Es no trivial porque no basta un cruce afortunado: en cada semilla tienen
#: que cuajar todos los cruces posibles del catálogo, y además al menos una
#: propuesta nueva del modelo que no esté en él (si no, el canal no se ha
#: ejercitado). El nodo nace como `combinacion`; el canal se cuenta aparte.
K_NODOS_FUERA = 5
#: Fracción mínima de líneas narradas que deben concentrar los tres individuos
#: con más saliencia acumulada.
CONCENTRACION_MINIMA = 0.5
#: Barrido que publica la puerta: las cinco primeras semillas, 3000 ticks.
SEMILLAS_PUERTA_F2: tuple[int, ...] = tuple(range(1, 6))
TICKS_PUERTA_F2 = 3000
#: Orígenes que cuentan como **procedencia no-`arbol`**. `llm` es nivel 1 de §8b
#: y entra tanto en el KPI de `objetivo.md` §3.2 como en el informe de la puerta
#: F2: la lista vive en `arbol.ORIGENES_EMERGENTES` y aquí solo se publica con su
#: nombre.
ORIGENES_FUERA: tuple[str, ...] = ORIGENES_EMERGENTES
#: Un backend guionizado intercala un rechazo cada seis propuestas: uno por
#: prerrequisito inexistente y otro por id ya descubierto.
CADENCIA_RECHAZO = 6
#: Pares con los que el guion diverso **abre** la exploración. Medidos contra la
#: ventana previa a la imitación (tick 101, semilla 1): solo estos cinco textos
#: quedan por debajo de `ramas.UMBRAL` antes de que la co-transmisión amplíe los
#: candidatos y suba el coseno de todos los pares por encima de 0.25. Después de
#: ellos el guion sigue con el resto de pares en orden de hash.
PARES_E2E: tuple[tuple[str, str], ...] = (
    ("bifaz", "ritual"),
    ("bifaz", "friccion"),
    ("friccion", "raedera"),
    ("friccion", "ritual"),
    ("raedera", "ritual"),
)


@dataclass(frozen=True, slots=True)
class FilaF2:
    """Lo que publica una semilla de la puerta F2→F3."""

    seed: int
    ticks: int
    crisis: bool
    #: Nodos activos al final; `por_origen` y los porcentajes usan lo mismo.
    nodos_totales: int
    por_origen: dict[str, int]
    fuera_arbol: tuple[dict[str, Any], ...]
    pct_fuera_seed: float
    pct_emergentes: float
    #: Última era que el modelo puso a la partida (F3); vacía sin LLM.
    era: str
    lineas_narradas: int
    narraciones_por_individuo: dict[int, int]
    top3: tuple[tuple[int, float], ...]
    concentracion: float
    propuestas: dict[str, Any]
    #: Contadores de la cola asíncrona (enviadas/aplicadas/descartadas/fallos);
    #: `{}` sin cola. El descarte se publica, no se esconde.
    llm_cola: dict[str, int]
    #: Latencia por decisión de la cola (`ColaLLM.latencia_ms`); `{}` sin cola.
    llm_latencia_ms: dict[str, Any]
    #: La fórmula vigente de §3 sobre el grafo de la partida (`KPI.a_json`).
    kpi: dict[str, Any]

    @property
    def nodos_fuera(self) -> int:
        return self.por_origen.get("combinacion", 0) + self.por_origen.get("llm", 0)

    def veredicto(self) -> dict[str, Any]:
        """Los cuatro criterios de la puerta, uno por uno y sin promedios."""
        nodos = self.nodos_fuera >= K_NODOS_FUERA
        # El canal del modelo se ejerce cuando acepta al menos una propuesta
        # que no está en el catálogo. El nodo nace como `combinacion` (nivel 1
        # de §8b), así que se cuenta el canal, no un origen `llm` residual.
        llm = self.propuestas.get("por_origen", {}).get("llm", 0) >= 1
        concentracion = self.concentracion >= CONCENTRACION_MINIMA
        rechazo = self.propuestas.get("rechazadas", 0) >= 1
        return {
            "nodos_fuera": self.nodos_fuera,
            "k": K_NODOS_FUERA,
            "nodos_fuera_ok": nodos,
            "llm_ok": llm,
            "concentracion": round(self.concentracion, 3),
            "concentracion_minima": CONCENTRACION_MINIMA,
            "concentracion_ok": concentracion,
            "propuestas_rechazadas": self.propuestas.get("rechazadas", 0),
            "rechazo_ok": rechazo,
            "success": nodos and llm and concentracion and rechazo,
        }

    def a_json(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "ticks": self.ticks,
            "crisis": self.crisis,
            "nodos_totales": self.nodos_totales,
            "por_origen": self.por_origen,
            "fuera_arbol": list(self.fuera_arbol),
            "pct_fuera_seed": self.pct_fuera_seed,
            "pct_emergentes": self.pct_emergentes,
            "era": self.era,
            "lineas_narradas": self.lineas_narradas,
            "narraciones_por_individuo": {
                str(individuo): lineas
                for individuo, lineas in sorted(self.narraciones_por_individuo.items())
            },
            "top3": [[individuo, round(saliencia, 3)] for individuo, saliencia in self.top3],
            "concentracion": round(self.concentracion, 3),
            "propuestas": self.propuestas,
            "llm_cola": self.llm_cola,
            "llm_latencia_ms": self.llm_latencia_ms,
            "kpi": self.kpi,
            "veredicto": self.veredicto(),
        }


@dataclass(frozen=True, slots=True)
class BarridoF2:
    """La tabla completa y su veredicto, serializables."""

    ticks: int
    crisis: bool
    llm: str
    filas: tuple[FilaF2, ...]
    #: Censo y composición con los que se midió (Page & French, 2020).
    individuos: int = 12
    movilidad: float = 1.0
    familias: int = 0
    #: Reparto de excedente (Winterhalder, 1986), el mismo eje que acepta F1.
    reparto: bool = False

    @property
    def success(self) -> bool:
        return bool(self.filas) and all(fila.veredicto()["success"] for fila in self.filas)

    def veredicto(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "semillas": len(self.filas),
            "semillas_ok": sum(1 for fila in self.filas if fila.veredicto()["success"]),
            "k": K_NODOS_FUERA,
            "concentracion_minima": CONCENTRACION_MINIMA,
            "criterios": {
                "k_nodos_fuera": all(fila.veredicto()["nodos_fuera_ok"] for fila in self.filas),
                "al_menos_un_llm": all(fila.veredicto()["llm_ok"] for fila in self.filas),
                "concentracion_top3": all(
                    fila.veredicto()["concentracion_ok"] for fila in self.filas
                ),
                "rechazo_demostrado": all(fila.veredicto()["rechazo_ok"] for fila in self.filas),
            },
            # El criterio de la fórmula vigente de §3 (hitos + los dos umbrales
            # del 50 %), aparte del estructural de gate-f2: no son lo mismo y
            # mezclarlos dejaría un veredicto que se lee mal.
            "kpi": {
                "success": bool(self.filas)
                and all(fila.kpi.get("veredicto") for fila in self.filas),
                "semillas_ok": sum(1 for fila in self.filas if fila.kpi.get("veredicto")),
                "semillas": len(self.filas),
                "umbral": UMBRAL_PCT,
            },
        }

    def a_json(self) -> dict[str, Any]:
        return {
            "ticks": self.ticks,
            "crisis": self.crisis,
            "llm": self.llm,
            "individuos": self.individuos,
            "movilidad": self.movilidad,
            "familias": self.familias,
            "reparto": self.reparto,
            "filas": [fila.a_json() for fila in self.filas],
            "veredicto": self.veredicto(),
        }

    def texto(self) -> str:
        """La tabla en texto plano, más los nodos fuera del árbol y el veredicto."""
        lineas = [
            "seed | activos | arbol comb inter llm | nuevos | fuera | %seed | %emerg | lineas | "
            "top3 (peso narrativo) | conc | propuestas sol/ok/rech | ok"
        ]
        for fila in self.filas:
            por = fila.por_origen
            top3 = " ".join(f"{individuo}:{saliencia:.1f}" for individuo, saliencia in fila.top3)
            propuestas = fila.propuestas
            fuera = sum(por[origen] for origen in ORIGENES_FUERA)
            lineas.append(
                f"{fila.seed:4d} | {fila.nodos_totales:7d} | "
                f"{por['arbol']:4d} {por['combinacion']:4d} {por['interaccion']:5d} "
                f"{por['llm']:3d} | {fila.nodos_fuera:6d} | {fuera:5d} | "
                f"{fila.pct_fuera_seed:5.1f}% | "
                f"{fila.pct_emergentes:5.1f}% | "
                f"{fila.lineas_narradas:6d} | "
                f"{top3:<30} | {fila.concentracion:5.1f} | "
                f"{propuestas['solicitadas']:3d}/{propuestas['aceptadas']:2d}/"
                f"{propuestas['rechazadas']:2d} | {fila.veredicto()['success']}"
            )
        lineas.append("")
        lineas.append("NODOS FUERA DEL ÁRBOL")
        for fila in self.filas:
            lineas.append(f"  seed {fila.seed}:")
            if not fila.fuera_arbol:
                lineas.append("    (ninguno)")
            for nodo in fila.fuera_arbol:
                lineas.append(
                    f"    {nodo['id']:<24} {nodo['rama']:<9} nivel {nodo['nivel']} "
                    f"{nodo['origen']:<12} autor {nodo['autor']:<3} tick {nodo['tick']}"
                )
        veredicto = self.veredicto()
        lineas.extend(["", "ERA (resumen del modelo, no una etapa impuesta)"])
        lineas.extend(f"  seed {fila.seed}: {fila.era or '(sin era)'}" for fila in self.filas)
        lineas.extend(["", f"KPI VIGENTE (hitos + los dos umbrales del {UMBRAL_PCT:.0f} %)"])
        for fila in self.filas:
            kpi = fila.kpi
            hitos = kpi.get("hitos", {})
            lineas.append(
                f"  seed {fila.seed}: fuego={_si(hitos.get('fuego'))} "
                f"herramienta_compuesta={_si(hitos.get('herramienta_compuesta'))} "
                f"proto_lenguaje={_si(hitos.get('proto_lenguaje'))} "
                f"mito={_si(hitos.get('mito'))} | "
                f"pct_fuera_seed {kpi.get('pct_fuera_seed')} % "
                f"({kpi.get('fuera_seed')}/{kpi.get('activos')}) | "
                f"pct_emergentes {kpi.get('pct_emergentes')} % "
                f"({kpi.get('emergentes')}/{kpi.get('activos')}) | "
                f"veredicto {kpi.get('veredicto')}"
            )
        lineas.extend(["", "LLM REAL (cola asíncrona)"])
        for fila in self.filas:
            cola = fila.llm_cola
            latencia = fila.llm_latencia_ms
            if not cola and not latencia:
                lineas.append(f"  seed {fila.seed}: (sin cola LLM)")
                continue
            lineas.append(
                f"  seed {fila.seed}: enviadas {cola.get('enviadas', 0)} | "
                f"aplicadas {cola.get('aplicadas', 0)} | "
                f"descartadas {cola.get('descartadas', 0)} | "
                f"fallos {cola.get('fallos', 0)}"
            )
            lineas.append(
                f"    latencia_ms n={latencia.get('n', 0)} primera={latencia.get('primera')} "
                f"mediana_sin_primera={latencia.get('mediana_sin_primera')} "
                f"p95_sin_primera={latencia.get('p95_sin_primera')}"
            )
        lineas.extend(
            [
                "",
                f"VEREDICTO F2->F3: estructural={veredicto['success']} "
                f"({veredicto['semillas_ok']}/{veredicto['semillas']} semillas | "
                f"K={K_NODOS_FUERA} nodos fuera | "
                f"concentración top-3 >= {CONCENTRACION_MINIMA:.0%}) | "
                f"kpi={veredicto['kpi']['success']} "
                f"({veredicto['kpi']['semillas_ok']}/{veredicto['kpi']['semillas']} semillas | "
                f"hitos + pct_fuera_seed y pct_emergentes >= {veredicto['kpi']['umbral']:.1f} %)",
            ]
        )
        return "\n".join(lineas)


def _si(valor: Any) -> str:
    """`si`/`no` para los hitos del KPI; `None` también es `no`."""
    return "si" if valor else "no"


def medir_semilla(
    seed: int,
    *,
    ticks: int = TICKS_PUERTA_F2,
    crisis: bool = True,
    llm: str = "script",
    sincrono: bool = True,
    individuos: int = 12,
    movilidad: float = 1.0,
    familias: int = 0,
    reparto: bool = False,
    timeout: float | None = None,
    pausa_s: float = 0.0,
) -> FilaF2:
    """Corre una partida y devuelve lo que la puerta publica de esa semilla."""
    if ticks <= 0:
        raise ValueError(f"ticks debe ser mayor que 0 (recibido {ticks})")
    config = replace(
        SimConfig(seed=seed, individuos=individuos),
        crisis=crisis,
        movilidad=movilidad,
        familias=familias,
        reparto=reparto,
    )
    cola = _crear_cola(llm, sincrono, timeout)
    simulacion = run(
        ticks,
        seed,
        headless=True,
        individuos=config.individuos,
        config=config,
        cola=cola,
        pausa_s=pausa_s,
    )
    return _fila(simulacion, seed=seed, ticks=ticks, crisis=crisis, llm=llm)


def medir_puerta(
    semillas: Sequence[int],
    *,
    ticks: int = TICKS_PUERTA_F2,
    crisis: bool = True,
    llm: str = "script",
    sincrono: bool = True,
    individuos: int = 12,
    movilidad: float = 1.0,
    familias: int = 0,
    reparto: bool = False,
    timeout: float | None = None,
    pausa_s: float = 0.0,
) -> BarridoF2:
    """La puerta para cada semilla, con la misma configuración."""
    if not semillas:
        raise ValueError("la puerta necesita al menos una semilla")
    if len(semillas) != len(set(semillas)):
        raise ValueError("hay semillas repetidas")
    if not MIN_INDIVIDUOS <= individuos <= MAX_INDIVIDUOS_BARRIDO:
        raise ValueError(
            f"individuos debe estar entre {MIN_INDIVIDUOS} y {MAX_INDIVIDUOS_BARRIDO} "
            f"para la puerta (recibido {individuos})"
        )
    if movilidad <= 0:
        raise ValueError(f"movilidad debe ser mayor que 0 (recibido {movilidad})")
    if not 0 <= familias <= individuos:
        raise ValueError(f"familias debe estar entre 0 e individuos (recibido {familias})")
    filas = tuple(
        medir_semilla(
            seed,
            ticks=ticks,
            crisis=crisis,
            llm=llm,
            sincrono=sincrono,
            individuos=individuos,
            movilidad=movilidad,
            familias=familias,
            reparto=reparto,
            timeout=timeout,
            pausa_s=pausa_s,
        )
        for seed in semillas
    )
    return BarridoF2(
        ticks=ticks,
        crisis=crisis,
        llm=llm,
        filas=filas,
        individuos=individuos,
        movilidad=movilidad,
        familias=familias,
        reparto=reparto,
    )


def _crear_cola(llm: str, sincrono: bool, timeout: float | None = None) -> ColaLLM | None:
    if llm == "off":
        return None
    if llm == "script":
        return ColaLLM(ClienteLLM(transporte=backend_guionizado()), sincrona=sincrono)
    if llm == "stub":
        return ColaLLM(ClienteLLM(transporte=backend_stub()), sincrona=sincrono)
    if llm == "http":
        # Sin `timeout` manda el default del cliente (3 s); con la puerta medida
        # contra el modelo real el cold start pide un plazo mayor.
        cliente = ClienteLLM() if timeout is None else ClienteLLM(timeout=timeout)
        return ColaLLM(cliente, sincrona=False)
    raise ValueError(f"capa LLM desconocida: {llm!r}")


def _fila(simulacion: Simulacion, *, seed: int, ticks: int, crisis: bool, llm: str) -> FilaF2:
    resumen = simulacion.resumen()
    nodos = resumen["nodos"]
    # La cuenta por origen sale de `Grafo.cuenta_kpi`: es la misma que publica
    # `report kpi`, así que las dos tablas no pueden divergir.
    _, _, activos = simulacion.grafo.cuenta_kpi()
    por_origen = dict(resumen["nodos_por_origen"])
    fuera = tuple(
        nodo for nodo in nodos if nodo["estado"] == "activo" and nodo["origen"] in ORIGENES_FUERA
    )
    lineas = [
        entrada
        for entrada in simulacion.diario.entradas
        if entrada.narrada and entrada.narrador_id is not None
    ]
    por_individuo = Counter(
        entrada.narrador_id for entrada in lineas if entrada.narrador_id is not None
    )
    acumulada = simulacion.saliencia_acumulada
    top3 = tuple(
        (individuo, saliencia)
        for individuo, saliencia in sorted(
            ((individuo, valor) for individuo, valor in acumulada.items() if valor > 0.0),
            key=lambda par: (-par[1], par[0]),
        )[:3]
    )
    total = len(lineas)
    concentracion = (
        sum(por_individuo.get(individuo, 0) for individuo, _ in top3) / total if total else 0.0
    )
    era = str(resumen["era"]["texto"])
    return FilaF2(
        seed=seed,
        ticks=ticks,
        crisis=crisis,
        nodos_totales=activos,
        por_origen=por_origen,
        fuera_arbol=fuera,
        pct_fuera_seed=resumen["pct_fuera_seed"],
        pct_emergentes=simulacion.grafo.pct_emergentes(),
        era=era,
        lineas_narradas=total,
        narraciones_por_individuo=dict(por_individuo),
        top3=top3,
        concentracion=concentracion,
        propuestas=simulacion.propuestas_llm,
        llm_cola=dict(simulacion.cola.estadisticas) if simulacion.cola is not None else {},
        llm_latencia_ms=dict(simulacion.cola.latencia_ms) if simulacion.cola is not None else {},
        kpi=evaluar_grafo(simulacion.grafo, era).a_json(),
    )


def backend_guionizado(*, diverso: bool = False) -> Transporte:
    """Backend determinista de la puerta: propuestas válidas, imposibles y frases.

    No hay estado global ni red: cada petición se responde por su contenido. El
    contador de propuestas solo sirve para intercalar los rechazos de forma
    reproducible. Las propuestas del catálogo se leen de `combinaciones.py`; las
    nuevas combinan dos nodos activos cualesquiera (la puerta es local) y la era
    se resume a partir de los clústeres que trae el propio contexto.

    Con `diverso=True` el guion **no reinicia** en el primer par de cada turno:
    guarda los pares ya propuestos y avanza por el producto cartesiano, de modo
    que la partida explora cruces que el orden lexicográfico por defecto nunca
    llega a tocar. Es un fixture de test; la puerta publicada usa el default.
    """
    estado: dict[str, Any] = {"propuestas": 0}
    if diverso:
        estado["pares"] = set()

    def transporte(
        _metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if _metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        propiedades = _propiedades(cuerpo)
        prompt = _prompt(cuerpo)
        if "era" in propiedades:
            return _sobre({"era": _era_frase(_estado(prompt))})
        if "texto" in propiedades:
            return _sobre({"texto": _frase(prompt)})
        if "requisitos" in propiedades:
            estado["propuestas"] += 1
            return _sobre(
                _propuesta(_estado(prompt), estado["propuestas"], usados=estado.get("pares"))
            )
        candidatas = _candidatas(prompt)
        if not candidatas:
            return 500, b'{"error": "sin candidatas"}'
        return _sobre(
            {
                "accion": candidatas[0],
                "objetivo": "",
                "razon": "guion: la primera candidata por urgencia",
                "dialogo": "",
            }
        )

    return transporte


def _propuesta(
    estado: Mapping[str, Any], n: int, *, usados: set[tuple[str, str]] | None = None
) -> dict[str, Any]:
    """Una propuesta por turno: catálogo primero, luego un cruce nuevo.

    Con `usados` (backend diverso) cada par se propone una sola vez y el guion
    avanza al siguiente; sin él, se reinicia en el primero en cada turno.
    """
    activos = [
        nodo
        for nodo in estado.get("nodos_activos", [])
        if isinstance(nodo, Mapping) and isinstance(nodo.get("id"), str)
    ]
    ids = {nodo["id"] for nodo in activos}
    existentes = {nodo for nodo in estado.get("nodos", []) if isinstance(nodo, str)}

    if n % CADENCIA_RECHAZO == 0:
        return _imposible(n, motivo="prerrequisito")
    if n % CADENCIA_RECHAZO == 3:
        return _duplicada(n, sorted(ids))

    for combinacion in COMBINACIONES.values():
        if combinacion.id in existentes:
            continue
        if all(requisito in ids for requisito in combinacion.requisitos):
            return {
                "id": combinacion.id,
                "requisitos": list(combinacion.requisitos),
                "titulo": combinacion.titulo,
                "contenido": combinacion.contenido,
            }

    # Los cruces nuevos se apoyan en el árbol y el catálogo, no en nodos
    # nuevos: encadenar `llm_*`/`comb_*` convertía cada propuesta en un
    # requisito de la siguiente y el KPI crecía con el grafo, no con la cultura.
    # La pareja ya no tiene que ser de ramas adyacentes: la puerta es local.
    base = {nodo_id for nodo_id in ids if nodo_id in ARBOL or nodo_id in COMBINACIONES}
    pares = [
        (primero, segundo)
        for primero in sorted(base)
        for segundo in sorted(base)
        if primero < segundo
    ]
    if usados is not None:
        # El orden lexicográfico agota primero todas las parejas del id menor
        # (siempre `ahuyentar_depredadores`) y una partida corta nunca sale de
        # ese bloque. El guion diverso abre con los pares que fundan antes de
        # que la imitación cierre la ventana y sigue por el hash del id nuevo:
        # determinista, sin azar, y reparte la muestra por todo el espacio.
        preferidos = [par for par in PARES_E2E if par[0] in base and par[1] in base]
        resto = [par for par in pares if par not in preferidos]
        resto.sort(key=lambda par: _id_nuevo(*par))
        pares = preferidos + resto
    for primero, segundo in pares:
        nodo_id = _id_nuevo(primero, segundo)
        if nodo_id in existentes or nodo_id in ARBOL or nodo_id in COMBINACIONES:
            continue
        if usados is not None:
            if (primero, segundo) in usados:
                continue
            usados.add((primero, segundo))
        return {
            "id": nodo_id,
            "requisitos": [primero, segundo],
            "titulo": f"Cruce de {primero} y {segundo}"[:80],
            "contenido": f"Combinar {primero} con {segundo} abre una técnica nueva."[:240],
        }
    return _imposible(n, motivo="prerrequisito")


def _imposible(n: int, *, motivo: str) -> dict[str, Any]:
    """Propuesta que el motor debe rechazar: el nodo no existe."""
    return {
        "id": f"propuesta_imposible_{n}",
        "requisitos": [f"nodo_inexistente_{n}", f"nodo_inexistente_{n + 1}"],
        "titulo": f"Propuesta imposible {n}",
        "contenido": f"El guion sabe que esta propuesta no tiene {motivo}.",
    }


def _duplicada(n: int, ids: Sequence[str]) -> dict[str, Any]:
    """Propuesta con un id que ya existe; si no hay nodos, una imposible."""
    if len(ids) < 2:
        return _imposible(n, motivo="duplicado")
    return {
        "id": ids[0],
        "requisitos": [ids[0], ids[-1]],
        "titulo": f"Duplicado {n}",
        "contenido": "Ese nodo ya lo tiene la tribu: la propuesta debe caer.",
    }


def _id_nuevo(primero: str, segundo: str) -> str:
    """Id estable y corto: el par, no el título, identifica la propuesta.

    Es un nodo del modelo (`origen="llm"`, nivel 1 de §8b). Los `comb_*` son
    combinaciones de la regla de plausibilidad y no se encadenan.
    """
    digest = hashlib.sha256(f"{primero}|{segundo}".encode()).hexdigest()[:12]
    return f"llm_{digest}"


def _frase(prompt: str) -> str:
    hito = next(
        (
            linea.split(":", 1)[1].strip()
            for linea in prompt.splitlines()
            if linea.startswith("Hito:")
        ),
        "hito",
    )
    return f"la tribu recordó {hito}"


def _era_frase(estado: Mapping[str, Any]) -> str:
    """La era del guion: sale de los clústeres y del tick, sin azar.

    El backend no puede resumir de verdad, pero sí decir en qué rama dominante
    está la tribu y cuándo: es el resumen de lo que ya pasó, no una etapa.
    """
    clusters = estado.get("clusters")
    dominante = clusters[0]["rama"] if isinstance(clusters, list) and clusters else "nada"
    return f"la tribu vivía de {dominante} hacia el tick {estado.get('tick', 0)}"


def _sobre(contenido: Mapping[str, Any]) -> tuple[int, bytes]:
    sobre = {"message": {"role": "assistant", "content": json.dumps(contenido, ensure_ascii=False)}}
    return 200, json.dumps(sobre, ensure_ascii=False).encode("utf-8")


def _propiedades(cuerpo: Mapping[str, Any]) -> Mapping[str, Any]:
    formato = cuerpo.get("format")
    if not isinstance(formato, Mapping):
        return {}
    propiedades = formato.get("properties")
    return propiedades if isinstance(propiedades, Mapping) else {}


def _prompt(cuerpo: Mapping[str, Any]) -> str:
    mensajes = cuerpo.get("messages")
    if not isinstance(mensajes, list):
        return ""
    for mensaje in reversed(mensajes):
        if not isinstance(mensaje, Mapping) or mensaje.get("role") != "user":
            continue
        contenido = mensaje.get("content")
        if isinstance(contenido, str):
            return contenido
    return ""


def _estado(prompt: str) -> Mapping[str, Any]:
    for linea in prompt.splitlines():
        if not linea.startswith("Estado: "):
            continue
        try:
            datos = json.loads(linea.split(": ", 1)[1])
        except ValueError:
            return {}
        return datos if isinstance(datos, Mapping) else {}
    return {}


def _candidatas(prompt: str) -> tuple[str, ...]:
    for linea in prompt.splitlines():
        if not linea.startswith("Acciones candidatas:"):
            continue
        return tuple(parte.strip() for parte in linea.split(":", 1)[1].split(",") if parte.strip())
    return ()
