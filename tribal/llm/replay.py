"""
Paquete de reproducción por experimento (Baltes et al., 2026).

Baltes et al. (2026) piden que un estudio con LLM declare el uso y el rol del
modelo, su versión y configuración, el prompt exacto, las trazas de sesión y las
respuestas, y que el paquete de replicación cubra también las entradas al
modelo, no solo el código que las consume. Tribal ya es determinista con
`--llm stub`; lo que faltaba es que cada corrida deje ese contrato en disco.

Un paquete es un directorio por experimento con tres piezas:

- ``tape.jsonl``: una línea por petición, con orden, canal, modelo, versión del
  motor, hash del prompt, prompt exacto, candidatas, estado, esquema, traza
  (tick, individuo, estado HTTP), respuesta cruda y respuesta validada.
- ``meta.json``: modelo, backend de grabación, motor, semilla, ticks,
  configuración completa, número de decisiones y de entradas, tamaño del tape
  (bytes por 100 decisiones) y ``hash_resumen`` de la corrida original.
- ``README.md``: cómo reproducirla.

`reproducir` corre la misma partida con un transporte que solo lee el tape: no
hay cliente HTTP en el camino. Cada petición se compara por ``hash_prompt``; si
el prompt cambió (código, ejemplos, persona), falla con `TapeDesalineada` en vez
de devolver otra corrida. El resultado se compara por ``hash_resumen``.

Límite declarado: el tape guarda prompts completos, así que ocupa. Se acota con
`maximo_decisiones` (default 1000); al alcanzarlo se deja de grabar y el paquete
marca ``truncado=true``. Un tape truncado no se presenta como reproducción: no
cubre la corrida entera y `reproducir` se niega.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tribal import __version__
from tribal.config import SimConfig
from tribal.llm.cliente import (
    MODELO_POR_DEFECTO,
    TIMEOUT_POR_DEFECTO,
    ClienteLLM,
    Transporte,
    backend_stub,
)
from tribal.llm.cola import ColaLLM
from tribal.llm.esquema import (
    SISTEMA_DIALOGO,
    SISTEMA_NARRACION,
    SISTEMA_RELATO,
    ErrorValidacion,
    validar,
)
from tribal.sim import Simulacion, run

NOMBRE_TAPE = "tape.jsonl"
NOMBRE_META = "meta.json"
NOMBRE_README = "README.md"

#: Techo por defecto del tape. Una corrida normal de 600 ticks ronda 670
#: decisiones; por encima de 1000 el paquete deja de crecer y lo dice.
MAXIMO_DECISIONES_POR_DEFECTO = 1000

#: Canales de texto que comparten el mismo `format` y se distinguen por sistema.
_SISTEMAS_TEXTO: dict[str, str] = {
    "narracion": SISTEMA_NARRACION,
    "dialogo": SISTEMA_DIALOGO,
    "relato": SISTEMA_RELATO,
}


class TapeAgotada(RuntimeError):
    """La partida pidió una petición que el tape no tiene."""


class TapeDesalineada(RuntimeError):
    """El prompt de la partida no coincide con el que se grabó."""


class TapeIncompleta(RuntimeError):
    """El paquete se truncó al grabar: no cubre la corrida entera."""


class ReproduccionDivergente(RuntimeError):
    """La partida reproducida no da el mismo `resumen()` que la original."""


def hash_prompt(mensajes: Sequence[Mapping[str, Any]]) -> str:
    """SHA-256 canónico de los mensajes exactos: el orden de los mensajes importa."""
    texto = json.dumps(mensajes, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def hash_resumen(datos: Any) -> str:
    """SHA-256 canónico de un objeto JSON, para comparar resultados."""
    texto = json.dumps(datos, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _mensajes(cuerpo: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Copia plana de los mensajes del cuerpo; no guarda referencias vivas."""
    mensajes = cuerpo.get("messages")
    if not isinstance(mensajes, list):
        return []
    return [dict(mensaje) for mensaje in mensajes if isinstance(mensaje, Mapping)]


def _ultimo_usuario(mensajes: Sequence[Mapping[str, Any]]) -> str:
    for mensaje in reversed(mensajes):
        if mensaje.get("role") == "user":
            contenido = mensaje.get("content")
            if isinstance(contenido, str):
                return contenido
    return ""


def _estado(usuario: str) -> dict[str, Any]:
    """El estado que `esquema._texto` embute en la última línea del prompt."""
    for linea in usuario.splitlines():
        if linea.startswith("Estado: "):
            try:
                datos = json.loads(linea[len("Estado: ") :])
            except ValueError:
                return {}
            return dict(datos) if isinstance(datos, Mapping) else {}
    return {}


def _candidatas(usuario: str) -> tuple[str, ...]:
    for linea in usuario.splitlines():
        if linea.startswith("Acciones candidatas: "):
            return tuple(
                parte.strip()
                for parte in linea[len("Acciones candidatas: ") :].split(",")
                if parte.strip()
            )
    return ()


def _canal(cuerpo: Mapping[str, Any], mensajes: Sequence[Mapping[str, Any]]) -> str:
    """Canal de la petición a partir del `format` y del mensaje de sistema."""
    formato = cuerpo.get("format")
    propiedades = formato.get("properties") if isinstance(formato, Mapping) else None
    if isinstance(propiedades, Mapping):
        if "accion" in propiedades:
            return "decision"
        if "requisitos" in propiedades:
            return "propuesta"
        if "era" in propiedades:
            return "era"
        if "texto" in propiedades:
            sistema = mensajes[0].get("content") if mensajes else ""
            for canal, texto in _SISTEMAS_TEXTO.items():
                if sistema == texto:
                    return canal
            return "texto"
    return "otro"


def _json_del_sobre(crudo: str) -> Any | ErrorValidacion:
    """Desenvuelve el sobre de `/api/chat` y devuelve el JSON del mensaje."""
    try:
        sobre = json.loads(crudo)
    except ValueError:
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


def _respuesta_validada(canal: str, crudo: str) -> Any:
    """Lo que el motor entendió de la respuesta, no solo lo que llegó."""
    datos = _json_del_sobre(crudo)
    if isinstance(datos, ErrorValidacion):
        return {"error": datos.motivo}
    if canal == "decision":
        decision = validar(datos)
        if isinstance(decision, ErrorValidacion):
            return {"error": decision.motivo}
        return {
            "accion": decision.accion,
            "objetivo": decision.objetivo,
            "razon": decision.razon,
            "dialogo": decision.dialogo,
        }
    campo = {"era": "era", "narracion": "texto", "dialogo": "texto", "relato": "texto"}.get(canal)
    if campo is not None:
        if isinstance(datos, Mapping) and isinstance(datos.get(campo), str):
            return {campo: datos[campo]}
        return {"error": f"falta {campo!r} o no es texto"}
    if isinstance(datos, Mapping):
        return dict(datos)
    return {"error": "la respuesta no es un objeto JSON"}


def _entrada(n: int, cuerpo: Mapping[str, Any], respuesta: tuple[int, bytes]) -> dict[str, Any]:
    """Una línea del tape: todo lo que hace falta para repetir esta decisión."""
    mensajes = _mensajes(cuerpo)
    usuario = _ultimo_usuario(mensajes)
    estado = _estado(usuario)
    canal = _canal(cuerpo, mensajes)
    crudo = respuesta[1].decode("utf-8", "replace")
    tick = estado.get("tick")
    individuo = estado.get("individuo")
    entrada: dict[str, Any] = {
        "n": n,
        "canal": canal,
        "modelo": str(cuerpo.get("model") or ""),
        "motor": __version__,
        "hash_prompt": hash_prompt(mensajes),
        "traza": {
            "tick": tick if isinstance(tick, int) else None,
            "individuo": individuo if isinstance(individuo, int) else None,
            "http": respuesta[0],
        },
        "prompt": mensajes,
        "candidatas": list(_candidatas(usuario)),
        "esquema": cuerpo.get("format"),
        "respuesta_cruda": crudo,
        "respuesta_validada": _respuesta_validada(canal, crudo),
    }
    if canal == "decision":
        entrada["estado"] = estado
    return entrada


@dataclass
class Grabador:
    """Transporte que graba petición y respuesta sin alterar ninguna de las dos."""

    base: Transporte
    maximo_decisiones: int | None = MAXIMO_DECISIONES_POR_DEFECTO
    entradas: list[dict[str, Any]] = field(default_factory=list)
    decisiones: int = 0
    truncado: bool = False

    def __post_init__(self) -> None:
        if self.maximo_decisiones is not None and self.maximo_decisiones < 1:
            raise ValueError(
                f"maximo_decisiones debe ser mayor que 0 (recibido {self.maximo_decisiones})"
            )

    def transporte(
        self,
        metodo: str,
        url: str,
        cuerpo: dict[str, Any] | None,
        timeout: float,
    ) -> tuple[int, bytes]:
        respuesta = self.base(metodo, url, cuerpo, timeout)
        if self.truncado or metodo != "POST" or not isinstance(cuerpo, Mapping):
            return respuesta
        entrada = _entrada(len(self.entradas), cuerpo, respuesta)
        if (
            entrada["canal"] == "decision"
            and self.maximo_decisiones is not None
            and self.decisiones >= self.maximo_decisiones
        ):
            self.truncado = True
            return respuesta
        self.entradas.append(entrada)
        if entrada["canal"] == "decision":
            self.decisiones += 1
        return respuesta


def _linea(entrada: Mapping[str, Any]) -> str:
    return json.dumps(entrada, ensure_ascii=False, sort_keys=True) + "\n"


def _readme(meta: Mapping[str, Any]) -> str:
    return (
        f"# Paquete de reproducción `{meta['id']}`\n\n"
        "Generado por `tribal replay grabar` siguiendo las guías de Baltes et al.\n"
        "(2026): modelo, versión del motor, prompt, candidatas, esquema, trazas y\n"
        "respuestas quedan en el paquete, no en una nota aparte.\n\n"
        f"- Motor: `{meta['motor']}`\n"
        f"- Modelo: `{meta['modelo']}` (backend de grabación: `{meta['backend']}`)\n"
        f"- Semilla: {meta['seed']} · ticks: {meta['ticks']}\n"
        f"- Decisiones: {meta['decisiones']} en {meta['entradas']} entradas\n"
        f"- Tape: {meta['tamano_tape_bytes']} bytes "
        f"({meta['bytes_por_100_decisiones']} por 100 decisiones)\n"
        f"- `hash_resumen`: `{meta['hash_resumen']}`\n\n"
        "## Cómo reproducir\n\n"
        "Desde el directorio que contiene el paquete:\n\n"
        "```bash\n"
        f"uv run python -m tribal replay reproducir --dir {meta['id']} --json\n"
        "```\n\n"
        "La reproducción no consulta al LLM: cada petición se sirve desde\n"
        f"`{NOMBRE_TAPE}` y su `hash_prompt` tiene que coincidir con el de la\n"
        "corrida original. Si el prompt cambió (código, ejemplos, persona) el\n"
        "replay falla con `TapeDesalineada`; si el resultado cambia, con\n"
        "`ReproduccionDivergente`; si el tape no cubre la corrida, con\n"
        "`TapeAgotada`. Un paquete con `truncado=true` no se reproduce. Si el\n"
        "motor cambió, el replay lo publica en `advertencias`.\n\n"
        "## Ficheros\n\n"
        f"- `{NOMBRE_TAPE}`: una línea JSON por petición, en orden.\n"
        f"- `{NOMBRE_META}`: modelo, versión, semilla, config, tamaños y hash.\n"
        "- `README.md`: este fichero.\n"
    )


def _escribir(
    directorio: Path,
    entradas: Sequence[Mapping[str, Any]],
    meta: dict[str, Any],
) -> None:
    directorio.mkdir(parents=True, exist_ok=True)
    texto = "".join(_linea(entrada) for entrada in entradas)
    tamano = len(texto.encode("utf-8"))
    decisiones = int(meta["decisiones"])
    meta["tamano_tape_bytes"] = tamano
    meta["bytes_por_100_decisiones"] = round(tamano * 100 / decisiones) if decisiones else 0
    _escribir_texto(directorio / NOMBRE_TAPE, texto)
    _escribir_texto(
        directorio / NOMBRE_META,
        json.dumps(meta, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    )
    _escribir_texto(directorio / NOMBRE_README, _readme(meta))


def _escribir_texto(ruta: Path, texto: str) -> None:
    """UTF-8 con LF: el paquete no cambia de bytes entre Windows y Linux."""
    with open(ruta, "w", encoding="utf-8", newline="\n") as fichero:
        fichero.write(texto)


def grabar_partida(
    directorio: str | Path,
    *,
    ticks: int,
    seed: int,
    config: SimConfig | None = None,
    modelo: str = MODELO_POR_DEFECTO,
    timeout: float = TIMEOUT_POR_DEFECTO,
    backend: Transporte | None = None,
    origen: str = "stub",
    maximo_decisiones: int | None = MAXIMO_DECISIONES_POR_DEFECTO,
) -> dict[str, Any]:
    """Corre una partida con `backend`, graba el tape y devuelve su `meta`.

    El backend por defecto es `backend_stub`: determinista y sin red. Con un
    transporte HTTP real el tape guarda lo que respondió `tribal-llm`; la
    reproducción no vuelve a pedírselo.
    """
    if ticks <= 0:
        raise ValueError(f"ticks debe ser mayor que 0 (recibido {ticks})")
    destino = Path(directorio)
    grabador = Grabador(backend or backend_stub(), maximo_decisiones=maximo_decisiones)
    cola = ColaLLM(
        ClienteLLM(transporte=grabador.transporte, modelo=modelo, timeout=timeout), sincrona=True
    )
    individuos = config.individuos if config is not None else 12
    simulacion = run(
        ticks,
        seed,
        headless=True,
        individuos=individuos,
        config=config,
        cola=cola,
    )
    resumen = simulacion.resumen()
    meta: dict[str, Any] = {
        "id": destino.name,
        "descripcion": "paquete de reproducción por experimento (Baltes et al., 2026)",
        "motor": __version__,
        "modelo": modelo,
        "backend": origen,
        "ticks": ticks,
        "seed": seed,
        "config": simulacion.config.a_json(),
        "decisiones": grabador.decisiones,
        "entradas": len(grabador.entradas),
        "truncado": grabador.truncado,
        "hash_resumen": hash_resumen(resumen),
    }
    _escribir(destino, grabador.entradas, meta)
    return meta


@dataclass
class Tape:
    """Un paquete cargado: `meta` y las entradas, con la posición de lectura.

    `error` es el canal lateral que hace visible un fallo del transporte al
    llamador de `reproducir`: `ClienteLLM` degrada cualquier excepción a
    `degradado`, así que el primer `TapeDesalineada`/`TapeAgotada` se guarda
    aquí y se relanza al final, en vez de disfrazarse de divergencia.
    """

    directorio: Path
    meta: dict[str, Any]
    entradas: list[dict[str, Any]]
    posicion: int = 0
    error: BaseException | None = None

    def _anotar(self, error: BaseException) -> None:
        """Conserva el primer error: los siguientes son su consecuencia."""
        if self.error is None:
            self.error = error

    @classmethod
    def cargar(cls, directorio: str | Path) -> Tape:
        """Lee `meta.json` y `tape.jsonl`; `ValueError` si el paquete no sirve."""
        ruta = Path(directorio)
        meta = json.loads((ruta / NOMBRE_META).read_text(encoding="utf-8"))
        if not isinstance(meta, Mapping):
            raise ValueError(f"{ruta / NOMBRE_META}: se esperaba un objeto JSON")
        claves = (
            "id",
            "motor",
            "modelo",
            "ticks",
            "seed",
            "config",
            "decisiones",
            "bytes_por_100_decisiones",
            "hash_resumen",
            "truncado",
        )
        faltan = [clave for clave in claves if clave not in meta]
        if faltan:
            raise ValueError(f"{ruta / NOMBRE_META}: faltan {', '.join(faltan)}")
        entradas: list[dict[str, Any]] = []
        with open(ruta / NOMBRE_TAPE, encoding="utf-8") as fichero:
            for numero, linea in enumerate(fichero, start=1):
                if not linea.strip():
                    continue
                datos = json.loads(linea)
                if not isinstance(datos, Mapping):
                    raise ValueError(f"{ruta / NOMBRE_TAPE}:{numero}: se esperaba un objeto")
                for clave in ("n", "hash_prompt", "prompt", "respuesta_cruda", "traza"):
                    if clave not in datos:
                        raise ValueError(f"{ruta / NOMBRE_TAPE}:{numero}: falta {clave!r}")
                entradas.append(dict(datos))
        return cls(directorio=ruta, meta=dict(meta), entradas=entradas)

    @property
    def restantes(self) -> int:
        return len(self.entradas) - self.posicion

    def transporte(self, *, fallback: Transporte | None = None) -> Transporte:
        """Sirve las respuestas grabadas en orden; nunca habla con el LLM.

        Si el tape se agota se delega en `fallback` (o se lanza `TapeAgotada`),
        y si el prompt no coincide se lanza `TapeDesalineada`. Las dos cosas se
        comprueban, no se suponen.
        """

        def transporte(
            metodo: str,
            url: str,
            cuerpo: dict[str, Any] | None,
            timeout: float,
        ) -> tuple[int, bytes]:
            if metodo != "POST" or cuerpo is None:
                return 200, b'{"models": []}'
            if self.posicion >= len(self.entradas):
                if fallback is None:
                    agotada = TapeAgotada(
                        f"{self.directorio}: la partida pidió más de "
                        f"{len(self.entradas)} peticiones"
                    )
                    self._anotar(agotada)
                    raise agotada
                try:
                    return fallback(metodo, url, cuerpo, timeout)
                except BaseException as exc:  # el fallback no cubre el tape
                    self._anotar(exc)
                    raise
            entrada = self.entradas[self.posicion]
            recibido = hash_prompt(_mensajes(cuerpo))
            if recibido != entrada["hash_prompt"]:
                desalineada = TapeDesalineada(
                    f"{self.directorio}: petición {entrada['n']} con otro prompt "
                    f"(esperado {entrada['hash_prompt'][:12]}, recibido {recibido[:12]})"
                )
                self._anotar(desalineada)
                raise desalineada
            self.posicion += 1
            estado = int(entrada["traza"].get("http", 200))
            return estado, str(entrada["respuesta_cruda"]).encode("utf-8")

        return transporte


def transporte_que_lanza() -> Transporte:
    """Fallback de la reproducción: si el tape no basta, no se consulta al LLM."""

    def transporte(
        _metodo: str,
        _url: str,
        _cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        raise TapeAgotada("el tape no cubre esta petición: reproducir no vuelve a consultar al LLM")

    return transporte


def reproducir(
    directorio: str | Path,
    *,
    transporte_llm: Transporte | None = None,
) -> tuple[Simulacion, dict[str, Any]]:
    """Repite la partida desde el tape y exige el mismo `hash_resumen`.

    `transporte_llm` es el transporte que se usaría si el tape no bastara. Por
    defecto lanza: un paquete que no cubre la corrida no se rellena consultando
    al modelo. El test lo sustituye por un contador para demostrar que la
    reproducción no lo toca.
    """
    tape = Tape.cargar(directorio)
    meta = tape.meta
    if bool(meta["truncado"]):
        raise TapeIncompleta(
            f"{tape.directorio}: el tape se truncó al grabar; no cubre la corrida entera"
        )
    config = SimConfig(**meta["config"])
    fallback = transporte_llm or transporte_que_lanza()
    cola = ColaLLM(
        ClienteLLM(transporte=tape.transporte(fallback=fallback), modelo=str(meta["modelo"])),
        sincrona=True,
    )
    simulacion = run(
        int(meta["ticks"]),
        int(meta["seed"]),
        headless=True,
        individuos=config.individuos,
        config=config,
        cola=cola,
    )
    # `ClienteLLM` convierte en `degradado` cualquier excepción del transporte:
    # el primer fallo del tape se guarda y se relanza aquí, con su tipo.
    if tape.error is not None:
        raise tape.error
    actual = hash_resumen(simulacion.resumen())
    if actual != meta["hash_resumen"]:
        raise ReproduccionDivergente(
            f"{tape.directorio}: el resumen cambió "
            f"(esperado {str(meta['hash_resumen'])[:12]}, obtenido {actual[:12]})"
        )
    if tape.restantes:
        raise ReproduccionDivergente(
            f"{tape.directorio}: sobran {tape.restantes} entradas; la partida hizo menos peticiones"
        )
    advertencias: list[str] = []
    if meta["motor"] != __version__:
        advertencias.append(
            f"grabado con motor {meta['motor']}, reproducido con {__version__}: "
            "el prompt o el resultado pueden haber cambiado entre versiones"
        )
    return simulacion, {
        "id": meta["id"],
        "motor": __version__,
        "motor_original": meta["motor"],
        "modelo": meta["modelo"],
        "decisiones": meta["decisiones"],
        "entradas": len(tape.entradas),
        "consumidas": tape.posicion,
        "hash_resumen": actual,
        "coincide": True,
        "bytes_por_100_decisiones": meta["bytes_por_100_decisiones"],
        "truncado": False,
        "advertencias": advertencias,
    }
