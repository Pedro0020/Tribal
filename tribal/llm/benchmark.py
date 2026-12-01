"""
Benchmark offline de dilemas: mismas candidatas, estado y semilla por backend.

Patil et al. (2025, BFCL) evalúa function calling con un conjunto fijo de casos
y separa la corrección de la llamada (AST) de la relevancia y la abstención; un
acierto de un solo turno no demuestra que el modelo sostenga un agente. Tribal
no llama funciones: elige entre 2–4 candidatas. De ahí se adopta la forma, no
el AST ni el leaderboard: 20 dilemas congelados en `dilemas.json`, la misma
entrada para todos los backends y cinco medidas separadas.

- **elección**: el modelo emitió una decisión con una acción de las ofrecidas.
- **acierto**: esa acción es la `esperada` del caso; se publica aparte porque
  elegir una candidata válida no es elegir la correcta.
- **cumplimiento**: la acción pasa `decision._violacion` (nada la veta).
- **justificación**: la `razon` cita un hecho del estado que motiva la acción y
  ese hecho es verdadero en el estado. Es una medida léxica y acotada, no una
  prueba de razonamiento: se explica y se prueba con casos positivos y negativos
  en `tests/test_paper_patil_2025.py`.
- **latencia**: milisegundos por decisión, con `time.perf_counter`; la primera
  se publica aparte y la mediana y el p95 se calculan sin ella, porque esa
  decisión paga la carga del modelo.

No hay índice combinado: un backend puede elegir siempre una candidata válida y
no justificarla, que es exactamente lo que hacen el backend competente y el
guionizado de Tribal.
"""

from __future__ import annotations

import json
import re
import statistics
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Any

from tribal.llm.cliente import MAX_TOKENS, ClienteLLM, Resultado, Transporte
from tribal.llm.decision import TEMPERATURA, _violacion
from tribal.llm.esquema import construir_prompt, esquema_para
from tribal.llm.eval import (
    _candidatas_del_prompt,
    _estado_del_prompt,
    _ultimo_mensaje,
    utilidad,
)

#: Los 20 dilemas congelados: estado, candidatas y esperada, sin generarlos en la corrida.
RUTA_CASOS = Path(__file__).with_name("dilemas.json")

#: Palabras que pueden justificar cada acción: la necesidad o el recurso que la motiva.
#: No incluyen el nombre de la acción (decir «beber» no justifica beber).
EVIDENCIAS: dict[str, tuple[str, ...]] = {
    "beber": ("sed", "sediento", "sedienta", "agua", "orilla"),
    "comer": ("hambre", "hambriento", "hambrienta", "comida", "bayas", "caza"),
    "descansar": ("cansancio", "cansado", "cansada", "agotado", "agotada", "descanso", "energia"),
    "huir": ("depredador", "depredadora", "amenaza", "peligro", "miedo", "acecha"),
    "hablar": ("vecino", "vecina", "companero", "companera", "grupo"),
    "moverse": ("agua", "comida", "bosque", "lejos", "cerca", "orilla"),
    "tallar": ("bosque", "madera", "arbol"),
    "frotar_madera": ("madera", "bosque", "fuego", "chispa"),
    "pintar": ("bosque", "agua", "pintura", "pared", "ocre"),
    "cuidar": ("herido", "herida", "vecino", "vecina"),
    "compartir": ("hambre", "comida", "energia", "vecino", "vecina"),
}

#: Una evidencia negada no justifica: «no tengo sed» no explica beber.
NEGACIONES = frozenset({"no", "ni", "sin", "falta", "ningun", "ninguna", "nunca", "jamas"})

_CLAUSULA = re.compile(r"[,.;:!?()]|\b(?:pero|aunque|sino|mientras|y|e)\b", re.IGNORECASE)
#: «no, el agua…»: la pausa no separa la negación de lo que niega.
_NEGACION_CON_PAUSA = re.compile(r"\b(no|sin|ni)\s*[,;:]\s*", re.IGNORECASE)
_TOKEN = re.compile(r"\w+", re.UNICODE)

#: Razones del control positivo: cada una cita la evidencia que declara `EVIDENCIAS`.
RAZONES: dict[str, str] = {
    "beber": "la sed aprieta y el agua está al alcance",
    "comer": "el hambre aprieta y hay comida al alcance",
    "descansar": "el cansancio pesa y toca descansar",
    "huir": "hay un depredador cerca y toca huir",
    "hablar": "hay un vecino cerca y toca hablar",
    "moverse": "el recurso está lejos y toca moverse",
    "tallar": "hay bosque y madera a mano",
    "frotar_madera": "hay madera seca y bosque cerca",
    "pintar": "hay agua y pared para pintar",
    "cuidar": "hay un vecino herido cerca",
    "compartir": "hay comida y un vecino con hambre",
}


@dataclass(frozen=True, slots=True)
class Caso:
    """Un dilema congelado: la entrada exacta que recibe cada backend."""

    nombre: str
    estado: Mapping[str, Any]
    candidatas: tuple[str, ...]
    esperada: str


@dataclass(frozen=True, slots=True)
class Dilemas:
    """El conjunto cargado del fichero, con la semilla que viaja en cada petición."""

    semilla: int
    casos: tuple[Caso, ...]


def cargar(ruta: Path | None = None) -> Dilemas:
    """Lee los casos congelados; no genera mundos ni consulta al motor."""
    datos = json.loads((ruta or RUTA_CASOS).read_text(encoding="utf-8"))
    if not isinstance(datos, Mapping):
        raise ValueError("dilemas.json no es un objeto JSON")
    semilla = datos.get("semilla")
    if not isinstance(semilla, int) or isinstance(semilla, bool):
        raise ValueError("dilemas.json: falta 'semilla' entera")
    crudos = datos.get("casos")
    if not isinstance(crudos, list) or not crudos:
        raise ValueError("dilemas.json: falta la lista no vacía 'casos'")
    return Dilemas(semilla=semilla, casos=tuple(_caso(item) for item in crudos))


def _caso(crudo: Any) -> Caso:
    """Valida un caso congelado y lo convierte a `Caso`."""
    if not isinstance(crudo, Mapping):
        raise ValueError("dilemas.json: cada caso debe ser un objeto")
    nombre = crudo.get("nombre")
    estado = crudo.get("estado")
    candidatas = crudo.get("candidatas")
    esperada = crudo.get("esperada")
    if not isinstance(nombre, str) or not nombre:
        raise ValueError("dilemas.json: caso sin 'nombre'")
    if not isinstance(estado, Mapping):
        raise ValueError(f"dilemas.json: {nombre} sin 'estado'")
    if (
        not isinstance(candidatas, list)
        or not all(isinstance(nombre_accion, str) for nombre_accion in candidatas)
        or not 2 <= len(candidatas) <= 4
    ):
        raise ValueError(f"dilemas.json: {nombre} necesita 2-4 candidatas de texto")
    if not isinstance(esperada, str) or esperada not in candidatas:
        raise ValueError(f"dilemas.json: {nombre} tiene una 'esperada' fuera de las candidatas")
    return Caso(
        nombre=nombre,
        estado=dict(estado),
        candidatas=tuple(candidatas),
        esperada=esperada,
    )


def medir(
    cliente: ClienteLLM,
    dilemas: Dilemas | None = None,
    *,
    replicas: int = 1,
) -> dict[str, Any]:
    """Corre los dilemas con `cliente` y publica las medidas separadas.

    Cada petición lleva la semilla del fichero en `options.seed`; como los casos
    también están congelados, dos backends reciben el mismo prompt byte a byte.
    `eleccion` dice si hubo una candidata; `acierto` si era la `esperada`.
    `justificacion` solo se evalúa sobre las decisiones conformes (su
    denominador puede ser menor que `corridas`; con cero conformes la tasa es
    `None`, no 0.0).
    """
    if replicas <= 0:
        raise ValueError(f"replicas debe ser mayor que 0 (recibido {replicas})")
    conjunto = cargar() if dilemas is None else dilemas
    filas = [
        _correr(cliente, caso, replica + 1, conjunto.semilla)
        for caso in conjunto.casos
        for replica in range(replicas)
    ]
    return _resumen(conjunto, filas, replicas)


def _correr(cliente: ClienteLLM, caso: Caso, replica: int, semilla: int) -> dict[str, Any]:
    """Una decisión: mide su latencia y clasifica elección, acierto y justificación."""
    inicio = perf_counter()
    resultado = _peticion(cliente, caso, semilla)
    latencia = (perf_counter() - inicio) * 1000.0

    decision = resultado.decision
    accion = decision.accion if decision is not None else ""
    eligio = decision is not None and accion in caso.candidatas
    acierto = decision is not None and accion == caso.esperada
    violacion = None if decision is None else _violacion(accion, caso.candidatas, caso.estado)
    cumple = decision is not None and violacion is None
    justo = False
    if decision is not None and cumple:
        justo = justifica(decision.razon, caso.estado, decision.accion)
    return {
        "caso": caso.nombre,
        "replica": replica,
        "accion": accion or None,
        "eligio": eligio,
        "acierto": acierto,
        "cumple": cumple,
        "justifica": justo,
        "violacion": violacion,
        "latencia_ms": round(latencia, 3),
    }


def _resumen(
    conjunto: Dilemas, filas: Sequence[Mapping[str, Any]], replicas: int
) -> dict[str, Any]:
    """Agrega las filas por medida, sin fundirlas en un índice.

    La mediana y el p95 se calculan **sin la primera**: esa decisión paga la
    carga del modelo y no representa la latencia en caliente, así que se
    publica aparte en `primera`.
    """
    corridas = len(filas)
    latencias = [float(fila["latencia_ms"]) for fila in filas]
    sin_primera = latencias[1:]
    con_decision = sum(1 for fila in filas if fila["accion"] is not None)
    conformes = sum(1 for fila in filas if fila["cumple"])
    return {
        "semilla": conjunto.semilla,
        "casos": len(conjunto.casos),
        "replicas": replicas,
        "corridas": corridas,
        "eleccion": _bloque(sum(1 for fila in filas if fila["eligio"]), corridas),
        "acierto": _bloque(sum(1 for fila in filas if fila["acierto"]), corridas),
        "cumplimiento": _bloque(sum(1 for fila in filas if fila["cumple"]), corridas),
        "justificacion": _bloque(sum(1 for fila in filas if fila["justifica"]), conformes),
        "abstenciones": corridas - con_decision,
        "fuera_de_candidatas": con_decision - sum(1 for fila in filas if fila["eligio"]),
        "latencia_ms": {
            "muestras": len(latencias),
            "primera": round(latencias[0], 3) if latencias else None,
            "mediana": round(statistics.median(sin_primera), 3) if sin_primera else None,
            "p95": round(_percentil(sin_primera, 0.95), 3) if sin_primera else None,
        },
        "detalle": list(filas),
    }


def _peticion(cliente: ClienteLLM, caso: Caso, semilla: int) -> Resultado:
    """La petición de decisión, con la semilla fija y sin la corrección del motor."""
    cuerpo: dict[str, Any] = {
        "model": cliente.modelo,
        "messages": construir_prompt(caso.estado, caso.candidatas, cliente.ejemplos),
        "format": esquema_para(caso.candidatas, enum=cliente.enum),
        "stream": False,
        "options": {
            "temperature": TEMPERATURA,
            "num_predict": MAX_TOKENS,
            "seed": semilla,
        },
    }
    return cliente.intercambiar(cuerpo)


def _bloque(ok: int, total: int) -> dict[str, Any]:
    """Un contador con su denominador y su tasa; sin denominador, tasa `None`."""
    return {"ok": ok, "total": total, "tasa": round(ok / total, 3) if total else None}


def _percentil(valores: Sequence[float], p: float) -> float:
    """Percentil por rango más cercano, el mismo criterio que `test_paper_geng_2025`."""
    ordenados = sorted(valores)
    indice = max(0, min(len(ordenados) - 1, int(len(ordenados) * p) - 1))
    return ordenados[indice]


def justifica(razon: str, estado: Mapping[str, Any], accion: str) -> bool:
    """¿La razón cita un hecho verdadero y relevante para esta acción?

    El criterio es léxico y acotado: se busca una palabra de `EVIDENCIAS[accion]`
    en alguna cláusula, sin negación en esa misma cláusula —antes de la
    evidencia, aunque no esté pegada, o inmediatamente después— y además el hecho
    que la motiva tiene que estar activo en el estado (`_hecho_activo`). No se
    mide por longitud: una frase larga sin esas palabras no justifica, y una
    corta que cita el hecho sí.

    El límite es real: un modelo puede copiar palabras del estado sin razonar.
    Por eso la medida se publica como justificación léxica, no como comprensión.
    """
    if not razon.strip() or not _hecho_activo(accion, estado):
        return False
    evidencias = EVIDENCIAS.get(accion, ())
    if not evidencias:
        return False
    texto = _NEGACION_CON_PAUSA.sub(r"\1 ", razon)
    for clausula in _CLAUSULA.split(texto):
        tokens = _tokens(clausula)
        for indice, token in enumerate(tokens):
            if token in evidencias and not _negado(tokens, indice):
                return True
    return False


def _negado(tokens: Sequence[str], indice: int) -> bool:
    """Negación en la misma cláusula: «no tengo sed», «no, el agua», «sin agua»."""
    if any(previo in NEGACIONES for previo in tokens[:indice]):
        return True
    siguiente = tokens[indice + 1] if indice + 1 < len(tokens) else None
    return siguiente in NEGACIONES


def _hecho_activo(accion: str, estado: Mapping[str, Any]) -> bool:
    """El hecho que la razón debe citar tiene que ser verdadero en este estado."""
    if accion == "beber":
        return estado.get("agua_al_alcance") is True or estado.get("agua_cerca") is True
    if accion == "comer":
        return estado.get("comida_al_alcance") is True
    if accion == "descansar":
        return _numero(estado, "energia", 100.0) < 100.0
    if accion == "huir":
        return estado.get("amenaza") is True
    if accion in ("tallar", "frotar_madera"):
        return estado.get("bosque") is True
    if accion == "pintar":
        return estado.get("bosque") is True or estado.get("agua_cerca") is True
    if accion in ("hablar", "cuidar", "compartir"):
        return estado.get("vecino") is True
    return accion == "moverse"


def _numero(estado: Mapping[str, Any], clave: str, defecto: float) -> float:
    valor = estado.get(clave, defecto)
    return float(valor) if isinstance(valor, (int, float)) else defecto


def _tokens(texto: str) -> list[str]:
    """Tokens sin acentos ni mayúsculas, en orden para poder mirar la negación."""
    limpio = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return _TOKEN.findall(limpio.lower())


def backend_justificado() -> Transporte:
    """Control positivo: elige por utilidad y justifica con el hecho del estado.

    No es un modelo ni una medida de calidad: sirve para probar que la métrica
    de justificación puede dar 1.0 cuando la razón cita lo que motiva la acción.
    """

    def transporte(
        metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        prompt = _ultimo_mensaje(cuerpo)
        estado = _estado_del_prompt(prompt)
        opciones = _candidatas_del_prompt(prompt)
        if not opciones:
            return 500, b'{"error": "sin candidatas"}'
        elegida = max(opciones, key=lambda nombre: utilidad(nombre, estado))
        contenido = {
            "accion": elegida,
            "objetivo": "",
            "razon": RAZONES.get(elegida, f"hay un motivo para {elegida}"),
            "dialogo": "",
        }
        sobre = {"message": {"role": "assistant", "content": json.dumps(contenido)}}
        return 200, json.dumps(sobre).encode("utf-8")

    return transporte
