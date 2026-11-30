"""
Instinto: la política por defecto, determinista y sin LLM.

Decide qué verbo del vocabulario de `tribal.core.acciones` toca este tick
según la urgencia de las necesidades. Primero se cubre la sed, luego el
hambre; pero lo que ya está al alcance se aprovecha siempre, porque un
individuo que pasa junto a unas bayas con el estómago vacío no tiene motivo
para no comer. Si no hay nada urgente, deambula hacia un punto cercano o
practica lo que el lugar permite (enseñar, cuidar, hablar, pintar, tallar,
frotar madera): esa práctica es la que conecta las ramas del árbol con la
conducta que las hace avanzar.

El temperamento (`divergencia`) cambia **la conducta**, no la aptitud. En el
tramo ocioso cambia el paseo: el divergente explora un radio grande y se aparta
del vecino, el conformista se queda cerca del grupo y tiende a él. Y cuando el
hambre aprieta cambia **lo que ve**: el conformista busca comida en un radio
corto y, si no hay, vuelve al último parche que conoce; el neutro mira más
lejos; el divergente mira más lejos todavía y, si no ve nada, explora el parche
migrado más reciente (o la zona menos visitada). Esa búsqueda cuesta energía de
más, porque es viaje y no comida. Ninguno de esos efectos toca el bocado, la
sed, la cría ni el genoma.

La decisión no aplica nada al mundo: eso lo hace el motor. Lo único que
actualiza es la memoria del último parche de comida visto.

La **necesidad social** (`SimConfig.necesidad_social`, apagada por defecto) es
una rama más: cuando la carencia llega a `UMBRAL_SOCIAL` y no hay un congénere a
distancia social, se va hacia el más próximo antes de practicar o pasear. No
toca la salud ni la comida: cambia a dónde se va.
"""

from __future__ import annotations

import math

from tribal.agents import necesidades as nec
from tribal.core import acciones, recursos
from tribal.core.acciones import Accion, NombreAccion
from tribal.core.genoma import temperamento
from tribal.core.modelos import (
    Depredador,
    Individuo,
    Mundo,
    Parche,
    Recurso,
    TipoRecurso,
    TipoTile,
)

#: Radio en el que el depredador deja de ser paisaje y pasa a ser urgencia.
UMBRAL_HUIDA = 4.0
#: Al deambular, 40 % de las veces se va hacia el vecino más cercano en vez de
#: a un punto al azar: sin esa cohesión el grupo se dispersa y la calma pierde
#: los encuentros que sostienen la reproducción. El sesgo es firmado: el
#: conformista lo cobra entero y el divergente lo cobra al revés (evita).
SESGO_COHESION = 0.4
#: Divergencia en la que el paseo no tiene preferencia: ni explora ni se pega.
DIVERGENCIA_NEUTRA = 0.5
#: Radio del paseo ocioso en cada tramo del temperamento, en tiles. El
#: divergente explora lejos; el conformista se queda en el entorno del grupo.
RADIO_DEAMBULAR_CONFORMISTA = 3.0
RADIO_DEAMBULAR_NEUTRO = 5.0
RADIO_DEAMBULAR_DIVERGENTE = 10.0
#: Radio (tiles) en el que cada temperamento **ve** un parche de comida. El
#: agua no entra: es terreno y se ve desde lejos. La diferencia no es un premio,
#: es información: quien mira más lejos encuentra antes el parche que migró.
RADIO_PERCEPCION_CONFORMISTA = 4.0
RADIO_PERCEPCION_NEUTRO = 8.0
RADIO_PERCEPCION_DIVERGENTE = 14.0
#: Radio en el que un conformista copia el parche recordado de un vecino. La
#: información es del vecino, no del mapa: si el parche migró, la copia está
#: vieja y lleva a una zona agotada. Copiar mal es la desventaja del
#: conformismo bajo cambio ambiental, no una penalización al rasgo.
RADIO_IMITACION_VECINO = 8.0
#: La copia es **conformista**: se adopta el parche que recuerda la mayoría de
#: los vecinos, no el del vecino con más energía. Morgan, Suchow & Griffiths
#: (2022) muestran que la transmisión conformista —adoptar lo mayoritario—
#: bloquea los rasgos raros y puede agravar el descenso de aptitud cuando el
#: entorno cambia; por eso la frecuencia del grupo manda sobre el prestigio.

#: Se considera llegado el paseo a esta distancia del destino, en tiles.
TOLERANCIA_PASEO = 0.5


def elegir(individuo: Individuo, mundo: Mundo) -> Accion:
    """Acción que corresponde a este individuo en este tick.

    Es la política de siempre, sin reparto de excedente: los tests y los
    llamadores que no piden el mecanismo de Winterhalder (1986) no cambian.
    La necesidad social tiene su propia entrada (`elegir_con_grupo`) para no
    cambiar esta firma: hay tests que la sustituyen con `monkeypatch`.
    """
    return _elegir_base(individuo, mundo, reparto=False, buscar_grupo=False)


def elegir_sin_ensenanza(individuo: Individuo, mundo: Mundo) -> Accion:
    """La misma política con el canal de enseñanza apagado (ABLACION-001).

    Existe como entrada propia para no cambiar la firma de `elegir`, que varios
    tests sustituyen con `monkeypatch`.
    """
    return _elegir_base(individuo, mundo, reparto=False, buscar_grupo=False, ensenanza=False)


def elegir_con_reparto(individuo: Individuo, mundo: Mundo, *, ensenanza: bool = True) -> Accion:
    """La misma política con el reparto encendido (`SimConfig.reparto`).

    En el tramo ocioso, después de transmitir y cuidar, quien tiene excedente
    da una ración al vecino con hambre. No gana nada por dar: comparte el
    riesgo de que a cualquiera le toque un mal día.
    """
    return _elegir_base(individuo, mundo, reparto=True, buscar_grupo=False, ensenanza=ensenanza)


def elegir_con_grupo(
    individuo: Individuo, mundo: Mundo, *, reparto: bool = False, ensenanza: bool = True
) -> Accion:
    """La política con la necesidad social encendida (`SimConfig.necesidad_social`).

    Cuando la carencia social aprieta y no hay un congénere a distancia social,
    se va hacia el más próximo antes de practicar o pasear. `reparto` conserva
    la búsqueda de a quién dar si el mecanismo de Winterhalder está activo.
    """
    return _elegir_base(individuo, mundo, reparto=reparto, buscar_grupo=True, ensenanza=ensenanza)


def _elegir_base(
    individuo: Individuo,
    mundo: Mundo,
    *,
    reparto: bool,
    buscar_grupo: bool,
    ensenanza: bool = True,
) -> Accion:
    """Cuerpo de la política; `reparto` busca a quién dar y `buscar_grupo` enciende
    la rama de la necesidad social; `ensenanza=False` quita el canal de enseñar."""
    amenaza = depredador_cercano(individuo, mundo)
    if amenaza is not None and not nec.agotado(individuo.necesidades):
        return Accion("huir", amenaza=(amenaza.x, amenaza.y))

    # El agua es terreno: se ve desde lejos. La comida se busca en el radio del
    # temperamento, y lo que se ve se recuerda para cuando el parche se agote.
    agua = recursos.mas_cercano(mundo, individuo, (TipoRecurso.AGUA,))
    comida = recursos.mas_cercano_en_radio(
        mundo,
        individuo,
        (TipoRecurso.BAYAS, TipoRecurso.CAZA),
        radio_percepcion(individuo),
    )
    if comida is not None:
        _recordar(individuo, mundo, comida)

    if nec.sed_critica(individuo.necesidades) and _al_alcance(individuo, agua):
        return Accion("beber")

    if nec.energia_baja(individuo.necesidades) and _al_alcance(individuo, comida):
        return Accion("comer")

    if nec.sed_critica(individuo.necesidades) and agua is not None:
        return Accion("moverse", destino=(float(agua.x), float(agua.y)))

    if nec.agotado(individuo.necesidades):
        return Accion("descansar")

    if nec.energia_baja(individuo.necesidades) and comida is not None:
        return Accion("moverse", destino=(float(comida.x), float(comida.y)))

    if nec.energia_baja(individuo.necesidades):
        destino = _buscar_comida(individuo, mundo)
        if destino is not None:
            punto, explora = destino
            return Accion("moverse", destino=punto, explora=explora)

    # Con la salud por los suelos y las necesidades cubiertas, se aparta del grupo.
    if nec.salud_critica(individuo.necesidades):
        vecino = _mas_cercano(mundo, individuo)
        if vecino is not None:
            return Accion("huir", amenaza=(vecino.x, vecino.y))

    # La carencia social no resta salud: cambia a dónde se va. Sin un congénere
    # a distancia social, se busca al más cercano antes de practicar o pasear.
    # Es opt-in (`SimConfig.necesidad_social`): encendida por defecto movía la
    # invariante de crisis de `test_divergencia` (3/5 extinciones en crisis).
    if buscar_grupo and nec.social_critica(individuo.necesidades):
        congenere = _mas_cercano(mundo, individuo)
        if congenere is not None and (
            recursos.distancia(individuo.x, individuo.y, congenere.x, congenere.y)
            > acciones.DISTANCIA_SOCIAL
        ):
            return Accion("moverse", destino=(congenere.x, congenere.y))

    # El tramo ocioso —sin sed, hambre, agotamiento ni heridas— es el único en
    # el que se practica: primero transmitir, luego cuidar y, si no hay nada de
    # eso, una práctica del lugar donde está.
    if not _urgente(individuo):
        aprendiz = acciones.candidato_a_ensenar(individuo, mundo) if ensenanza else None
        if aprendiz is not None:
            return Accion("ensenar", objetivo=aprendiz.id)

        atendido = acciones.candidato_a_cuidar(individuo, mundo)
        if atendido is not None:
            return Accion("cuidar", objetivo=atendido.id)

        # Reparto de excedente (Winterhalder, 1986): quien tiene de sobra da al
        # vecino con hambre. No gana nada por dar; comparte el riesgo.
        if reparto:
            receptor = acciones.candidato_a_recibir(individuo, mundo)
            if receptor is not None:
                return Accion("compartir", objetivo=receptor.id)

        disponibles = _practicas_disponibles(individuo, mundo)
        if disponibles:
            return Accion(disponibles[(individuo.id + mundo.tick) % len(disponibles)])

    return deambular(individuo, mundo)


def radio_percepcion(individuo: Individuo) -> float:
    """Radio (tiles) en el que el temperamento ve un parche de comida.

    Es conducta: cambia **qué sabe** el individuo, no lo que rinde comérselo.
    Dos individuos con la misma hambre y el mismo recurso al alcance comen
    exactamente igual; lo que cambia es a dónde van cuando no hay nada cerca.
    """
    tramo = temperamento(individuo.genoma)
    if tramo == "divergente":
        return RADIO_PERCEPCION_DIVERGENTE
    if tramo == "conformista":
        return RADIO_PERCEPCION_CONFORMISTA
    return RADIO_PERCEPCION_NEUTRO


def _buscar_comida(individuo: Individuo, mundo: Mundo) -> tuple[tuple[float, float], bool] | None:
    """A dónde ir con hambre y sin comida a la vista.

    El conformista (y el neutro, con más radio) vuelve a su última memoria
    **mientras su parche no haya migrado**: si no ha migrado, la copia sigue
    siendo cierta aunque el consumo lo haya dejado vacío, y puede esperar la
    regeneración. Si el parche migró, la memoria está obsoleta y copia la del
    parche que recuerda la **mayoría** de sus vecinos (que puede ser igual de
    vieja): es copiar mal, no una penalización al rasgo. El divergente, si no ve
    nada, rastrea el parche migrado más reciente o el menos visitado. `None` si
    no hay a dónde ir.
    """
    if temperamento(individuo.genoma) == "divergente":
        destino = _destino_explorar(mundo, individuo)
        if destino is not None:
            return destino, True
    if _memoria_vigente(mundo, individuo) and individuo.ultimo_recurso is not None:
        return individuo.ultimo_recurso, False
    # Memoria obsoleta: copia la del parche mayoritario entre los vecinos, no su
    # posición ni la del vecino con más energía (conformidad, no prestigio). Si
    # el parche migró, el viaje lleva a una zona agotada; ese es el coste de
    # copiar información vieja.
    referente, margen = _mayoria(mundo, individuo)
    if referente is not None and referente.ultimo_recurso is not None:
        destino = referente.ultimo_recurso
        if recursos.distancia(individuo.x, individuo.y, destino[0], destino[1]) > TOLERANCIA_PASEO:
            _copiar_memoria(individuo, referente, mundo)
            mundo.margenes_copia.append(margen)
            return destino, False
    vecino = _mas_cercano(mundo, individuo)
    if vecino is not None:
        return (vecino.x, vecino.y), False
    return None


def _recordar(individuo: Individuo, mundo: Mundo, recurso: Recurso) -> None:
    """Guarda el sitio y el estado de migración del parche al verlo o usarlo.

    La experiencia local es del sitio, no del individuo: se acumula cada tick
    con el mismo parche a la vista o usado y se reinicia al cambiar de zona. Es
    lo que distingue a un demostrador que conoce el lugar de uno que acaba de
    llegar.
    """
    parche = recursos.parche_de(mundo, recurso)
    parche_id = parche.id if parche is not None else None
    if parche_id is not None and parche_id == individuo.ultimo_parche:
        individuo.experiencia_local += 1
    else:
        individuo.experiencia_local = 1 if parche_id is not None else 0
    individuo.ultimo_recurso = (float(recurso.x), float(recurso.y))
    individuo.ultimo_parche = parche_id
    individuo.ultimo_parche_migracion = parche.tick_migracion if parche is not None else -1


def _copiar_memoria(destino: Individuo, fuente: Individuo, mundo: Mundo) -> None:
    """Copia la memoria de otra persona, con su marca de migración incluida.

    Se anota si la información copiada era fiable: el parche del demostrador no
    había migrado y todavía tenía comida. Deffner et al. (2020) muestran que
    tras migrar se copia más, pero la copia no es buena por ser social: su
    fiabilidad es un dato que aquí se mide, no una suposición del motor.
    """
    destino.ultimo_recurso = fuente.ultimo_recurso
    destino.ultimo_parche = fuente.ultimo_parche
    destino.ultimo_parche_migracion = fuente.ultimo_parche_migracion
    # Copiar una ubicación no es haber estado allí: la experiencia local del
    # receptor empieza de cero, la del demostrador se conserva como dato.
    destino.experiencia_local = 0
    destino.experiencia_demostradores += max(0, fuente.experiencia_local)
    destino.copias_sociales += 1
    if _memoria_vigente(mundo, fuente) and _parche_con_comida(mundo, fuente.ultimo_parche):
        destino.copias_utiles += 1


def _parche_con_comida(mundo: Mundo, parche_id: int | None) -> bool:
    """True si ese parche existe y aún tiene comida: la copia sirve para algo."""
    if parche_id is None:
        return False
    parche = next((candidato for candidato in mundo.parches if candidato.id == parche_id), None)
    return parche is not None and recursos.abundancia(mundo, parche) > 0.0


def _memoria_vigente(mundo: Mundo, individuo: Individuo) -> bool:
    """True si el parche recordado no ha migrado desde que se guardó la memoria.

    El consumo puede vaciarlo un rato: la ubicación sigue siendo correcta y el
    conformista puede volver y esperar la regeneración. Lo que invalida la copia
    es que el parche se haya mudado.
    """
    if individuo.ultimo_recurso is None or individuo.ultimo_parche is None:
        return False
    parche = next(
        (candidato for candidato in mundo.parches if candidato.id == individuo.ultimo_parche),
        None,
    )
    return parche is not None and parche.tick_migracion == individuo.ultimo_parche_migracion


def _referente_mayoritario(mundo: Mundo, individuo: Individuo) -> Individuo | None:
    """El vecino cuya memoria comparte la mayoría del grupo; empata por energía."""
    return _mayoria(mundo, individuo)[0]


def _mayoria(mundo: Mundo, individuo: Individuo) -> tuple[Individuo | None, int]:
    """El referente mayoritario y el margen con que ganó (0 si hubo empate).

    El margen es el tamaño del grupo mayoritario menos el del segundo grupo,
    medido en el momento de la copia: es la fuerza de la conformidad. No
    interviene en la decisión —que sigue siendo la misma de siempre— ni consume
    azar; solo se devuelve para poder publicarlo.

    Conformidad mínima (Morgan et al., 2022): se copia **lo que hace la
    mayoría**, no al vecino más prestigioso. El grupo se agrupa por el parche
    recordado, no por la posición: dos vecinos que recuerdan el mismo parche
    cuentan para el mismo bando aunque no estén juntos. **El bloqueo conformista
    —copiar información obsoleta— solo puede emerger cuando ningún vecino tiene
    una memoria útil**: si alguna lo es, la mayoría se calcula entre las
    fiables y la copia no es vieja; solo si todas fallan se recurre al conjunto
    completo. Si ninguna memoria es estrictamente mayoritaria, decide el
    criterio de siempre (más energía) para no convertir un empate en una
    elección arbitraria; dentro del bando mayoritario también se copia al que
    más energía tiene.
    """
    candidatos: list[tuple[float, Individuo]] = []
    for otro in mundo.individuos:
        if otro.id == individuo.id or otro.ultimo_recurso is None:
            continue
        distancia = recursos.distancia(individuo.x, individuo.y, otro.x, otro.y)
        if distancia > RADIO_IMITACION_VECINO:
            continue
        candidatos.append((distancia, otro))
    if not candidatos:
        return None, 0
    # La conformidad no copia a ciegas una memoria caducada si hay algo mejor:
    # primero la mayoría entre las memorias todavía fiables; solo si ninguna lo
    # es se recurre al conjunto completo (el criterio de siempre para ese caso).
    fiables = [
        par
        for par in candidatos
        if _memoria_vigente(mundo, par[1]) and _parche_con_comida(mundo, par[1].ultimo_parche)
    ]
    if fiables:
        candidatos = fiables
    grupos: dict[int | None, list[tuple[float, Individuo]]] = {}
    for par in candidatos:
        grupos.setdefault(par[1].ultimo_parche, []).append(par)
    tamanos = sorted((len(vecinos) for vecinos in grupos.values()), reverse=True)
    margen = tamanos[0] - (tamanos[1] if len(tamanos) > 1 else 0)
    tamano = tamanos[0]
    mayoritarios = [vecinos for vecinos in grupos.values() if len(vecinos) == tamano]
    vecinos = min(mayoritarios, key=lambda grupo: min(par[1].id for par in grupo))
    if len(mayoritarios) > 1:
        # Empate entre memorias: manda el criterio de siempre, no un desempate
        # por cercanía que no representa a ninguna mayoría.
        vecinos = [par for grupo in mayoritarios for par in grupo]
    return max(vecinos, key=lambda par: (par[1].necesidades.energia, -par[0], -par[1].id))[
        1
    ], margen


def _destino_explorar(mundo: Mundo, individuo: Individuo) -> tuple[float, float] | None:
    """Parche de comida al que ir cuando no se ve ninguno desde donde está.

    Prioridad: el último que migró (la comida se ha mudado y el conformista no
    lo sabe) y, si no ha migrado ninguno todavía, el menos visitado —el que
    menos individuos tiene alrededor—. Solo parches con comida: mandar a
    alguien a un parche vacío no es explorar, es un paseo.
    """
    parches = [
        parche
        for parche in mundo.parches
        if parche.tipo != TipoRecurso.AGUA
        and recursos.abundancia(mundo, parche) > 0.0
        and recursos.distancia(individuo.x, individuo.y, parche.x, parche.y) > TOLERANCIA_PASEO
    ]
    if not parches:
        return None
    migrados = [parche for parche in parches if parche.tick_migracion > 0]
    if migrados:
        reciente = max(migrados, key=lambda parche: (parche.tick_migracion, parche.id))
        return (reciente.x, reciente.y)
    menos_visitado = min(
        parches,
        key=lambda parche: (
            _vecinos_en_parche(mundo, parche),
            recursos.distancia(individuo.x, individuo.y, parche.x, parche.y),
            parche.id,
        ),
    )
    return (menos_visitado.x, menos_visitado.y)


def _vecinos_en_parche(mundo: Mundo, parche: Parche) -> int:
    """Cuántos individuos hay alrededor del parche."""
    return sum(
        1
        for individuo in mundo.individuos
        if recursos.distancia(individuo.x, individuo.y, parche.x, parche.y) <= recursos.RADIO_PARCHE
    )


def _urgente(individuo: Individuo) -> bool:
    """True si hay algo que atender antes de practicar."""
    return (
        nec.sed_critica(individuo.necesidades)
        or nec.energia_baja(individuo.necesidades)
        or nec.agotado(individuo.necesidades)
        or nec.salud_critica(individuo.necesidades)
    )


def _practicas_disponibles(individuo: Individuo, mundo: Mundo) -> tuple[NombreAccion, ...]:
    """Prácticas ociosas que la situación permite, en orden fijo.

    El llamador rota con `(id + tick)` para que un mismo individuo no repita
    siempre la primera y todas las ramas tengan ocasión de avanzar.
    """
    disponibles: list[NombreAccion] = []
    if acciones.vecino(individuo, mundo) is not None:
        disponibles.append("hablar")
    if acciones.junto_a(mundo, individuo, TipoTile.BOSQUE, TipoTile.AGUA):
        disponibles.append("pintar")
    if acciones.junto_a(mundo, individuo, TipoTile.BOSQUE):
        disponibles.extend(("tallar", "frotar_madera"))
    return tuple(disponibles)


def deambular(individuo: Individuo, mundo: Mundo) -> Accion:
    """Un paso hacia un punto cercano; el descanso activo de la política."""
    return Accion("moverse", destino=_punto_errante(individuo, mundo))


def radio_deambular(individuo: Individuo) -> float:
    """Radio del paseo ocioso, en tiles: crece con `divergencia`.

    Es conducta, no aptitud: el divergente explora lejos y el conformista se
    queda alrededor del grupo. La interpolación es lineal por tramos, con
    `DIVERGENCIA_NEUTRA` como bisagra, para que no haya saltos al cruzar los
    umbrales del temperamento.
    """
    divergencia = individuo.genoma.divergencia
    if divergencia <= DIVERGENCIA_NEUTRA:
        avance = divergencia / DIVERGENCIA_NEUTRA
        return RADIO_DEAMBULAR_CONFORMISTA + avance * (
            RADIO_DEAMBULAR_NEUTRO - RADIO_DEAMBULAR_CONFORMISTA
        )
    avance = (divergencia - DIVERGENCIA_NEUTRA) / (1.0 - DIVERGENCIA_NEUTRA)
    return RADIO_DEAMBULAR_NEUTRO + avance * (RADIO_DEAMBULAR_DIVERGENTE - RADIO_DEAMBULAR_NEUTRO)


def _al_alcance(individuo: Individuo, recurso: Recurso | None) -> bool:
    return recurso is not None and recursos.en_alcance(individuo, recurso)


def depredador_cercano(individuo: Individuo, mundo: Mundo) -> Depredador | None:
    """El depredador más próximo, si está dentro del radio de huida."""
    if not mundo.depredadores:
        return None
    cercano = min(
        mundo.depredadores,
        key=lambda depredador: recursos.distancia(
            individuo.x, individuo.y, depredador.x, depredador.y
        ),
    )
    distancia = recursos.distancia(individuo.x, individuo.y, cercano.x, cercano.y)
    return cercano if distancia <= UMBRAL_HUIDA else None


def _mas_cercano(mundo: Mundo, individuo: Individuo) -> Individuo | None:
    otros = [otro for otro in mundo.individuos if otro.id != individuo.id]
    if not otros:
        return None
    return min(
        otros,
        key=lambda otro: (recursos.distancia(individuo.x, individuo.y, otro.x, otro.y), otro.id),
    )


def _punto_errante(individuo: Individuo, mundo: Mundo) -> tuple[float, float]:
    """Destino de un paso ocioso, con el sesgo de cohesión del temperamento.

    El paseo puro dispersa al grupo; el sesgo de cohesión lo mantiene cerca.
    Ese sesgo es firmado: el conformista tiende al vecino más cercano y el
    divergente se aparta de él. El conformista va al vecino en el acto —su
    paseo no acumula rumbo—; el resto recuerda el destino hasta llegar, así
    que un radio grande es un rumbo largo y no difusión. Dos individuos con la
    misma semilla no caminan igual según su `divergencia`.
    """
    vecino = _mas_cercano(mundo, individuo)
    sesgo = SESGO_COHESION * (1.0 - 2.0 * individuo.genoma.divergencia)
    if vecino is not None and sesgo > 0.0 and mundo.azar.random() < sesgo:
        individuo.paseo = None
        return vecino.x, vecino.y
    paseo = individuo.paseo
    if paseo is None or _distancia(individuo, paseo) <= TOLERANCIA_PASEO:
        paseo = _nuevo_destino(individuo, mundo, vecino, sesgo)
        if _distancia(individuo, paseo) <= TOLERANCIA_PASEO:
            # Un destino encima de uno mismo no es un rumbo: se pasea al azar.
            paseo = _paseo_al_azar(individuo, mundo)
        individuo.paseo = paseo
    return paseo


def _nuevo_destino(
    individuo: Individuo, mundo: Mundo, vecino: Individuo | None, sesgo: float
) -> tuple[float, float]:
    """Elige el próximo destino del paseo: lejos del vecino, o al azar."""
    radio = radio_deambular(individuo)
    if vecino is not None and sesgo < 0.0 and mundo.azar.random() < -sesgo:
        # Evitación: un punto al otro lado, a radio de paseo del vecino.
        dx = individuo.x - vecino.x
        dy = individuo.y - vecino.y
        norma = math.hypot(dx, dy) or 1.0
        return (
            min(max(individuo.x + radio * dx / norma, 0.0), float(mundo.ancho - 1)),
            min(max(individuo.y + radio * dy / norma, 0.0), float(mundo.alto - 1)),
        )
    return _paseo_al_azar(individuo, mundo)


def _paseo_al_azar(individuo: Individuo, mundo: Mundo) -> tuple[float, float]:
    """Un punto uniforme dentro del radio de paseo del individuo."""
    radio = radio_deambular(individuo)
    x = individuo.x + mundo.azar.uniform(-radio, radio)
    y = individuo.y + mundo.azar.uniform(-radio, radio)
    return (
        min(max(x, 0.0), float(mundo.ancho - 1)),
        min(max(y, 0.0), float(mundo.alto - 1)),
    )


def _distancia(individuo: Individuo, punto: tuple[float, float]) -> float:
    return recursos.distancia(individuo.x, individuo.y, punto[0], punto[1])
