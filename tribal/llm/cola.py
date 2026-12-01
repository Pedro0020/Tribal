"""
Cola asíncrona de inferencia: el bucle encola y recoge, nunca espera.

Un único hilo daemon (`tribal-llm`) consume de una `queue.Queue` acotada, llama
al cliente —que ya no lanza— y deposita la respuesta en otra cola acotada. El
hilo del bucle solo hace `put_nowait`/`get_nowait`: el LLM **nunca** se llama
desde el hilo de render (arquitectura §3, stack §8).

El presupuesto son dos cosas a la vez: como mucho `max_en_vuelo` peticiones
aceptadas sin respuesta (si está lleno, `encolar` devuelve `False` y el
individuo sigue por instinto) y una sola inferencia a la vez, porque el hilo
es único. La ventana de validez la aplica `drenar(tick_actual)`: un resultado
que llega después de `tick + ventana` se descarta y cuenta como descartado.

El orden de aplicación no depende de la carrera: `drenar` devuelve las
respuestas ordenadas por `(tick, id)`.
"""

from __future__ import annotations

import contextlib
import math
import queue
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from tribal.llm.cliente import ClienteLLM
from tribal.llm.decision import decidir_con_candidatas
from tribal.llm.esquema import Decision

#: Ticks que sigue siendo válida una decisión: 180 ticks ≈ 3 s a 60 fps (§3).
VENTANA_POR_DEFECTO = 180
#: Peticiones aceptadas sin respuesta antes de que `encolar` diga que no.
MAX_EN_VUELO_POR_DEFECTO = 4
#: Nombre del hilo, para poder comprobar en los tests que no queda ninguno vivo.
NOMBRE_HILO = "tribal-llm"
#: Muestras de latencia que se guardan para los percentiles: techo de memoria.
#: Al llenarse se tira la más vieja, así una partida larga mide el presente.
MUESTRAS_LATENCIA_MAX = 1000


@dataclass(frozen=True, slots=True)
class Peticion:
    """Lo que viaja al hilo del LLM: datos planos, nunca objetos vivos del mundo."""

    id: int
    tick: int
    individuo_id: int
    contexto: Mapping[str, Any] | str
    candidatas: tuple[str, ...]
    valida_hasta: int


@dataclass(frozen=True, slots=True)
class Respuesta:
    """Lo que vuelve del hilo del LLM. `tick` es el de la petición de origen."""

    id: int
    individuo_id: int
    decision: Decision | None
    error: str | None
    tick: int
    corregida: bool = False


@dataclass(frozen=True, slots=True)
class PeticionNarracion:
    """Un hito para el cronista. No decide nada y no caduca: se narra lo que pasó."""

    entrada: int
    tick: int
    hito: str
    contexto: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class TextoNarrado:
    """La frase que devolvió el hilo para la entrada `entrada`."""

    entrada: int
    texto: str


@dataclass(frozen=True, slots=True)
class PeticionNodo:
    """Una propuesta de nodo para el inventor. El motor la valida al aplicarla."""

    id: int
    tick: int
    individuo_id: int
    contexto: Mapping[str, Any]
    valida_hasta: int


@dataclass(frozen=True, slots=True)
class PropuestaNodo:
    """Lo que devolvió el inventor: el JSON crudo o el motivo de no tenerlo."""

    id: int
    individuo_id: int
    tick: int
    propuesta: dict[str, Any] | None
    error: str | None


@dataclass(frozen=True, slots=True)
class PeticionDialogo:
    """La réplica de un diálogo: quién contesta, a quién y qué se acaba de oír.

    `entrada` es la del diario donde ya está el turno 1: la réplica lo completa.
    `nivel` viaja con la petición para que los dos turnos del intercambio usen
    el mismo registro aunque el grafo avance entre uno y otro. No decide nada y
    no caduca: completa un intercambio que ya ocurrió, como la narración.
    """

    id: int
    tick: int
    hablante_id: int
    oyente_id: int
    entrada: int
    previo: str
    nivel: int
    contexto: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class TextoDialogo:
    """Lo que devolvió el conversador: el texto crudo y a qué entrada completa."""

    id: int
    hablante_id: int
    oyente_id: int
    entrada: int
    tick: int
    nivel: int
    texto: str


@dataclass(frozen=True, slots=True)
class PeticionRelato:
    """El relato de un nodo simbólico (E3). No decide nada y no caduca.

    Un mito que el modelo cuenta tarde sigue describiendo el mismo rito: el
    nodo ya nació, así que el texto no pierde validez por esperar.
    """

    id: int
    tick: int
    individuo_id: int
    nodo_id: str
    contexto: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class TextoRelato:
    """Lo que devolvió el que cuenta el mito: el texto y a qué nodo pertenece."""

    id: int
    individuo_id: int
    nodo_id: str
    tick: int
    texto: str


@dataclass(frozen=True, slots=True)
class PeticionEra:
    """El resumen narrativo de una era (auditoría F3). No decide nada.

    A diferencia de una decisión no caduca: la era describe lo que ya ocurrió,
    así que una inferencia lenta no la invalida.
    """

    id: int
    tick: int
    contexto: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class TextoEra:
    """Lo que devolvió el cronista de la era: el texto y el tick que resume."""

    id: int
    tick: int
    texto: str


def _percentil(valores: Sequence[float], p: float) -> float:
    """Percentil por interpolación lineal sobre la lista ordenada.

    Posición `(n - 1) * p`; si cae entre dos vecinos se interpola entre ellos.
    Con un solo valor devuelve ese valor.
    """
    ordenados = sorted(valores)
    if len(ordenados) == 1:
        return ordenados[0]
    posicion = (len(ordenados) - 1) * p
    bajo = math.floor(posicion)
    alto = math.ceil(posicion)
    if bajo == alto:
        return ordenados[bajo]
    return ordenados[bajo] + (ordenados[alto] - ordenados[bajo]) * (posicion - bajo)


class ColaLLM:
    """Hilo dedicado + dos colas acotadas. `sincrona` existe para los tests."""

    def __init__(
        self,
        cliente: ClienteLLM,
        max_en_vuelo: int = MAX_EN_VUELO_POR_DEFECTO,
        ventana: int = VENTANA_POR_DEFECTO,
        *,
        sincrona: bool = False,
    ) -> None:
        if max_en_vuelo < 1:
            raise ValueError(f"max_en_vuelo debe ser mayor que 0 (recibido {max_en_vuelo})")
        if ventana < 0:
            raise ValueError(f"ventana no puede ser negativa (recibido {ventana})")
        self.cliente = cliente
        self.max_en_vuelo = max_en_vuelo
        self.ventana = ventana
        self.sincrona = sincrona
        self._peticiones: queue.Queue[
            Peticion
            | PeticionNarracion
            | PeticionNodo
            | PeticionDialogo
            | PeticionRelato
            | PeticionEra
            | None
        ] = queue.Queue(maxsize=max_en_vuelo)
        self._resultados: queue.Queue[Respuesta] = queue.Queue(maxsize=max_en_vuelo * 2)
        self._textos: queue.Queue[TextoNarrado] = queue.Queue(maxsize=max_en_vuelo * 2)
        self._propuestas: queue.Queue[PropuestaNodo] = queue.Queue(maxsize=max_en_vuelo * 2)
        self._dialogos: queue.Queue[TextoDialogo] = queue.Queue(maxsize=max_en_vuelo * 2)
        self._relatos: queue.Queue[TextoRelato] = queue.Queue(maxsize=max_en_vuelo * 2)
        self._eras: queue.Queue[TextoEra] = queue.Queue(maxsize=max_en_vuelo * 2)
        self._cerrojo = threading.Lock()
        self._hilo: threading.Thread | None = None
        self._cerrada = False
        self._en_vuelo = 0
        self._enviadas = 0
        self._aplicadas = 0
        self._descartadas = 0
        self._fallos = 0
        self._corregidas = 0
        self._latencia_ms_total = 0.0
        self._resueltas = 0
        #: Latencia de cada decisión resuelta, en orden de llegada (acotada).
        self._muestras_ms: list[float] = []
        #: En modo síncrono no hay hilo: las respuestas esperan aquí.
        self._sincronas: list[Respuesta] = []
        self._textos_sincronos: list[TextoNarrado] = []
        self._propuestas_sincronas: list[PropuestaNodo] = []
        self._dialogos_sincronos: list[TextoDialogo] = []
        self._relatos_sincronos: list[TextoRelato] = []
        self._eras_sincronas: list[TextoEra] = []

    def encolar(self, peticion: Peticion) -> bool:
        """Acepta la petición si hay hueco. Nunca bloquea; `False` si está lleno."""
        if self._cerrada:
            return False
        if self.sincrona:
            respuesta = self._resolver(peticion)
            self._sincronas.append(respuesta)
            with self._cerrojo:
                self._enviadas += 1
            return True

        self._arrancar()
        with self._cerrojo:
            if self._en_vuelo >= self.max_en_vuelo:
                return False
            self._en_vuelo += 1
            self._enviadas += 1
        try:
            self._peticiones.put_nowait(peticion)
        except queue.Full:  # el contador y la cola discrepan: no se acepta
            with self._cerrojo:
                self._en_vuelo -= 1
                self._enviadas -= 1
            return False
        return True

    def drenar(self, tick_actual: int | None = None) -> list[Respuesta]:
        """Recoge lo que haya, sin bloquear.

        Con `tick_actual`, lo que llegó fuera de su ventana se descarta, se
        cuenta y no se devuelve. Sin él se devuelve todo: es la lectura cruda.
        """
        if self.sincrona:
            pendientes = self._sincronas
            self._sincronas = []
        else:
            pendientes = []
            while True:
                try:
                    pendientes.append(self._resultados.get_nowait())
                except queue.Empty:
                    break

        respuestas: list[Respuesta] = []
        for respuesta in sorted(pendientes, key=lambda item: (item.tick, item.id)):
            with self._cerrojo:
                if tick_actual is not None and tick_actual > respuesta.tick + self.ventana:
                    self._descartadas += 1
                    continue
                if respuesta.decision is None:
                    self._fallos += 1
                elif respuesta.corregida:
                    # Solo cuentan las correcciones que no se descartan por tardías.
                    self._corregidas += 1
            respuestas.append(respuesta)
        return respuestas

    def narrar(self, peticion: PeticionNarracion) -> bool:
        """Encola una narración sin bloquear. `False` si no cabe o está cerrada.

        Comparte el presupuesto en vuelo con las decisiones: si no hay hueco, el
        hito se queda sin frase y no pasa nada, porque el diario ya lo tiene.
        """
        if self._cerrada:
            return False
        if self.sincrona:
            self._textos_sincronos.append(self._resolver_narracion(peticion))
            return True

        self._arrancar()
        with self._cerrojo:
            if self._en_vuelo >= self.max_en_vuelo:
                return False
            self._en_vuelo += 1
        try:
            self._peticiones.put_nowait(peticion)
        except queue.Full:  # el contador y la cola discrepan: no se acepta
            with self._cerrojo:
                self._en_vuelo -= 1
            return False
        return True

    def drenar_textos(self) -> list[TextoNarrado]:
        """Narraciones ya resueltas, sin bloquear; las vacías no se devuelven."""
        if self.sincrona:
            pendientes, self._textos_sincronos = self._textos_sincronos, []
        else:
            pendientes = []
            while True:
                try:
                    pendientes.append(self._textos.get_nowait())
                except queue.Empty:
                    break
        return [texto for texto in pendientes if texto.texto]

    def solicitar_nodo(self, peticion: PeticionNodo) -> bool:
        """Pide una propuesta sin bloquear. `False` si no cabe o está cerrada.

        Comparte el presupuesto en vuelo con las decisiones y las narraciones:
        si no hay hueco, ese experimento se queda sin propuesta y el motor no
        inventa nada por su cuenta.
        """
        if self._cerrada:
            return False
        if self.sincrona:
            self._propuestas_sincronas.append(self._resolver_propuesta(peticion))
            return True

        self._arrancar()
        with self._cerrojo:
            if self._en_vuelo >= self.max_en_vuelo:
                return False
            self._en_vuelo += 1
        try:
            self._peticiones.put_nowait(peticion)
        except queue.Full:  # el contador y la cola discrepan: no se acepta
            with self._cerrojo:
                self._en_vuelo -= 1
            return False
        return True

    def drenar_propuestas(self, tick_actual: int | None = None) -> list[PropuestaNodo]:
        """Propuestas ya resueltas, sin bloquear; las caducadas se descartan."""
        if self.sincrona:
            pendientes, self._propuestas_sincronas = self._propuestas_sincronas, []
        else:
            pendientes = []
            while True:
                try:
                    pendientes.append(self._propuestas.get_nowait())
                except queue.Empty:
                    break
        propuestas: list[PropuestaNodo] = []
        for propuesta in sorted(pendientes, key=lambda item: (item.tick, item.id)):
            if tick_actual is not None and tick_actual > propuesta.tick + self.ventana:
                with self._cerrojo:
                    self._descartadas += 1
                continue
            propuestas.append(propuesta)
        return propuestas

    def solicitar_dialogo(self, peticion: PeticionDialogo) -> bool:
        """Pide una réplica sin bloquear. `False` si no cabe o está cerrada.

        Comparte el presupuesto en vuelo con decisiones, narraciones y
        propuestas: si no hay hueco, el intercambio se queda en un turno y el
        motor no inventa la respuesta por su cuenta.
        """
        if self._cerrada:
            return False
        if self.sincrona:
            self._dialogos_sincronos.append(self._resolver_dialogo(peticion))
            return True

        self._arrancar()
        with self._cerrojo:
            if self._en_vuelo >= self.max_en_vuelo:
                return False
            self._en_vuelo += 1
        try:
            self._peticiones.put_nowait(peticion)
        except queue.Full:  # el contador y la cola discrepan: no se acepta
            with self._cerrojo:
                self._en_vuelo -= 1
            return False
        return True

    def drenar_dialogos(self) -> list[TextoDialogo]:
        """Réplicas ya resueltas, sin bloquear; ninguna caduca.

        A diferencia de decisiones y propuestas, una réplica no actúa sobre el
        mundo: completa un turno 1 que el diario ya anotó, así que una
        inferencia lenta no puede borrar lo que se dijo.
        """
        if self.sincrona:
            pendientes, self._dialogos_sincronos = self._dialogos_sincronos, []
        else:
            pendientes = []
            while True:
                try:
                    pendientes.append(self._dialogos.get_nowait())
                except queue.Empty:
                    break
        return sorted(pendientes, key=lambda item: (item.tick, item.id))

    def solicitar_relato(self, peticion: PeticionRelato) -> bool:
        """Pide el relato de un nodo simbólico sin bloquear (E3).

        Comparte el presupuesto en vuelo con el resto de canales: si no hay
        hueco, el nodo se queda con la descripción del árbol y el motor no
        escribe el mito por su cuenta.
        """
        if self._cerrada:
            return False
        if self.sincrona:
            self._relatos_sincronos.append(self._resolver_relato(peticion))
            return True

        self._arrancar()
        with self._cerrojo:
            if self._en_vuelo >= self.max_en_vuelo:
                return False
            self._en_vuelo += 1
        try:
            self._peticiones.put_nowait(peticion)
        except queue.Full:  # el contador y la cola discrepan: no se acepta
            with self._cerrojo:
                self._en_vuelo -= 1
            return False
        return True

    def drenar_relatos(self) -> list[TextoRelato]:
        """Relatos ya resueltos, sin bloquear; ninguno caduca.

        Un relato no actúa sobre el mundo: describe un nodo que ya nació, así
        que una inferencia lenta no lo invalida.
        """
        if self.sincrona:
            pendientes, self._relatos_sincronos = self._relatos_sincronos, []
        else:
            pendientes = []
            while True:
                try:
                    pendientes.append(self._relatos.get_nowait())
                except queue.Empty:
                    break
        return sorted(pendientes, key=lambda item: (item.tick, item.id))

    def solicitar_era(self, peticion: PeticionEra) -> bool:
        """Pide el resumen de la era sin bloquear (auditoría F3).

        Comparte el presupuesto en vuelo con el resto de canales: si no hay
        hueco, esa era se queda sin frase y el motor no la escribe por su cuenta.
        """
        if self._cerrada:
            return False
        if self.sincrona:
            self._eras_sincronas.append(self._resolver_era(peticion))
            return True

        self._arrancar()
        with self._cerrojo:
            if self._en_vuelo >= self.max_en_vuelo:
                return False
            self._en_vuelo += 1
        try:
            self._peticiones.put_nowait(peticion)
        except queue.Full:  # el contador y la cola discrepan: no se acepta
            with self._cerrojo:
                self._en_vuelo -= 1
            return False
        return True

    def drenar_eras(self) -> list[TextoEra]:
        """Eras ya resueltas, sin bloquear; ninguna caduca.

        Una era describe lo que ya pasó: una inferencia lenta no la invalida.
        """
        if self.sincrona:
            pendientes, self._eras_sincronas = self._eras_sincronas, []
        else:
            pendientes = []
            while True:
                try:
                    pendientes.append(self._eras.get_nowait())
                except queue.Empty:
                    break
        return sorted(pendientes, key=lambda item: (item.tick, item.id))

    def registrar_aplicada(self) -> None:
        """El bucle aplicó la decisión; solo la cola lleva la cuenta."""
        with self._cerrojo:
            self._aplicadas += 1

    @property
    def latencia_ms_media(self) -> float:
        """Media de las inferencias de decisión resueltas, en milisegundos.

        Con `backend_stub` mide el tiempo real del stub (prácticamente 0): solo
        un backend HTTP da una latencia representativa del modelo.
        """
        with self._cerrojo:
            if not self._resueltas:
                return 0.0
            return round(self._latencia_ms_total / self._resueltas, 1)

    @property
    def latencia_ms(self) -> dict[str, float | int | None]:
        """Latencia por decisión resuelta, en milisegundos (muestra acotada).

        `primera` es el cold start: la primera inferencia de decisión resuelta,
        que incluye la carga del modelo en el servicio. Las claves
        `*_sin_primera` repiten los estadísticos sin ella, porque una sola
        petición fría no representa el ritmo de la partida. p95 por
        interpolación lineal sobre la lista ordenada (`_percentil`). Con n=0
        las claves numéricas son `None`: un hueco, no un 0.0 disfrazado.
        """
        with self._cerrojo:
            muestras = list(self._muestras_ms)
        if not muestras:
            return {
                "n": 0,
                "primera": None,
                "min": None,
                "mediana": None,
                "p95": None,
                "max": None,
                "media": None,
                "n_sin_primera": 0,
                "mediana_sin_primera": None,
                "p95_sin_primera": None,
                "media_sin_primera": None,
            }
        primera, resto = muestras[0], muestras[1:]
        resultado: dict[str, float | int | None] = {
            "n": len(muestras),
            "primera": round(primera, 1),
            "min": round(min(muestras), 1),
            "mediana": round(_percentil(muestras, 0.5), 1),
            "p95": round(_percentil(muestras, 0.95), 1),
            "max": round(max(muestras), 1),
            "media": round(sum(muestras) / len(muestras), 1),
            "n_sin_primera": len(resto),
        }
        if resto:
            resultado["mediana_sin_primera"] = round(_percentil(resto, 0.5), 1)
            resultado["p95_sin_primera"] = round(_percentil(resto, 0.95), 1)
            resultado["media_sin_primera"] = round(sum(resto) / len(resto), 1)
        else:
            resultado["mediana_sin_primera"] = None
            resultado["p95_sin_primera"] = None
            resultado["media_sin_primera"] = None
        return resultado

    @property
    def estadisticas(self) -> dict[str, int]:
        """Enviadas, aplicadas, descartadas, fallos y en vuelo (0 tras `cerrar`)."""
        with self._cerrojo:
            return {
                "enviadas": self._enviadas,
                "aplicadas": self._aplicadas,
                "descartadas": self._descartadas,
                "fallos": self._fallos,
                "corregidas": self._corregidas,
                "en_vuelo": self._en_vuelo,
            }

    def cerrar(self) -> bool:
        """Para el hilo y lo une. Idempotente. True si no queda hilo vivo.

        Deja de aceptar, vacía las peticiones que aún no habían empezado
        (cuentan como descartadas), pone el centinela al final y espera a que
        el worker salga. El peor caso es una inferencia por cada petición ya
        aceptada: `en_vuelo * (timeout + 1)`, no el de la cola entera. Si el
        transporte se pasa de ese plazo, el hilo es daemon: se devuelve `False`
        para que el llamante pueda avisar, pero `en_vuelo` queda a 0 porque esa
        petición ya no se va a aplicar.
        """
        with self._cerrojo:
            if self._cerrada:
                self._descartar_textos()
                self._descartar_propuestas()
                self._descartar_dialogos()
                self._descartar_relatos()
                self._descartar_eras()
                return self._hilo is None or not self._hilo.is_alive()
            self._cerrada = True

        hilo = self._hilo
        if hilo is None:  # modo síncrono o cola nunca usada
            self._descartar_resultados()
            self._descartar_en_vuelo()
            self._descartar_textos()
            self._descartar_propuestas()
            self._descartar_dialogos()
            self._descartar_relatos()
            self._descartar_eras()
            return True

        # Lo aceptado y no empezado no se va a inferir: se descarta sin gastar
        # una llamada al cliente. Así el cierre espera como mucho *una* cola de
        # inferencias, no toda la cola de peticiones.
        while True:
            try:
                self._peticiones.get_nowait()
            except queue.Empty:
                break
            with self._cerrojo:
                self._en_vuelo = max(0, self._en_vuelo - 1)
                self._descartadas += 1

        # No debería llenarse: la cola se vació justo antes.
        with contextlib.suppress(queue.Full):
            self._peticiones.put(None, timeout=self.cliente.timeout + 1.0)
        plazo = time.perf_counter() + self._en_vuelo * (self.cliente.timeout + 1.0) + 1.0
        while hilo.is_alive() and time.perf_counter() < plazo:
            hilo.join(timeout=0.05)

        self._descartar_resultados()
        self._descartar_en_vuelo()
        self._descartar_textos()
        self._descartar_propuestas()
        self._descartar_dialogos()
        self._descartar_relatos()
        self._descartar_eras()
        return not hilo.is_alive()

    def _descartar_resultados(self) -> None:
        """Vacía la cola de resultados: un error es fallo, una decisión descarte."""
        while True:
            try:
                respuesta = self._resultados.get_nowait()
            except queue.Empty:
                break
            with self._cerrojo:
                if respuesta.decision is None:
                    self._fallos += 1
                else:
                    self._descartadas += 1
        # En modo síncrono las respuestas esperan en una lista, no en la cola.
        pendientes, self._sincronas = self._sincronas, []
        with self._cerrojo:
            for respuesta in pendientes:
                if respuesta.decision is None:
                    self._fallos += 1
                else:
                    self._descartadas += 1

    def _descartar_en_vuelo(self) -> None:
        """Lo aceptado que no llegó a respuesta también es un descarte."""
        with self._cerrojo:
            self._descartadas += self._en_vuelo
            self._en_vuelo = 0

    def _arrancar(self) -> None:
        """Arranca el hilo en la primera petición: sin peticiones, sin hilo."""
        with self._cerrojo:
            if self._hilo is not None:
                return
            self._hilo = threading.Thread(target=self._bucle, name=NOMBRE_HILO, daemon=True)
            self._hilo.start()

    def _bucle(self) -> None:
        while True:
            trabajo = self._peticiones.get()
            if trabajo is None:
                return
            if isinstance(trabajo, PeticionNarracion):
                try:
                    texto = self._resolver_narracion(trabajo)
                except Exception:  # el worker no puede morir: dejaría cola sin consumidor
                    texto = TextoNarrado(trabajo.entrada, "")
                self._guardar_texto(texto)
                with self._cerrojo:
                    # `cerrar` puede haber puesto el contador a 0 mientras tanto.
                    self._en_vuelo = max(0, self._en_vuelo - 1)
                continue
            if isinstance(trabajo, PeticionNodo):
                try:
                    propuesta = self._resolver_propuesta(trabajo)
                except Exception as exc:  # el worker no puede morir
                    propuesta = PropuestaNodo(
                        id=trabajo.id,
                        individuo_id=trabajo.individuo_id,
                        tick=trabajo.tick,
                        propuesta=None,
                        error=f"excepción: {exc}",
                    )
                self._guardar_propuesta(propuesta)
                with self._cerrojo:
                    self._en_vuelo = max(0, self._en_vuelo - 1)
                continue
            if isinstance(trabajo, PeticionDialogo):
                try:
                    dialogo = self._resolver_dialogo(trabajo)
                except Exception:  # el worker no puede morir: se queda en un turno
                    dialogo = TextoDialogo(
                        id=trabajo.id,
                        hablante_id=trabajo.hablante_id,
                        oyente_id=trabajo.oyente_id,
                        entrada=trabajo.entrada,
                        tick=trabajo.tick,
                        nivel=trabajo.nivel,
                        texto="",
                    )
                self._guardar_dialogo(dialogo)
                with self._cerrojo:
                    self._en_vuelo = max(0, self._en_vuelo - 1)
                continue
            if isinstance(trabajo, PeticionRelato):
                try:
                    relato = self._resolver_relato(trabajo)
                except Exception:  # el worker no puede morir: el nodo se queda igual
                    relato = TextoRelato(
                        id=trabajo.id,
                        individuo_id=trabajo.individuo_id,
                        nodo_id=trabajo.nodo_id,
                        tick=trabajo.tick,
                        texto="",
                    )
                self._guardar_relato(relato)
                with self._cerrojo:
                    self._en_vuelo = max(0, self._en_vuelo - 1)
                continue
            if isinstance(trabajo, PeticionEra):
                try:
                    era = self._resolver_era(trabajo)
                except Exception:  # el worker no puede morir: la era se queda igual
                    era = TextoEra(id=trabajo.id, tick=trabajo.tick, texto="")
                self._guardar_era(era)
                with self._cerrojo:
                    self._en_vuelo = max(0, self._en_vuelo - 1)
                continue
            peticion = trabajo
            try:
                respuesta = self._resolver(peticion)
            except Exception as exc:  # el worker no puede morir: dejaría cola sin consumidor
                respuesta = Respuesta(
                    id=peticion.id,
                    individuo_id=peticion.individuo_id,
                    decision=None,
                    error=f"excepción: {exc}",
                    tick=peticion.tick,
                )
            try:
                self._resultados.put_nowait(respuesta)
            except queue.Full:  # no debería: `drenar` corre cada tick
                with self._cerrojo:
                    self._fallos += 1
            with self._cerrojo:
                # `cerrar` puede haber puesto el contador a 0 mientras esta
                # inferencia seguía viva: nunca se baja de cero.
                self._en_vuelo = max(0, self._en_vuelo - 1)

    def _resolver(self, peticion: Peticion) -> Respuesta:
        inicio = time.perf_counter()
        eleccion = decidir_con_candidatas(self.cliente, peticion.contexto, peticion.candidatas)
        with self._cerrojo:
            latencia_ms = (time.perf_counter() - inicio) * 1000
            self._latencia_ms_total += latencia_ms
            self._resueltas += 1
            self._muestras_ms.append(latencia_ms)
            if len(self._muestras_ms) > MUESTRAS_LATENCIA_MAX:
                del self._muestras_ms[0]
        return Respuesta(
            id=peticion.id,
            individuo_id=peticion.individuo_id,
            decision=eleccion.decision,
            error=None if eleccion.decision is not None else (eleccion.motivo or "sin decision"),
            tick=peticion.tick,
            corregida=eleccion.corregida,
        )

    def _resolver_narracion(self, peticion: PeticionNarracion) -> TextoNarrado:
        resultado = self.cliente.narrar(peticion.hito, peticion.contexto)
        return TextoNarrado(peticion.entrada, resultado.texto)

    def _resolver_propuesta(self, peticion: PeticionNodo) -> PropuestaNodo:
        resultado = self.cliente.proponer(peticion.contexto)
        return PropuestaNodo(
            id=peticion.id,
            individuo_id=peticion.individuo_id,
            tick=peticion.tick,
            propuesta=resultado.propuesta,
            error=None
            if resultado.propuesta is not None
            else (resultado.motivo or "sin propuesta"),
        )

    def _resolver_dialogo(self, peticion: PeticionDialogo) -> TextoDialogo:
        resultado = self.cliente.conversar(
            peticion.hablante_id,
            peticion.oyente_id,
            peticion.nivel,
            peticion.previo,
            peticion.contexto,
        )
        return TextoDialogo(
            id=peticion.id,
            hablante_id=peticion.hablante_id,
            oyente_id=peticion.oyente_id,
            entrada=peticion.entrada,
            tick=peticion.tick,
            nivel=peticion.nivel,
            texto=resultado.texto,
        )

    def _resolver_relato(self, peticion: PeticionRelato) -> TextoRelato:
        resultado = self.cliente.relatar(peticion.contexto)
        return TextoRelato(
            id=peticion.id,
            individuo_id=peticion.individuo_id,
            nodo_id=peticion.nodo_id,
            tick=peticion.tick,
            texto=resultado.texto,
        )

    def _guardar_texto(self, texto: TextoNarrado) -> None:
        """Deposita la frase; si no cabe, el diario conserva el hito sin narrar."""
        with contextlib.suppress(queue.Full):
            self._textos.put_nowait(texto)

    def _guardar_propuesta(self, propuesta: PropuestaNodo) -> None:
        """Deposita la propuesta; si no cabe, el motor no inventa nada."""
        with contextlib.suppress(queue.Full):
            self._propuestas.put_nowait(propuesta)

    def _guardar_dialogo(self, dialogo: TextoDialogo) -> None:
        """Deposita la réplica; si no cabe, el intercambio se queda en un turno."""
        with contextlib.suppress(queue.Full):
            self._dialogos.put_nowait(dialogo)

    def _guardar_relato(self, relato: TextoRelato) -> None:
        """Deposita el relato; si no cabe, el nodo se queda con su descripción."""
        with contextlib.suppress(queue.Full):
            self._relatos.put_nowait(relato)

    def _resolver_era(self, peticion: PeticionEra) -> TextoEra:
        resultado = self.cliente.resumir_era(peticion.contexto)
        return TextoEra(id=peticion.id, tick=peticion.tick, texto=resultado.texto)

    def _guardar_era(self, era: TextoEra) -> None:
        """Deposita la era; si no cabe, la tribu se queda sin esa frase."""
        with contextlib.suppress(queue.Full):
            self._eras.put_nowait(era)

    def _descartar_textos(self) -> None:
        """Vacía lo narrado y no leído: al cerrar nadie va a aplicarlo."""
        while True:
            try:
                self._textos.get_nowait()
            except queue.Empty:
                break
        self._textos_sincronos = []

    def _descartar_propuestas(self) -> None:
        """Vacía las propuestas y no leídas: al cerrar nadie va a aplicarlas."""
        while True:
            try:
                self._propuestas.get_nowait()
            except queue.Empty:
                break
        self._propuestas_sincronas = []

    def _descartar_dialogos(self) -> None:
        """Vacía las réplicas y no leídas: al cerrar nadie va a aplicarlas."""
        while True:
            try:
                self._dialogos.get_nowait()
            except queue.Empty:
                break
        self._dialogos_sincronos = []

    def _descartar_relatos(self) -> None:
        """Vacía los relatos y no leídos: al cerrar nadie va a escribirlos."""
        while True:
            try:
                self._relatos.get_nowait()
            except queue.Empty:
                break
        self._relatos_sincronos = []

    def _descartar_eras(self) -> None:
        """Vacía las eras y no leídas: al cerrar nadie va a aplicarlas."""
        while True:
            try:
                self._eras.get_nowait()
            except queue.Empty:
                break
        self._eras_sincronas = []
