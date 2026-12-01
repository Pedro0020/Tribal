"""
Cliente HTTP de Ollama para la capa LLM.

Habla con `127.0.0.1:11434/api/chat` usando `model: tribal-llm`, el esquema
JSON de `esquema.py` en el campo `format`, temperatura baja y timeout corto.
El transporte se inyecta para que los tests no abran red: `backend_falso`
devuelve respuestas en cola de forma determinista.

Ningún fallo sube al bucle: una conexión rechazada o un timeout se convierten
en `degradado` y un JSON inválido en `error`. El motor sigue por instinto.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from tribal.llm.esquema import (
    EJEMPLOS,
    ESQUEMA_DIALOGO,
    ESQUEMA_ERA,
    ESQUEMA_NARRACION,
    ESQUEMA_PROPUESTA,
    ESQUEMA_RELATO,
    Decision,
    ErrorValidacion,
    construir_prompt,
    construir_prompt_dialogo,
    construir_prompt_era,
    construir_prompt_narracion,
    construir_prompt_propuesta,
    construir_prompt_relato,
    esquema_para,
    validar,
)
from tribal.llm.http import Transporte, transporte_http

ENDPOINT_POR_DEFECTO = "http://127.0.0.1:11434"
MODELO_POR_DEFECTO = "tribal-llm"
#: Timeout corto: si no llega, el individuo sigue por instinto (stack §8).
TIMEOUT_POR_DEFECTO = 3.0
#: Timeout del precalentado. Medido el 2026-12-01 (GPU, `size_vram` 3,67 GB):
#: la primera inferencia tras descargar el modelo cuesta 2,8-3,7 s, por encima
#: del timeout de decisión, así que el calentamiento necesita su propio plazo.
#: 10 s deja ~3x de margen y se paga una vez, antes de que exista bucle.
TIMEOUT_PRECALENTADO = 10.0
TEMPERATURA = 0.3
#: Tokens por decisión, sobre JSON incluido. Una elección + razón + diálogo.
#: Medido contra `tribal-llm` (stack §8): una decisión llega a 51 tokens y el
#: relato a 112 (máximos de una muestra pequeña, con `persona` y `memoria`
#: completas), así que 64 deja ≥ 13 de margen. Con 32 el JSON se corta a media
#: cadena (`done_reason: length`) y el cliente devuelve `error`.
MAX_TOKENS = 64

#: Frases del stub, elegidas por hash del prompt: mismas peticiones, mismas frases.
FRASES_STUB: tuple[str, ...] = (
    "el humo subió y nadie volvió a mirar atrás",
    "la presa cayó entre varios y la carne alcanzó para todos",
    "la primera palabra quedó dicha y el silencio ya no fue igual",
    "el gesto se repitió sin que nadie lo mandara",
    "el viejo se fue y su memoria se quedó en los suyos",
    "el grupo reconoció en sí mismo lo que antes solo hacía",
)

Estado = Literal["ok", "degradado", "error"]


@dataclass(frozen=True, slots=True)
class Resultado:
    """Lo que devuelve `decidir`: una decisión o el motivo por el que no la hay."""

    estado: Estado
    decision: Decision | None = None
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class ResultadoNarracion:
    """Lo que devuelve `narrar`: la frase o el motivo por el que no la hay."""

    estado: Estado
    texto: str = ""
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class ResultadoPropuesta:
    """Lo que devuelve `proponer`: el JSON crudo que el motor validará."""

    estado: Estado
    propuesta: dict[str, Any] | None = None
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class ResultadoDialogo:
    """Lo que devuelve `conversar`: la réplica o el motivo por el que no la hay."""

    estado: Estado
    texto: str = ""
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class ResultadoRelato:
    """Lo que devuelve `relatar`: el relato del nodo o por qué no lo hay."""

    estado: Estado
    texto: str = ""
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class ResultadoEra:
    """Lo que devuelve `resumir_era`: la frase de la era o por qué no la hay."""

    estado: Estado
    texto: str = ""
    motivo: str | None = None


@dataclass(frozen=True, slots=True)
class Servicio:
    """Estado del servicio para `llm selfcheck`."""

    disponible: bool
    latencia_ms: float | None = None
    error: str | None = None
    #: `None` si no se pudo preguntar; `False` si el servicio responde pero el
    #: modelo no aparece en `/api/tags`.
    modelo_presente: bool | None = None


@dataclass(frozen=True, slots=True)
class Calentamiento:
    """Lo que devuelve `precalentar`: si el modelo quedó cargado y cuánto costó."""

    ok: bool
    latencia_ms: float | None = None
    motivo: str | None = None


class ClienteLLM:
    """Cliente síncrono de Ollama con transporte inyectable."""

    def __init__(
        self,
        endpoint: str = ENDPOINT_POR_DEFECTO,
        modelo: str = MODELO_POR_DEFECTO,
        timeout: float = TIMEOUT_POR_DEFECTO,
        *,
        transporte: Transporte | None = None,
        ejemplos: Sequence[Mapping[str, Any]] | None = None,
        enum: bool = True,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.modelo = modelo
        self.timeout = timeout
        #: Brazo de comparación del benchmark: con `enum=False` el `format`
        #: conserva el contrato pero no restringe `accion` a las candidatas.
        self.enum = enum
        self._transporte = transporte or transporte_http
        self._ejemplos: Sequence[Mapping[str, Any]] = (
            EJEMPLOS if ejemplos is None else tuple(ejemplos)
        )

    @property
    def ejemplos(self) -> Sequence[Mapping[str, Any]]:
        """Few-shot del prompt; un cliente con `ejemplos=` los cambia."""
        return self._ejemplos

    def disponible(self) -> Servicio:
        """GET `/api/tags`: ¿está Ollama levantado y el modelo instalado? Nunca lanza."""
        inicio = time.perf_counter()
        try:
            estado, bruto = self._transporte("GET", f"{self.endpoint}/api/tags", None, self.timeout)
        except Exception as exc:  # servicio caído, DNS, timeout: no es excepción del bucle
            return Servicio(False, error=f"servicio caído: {exc}")
        latencia = round((time.perf_counter() - inicio) * 1000, 1)
        if estado != 200:
            return Servicio(False, latencia, f"http {estado}")
        return Servicio(True, latencia, modelo_presente=_modelo_en_tags(bruto, self.modelo))

    def precalentar(self) -> Calentamiento:
        """Carga el modelo con una inferencia trivial antes del primer tick.

        Sin esto, la primera decisión paga la carga del modelo (2,8-3,7 s
        medidos el 2026-12-01 en GPU) con el timeout de decisión (3 s): las dos
        primeras peticiones se degradan y se pierden. Con el modelo ya cargado,
        la primera decisión real llega en ~1 s, dentro de la ventana de validez.
        Nunca lanza: si el servicio no está, el motor sigue por instinto.
        """
        cuerpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": [{"role": "user", "content": "ok"}],
            "stream": False,
            "options": {"num_predict": 1, "temperature": 0.0},
        }
        inicio = time.perf_counter()
        try:
            estado, _bruto = self._transporte(
                "POST", f"{self.endpoint}/api/chat", cuerpo, TIMEOUT_PRECALENTADO
            )
        except Exception as exc:  # servicio caído o carga que no cabe: no es del bucle
            return Calentamiento(False, motivo=f"transporte: {exc}")
        latencia = round((time.perf_counter() - inicio) * 1000, 1)
        if estado != 200:
            return Calentamiento(False, latencia, f"http {estado}")
        return Calentamiento(True, latencia)

    def decidir(
        self,
        contexto: Mapping[str, Any] | str,
        candidatas: Sequence[str],
    ) -> Resultado:
        """Pide una elección entre `candidatas`; nunca lanza.

        El `format` lleva el `enum` restringido a las candidatas de esta
        petición, como en `decision.decidir_con_candidatas`. Es una guía del
        decodificador, no una garantía: Ollama puede ignorarla o no implementar
        todos los campos, así que el enum se vuelve a comprobar aquí y la
        viabilidad (`huir` sin amenaza, `beber` sin agua…) la valida el motor.
        """
        candidatas = tuple(candidatas)
        if not candidatas:
            return Resultado("error", motivo="sin acciones candidatas")

        cuerpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": construir_prompt(contexto, candidatas, self._ejemplos),
            "format": esquema_para(candidatas, enum=self.enum),
            "stream": False,
            "options": {"temperature": TEMPERATURA, "num_predict": MAX_TOKENS},
        }
        resultado = self.intercambiar(cuerpo)
        if resultado.estado != "ok" or resultado.decision is None:
            return resultado
        if resultado.decision.accion not in candidatas:
            return Resultado(
                "error", motivo=f"accion fuera de candidatas: {resultado.decision.accion}"
            )
        return resultado

    def narrar(self, hito: str, contexto: Mapping[str, Any] | str) -> ResultadoNarracion:
        """Pide una frase sobre `hito`; nunca lanza, como `decidir`.

        Sin servicio, HTTP no 200 o JSON inválido devuelve texto vacío: el hito
        ya está en el diario y la falta de frase no es un fallo del motor.
        """
        cuerpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": construir_prompt_narracion(hito, contexto),
            "format": ESQUEMA_NARRACION,
            "stream": False,
            "options": {"temperature": TEMPERATURA, "num_predict": MAX_TOKENS},
        }
        try:
            estado, bruto = self._transporte(
                "POST", f"{self.endpoint}/api/chat", cuerpo, self.timeout
            )
        except Exception as exc:  # conexión rechazada, timeout, transporte roto
            return ResultadoNarracion("degradado", motivo=f"transporte: {exc}")

        if estado != 200:
            return ResultadoNarracion("degradado", motivo=f"http {estado}")

        texto = _texto_de(bruto)
        if isinstance(texto, ErrorValidacion):
            return ResultadoNarracion("error", motivo=texto.motivo)
        return ResultadoNarracion("ok", texto=texto)

    def conversar(
        self,
        hablante: int,
        oyente: int,
        nivel: int,
        previo: str,
        contexto: Mapping[str, Any] | str,
    ) -> ResultadoDialogo:
        """Pide la réplica de un diálogo; nunca lanza, como `narrar`.

        El registro viaja en el prompt, pero el texto se devuelve crudo: quien
        lo recorta al nivel del grafo es el motor, con
        `tribal.culture.lenguaje.formatear`.
        """
        cuerpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": construir_prompt_dialogo(hablante, oyente, nivel, previo, contexto),
            "format": ESQUEMA_DIALOGO,
            "stream": False,
            "options": {"temperature": TEMPERATURA, "num_predict": MAX_TOKENS},
        }
        try:
            estado, bruto = self._transporte(
                "POST", f"{self.endpoint}/api/chat", cuerpo, self.timeout
            )
        except Exception as exc:  # conexión rechazada, timeout, transporte roto
            return ResultadoDialogo("degradado", motivo=f"transporte: {exc}")

        if estado != 200:
            return ResultadoDialogo("degradado", motivo=f"http {estado}")

        texto = _texto_de(bruto)
        if isinstance(texto, ErrorValidacion):
            return ResultadoDialogo("error", motivo=texto.motivo)
        return ResultadoDialogo("ok", texto=texto)

    def relatar(self, contexto: Mapping[str, Any] | str) -> ResultadoRelato:
        """Pide el relato de un nodo simbólico; nunca lanza, como `narrar`.

        El texto es del modelo (E3); que el nodo sea simbólico, que no tenga ya
        relato y que el texto quepa lo valida `tribal.culture.relato` al
        aplicarlo. Aquí solo se desenvuelve el sobre.
        """
        cuerpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": construir_prompt_relato(contexto),
            "format": ESQUEMA_RELATO,
            "stream": False,
            "options": {"temperature": TEMPERATURA, "num_predict": MAX_TOKENS * 2},
        }
        try:
            estado, bruto = self._transporte(
                "POST", f"{self.endpoint}/api/chat", cuerpo, self.timeout
            )
        except Exception as exc:  # conexión rechazada, timeout, transporte roto
            return ResultadoRelato("degradado", motivo=f"transporte: {exc}")

        if estado != 200:
            return ResultadoRelato("degradado", motivo=f"http {estado}")

        texto = _texto_de(bruto)
        if isinstance(texto, ErrorValidacion):
            return ResultadoRelato("error", motivo=texto.motivo)
        return ResultadoRelato("ok", texto=texto)

    def resumir_era(self, contexto: Mapping[str, Any] | str) -> ResultadoEra:
        """Pide la frase de la era; nunca lanza, como `narrar` y `relatar`.

        La era es un resumen de lo que ya pasó: que el texto no esté vacío y
        quepa lo valida `tribal.culture.era` al aplicarlo. Aquí solo se
        desenvuelve el sobre.
        """
        cuerpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": construir_prompt_era(contexto),
            "format": ESQUEMA_ERA,
            "stream": False,
            "options": {"temperature": TEMPERATURA, "num_predict": MAX_TOKENS * 2},
        }
        try:
            estado, bruto = self._transporte(
                "POST", f"{self.endpoint}/api/chat", cuerpo, self.timeout
            )
        except Exception as exc:  # conexión rechazada, timeout, transporte roto
            return ResultadoEra("degradado", motivo=f"transporte: {exc}")

        if estado != 200:
            return ResultadoEra("degradado", motivo=f"http {estado}")

        texto = _texto_de(bruto, campo="era")
        if isinstance(texto, ErrorValidacion):
            return ResultadoEra("error", motivo=texto.motivo)
        return ResultadoEra("ok", texto=texto)

    def proponer(self, contexto: Mapping[str, Any] | str) -> ResultadoPropuesta:
        """Pide una combinación nueva; nunca lanza, como `decidir` y `narrar`.

        Aquí solo se comprueba que la respuesta sea un objeto JSON. La
        plausibilidad la decide `tribal.culture.propuestas` con el grafo del
        tick: el cliente no conoce el catálogo ni puede ampliarlo.
        """
        cuerpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": construir_prompt_propuesta(contexto),
            "format": ESQUEMA_PROPUESTA,
            "stream": False,
            "options": {"temperature": TEMPERATURA, "num_predict": MAX_TOKENS * 2},
        }
        try:
            estado, bruto = self._transporte(
                "POST", f"{self.endpoint}/api/chat", cuerpo, self.timeout
            )
        except Exception as exc:  # conexión rechazada, timeout, transporte roto
            return ResultadoPropuesta("degradado", motivo=f"transporte: {exc}")

        if estado != 200:
            return ResultadoPropuesta("degradado", motivo=f"http {estado}")

        datos = _mensaje_json(bruto)
        if isinstance(datos, ErrorValidacion):
            return ResultadoPropuesta("error", motivo=datos.motivo)
        if not isinstance(datos, Mapping):
            return ResultadoPropuesta("error", motivo="la propuesta no es un objeto JSON")
        return ResultadoPropuesta("ok", propuesta=dict(datos))

    def intercambiar(self, cuerpo: Mapping[str, Any]) -> Resultado:
        """POST `/api/chat` con un cuerpo ya construido; nunca lanza.

        El esquema y el prompt los decide quien llama (`decision.py` o
        `decidir`), que restringe el `enum` a las candidatas de este estado.
        Aquí solo se desenvuelve el sobre y se valida el JSON contra el
        vocabulario.
        """
        try:
            estado, bruto = self._transporte(
                "POST", f"{self.endpoint}/api/chat", dict(cuerpo), self.timeout
            )
        except Exception as exc:  # conexión rechazada, timeout, transporte roto
            return Resultado("degradado", motivo=f"transporte: {exc}")

        if estado != 200:
            return Resultado("degradado", motivo=f"http {estado}")

        valido = _contenido(bruto)
        if isinstance(valido, ErrorValidacion):
            return Resultado("error", motivo=valido.motivo)
        return Resultado("ok", decision=valido)


def _modelo_en_tags(bruto: bytes, modelo: str) -> bool:
    """¿Aparece `modelo` en la lista de `/api/tags`? Un cuerpo roto es `False`."""
    try:
        datos = json.loads(bruto)
    except (TypeError, ValueError):
        return False
    if not isinstance(datos, Mapping):
        return False
    modelos = datos.get("models")
    if not isinstance(modelos, list):
        return False
    buscado = modelo.split(":", 1)[0]
    for item in modelos:
        if not isinstance(item, Mapping):
            continue
        nombre = item.get("name") or item.get("model")
        if isinstance(nombre, str) and nombre.split(":", 1)[0] == buscado:
            return True
    return False


def backend_stub() -> Transporte:
    """Transporte de mentira para `--llm stub`: responde por contenido.

    Elige una de las candidatas del prompt con un hash estable (SHA-256, no
    `hash()`, que cambia entre procesos) del propio prompt y devuelve un JSON
    válido del esquema. Misma petición → misma respuesta, en cualquier proceso:
    es lo que hace reproducible `run --llm stub --llm-sincrono`.
    """

    def transporte(
        metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if metodo != "POST" or cuerpo is None:
            return 200, b'{"models": []}'
        prompt = _prompt_del_cuerpo(cuerpo)
        digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        if _campo_de(cuerpo) == "era":
            # La era del stub también es de guion: una frase de la lista, la que
            # señala el hash del prompt.
            frase = FRASES_STUB[int(digest, 16) % len(FRASES_STUB)]
            sobre_era = {"message": {"role": "assistant", "content": json.dumps({"era": frase})}}
            return 200, json.dumps(sobre_era).encode("utf-8")
        if _es_narracion(cuerpo):
            frase = FRASES_STUB[int(digest, 16) % len(FRASES_STUB)]
            sobre_texto = {
                "message": {"role": "assistant", "content": json.dumps({"texto": frase})}
            }
            return 200, json.dumps(sobre_texto).encode("utf-8")
        candidatas = _candidatas_del_prompt(prompt)
        if not candidatas:
            return 500, b'{"error": "sin candidatas"}'
        elegida = candidatas[int(digest, 16) % len(candidatas)]
        contenido = {
            "accion": elegida,
            "objetivo": "",
            "razon": "stub: la candidata que el hash señala",
            "dialogo": "",
        }
        sobre = {"message": {"role": "assistant", "content": json.dumps(contenido)}}
        return 200, json.dumps(sobre).encode("utf-8")

    return transporte


def _es_narracion(cuerpo: Mapping[str, Any]) -> bool:
    """El `format` distingue la petición del cronista de la de decisión."""
    return _campo_de(cuerpo) == "texto"


def _campo_de(cuerpo: Mapping[str, Any]) -> str:
    """Campo de texto del `format`: `texto` (narración, diálogo, relato) o `era`."""
    formato = cuerpo.get("format")
    if not isinstance(formato, Mapping):
        return ""
    propiedades = formato.get("properties")
    if not isinstance(propiedades, Mapping):
        return ""
    for campo in ("era", "texto"):
        if campo in propiedades:
            return campo
    return ""


def _prompt_del_cuerpo(cuerpo: Mapping[str, Any]) -> str:
    """El último mensaje de usuario del prompt, o cadena vacía."""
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


def _candidatas_del_prompt(prompt: str) -> tuple[str, ...]:
    """Extrae las candidatas de la línea que escribe `esquema.construir_prompt`."""
    for linea in prompt.splitlines():
        if linea.startswith("Acciones candidatas:"):
            return tuple(
                parte.strip() for parte in linea.split(":", 1)[1].split(",") if parte.strip()
            )
    return ()


def backend_falso(respuestas: Iterable[Any]) -> Transporte:
    """Transporte determinista para tests: consume `respuestas` en orden.

    Cada elemento puede ser un cuerpo JSON (dict/list/str), una tupla
    `(estado, cuerpo)` o una excepción que el cliente debe degradar.
    """
    cola = list(respuestas)

    def transporte(
        _metodo: str,
        _url: str,
        _cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        if not cola:
            raise AssertionError("backend_falso: no quedan respuestas")
        respuesta = cola.pop(0)
        if isinstance(respuesta, Exception):
            raise respuesta
        if isinstance(respuesta, tuple) and len(respuesta) == 2:
            estado, bruto = respuesta
            return int(estado), _bytes(bruto)
        return 200, _bytes(respuesta)

    return transporte


def _bytes(respuesta: Any) -> bytes:
    if isinstance(respuesta, bytes):
        return respuesta
    if isinstance(respuesta, str):
        return respuesta.encode("utf-8")
    return json.dumps(respuesta).encode("utf-8")


def _contenido(bruto: bytes) -> Decision | ErrorValidacion:
    """Desenvuelve el sobre de `/api/chat` y valida el JSON del mensaje."""
    datos = _mensaje_json(bruto)
    if isinstance(datos, ErrorValidacion):
        return datos
    return validar(datos)


def _texto_de(bruto: bytes, *, campo: str = "texto") -> str | ErrorValidacion:
    """Igual que `_contenido`, para la respuesta del cronista: solo un texto."""
    datos = _mensaje_json(bruto)
    if isinstance(datos, ErrorValidacion):
        return datos
    if not isinstance(datos, Mapping):
        return ErrorValidacion("la respuesta no es un objeto JSON")
    texto = datos.get(campo)
    if not isinstance(texto, str):
        return ErrorValidacion(f"falta {campo!r} o no es texto")
    return texto


def _mensaje_json(bruto: bytes) -> Any | ErrorValidacion:
    """Desenvuelve el sobre de `/api/chat` y devuelve el JSON del mensaje."""
    try:
        sobre = json.loads(bruto)
    except (TypeError, ValueError):
        return ErrorValidacion("la respuesta HTTP no es JSON")
    if not isinstance(sobre, Mapping):
        return ErrorValidacion("la respuesta HTTP no es un objeto")
    mensaje = sobre.get("message")
    if not isinstance(mensaje, Mapping):
        return ErrorValidacion("la respuesta no trae 'message'")
    contenido = mensaje.get("content")
    if not isinstance(contenido, str):
        return ErrorValidacion("el mensaje no trae 'content'")
    try:
        return json.loads(contenido)
    except ValueError:
        return ErrorValidacion("el contenido no es JSON")
