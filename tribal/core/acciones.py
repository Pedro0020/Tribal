"""
Vocabulario de acciones del motor.

Cada acción **valida y aplica**: comprueba que hay un recurso al alcance, que
la condición de la práctica se cumple (bosque, agua, un vecino) o que el
destino es pisable y, si no, devuelve False sin tocar el estado. Quién elige
la acción es `tribal.agents.instinto`; el motor no decide nada por su cuenta.

Los verbos ociosos (`tallar`, `frotar_madera`, `hablar`, `cuidar`, `pintar`)
son las prácticas que conectan las ramas del árbol de conocimiento con lo que
la tribu hace: no dan puntos, cuestan energía o el tick, y son la condición
que `tribal.sim` exige para que una rama avance.

`compartir` no es una práctica cultural: es el reparto de excedente que
Winterhalder (1986) modela como reducción de varianza. El que da no recibe
nada por dar —la energía sale de su propia reserva—, así que la media del
grupo no sube; lo que baja es la dispersión del consumo y, con ella, el riesgo
de que uno se quede sin nada.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from tribal.core import recursos
from tribal.core.modelos import Individuo, Mundo, TipoRecurso, TipoTile

if TYPE_CHECKING:
    from tribal.culture.transmision import AnotadorTransmision, Canal, Resultado

NombreAccion = Literal[
    "beber",
    "comer",
    "descansar",
    "moverse",
    "huir",
    "ensenar",
    "cuidar",
    "compartir",
    "hablar",
    "tallar",
    "frotar_madera",
    "pintar",
]

#: Agua que calma una sed entera, y energía que aporta cada tipo de comida.
SED_SACIADA = 70.0
ENERGIA_BAYAS = 40.0
ENERGIA_CAZA = 60.0
ENERGIA_DESCANSO = 0.5
#: Rendimiento extra de quien domina la habilidad de la fuente (concepto §5).
BONUS_HABILIDAD = 0.5
#: Alcance de la enseñanza y de la imitación pasiva, en tiles.
DISTANCIA_ENSENANZA = 2.0
RADIO_IMITACION = 2.0
#: Distancia de una conversación y de un cuidado, en tiles.
DISTANCIA_SOCIAL = 2.0
#: Reparto de excedente (Winterhalder, 1986). El dador solo da lo que le sobra
#: y nunca baja de `UMBRAL_REPARTO_DA`; el receptor solo admite si tiene hambre.
#: La ración no es un premio: es la misma energía que sale de una reserva y
#: entra en otra, para que la varianza del consumo caiga sin tocar la media.
DISTANCIA_REPARTO = DISTANCIA_SOCIAL
UMBRAL_REPARTO_DA = 75.0
UMBRAL_REPARTO_RECIBE = 30.0
RACION_REPARTO = 10.0
#: Coste de energía de las prácticas ociosas: la técnica gasta al que la hace.
COSTE_TALLAR = 0.5
COSTE_FROTAR_MADERA = 1.0
COSTE_PINTAR = 0.2
COSTE_CUIDAR = 0.2
#: Coste por tick de buscar comida fuera de lo que se ve: explorar es viaje, y
#: el viaje gasta. Pequeño a propósito: un explorador debe poder volver con
#: comida, no morir en el intento (si el coste mata, la selección va al revés).
COSTE_EXPLORAR = 0.05
#: Radio en el que un individuo que come enseña el sitio a quien lo ve. Es
#: transmisión local de lugar (no de habilidad): el grupo aprende dónde hay
#: comida si está cerca, no porque el mapa sea transparente. En crisis, el
#: parche nuevo suele estar fuera de ese radio y el descubridor saca ventaja.
RADIO_APRENDIZAJE_SITIO = 6.0
#: Salud que recupera quien recibe cuidados en un tick.
CUIDADO_SALUD = 0.5
#: Por debajo de esta salud el individuo cuenta como herido y admite cuidados.
#: A 100 el cuidado no tendría ganancia: solo gastaría al cuidador.
SALUD_PARA_CUIDAR = 100.0
#: Probabilidad base; la inteligencia del aprendiz y la cercanía la modulan.
PROB_ENSENANZA = 0.5
PROB_IMITACION = 0.4
#: Tiles por tick. A 60 fps son ~6 tiles/s: cruzar el mapa lleva unos 10 s.
PASO = 0.10
#: Distancia a la que se considera que ya se llegó al destino.
TOLERANCIA = 0.05
#: Direcciones de respaldo, normalizadas, cuando el paso directo está bloqueado.
_DIRECCIONES = (
    (1.0, 0.0),
    (0.0, 1.0),
    (-1.0, 0.0),
    (0.0, -1.0),
    (0.7071067811865476, 0.7071067811865476),
    (-0.7071067811865476, 0.7071067811865476),
    (0.7071067811865476, -0.7071067811865476),
    (-0.7071067811865476, -0.7071067811865476),
)


@dataclass(frozen=True, slots=True)
class Accion:
    nombre: NombreAccion
    destino: tuple[float, float] | None = None
    amenaza: tuple[float, float] | None = None
    #: Individuo al que se dirige una acción social (enseñar).
    objetivo: int | None = None
    #: True si el destino es una búsqueda activa (no se ve el recurso desde
    #: donde está). El motor cobra `COSTE_EXPLORAR` por tick de viaje.
    explora: bool = False


def _anotar(
    anotar: AnotadorTransmision | None,
    canal: Canal,
    rasgo: str,
    emisor: int,
    receptor: int,
    resultado: Resultado,
    tick: int,
) -> None:
    """Anota el evento si alguien escucha; sin registro, la acción no cambia."""
    if anotar is not None:
        anotar.anotar(
            canal=canal,
            rasgo=rasgo,
            emisor=emisor,
            receptor=receptor,
            resultado=resultado,
            tick=tick,
        )


def beber(individuo: Individuo, mundo: Mundo) -> bool:
    """Bebe de la fuente de agua más próxima si está al alcance."""
    fuente = recursos.mas_cercano(mundo, individuo, (TipoRecurso.AGUA,))
    if fuente is None or not recursos.en_alcance(individuo, fuente):
        return False
    if not recursos.consumir(fuente):
        return False
    individuo.necesidades.sed = max(0.0, individuo.necesidades.sed - SED_SACIADA)
    return True


def comer(
    individuo: Individuo,
    mundo: Mundo,
    *,
    bonus_bayas: float = 1.0,
    bonus_caza: float = 1.0,
    anotar: AnotadorTransmision | None = None,
    imitar: bool = True,
) -> bool:
    """Come bayas o caza al alcance; la caza aporta más energía.

    La habilidad de la fuente (recolectar para bayas, cazar para caza) suma un
    50 % de energía y, de paso, quien lo ve comer puede imitarla. Los bonus de
    las combinaciones activas llegan de `tribal.culture.beneficios`: son la
    utilidad situacional de la técnica en el mundo de ese tick —escasez del
    recurso y cuántos la saben—, y la cobra quien sabe usarla, sea divergente o
    no. El temperamento no se mira aquí ni en `beneficios`. `imitar=False` apaga
    el canal pasivo de imitación (ABLACION-001) sin tocar el bocado.
    """
    comida = recursos.mas_cercano(mundo, individuo, (TipoRecurso.BAYAS, TipoRecurso.CAZA))
    if comida is None or not recursos.en_alcance(individuo, comida):
        return False
    if not recursos.consumir(comida):
        return False
    aporte = ENERGIA_CAZA if comida.tipo == TipoRecurso.CAZA else ENERGIA_BAYAS
    aporte *= bonus_caza if comida.tipo == TipoRecurso.CAZA else bonus_bayas
    habilidad = _habilidad_de(comida.tipo)
    if habilidad is not None and individuo.habilidades.sabe(habilidad):
        aporte *= 1.0 + BONUS_HABILIDAD
        if imitar:
            _imitar(individuo, habilidad, mundo, anotar)
    individuo.necesidades.energia = min(100.0, individuo.necesidades.energia + aporte)
    # El sitio se comparte con quien está cerca: es imitación de lugar, no un
    # mapa transparente. Un parche agotado no se enseña; uno con comida, sí.
    if comida.cantidad * 2 >= comida.capacidad:
        sitio = (float(comida.x), float(comida.y))
        parche = recursos.parche_de(mundo, comida)
        for observador in mundo.individuos:
            if (
                recursos.distancia(observador.x, observador.y, comida.x, comida.y)
                <= RADIO_APRENDIZAJE_SITIO
            ):
                observador.ultimo_recurso = sitio
                observador.ultimo_parche = parche.id if parche is not None else None
                observador.ultimo_parche_migracion = (
                    parche.tick_migracion if parche is not None else -1
                )
    return True


def descansar(individuo: Individuo, mundo: Mundo) -> bool:
    """Recupera energía despacio. Sin efecto si ya está al máximo."""
    if individuo.necesidades.energia >= 100.0:
        return False
    individuo.necesidades.energia = min(100.0, individuo.necesidades.energia + ENERGIA_DESCANSO)
    return True


def moverse(
    individuo: Individuo, mundo: Mundo, destino: tuple[float, float], *, movilidad: float = 1.0
) -> bool:
    """Un paso hacia `destino`; si el agua lo bloquea, rodea en tangente.

    `movilidad` multiplica el paso del tick (Page & French, 2020: el tamaño y la
    composición del grupo van con la movilidad, así que es un eje de sensibilidad
    del censo, no una tasa fija). 1.0 es el paso de siempre.
    """
    dx = destino[0] - individuo.x
    dy = destino[1] - individuo.y
    distancia = math.hypot(dx, dy)
    if distancia <= TOLERANCIA:
        return False
    paso = PASO * individuo.genoma.velocidad * movilidad
    ux = dx / distancia
    uy = dy / distancia
    # Primero el paso directo, que es el único que da movimiento continuo.
    if _intentar(individuo, mundo, ux, uy, paso):
        return True
    # Bloqueado por una orilla: se avanza por la tangente izquierda ajustada a
    # la rejilla de 8 direcciones. Seguir siempre el mismo lado es lo que evita
    # el vaivén de elegir «la dirección más parecida al destino» en cada tick.
    izquierda = _tangente(ux, uy, 1.0)
    if _intentar(individuo, mundo, izquierda[0], izquierda[1], paso):
        return True
    # Esquina cerrada: el lado contrario, solo para este paso.
    derecha = _tangente(ux, uy, -1.0)
    return _intentar(individuo, mundo, derecha[0], derecha[1], paso)


def _tangente(ux: float, uy: float, signo: float) -> tuple[float, float]:
    """Dirección de la rejilla de 8 más parecida a girar 90° hacia `signo`."""
    tx = -uy * signo
    ty = ux * signo
    return max(_DIRECCIONES, key=lambda direccion: direccion[0] * tx + direccion[1] * ty)


def _intentar(individuo: Individuo, mundo: Mundo, ux: float, uy: float, paso: float) -> bool:
    nx = individuo.x + paso * ux
    ny = individuo.y + paso * uy
    if not mundo.pisable(nx, ny):
        return False
    individuo.x, individuo.y = nx, ny
    individuo.movido = True
    return True


def huir(
    individuo: Individuo,
    mundo: Mundo,
    amenaza: tuple[float, float],
    *,
    movilidad: float = 1.0,
) -> bool:
    """Se aleja de `amenaza` en un sprint de dos pasos, en la dirección opuesta."""
    dx = individuo.x - amenaza[0]
    dy = individuo.y - amenaza[1]
    if dx == 0.0 and dy == 0.0:
        dx = 1.0
    destino = (individuo.x + 4 * dx, individuo.y + 4 * dy)
    primero = moverse(individuo, mundo, destino, movilidad=movilidad)
    segundo = moverse(individuo, mundo, destino, movilidad=movilidad)
    return primero or segundo


def candidato_a_ensenar(maestro: Individuo, mundo: Mundo) -> Individuo | None:
    """Aprendiz más cercano al que un adulto le pueda enseñar algo (concepto §3)."""
    if maestro.edad < maestro.madurez:
        return None
    mejor: Individuo | None = None
    mejor_clave = (math.inf, 0)
    for otro in mundo.individuos:
        if otro.id == maestro.id:
            continue
        if otro.habilidades.conocidas >= maestro.habilidades.conocidas:
            continue
        distancia = recursos.distancia(maestro.x, maestro.y, otro.x, otro.y)
        if distancia > DISTANCIA_ENSENANZA:
            continue
        clave = (distancia, otro.id)
        if clave < mejor_clave:
            mejor = otro
            mejor_clave = clave
    return mejor


def ensenar(
    maestro: Individuo,
    mundo: Mundo,
    aprendiz: Individuo,
    *,
    lenguaje: bool,
    anotar: AnotadorTransmision | None = None,
) -> bool:
    """El adulto transmite una habilidad que el aprendiz todavía no tiene.

    Exige proximidad y un nodo de lenguaje previo (`lenguaje`): sin palabras, el
    gesto no alcanza a contar un procedimiento, y la habilidad no se transfiere
    (concepto §6 y §9). La probabilidad crece con la inteligencia del aprendiz y
    con la cercanía, y sale de `Mundo.azar`: con la misma semilla se repite.

    Todos los intentos se anotan con su rasgo: `integro` si la habilidad llega,
    `perdido` si la tirada falla o falta el lenguaje. El intento sin lenguaje se
    cuenta como pérdida porque el canal existe y el procedimiento no pasó, que
    es exactamente lo que mide Lewis & Laland (2012).
    """
    if maestro.edad < maestro.madurez:
        return False
    distancia = recursos.distancia(maestro.x, maestro.y, aprendiz.x, aprendiz.y)
    if distancia > DISTANCIA_ENSENANZA:
        return False
    pendiente = next(
        (
            habilidad
            for habilidad in sorted(maestro.habilidades.conocidas)
            if not aprendiz.habilidades.sabe(habilidad)
        ),
        None,
    )
    if pendiente is None:
        return False
    if not lenguaje:
        _anotar(anotar, "ensenanza", pendiente, maestro.id, aprendiz.id, "perdido", mundo.tick)
        return False
    probabilidad = min(
        1.0,
        PROB_ENSENANZA * aprendiz.genoma.inteligencia * _cercania(distancia, DISTANCIA_ENSENANZA),
    )
    if mundo.azar.random() >= probabilidad:
        _anotar(anotar, "ensenanza", pendiente, maestro.id, aprendiz.id, "perdido", mundo.tick)
        return False
    aprendida = aprendiz.habilidades.aprender(pendiente)
    _anotar(
        anotar,
        "ensenanza",
        pendiente,
        maestro.id,
        aprendiz.id,
        "integro" if aprendida else "perdido",
        mundo.tick,
    )
    return aprendida


def junto_a(mundo: Mundo, individuo: Individuo, *tipos: TipoTile) -> bool:
    """True si la casilla del individuo o una de sus vecinas es de alguno de `tipos`.

    Es la condición de las prácticas que necesitan materia prima: tallar y
    frotar piden bosque, pintar admite bosque o agua. Se mira la rejilla, no
    los recursos, para que la condición no dependa de que queden bayas.
    """
    tile_x = int(individuo.x)
    tile_y = int(individuo.y)
    for y in range(max(0, tile_y - 1), min(mundo.alto, tile_y + 2)):
        for x in range(max(0, tile_x - 1), min(mundo.ancho, tile_x + 2)):
            if mundo.tiles[y][x] in tipos:
                return True
    return False


def vecino(individuo: Individuo, mundo: Mundo) -> Individuo | None:
    """Otro individuo a distancia social, el más cercano (desempata por id)."""
    mejor: Individuo | None = None
    mejor_clave = (math.inf, 0)
    for otro in mundo.individuos:
        if otro.id == individuo.id:
            continue
        distancia = recursos.distancia(individuo.x, individuo.y, otro.x, otro.y)
        if distancia > DISTANCIA_SOCIAL:
            continue
        clave = (distancia, otro.id)
        if clave < mejor_clave:
            mejor = otro
            mejor_clave = clave
    return mejor


def tallar(individuo: Individuo, mundo: Mundo) -> bool:
    """Talla madera o piedra junto al bosque: la técnica cuesta energía."""
    if not junto_a(mundo, individuo, TipoTile.BOSQUE):
        return False
    individuo.necesidades.energia = max(0.0, individuo.necesidades.energia - COSTE_TALLAR)
    return True


def frotar_madera(individuo: Individuo, mundo: Mundo) -> bool:
    """Frota un palo contra otro junto al bosque; el esfuerzo gasta energía."""
    if not junto_a(mundo, individuo, TipoTile.BOSQUE):
        return False
    individuo.necesidades.energia = max(0.0, individuo.necesidades.energia - COSTE_FROTAR_MADERA)
    return True


def pintar(individuo: Individuo, mundo: Mundo) -> bool:
    """Pinta en la pared o en la orilla: consume el tick y un poco de energía."""
    if not junto_a(mundo, individuo, TipoTile.BOSQUE, TipoTile.AGUA):
        return False
    individuo.necesidades.energia = max(0.0, individuo.necesidades.energia - COSTE_PINTAR)
    return True


def hablar(
    individuo: Individuo,
    mundo: Mundo,
    *,
    lenguaje: bool = False,
    anotar: AnotadorTransmision | None = None,
    ensenanza: bool = True,
) -> bool:
    """Charlar con el vecino: además de habilitar el nodo, puede transmitir."""
    interlocutor = vecino(individuo, mundo)
    if interlocutor is None:
        return False
    # La conversación es un canal de transmisión más lento que la enseñanza:
    # usa la misma probabilidad y no falla la acción si no prende nada. Sin
    # lenguaje previo no hay procedimiento que contar (§6, §9).
    if ensenanza:
        ensenar(individuo, mundo, interlocutor, lenguaje=lenguaje, anotar=anotar)
    return True


def candidato_a_cuidar(cuidador: Individuo, mundo: Mundo) -> Individuo | None:
    """Herido más cercano (salud < `SALUD_PARA_CUIDAR`) al que cuidar."""
    mejor: Individuo | None = None
    mejor_clave = (math.inf, 0)
    for otro in mundo.individuos:
        if otro.id == cuidador.id:
            continue
        if otro.necesidades.salud >= SALUD_PARA_CUIDAR:
            continue
        distancia = recursos.distancia(cuidador.x, cuidador.y, otro.x, otro.y)
        if distancia > DISTANCIA_SOCIAL:
            continue
        clave = (distancia, otro.id)
        if clave < mejor_clave:
            mejor = otro
            mejor_clave = clave
    return mejor


def cuidar(cuidador: Individuo, mundo: Mundo, atendido: Individuo) -> bool:
    """Acompaña a un herido: el otro recupera salud, el cuidador gasta."""
    if recursos.distancia(cuidador.x, cuidador.y, atendido.x, atendido.y) > DISTANCIA_SOCIAL:
        return False
    cuidador.necesidades.energia = max(0.0, cuidador.necesidades.energia - COSTE_CUIDAR)
    atendido.necesidades.salud = min(100.0, atendido.necesidades.salud + CUIDADO_SALUD)
    return True


def candidato_a_recibir(dador: Individuo, mundo: Mundo) -> Individuo | None:
    """Vecino con hambre al que darle una ración; `None` si no toca dar.

    Solo hay candidato si el dador tiene excedente sobre `UMBRAL_REPARTO_DA`.
    Entre los que pasan hambre (`energia <= UMBRAL_REPARTO_RECIBE`) y están a
    `DISTANCIA_REPARTO`, se elige el más cercano y, a igual distancia, el de
    `id` menor: el reparto tiene que ser determinista con la misma semilla.
    """
    if dador.necesidades.energia <= UMBRAL_REPARTO_DA:
        return None
    mejor: Individuo | None = None
    mejor_clave = (math.inf, 0)
    for otro in mundo.individuos:
        if otro.id == dador.id or otro.necesidades.energia > UMBRAL_REPARTO_RECIBE:
            continue
        distancia = recursos.distancia(dador.x, dador.y, otro.x, otro.y)
        if distancia > DISTANCIA_REPARTO:
            continue
        clave = (distancia, otro.id)
        if clave < mejor_clave:
            mejor = otro
            mejor_clave = clave
    return mejor


def compartir(dador: Individuo, mundo: Mundo, receptor: Individuo) -> bool:
    """Transfiere una ración de energía del que tiene de sobra al que tiene hambre.

    No hay bonificación: el dador pierde exactamente lo que el receptor gana,
    así que la energía del grupo no cambia y nadie sube de saliencia ni de
    aptitud por dar. Lo que cambia es la distribución: el reparto reduce la
    varianza del consumo y, con ella, la probabilidad de que alguien se quede
    sin nada (Winterhalder, 1986). La reciprocidad es implícita —hoy recibe uno,
    mañana el que hoy dio puede recibir—, no un libro de deudas.
    """
    if dador.id == receptor.id:
        return False
    if recursos.distancia(dador.x, dador.y, receptor.x, receptor.y) > DISTANCIA_REPARTO:
        return False
    if receptor.necesidades.energia > UMBRAL_REPARTO_RECIBE:
        return False
    excedente = dador.necesidades.energia - UMBRAL_REPARTO_DA
    if excedente <= 0.0:
        return False
    aporte = min(RACION_REPARTO, excedente, 100.0 - receptor.necesidades.energia)
    if aporte <= 0.0:
        return False
    dador.necesidades.energia -= aporte
    receptor.necesidades.energia += aporte
    return True


def _imitar(
    modelo: Individuo,
    habilidad: str,
    mundo: Mundo,
    anotar: AnotadorTransmision | None = None,
) -> None:
    """Quien ve usar una habilidad puede copiarla (concepto §3).

    Se llama al comer (quien ve comer copia `recolectar`/`cazar`) y, con
    `transmision_viva` encendida, al practicar cualquier verbo de una rama en
    calma (quien ve tallar, frotar, hablar, cuidar o pintar copia el oficio de
    esa rama): así la imitación de habilidad no depende de que haya crisis ni
    de que alguien coma.

    Con más de un practicante de la misma habilidad a la vista del observador,
    el modelo se elige por **prestigio** (desempata la cercanía y luego el id):
    es el estado propio de `agents.prestigio`, no la saliencia. Con uno solo, la
    imitación es la de siempre y no cuenta como elección, así que una partida
    sin dos practicantes visibles se comporta igual que antes.

    Cada observador que podía copiar y no lo consiguió deja un evento
    `perdido`: la imitación pasiva es el canal de baja fidelidad del que habla
    Lewis & Laland (2012), y sin contar los fallos no se podría medir.
    """
    for observador in mundo.individuos:
        if observador.id == modelo.id or observador.habilidades.sabe(habilidad):
            continue
        distancia_modelo = recursos.distancia(observador.x, observador.y, modelo.x, modelo.y)
        if distancia_modelo > RADIO_IMITACION:
            continue
        practicantes = _practicantes_visibles(observador, modelo, habilidad, mundo)
        elegido, por_prestigio = elegir_practicante(observador, practicantes)
        if len(practicantes) > 1 and anotar is not None:
            anotar.anotar_eleccion(por_prestigio=por_prestigio)
        # La probabilidad de copiar sigue dependiendo de la demostración que se
        # está viendo (el que come), no del modelo elegido: así la elección no
        # altera las tiradas de azar ni la conducta, solo a quién se atribuye
        # la copia. Con un solo practicante el resultado es idéntico al de antes.
        probabilidad = min(
            1.0,
            PROB_IMITACION
            * observador.genoma.inteligencia
            * _cercania(distancia_modelo, RADIO_IMITACION),
        )
        if mundo.azar.random() < probabilidad:
            aprendida = observador.habilidades.aprender(habilidad)
            resultado: Resultado = "integro" if aprendida else "perdido"
        else:
            resultado = "perdido"
        _anotar(
            anotar,
            "imitacion",
            habilidad,
            elegido.id,
            observador.id,
            resultado,
            mundo.tick,
        )


def _practicantes_visibles(
    observador: Individuo, modelo: Individuo, habilidad: str, mundo: Mundo
) -> list[Individuo]:
    """Quienes saben `habilidad` y están dentro del radio de imitación del observador.

    El modelo que se está viendo usar la técnica siempre entra; se añaden los
    demás portadores a la vista. El radio se mide desde el observador, no desde
    el modelo: es lo que ve él.
    """
    practicantes = [modelo]
    for otro in mundo.individuos:
        if otro.id in (modelo.id, observador.id):
            continue
        if not otro.habilidades.sabe(habilidad):
            continue
        if recursos.distancia(observador.x, observador.y, otro.x, otro.y) > RADIO_IMITACION:
            continue
        practicantes.append(otro)
    return practicantes


def _cercania(distancia: float, radio: float) -> float:
    """1.0 encima del modelo, 0.5 en el borde del radio de aprendizaje."""
    return 1.0 - 0.5 * distancia / radio


def elegir_practicante(
    observador: Individuo, practicantes: list[Individuo]
) -> tuple[Individuo, bool]:
    """El practicante de más prestigio a la vista; desempata cercanía y luego id.

    Devuelve también si el prestigio decidió: hay prestigios distintos y ganó el
    máximo. Es la elección que comparten los dos canales de imitación —quien ve
    usar una habilidad (`_imitar`) y quien practica un nodo copiado
    (`Simulacion._practicar`)—, para que no puedan divergir.
    """
    elegido = max(
        practicantes,
        key=lambda otro: (
            otro.prestigio,
            -recursos.distancia(observador.x, observador.y, otro.x, otro.y),
            -otro.id,
        ),
    )
    prestigios = {otro.prestigio for otro in practicantes}
    return elegido, len(prestigios) > 1 and elegido.prestigio == max(prestigios)


def _habilidad_de(tipo: TipoRecurso) -> str | None:
    """Habilidad que mejora el rendimiento de cada fuente de comida."""
    if tipo == TipoRecurso.BAYAS:
        return "recolectar"
    if tipo == TipoRecurso.CAZA:
        return "cazar"
    return None


def aplicar(
    individuo: Individuo,
    mundo: Mundo,
    accion: Accion,
    *,
    bonus_bayas: float = 1.0,
    bonus_caza: float = 1.0,
    lenguaje: bool = False,
    anotar: AnotadorTransmision | None = None,
    movilidad: float = 1.0,
    ensenanza: bool = True,
    imitar: bool = True,
) -> bool:
    """Despacha la acción al verbo que toca. False si no se pudo aplicar.

    `ensenanza=False` e `imitar=False` son las palancas de ablación
    (ABLACION-001): apagan el canal, no un adorno.
    """
    if accion.nombre == "beber":
        return beber(individuo, mundo)
    if accion.nombre == "comer":
        return comer(
            individuo,
            mundo,
            bonus_bayas=bonus_bayas,
            bonus_caza=bonus_caza,
            anotar=anotar,
            imitar=imitar,
        )
    if accion.nombre == "descansar":
        return descansar(individuo, mundo)
    if accion.nombre == "moverse":
        if accion.destino is None:
            raise ValueError("la accion moverse necesita destino")
        return moverse(individuo, mundo, accion.destino, movilidad=movilidad)
    if accion.nombre == "ensenar":
        if not ensenanza:
            return False
        if accion.objetivo is None:
            raise ValueError("la accion ensenar necesita objetivo")
        aprendiz = _por_id(mundo, accion.objetivo)
        return ensenar(individuo, mundo, aprendiz, lenguaje=lenguaje, anotar=anotar)
    if accion.nombre == "cuidar":
        if accion.objetivo is None:
            raise ValueError("la accion cuidar necesita objetivo")
        return cuidar(individuo, mundo, _por_id(mundo, accion.objetivo))
    if accion.nombre == "compartir":
        if accion.objetivo is None:
            raise ValueError("la accion compartir necesita objetivo")
        return compartir(individuo, mundo, _por_id(mundo, accion.objetivo))
    if accion.nombre == "hablar":
        return hablar(individuo, mundo, lenguaje=lenguaje, anotar=anotar, ensenanza=ensenanza)
    if accion.nombre == "tallar":
        return tallar(individuo, mundo)
    if accion.nombre == "frotar_madera":
        return frotar_madera(individuo, mundo)
    if accion.nombre == "pintar":
        return pintar(individuo, mundo)
    if accion.amenaza is None:
        raise ValueError("la accion huir necesita amenaza")
    return huir(individuo, mundo, accion.amenaza, movilidad=movilidad)


def _por_id(mundo: Mundo, id_: int) -> Individuo:
    """Individuo con ese id; error si la acción social apunta a un fantasma."""
    for otro in mundo.individuos:
        if otro.id == id_:
            return otro
    raise ValueError(f"la accion social apunta a un id inexistente: {id_}")
