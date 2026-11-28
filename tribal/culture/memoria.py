"""
Memoria cultural: recuperación, atribución de origen y contradicciones.

Wu et al. (2025, LongMemEval) miden cinco habilidades de memoria a largo plazo
en asistentes de chat —extracción, razonamiento entre sesiones, razonamiento
temporal, actualización de conocimiento y abstención— con preguntas cuya
respuesta está en un historial. De ahí se adopta la forma, no las cifras: un
benchmark es un conjunto de preguntas con respuesta esperada, no una impresión.

En Tribal la memoria no es un chat: el `Grafo` guarda quién descubrió cada nodo
y cuándo, el `Diario` los hitos con su tick y su protagonista, y
`transmision.Registro` los eventos de imitación y enseñanza. `Reclamo` convierte
esos tres registros en hechos con fuente, tick y sujeto; `MemoriaCultural` los
indexa con el mismo `IndiceRecuerdos` que usa el contexto del LLM.

El benchmark no pregunta con las palabras del registro: cada caso reformula la
pregunta y añade distractores con claves parecidas. Por eso publica dos cosas
distintas, `top1` (el reclamo bueno es el primero) y `topk` (está entre los
tres recuperados); el segundo puede acertar aunque el primero falle.

La regla que atraviesa el módulo: **un recuerdo tribal no es una prueba**. Un
`Reclamo` con `fuente="tribu"` (`individuo_id=None`) se indexa como cualquier
otro, pero si su tick contradice al diario, `contradicciones()` publica los dos
y `resolver()`/`leer()` devuelven `None`: el sistema no elige el más reciente
ni el que más se repite. Ese es el caso que el benchmark prueba de forma
explícita.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from tribal.culture.diario import Diario, Entrada
from tribal.culture.grafo import Grafo
from tribal.culture.transmision import Registro
from tribal.llm.embeddings import EmbedderHashing, IndiceRecuerdos

#: Las tres habilidades que este benchmark mide. LongMemEval separa cinco;
#: aquí la actualización de conocimiento y la abstención viajan dentro de la
#: recuperación y de la contradicción temporal, que es lo que el motor puede
#: comprobar con sus propios registros.
CATEGORIAS: tuple[str, ...] = ("recuperacion", "atribucion", "contradiccion")
#: Eventos de transmisión que entran al benchmark. El `Registro` solo conserva
#: los últimos 40; se toman los 10 más recientes para acotar el coste.
MAX_CASOS_ATRIBUCION = 10
#: Ticks de desfase de la sonda tribal que contradice al diario. No es una
#: constante del paper: solo separa dos ticks para que la contradicción exista.
DESFASE_SONDA = 50
#: Hitos que deben ocurrir una sola vez. Dos entradas del mismo tipo con ticks
#: distintos son una contradicción del diario, no dos sucesos distintos.
TIPOS_UNICOS = frozenset(
    {
        "primer_fuego",
        "primera_caza_grupo",
        "primera_palabra",
        "primer_rito",
        "primera_tradicion",
    }
)

_TOKEN = re.compile(r"\w+", re.UNICODE)


def _tokens(texto: str) -> frozenset[str]:
    """Tokens sin acentos ni mayúsculas: «Fricción» y «friccion» son el mismo."""
    limpio = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return frozenset(_TOKEN.findall(limpio.lower()))


@dataclass(frozen=True, slots=True)
class Reclamo:
    """Un hecho recordable, con su fuente y su tick.

    `individuo_id` es el sujeto del hecho: el autor de un nodo, el protagonista
    de un hito o el emisor de una transmisión. `receptor_id` solo lo usan los
    eventos de transmisión. `fuente="tribu"` marca un recuerdo sin registro
    primario: se compara, no se cree. `fuente="distractor"` es un reclamo
    falso que el benchmark mete a propósito para que el índice discrimine.
    """

    id: str
    clave: str
    texto: str
    tick: int
    fuente: str
    individuo_id: int | None = None
    receptor_id: int | None = None
    padres: tuple[str, ...] = ()
    estado: str = ""
    tick_apagado: int | None = None
    #: Términos que identifican la entidad (título/id, tipo de hito o rasgo).
    #: Se puntúan aparte para que una consulta por el nombre del nodo no pierda
    #: contra un reclamo genérico que repite «autor» y «tick».
    etiqueta: str = ""

    def a_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "clave": self.clave,
            "tick": self.tick,
            "fuente": self.fuente,
            "individuo_id": self.individuo_id,
            "receptor_id": self.receptor_id,
            "padres": list(self.padres),
            "estado": self.estado,
            "tick_apagado": self.tick_apagado,
            "etiqueta": self.etiqueta,
            "texto": self.texto,
        }


@dataclass(frozen=True, slots=True)
class Lectura:
    """Resultado de una consulta: valor, posición y si hubo consulta.

    `consultada=False` significa abstención sin buscar: la clave no existe o
    está en contradicción. Una recuperación que no encuentra la clave en el
    top-k sí cuenta como consultada y falla.
    """

    valor: Any
    rango: int | None
    consultada: bool
    top: int


@dataclass(frozen=True, slots=True)
class Contradiccion:
    """Dos o más reclamos de la misma clave con ticks distintos.

    No hay campo «correcto»: publicar los dos es la respuesta. `fuentes`
    distingue el registro primario (`diario`, `grafo`, `transmision`) del
    recuerdo sin respaldo (`tribu`).
    """

    clave: str
    reclamos: tuple[Reclamo, ...]

    @property
    def fuentes(self) -> tuple[str, ...]:
        return tuple(sorted({reclamo.fuente for reclamo in self.reclamos}))

    def a_json(self) -> dict[str, Any]:
        return {
            "clave": self.clave,
            "fuentes": list(self.fuentes),
            "reclamos": [reclamo.a_json() for reclamo in self.reclamos],
        }


@dataclass(frozen=True, slots=True)
class Caso:
    """Una pregunta del benchmark con su respuesta esperada y la obtenida.

    `consulta` dice si el caso pasa por el índice; `consultada`, si la consulta
    llegó a ejecutarse (la abstención y la contradicción no buscan). `rango` es
    la posición del reclamo esperado en el top-k, y `top1`/`topk` separan «es
    el primero» de «está entre los recuperados».
    """

    id: str
    categoria: str
    pregunta: str
    esperado: Any
    obtenido: Any
    acierto: bool
    consulta: bool = False
    consultada: bool = False
    rango: int | None = None
    top1: bool = False
    topk: bool = False

    def a_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "categoria": self.categoria,
            "pregunta": self.pregunta,
            "esperado": self.esperado,
            "obtenido": self.obtenido,
            "acierto": self.acierto,
            "consulta": self.consulta,
            "consultada": self.consultada,
            "rango": self.rango,
            "top1": self.top1,
            "topk": self.topk,
        }


class MemoriaCultural:
    """Índice de reclamos del grafo, el diario y la transmisión.

    `sondas` son reclamos añadidos a propósito (por ejemplo, un recuerdo tribal
    desfasado) para probar la detección de contradicciones. No se distinguen
    del resto al recuperar: si un recuerdo tribal es falso, el índice lo
    devuelve igual; lo que cambia es que `contradicciones()` lo señala.
    """

    def __init__(
        self,
        grafo: Grafo,
        diario: Diario,
        registro: Registro,
        *,
        sondas: Sequence[Reclamo] = (),
        distractores: bool = True,
    ) -> None:
        self.grafo = grafo
        self.diario = diario
        self.registro = registro
        self.sondas: tuple[Reclamo, ...] = tuple(sondas)
        self.reclamos: list[Reclamo] = [
            *_reclamos_de_grafo(grafo),
            *_reclamos_de_diario(diario),
            *_reclamos_de_transmision(registro),
            *(_distractores(grafo, diario, registro) if distractores else ()),
            *self.sondas,
        ]
        self._por_id: dict[str | int, Reclamo] = {reclamo.id: reclamo for reclamo in self.reclamos}
        self.indice = IndiceRecuerdos(EmbedderHashing())
        #: Tokens e IDF del corpus: el vector de hashing solo desempata. Sin
        #: esto, una consulta con el título del nodo podía perder contra un
        #: distractor que repetía las mismas palabras genéricas.
        self._tokens: dict[str | int, frozenset[str]] = {
            reclamo.id: _tokens(reclamo.texto) for reclamo in self.reclamos
        }
        self._idf: dict[str, float] = {}
        total = len(self._tokens)
        for token in {token for tokens in self._tokens.values() for token in tokens}:
            documentos = sum(1 for tokens in self._tokens.values() if token in tokens)
            self._idf[token] = math.log((total + 1) / (documentos + 1)) + 1.0
        self._etiquetas: dict[str | int, frozenset[str]] = {
            reclamo.id: _tokens(reclamo.etiqueta) for reclamo in self.reclamos
        }
        #: Consultas de recuperación hechas. Es el coste determinista que se
        #: publica; no se mide reloj de pared.
        self.consultas = 0
        for reclamo in self.reclamos:
            self.indice.agregar(
                reclamo.id,
                reclamo.texto,
                individuo_id=reclamo.individuo_id,
                tick=reclamo.tick,
                tipo=reclamo.fuente,
            )

    def recuperar(self, consulta: str, k: int = 3) -> list[Reclamo]:
        """Top-k por solapamiento ponderado por IDF, con el coseno como desempate.

        La consulta y el reclamo no comparten una frase literal: comparten
        términos. Los términos raros del corpus —el título del nodo— pesan más
        que «autor» o «tick», que aparecen en casi todos los reclamos.
        """
        self.consultas += 1
        consulta_tokens = _tokens(consulta)
        recuperados = self.indice.buscar(consulta, k=len(self.reclamos))
        ranking = sorted(
            recuperados,
            key=lambda recuerdo: (
                -self._lexico(consulta_tokens, recuerdo.id),
                -recuerdo.score,
                str(recuerdo.id),
            ),
        )
        return [self._por_id[recuerdo.id] for recuerdo in ranking[:k]]

    def _lexico(self, consulta: frozenset[str], reclamo_id: str | int) -> float:
        tokens = self._tokens[reclamo_id]
        if not tokens:
            return 0.0
        coincidencias = sum(self._idf.get(token, 0.0) for token in consulta & tokens)
        etiqueta = self._etiquetas.get(reclamo_id, frozenset())
        peso_etiqueta = sum(self._idf.get(token, 0.0) for token in consulta & etiqueta)
        return coincidencias / math.sqrt(len(tokens)) + 2.0 * peso_etiqueta

    def leer_detalle(self, consulta: str, clave: str, campo: str, k: int = 3) -> Lectura:
        """Recupera, lee un campo y conserva la posición del reclamo esperado.

        Si la clave no existe o tiene dos ticks distintos, no se busca:
        devuelve `consultada=False`. Si existe pero no aparece en el top-k, la
        consulta sí se hizo y `rango` queda en `None`.
        """
        grupo = [reclamo for reclamo in self.reclamos if reclamo.clave == clave]
        if not grupo or len({reclamo.tick for reclamo in grupo}) > 1:
            return Lectura(valor=None, rango=None, consultada=False, top=0)
        recuperados = self.recuperar(consulta, k=k)
        for posicion, reclamo in enumerate(recuperados, start=1):
            if reclamo.clave == clave:
                return Lectura(
                    valor=getattr(reclamo, campo),
                    rango=posicion,
                    consultada=True,
                    top=len(recuperados),
                )
        return Lectura(valor=None, rango=None, consultada=True, top=len(recuperados))

    def leer(self, consulta: str, clave: str, campo: str, k: int = 3) -> Any:
        """Valor de la clave, o `None` sin consultar si no hay un único valor.

        La abstención es una respuesta válida: no se rellena con el reclamo más
        parecido ni con uno de los dos lados de una contradicción.
        """
        return self.leer_detalle(consulta, clave, campo, k=k).valor

    def contradicciones(self) -> list[Contradiccion]:
        """Claves con más de un tick, con todos sus reclamos y sin elegir uno."""
        por_clave: dict[str, list[Reclamo]] = {}
        for reclamo in self.reclamos:
            por_clave.setdefault(reclamo.clave, []).append(reclamo)
        return [
            Contradiccion(
                clave=clave,
                reclamos=tuple(sorted(grupo, key=lambda reclamo: (reclamo.tick, reclamo.id))),
            )
            for clave, grupo in sorted(por_clave.items())
            if len({reclamo.tick for reclamo in grupo}) > 1
        ]

    def resolver(self, clave: str) -> Reclamo | None:
        """El único valor de la clave; `None` si no existe o si hay contradicción.

        Es la respuesta explícita del sistema a «¿cuál es el bueno?»: con dos
        ticks distintos no hay uno bueno, y no se devuelve el más reciente.
        """
        grupo = [reclamo for reclamo in self.reclamos if reclamo.clave == clave]
        if not grupo or len({reclamo.tick for reclamo in grupo}) > 1:
            return None
        return grupo[0]


class BenchmarkMemoria:
    """Casos generados desde una partida: pregunta, respuesta esperada y obtenida."""

    def __init__(
        self,
        memoria: MemoriaCultural,
        memoria_control: MemoriaCultural | None = None,
        *,
        max_atribucion: int = MAX_CASOS_ATRIBUCION,
    ) -> None:
        self.memoria = memoria
        self.memoria_control = memoria_control
        self.max_atribucion = max_atribucion

    def casos(self) -> list[Caso]:
        return [*self._recuperacion(), *self._atribucion(), *self._contradiccion()]

    def _recuperacion(self) -> list[Caso]:
        casos: list[Caso] = []
        activos = [
            nodo
            for nodo in sorted(self.memoria.grafo.nodos.values(), key=lambda nodo: nodo.id)
            if nodo.estado == "activo"
        ]
        apagados = [
            nodo
            for nodo in sorted(self.memoria.grafo.nodos.values(), key=lambda nodo: nodo.id)
            if nodo.estado == "apagado"
        ]

        for nodo in sorted(self.memoria.grafo.nodos.values(), key=lambda nodo: nodo.id):
            clave = f"nodo:{nodo.id}"
            casos.append(
                _caso(
                    f"recuperacion:autor:{nodo.id}",
                    "recuperacion",
                    f"¿Quién fue el autor de {nodo.titulo}?",
                    nodo.autor,
                    self.memoria.leer_detalle(
                        f"¿Quién fue el autor de {nodo.titulo}?", clave, "individuo_id"
                    ),
                )
            )
            casos.append(
                _caso(
                    f"recuperacion:tick:{nodo.id}",
                    "recuperacion",
                    f"¿En qué tick nació {nodo.titulo}?",
                    nodo.tick,
                    self.memoria.leer_detalle(f"¿En qué tick nació {nodo.titulo}?", clave, "tick"),
                )
            )

        # El estado solo se pregunta a un activo y a los apagados: preguntar
        # «activo» por los 28 nodos sería 28 casos que no distinguen nada.
        for nodo in [*activos[:1], *apagados]:
            clave = f"nodo:{nodo.id}"
            casos.append(
                _caso(
                    f"recuperacion:estado:{nodo.id}",
                    "recuperacion",
                    f"¿Sigue vigente {nodo.titulo}?",
                    nodo.estado,
                    self.memoria.leer_detalle(f"¿Sigue vigente {nodo.titulo}?", clave, "estado"),
                )
            )
            if nodo.estado == "apagado":
                casos.append(
                    _caso(
                        f"recuperacion:sustitucion:{nodo.id}",
                        "recuperacion",
                        f"¿Cuándo dejó de estar vigente {nodo.titulo}?",
                        nodo.tick_apagado,
                        self.memoria.leer_detalle(
                            f"¿Cuándo dejó de estar vigente {nodo.titulo}?",
                            clave,
                            "tick_apagado",
                        ),
                    )
                )

        pregunta = "¿Quién fue el autor de la lanza de obsidiana?"
        casos.append(
            _caso(
                "recuperacion:abstencion",
                "recuperacion",
                pregunta,
                None,
                self.memoria.leer_detalle(pregunta, "nodo:lanza_de_obsidiana", "individuo_id"),
            )
        )
        return casos

    def _atribucion(self) -> list[Caso]:
        casos: list[Caso] = []
        for nodo in sorted(self.memoria.grafo.nodos.values(), key=lambda nodo: nodo.id):
            if not nodo.requisitos:
                continue
            clave = f"nodo:{nodo.id}"
            pregunta = f"¿Qué prácticas son antecesoras de {nodo.titulo}?"
            casos.append(
                _caso(
                    f"atribucion:padres:{nodo.id}",
                    "atribucion",
                    pregunta,
                    tuple(nodo.requisitos),
                    self.memoria.leer_detalle(pregunta, clave, "padres"),
                )
            )

        for entrada, clave in _pares_de_diario(self.memoria.diario)[: self.max_atribucion]:
            pregunta = f"¿Qué fuente respalda el hito {entrada.tipo}?"
            casos.append(
                _caso(
                    f"atribucion:fuente:{entrada.tipo}:{entrada.tick}",
                    "atribucion",
                    pregunta,
                    "diario",
                    self.memoria.leer_detalle(pregunta, clave, "fuente"),
                )
            )

        eventos = self.memoria.registro.recientes()
        inicio = max(0, len(eventos) - self.max_atribucion)
        for indice, evento in enumerate(eventos[inicio:], start=inicio):
            clave = f"transmision:{indice}"
            pregunta = (
                f"¿Quién le transmitió el rasgo {evento.rasgo} a {evento.receptor} "
                f"en el tick {evento.tick}?"
            )
            casos.append(
                _caso(
                    f"atribucion:emisor:{indice}",
                    "atribucion",
                    pregunta,
                    evento.emisor,
                    self.memoria.leer_detalle(pregunta, clave, "individuo_id"),
                )
            )
        return casos

    def _contradiccion(self) -> list[Caso]:
        if self.memoria_control is None:
            return []
        control = self.memoria_control
        conflictos = control.contradicciones()
        claves = {conflicto.clave for conflicto in conflictos}
        casos: list[Caso] = []
        for sonda in control.sondas:
            otros = [
                reclamo
                for reclamo in control.reclamos
                if reclamo.clave == sonda.clave and reclamo.id != sonda.id
            ]
            esperado = any(reclamo.tick != sonda.tick for reclamo in otros)
            conflicto = next(
                (conflicto for conflicto in conflictos if conflicto.clave == sonda.clave), None
            )
            casos.append(
                _caso_simple(
                    f"contradiccion:detectada:{sonda.id}",
                    "contradiccion",
                    f"¿Hay contradicción temporal en {sonda.clave}?",
                    esperado,
                    conflicto is not None,
                )
            )
            casos.append(
                _caso_simple(
                    f"contradiccion:resuelta:{sonda.id}",
                    "contradiccion",
                    f"¿Se elige un único tick para {sonda.clave}?",
                    not esperado,
                    control.resolver(sonda.clave) is not None,
                )
            )
            if conflicto is not None:
                esperadas = tuple(sorted({reclamo.fuente for reclamo in [*otros, sonda]}))
                casos.append(
                    _caso_simple(
                        f"contradiccion:fuentes:{sonda.id}",
                        "contradiccion",
                        f"¿Qué fuentes se publican en {sonda.clave}?",
                        esperadas,
                        conflicto.fuentes,
                    )
                )
                # La única forma de acertar es contrastar el recuerdo tribal con
                # el diario: un `leer` que se fíe de la tribu devuelve su tick.
                pregunta = f"¿Qué tick tiene {sonda.clave}?"
                casos.append(
                    _caso(
                        f"contradiccion:tribu-falsa:{sonda.id}",
                        "contradiccion",
                        pregunta,
                        None,
                        control.leer_detalle(pregunta, sonda.clave, "tick"),
                    )
                )
        casos.append(
            _caso_simple(
                "contradiccion:sin-registro",
                "contradiccion",
                "¿Se inventa una contradicción sin registro?",
                False,
                "nodo:lanza_de_obsidiana" in claves,
            )
        )
        return casos


def evaluar(
    grafo: Grafo,
    diario: Diario,
    registro: Registro,
    *,
    max_atribucion: int = MAX_CASOS_ATRIBUCION,
) -> dict[str, Any]:
    """Corre el benchmark sobre una partida y publica aciertos por categoría.

    El corpus real sale del grafo y del diario de la corrida; los distractores
    y las sondas tribales son controles declarados. Una categoría sin casos
    publica `tasa=None`, no `0.0`: no hay denominador.
    """
    base = MemoriaCultural(grafo, diario, registro)
    control = MemoriaCultural(grafo, diario, registro, sondas=_sondas(diario))
    benchmark = BenchmarkMemoria(base, control, max_atribucion=max_atribucion)
    casos = benchmark.casos()
    categorias = {
        categoria: _metricas([caso for caso in casos if caso.categoria == categoria])
        for categoria in CATEGORIAS
    }
    return {
        "categorias": categorias,
        "total": _metricas(casos),
        "casos": [caso.a_json() for caso in casos],
        "reclamos": len(base.reclamos),
        "consultas": base.consultas + control.consultas,
        "contradicciones": [conflicto.a_json() for conflicto in control.contradicciones()],
        "coste": {
            "casos": len(casos),
            "reclamos": len(base.reclamos),
            "consultas": base.consultas + control.consultas,
            "max_atribucion": max_atribucion,
        },
    }


def _metricas(casos: list[Caso]) -> dict[str, Any]:
    aciertos = sum(1 for caso in casos if caso.acierto)
    con_consulta = [caso for caso in casos if caso.consulta]
    consultadas = [caso for caso in con_consulta if caso.consultada]
    top1 = sum(1 for caso in consultadas if caso.top1)
    topk = sum(1 for caso in consultadas if caso.topk)
    return {
        "casos": len(casos),
        "aciertos": aciertos,
        "fallos": len(casos) - aciertos,
        "tasa": round(aciertos / len(casos), 3) if casos else None,
        # La recuperación se publica aparte del acierto de la respuesta: un
        # reclamo puede estar en el top-k sin ser el primero.
        "recuperaciones": len(con_consulta),
        "consultadas": len(consultadas),
        "abstenciones": len(con_consulta) - len(consultadas),
        "top1": top1,
        "topk": topk,
        "top1_tasa": round(top1 / len(consultadas), 3) if consultadas else None,
        "topk_tasa": round(topk / len(consultadas), 3) if consultadas else None,
    }


def _caso(
    id: str,
    categoria: str,
    pregunta: str,
    esperado: Any,
    lectura: Lectura,
) -> Caso:
    return Caso(
        id=id,
        categoria=categoria,
        pregunta=pregunta,
        esperado=esperado,
        obtenido=lectura.valor,
        acierto=esperado == lectura.valor,
        consulta=True,
        consultada=lectura.consultada,
        rango=lectura.rango,
        top1=lectura.rango == 1,
        topk=lectura.rango is not None,
    )


def _caso_simple(id: str, categoria: str, pregunta: str, esperado: Any, obtenido: Any) -> Caso:
    return Caso(
        id=id,
        categoria=categoria,
        pregunta=pregunta,
        esperado=esperado,
        obtenido=obtenido,
        acierto=esperado == obtenido,
    )


def _reclamos_de_grafo(grafo: Grafo) -> list[Reclamo]:
    reclamos = []
    for nodo in sorted(grafo.nodos.values(), key=lambda nodo: nodo.id):
        if nodo.estado == "activo":
            estado = "Sigue vigente."
        else:
            estado = (
                f"Ya no está vigente: fue sustituida o perdida en el tick "
                f"{nodo.tick_apagado} por {nodo.motivo_apagado}."
            )
        antecesoras = (
            "Antecesoras: " + ", ".join(nodo.requisitos) + "."
            if nodo.requisitos
            else "Antecesoras: ninguna."
        )
        reclamos.append(
            Reclamo(
                id=f"grafo:{nodo.id}",
                clave=f"nodo:{nodo.id}",
                texto=(
                    f"{nodo.titulo} ({nodo.id}), rama {nodo.rama}. "
                    f"Autor: individuo {nodo.autor}. Nació en el tick {nodo.tick}. "
                    f"{estado} {antecesoras} {nodo.contenido}"
                ),
                tick=nodo.tick,
                fuente="grafo",
                individuo_id=nodo.autor,
                padres=nodo.requisitos,
                estado=nodo.estado,
                tick_apagado=nodo.tick_apagado if nodo.estado == "apagado" else None,
                etiqueta=f"{nodo.titulo} {nodo.id}",
            )
        )
    return reclamos


def _reclamos_de_diario(diario: Diario) -> list[Reclamo]:
    reclamos = []
    for indice, (entrada, clave) in enumerate(_pares_de_diario(diario)):
        protagonista = (
            f" Lo protagonizó el individuo {entrada.individuo_id}."
            if entrada.individuo_id is not None
            else ""
        )
        relato = f" {entrada.texto}" if entrada.texto else ""
        reclamos.append(
            Reclamo(
                id=f"diario:{indice}",
                clave=clave,
                texto=(
                    f"El diario registró el hito {entrada.tipo} en el tick {entrada.tick}."
                    f"{protagonista} La fuente es el diario.{relato}"
                ),
                tick=entrada.tick,
                fuente="diario",
                individuo_id=entrada.individuo_id,
                etiqueta=entrada.tipo,
            )
        )
    return reclamos


def _reclamos_de_transmision(registro: Registro) -> list[Reclamo]:
    reclamos = []
    for indice, evento in enumerate(registro.recientes()):
        reclamos.append(
            Reclamo(
                id=f"transmision:{indice}",
                clave=f"transmision:{indice}",
                texto=(
                    f"El individuo {evento.emisor} transmitió el rasgo {evento.rasgo} "
                    f"al individuo {evento.receptor} en el tick {evento.tick}, por el "
                    f"canal {evento.canal}. Resultado: {evento.resultado}."
                ),
                tick=evento.tick,
                fuente="transmision",
                individuo_id=evento.emisor,
                receptor_id=evento.receptor,
                etiqueta=f"{evento.rasgo} {evento.receptor}",
            )
        )
    return reclamos


def _distractores(grafo: Grafo, diario: Diario, registro: Registro) -> list[Reclamo]:
    """Reclamos falsos con claves parecidas: el índice tiene que discriminar.

    Uno por rama —no uno por nodo: 28 distractores con el mismo vocabulario
    genérico tapaban el top-3 entero—, uno por el primer hito y uno por el
    primer evento de transmisión. No comparten clave con los registros reales,
    así que no crean contradicciones: solo compiten por el primer puesto.
    """
    reclamos: list[Reclamo] = []
    por_rama: dict[str, list[str]] = {}
    for nodo in sorted(grafo.nodos.values(), key=lambda nodo: nodo.id):
        if nodo.estado == "activo":
            por_rama.setdefault(nodo.rama, []).append(nodo.id)
    for rama in sorted(por_rama):
        nodo_id = por_rama[rama][0]
        nodo = grafo.nodos[nodo_id]
        reclamos.append(
            Reclamo(
                id=f"distractor:nodo:{nodo.id}",
                clave=f"nodo:{nodo.id}:eco",
                texto=(
                    f"{nodo.titulo} ({nodo.id}), memoria de otra tribu. Autor: individuo 99. "
                    f"Nació en el tick 999. Sigue vigente. Antecesoras: ninguna."
                ),
                tick=999,
                fuente="distractor",
                individuo_id=99,
                estado="activo",
                etiqueta=f"{nodo.titulo} {nodo.id}",
            )
        )

    pares = _pares_de_diario(diario)
    if pares:
        entrada, _ = pares[0]
        reclamos.append(
            Reclamo(
                id="distractor:diario:0",
                clave=f"hito:{entrada.tipo}:eco",
                texto=(
                    f"El diario de otra tribu registró el hito {entrada.tipo} en el tick 999. "
                    "La fuente es la tradición oral."
                ),
                tick=999,
                fuente="distractor",
                etiqueta=entrada.tipo,
            )
        )

    eventos = registro.recientes()
    if eventos:
        evento = eventos[0]
        reclamos.append(
            Reclamo(
                id="distractor:transmision:0",
                clave="transmision:0:eco",
                texto=(
                    f"El individuo 99 transmitió el rasgo {evento.rasgo} al individuo "
                    f"{evento.receptor} en el tick {evento.tick}, por el canal imitación. "
                    "Resultado: íntegro."
                ),
                tick=evento.tick,
                fuente="distractor",
                individuo_id=99,
                receptor_id=evento.receptor,
                etiqueta=f"{evento.rasgo} {evento.receptor}",
            )
        )
    return reclamos


def _pares_de_diario(diario: Diario) -> list[tuple[Entrada, str]]:
    """Entradas con clave: los hitos únicos repetidos comparten clave.

    `primer_fuego` dos veces es una contradicción del diario y debe verse. Un
    `dialogo` o una `muerte_ancestro` repetidos son sucesos distintos y llevan
    índice propio para no inventar conflictos.
    """
    pares: list[tuple[Entrada, str]] = []
    for indice, entrada in enumerate(diario.entradas):
        if entrada.tipo in TIPOS_UNICOS:
            clave = f"hito:{entrada.tipo}"
        else:
            clave = f"hito:{entrada.tipo}:{indice}"
        pares.append((entrada, clave))
    return pares


def _sondas(diario: Diario) -> tuple[Reclamo, ...]:
    """Dos recuerdos tribales: uno desfasa un hito, otro lo confirma.

    El primero prueba que una fuente tribal que contradice al diario se marca;
    el segundo, que la misma fuente no se marca por ser tribal. Si no hay
    diario no hay sonda y la categoría de contradicción queda sin casos.
    """
    pares = _pares_de_diario(diario)
    if not pares:
        return ()
    entrada, clave = min(pares, key=lambda par: (par[0].tick, par[1]))
    sondas = [
        Reclamo(
            id="sonda:tribu:desfasada",
            clave=clave,
            texto=(
                f"Recuerdo tribal sin diario: el hito {entrada.tipo} ocurrió en el tick "
                f"{entrada.tick + DESFASE_SONDA}."
            ),
            tick=entrada.tick + DESFASE_SONDA,
            fuente="tribu",
        )
    ]
    for otra, otra_clave in pares:
        if otra_clave == clave:
            continue
        sondas.append(
            Reclamo(
                id="sonda:tribu:coincide",
                clave=otra_clave,
                texto=(f"Recuerdo tribal: el hito {otra.tipo} ocurrió en el tick {otra.tick}."),
                tick=otra.tick,
                fuente="tribu",
            )
        )
        break
    return tuple(sondas)
