"""
Render top-down en pixel art. Los tiles, personajes y props salen del kit de
`docs/art` si está; si falta un PNG, cada pieza cae al dibujo procedural de 8 px
(ampliado ×2) que había antes. Todas las superficies se cachean. La UI solo lee
el mundo y devuelve una `Surface`; quién la pinta en pantalla es `tribal.ui.app`.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import cache, lru_cache

import pygame

from tribal.core.genoma import temperamento
from tribal.core.modelos import MADUREZ_TICKS, TILE_PX, Individuo, Mundo, TipoRecurso, TipoTile
from tribal.ui import assets

#: Franja superior con tick, población y medias.
ALTO_HUD = 14

#: Los sprites procedurales de respaldo se dibujan a 8 px y se escalan ×2 si
#: `TILE_PX` es 16, para que el fallback se vea como el de siempre, ampliado.
_LADO_BASE = 8

#: Lado visible de un personaje: 24 px, centrado en el tile y con los pies en
#: su borde inferior, así que crece hacia arriba y hacia los lados.
LADO_SPRITE = assets.LADO_SPRITE

#: Rotación del kit (columna de la hoja de 48 px) para cada dirección de
#: movimiento. El orden es el de `docs/art/README.md` §6.4: sur, sureste, este,
#: noreste, norte, noroeste, oeste, suroeste.
_ROTACION = {
    (0, 1): 0,
    (1, 1): 1,
    (1, 0): 2,
    (1, -1): 3,
    (0, -1): 4,
    (-1, -1): 5,
    (-1, 0): 6,
    (-1, 1): 7,
}

#: Edad (dos madureces cumplidas) a partir de la cual el sprite es el anciano.
EDAD_ANCIANO = 2 * MADUREZ_TICKS

#: Terreno de cada `TipoTile` en el kit (ver `assets._TILE`). No hay `TIERRA`.
_TILE_KIT = {
    TipoTile.HIERBA: "hierba",
    TipoTile.AGUA: "agua",
    TipoTile.BOSQUE: "bosque",
}

#: Prop que se pinta en el centro de cada parche con comida. El agua se ve por
#: el tileset, así que no lleva prop.
_PROP_PARCHE = {
    TipoRecurso.BAYAS: "bayas",
    TipoRecurso.CAZA: "rocas",
}
COLOR_HUD = (26, 26, 30)
COLOR_TEXTO = (232, 226, 210)
#: Teclas que atiende `tribal.ui.app.bucle`.
AYUDA_TECLAS = "ESPACIO pausa  1/2/3 velocidad  +/- zoom  F5 guardar  ESC salir"

_HIERBA = [(74, 140, 72), (82, 148, 76), (68, 132, 68)]
_HIERBA_PUNTO = (54, 112, 58)
#: Matas de hierba por variante: puntos sueltos, no una trama repetida.
_PUNTOS_HIERBA = (
    ((1, 3), (5, 6), (3, 1)),
    ((6, 2), (2, 6), (4, 4)),
    ((0, 5), (4, 0), (7, 3)),
)
_AGUA = [(40, 96, 168), (48, 106, 182)]
_AGUA_BRILLO = (86, 152, 208)
_TRONCO = (88, 62, 38)
_COPA = [(32, 92, 46), (40, 104, 52)]
_BAYA = (196, 48, 52)
_CAZA = (150, 112, 62)
_PIEL = (232, 190, 150)
_PELO = (44, 30, 22)
_PIERNAS = (58, 48, 40)
_TUNICA = {"m": (146, 88, 46), "f": (170, 66, 60)}
#: Depredador: pelaje oscuro y ojo rojo, para no confundirlo con la tribu.
_PELAJE = (66, 58, 52)
_PELAJE_CLARO = (92, 80, 70)
_OJO = (214, 54, 42)
#: Tinte de estación sobre el mapa: (color, alfa). Primavera y verano no llevan.
_TINTE_ESTACION = {
    "otono": ((204, 132, 44), 30),
    "invierno": ((150, 190, 226), 38),
}
#: Marcador del centro de cada parche; gris si está agotado (no da de comer).
_PARCHE = {
    TipoRecurso.AGUA: (86, 152, 208),
    TipoRecurso.BAYAS: (208, 72, 64),
    TipoRecurso.CAZA: (168, 124, 70),
}
_PARCHE_AGOTADO = (96, 96, 96)


def tamano_ventana(mundo: Mundo) -> tuple[int, int]:
    return (mundo.ancho * TILE_PX, mundo.alto * TILE_PX + ALTO_HUD)


def personaje_para(individuo: Individuo) -> str:
    """Rol visual determinista; el modelo no tiene campo de rol.

    Orden fijo de precedencia: anciano por edad → chamán si el temperamento es
    divergente (el que prueba combinaciones nuevas) o si sabe enseñar (rama de
    lenguaje) → recolectora si es mujer, cazador si es hombre. Edad y sexo
    mandan sobre el genoma; el genoma solo promociona a chamán al divergente.
    """
    if individuo.edad >= EDAD_ANCIANO:
        return "anciano"
    if temperamento(individuo.genoma) == "divergente":
        return "chaman"
    if individuo.habilidades.sabe("ensenar"):
        return "chaman"
    return "recolectora" if individuo.sexo == "f" else "cazador"


def _escalar(base: pygame.Surface) -> pygame.Surface:
    """Amplía un sprite procedural de 8 px por el factor entero de `TILE_PX`."""
    factor = TILE_PX // _LADO_BASE
    if factor == 1:
        return base
    return pygame.transform.scale(base, (base.get_width() * factor, base.get_height() * factor))


def _escalar_personaje(base: pygame.Surface) -> pygame.Surface:
    """Amplía un personaje procedural de 8 px a `LADO_SPRITE` y lo ancla por los pies."""
    factor = LADO_SPRITE // _LADO_BASE
    return assets.anclar(
        pygame.transform.scale(base, (base.get_width() * factor, base.get_height() * factor))
    )


def direccion(dx: float, dy: float) -> int | None:
    """Rotación de 8 de un desplazamiento (dx, dy); `None` si no hubo movimiento.

    Es el signo de cada eje, no el ángulo: un paso casi recto pero con algo de
    deriva usa la celda diagonal, que es la que le toca de verdad.
    """
    if dx == 0 and dy == 0:
        return None
    return _ROTACION[((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))]


def _posicion_sprite(individuo: Individuo) -> tuple[int, int]:
    """Esquina del sprite: centrado en el tile y con los pies en su borde inferior.

    Los individuos se solapan con los tiles vecinos porque el sprite mide más
    que un tile: es lo que se busca, y el HUD se pinta después para quedar encima.
    """
    return (
        int(individuo.x * TILE_PX) + (TILE_PX - LADO_SPRITE) // 2,
        ALTO_HUD + int(individuo.y * TILE_PX) + TILE_PX - LADO_SPRITE,
    )


def texto_hud(
    mundo: Mundo, nodos: int | None = None, era: str | None = None, estado: str | None = None
) -> str:
    """Línea del HUD: lo que el proyecto mide, con `—`/`n/a` cuando falta el dato.

    Es una función pura: el HUD lee el mundo y los datos culturales que le pasa
    la app, nunca los calcula ni los modifica. `estado` es el texto de la vista
    (pausa, velocidad, zoom, avisos) que solo se pinta.
    """
    vivos = mundo.individuos
    if vivos:
        energia = f"{sum(individuo.necesidades.energia for individuo in vivos) / len(vivos):.0f}"
        sed = f"{sum(individuo.necesidades.sed for individuo in vivos) / len(vivos):.0f}"
    else:
        energia = sed = "n/a"
    texto = f"tick {mundo.tick}  pob {len(vivos)}  energia {energia}  sed {sed}"
    if mundo.estacion:
        texto += f"  est {mundo.estacion}"
    texto += f"  nodos {nodos if nodos is not None else '—'}"
    texto += f"  era {era or '—'}"
    if estado:
        texto += f"  {estado}"
    return texto


def dibujar_frame(
    mundo: Mundo,
    nodos: int | None = None,
    era: str | None = None,
    estado: str | None = None,
    direcciones: dict[int, int] | None = None,
) -> pygame.Surface:
    """Dibuja el mundo entero en una Surface nueva (no toca el estado del mundo).

    `nodos` y `era` son datos culturales que solo se pintan; sin ellos el HUD
    muestra `—` y el frame es el mismo que sin HUD cultural. `estado` añade a
    la línea la pausa, la velocidad y el zoom que lleva la app. `direcciones` es
    la rotación de 8 de cada individuo (`id` → 0..7) que recuerda la app; sin
    ella todos miran al sur, la celda 0 del kit.
    """
    lienzo = pygame.Surface(tamano_ventana(mundo))
    lienzo.fill(COLOR_HUD)

    lienzo.blit(_capa_estatica(*_clave_capa(mundo)), (0, ALTO_HUD))

    for recurso in mundo.recursos:
        if recurso.tipo == TipoRecurso.BAYAS and recurso.cantidad > 0:
            lienzo.blit(_marcador_bayas(), (recurso.x * TILE_PX, ALTO_HUD + recurso.y * TILE_PX))
        elif recurso.tipo == TipoRecurso.CAZA and recurso.cantidad > 0:
            lienzo.blit(_marcador_caza(), (recurso.x * TILE_PX, ALTO_HUD + recurso.y * TILE_PX))

    giros = direcciones or {}
    for individuo in mundo.individuos:
        cria = individuo.edad < individuo.madurez
        if cria:
            sprite = _sprite_cria(individuo.sexo)
        else:
            sprite = _sprite(personaje_para(individuo), giros.get(individuo.id, 0))
        lienzo.blit(sprite, _posicion_sprite(individuo))

    for depredador in mundo.depredadores:
        lienzo.blit(
            _sprite_depredador(),
            (int(depredador.x * TILE_PX), ALTO_HUD + int(depredador.y * TILE_PX)),
        )

    _dibujar_hud(lienzo, mundo, nodos, era, estado)
    return lienzo


def _clave_capa(
    mundo: Mundo,
) -> tuple[
    int,
    int,
    tuple[tuple[TipoTile, ...], ...],
    str | None,
    tuple[tuple[TipoRecurso, float, float, bool], ...],
]:
    """Lo que identifica la capa estática: su **contenido**, no el objeto mundo.

    `id(mundo)` sería una trampa: la dirección de un `Mundo` liberado se
    reutiliza y dos partidas distintas acabarían compartiendo terreno. La
    clave es el mapa de tiles, la estación y el estado visible de cada parche.
    """
    return (
        mundo.ancho,
        mundo.alto,
        tuple(tuple(fila) for fila in mundo.tiles),
        mundo.estacion,
        _parches_visibles(mundo),
    )


def _parches_visibles(mundo: Mundo) -> tuple[tuple[TipoRecurso, float, float, bool], ...]:
    """Tipo, centro y si conserva comida de cada parche: lo que se pinta de él.

    Es la parte de la capa estática que cambia con el tiempo: un parche agotado
    pinta el punto gris y, cuando migra, se mueve.
    """
    con_comida = {recurso.id for recurso in mundo.recursos if recurso.cantidad > 0}
    return tuple(
        (parche.tipo, parche.x, parche.y, any(fuente in con_comida for fuente in parche.fuentes))
        for parche in mundo.parches
    )


@lru_cache(maxsize=4)
def _capa_estatica(
    ancho: int,
    alto: int,
    tiles: tuple[tuple[TipoTile, ...], ...],
    estacion: str | None,
    parches: tuple[tuple[TipoRecurso, float, float, bool], ...],
) -> pygame.Surface:
    """Terreno ya pintado: tiles, bosque, tinte y parches, sin HUD ni actores.

    Se dibuja **una vez por contenido** y se reutiliza entre frames. Lo que
    cambia cada tick (individuos, depredadores, marcadores de recursos y HUD)
    queda fuera. El tinte y los parches entran porque la estación y el
    agotamiento son estado del mundo, y por eso forman parte de la clave:
    cuando cambian, la capa se repinta sola.
    """
    lienzo = pygame.Surface((ancho * TILE_PX, alto * TILE_PX))
    _pintar_tiles(lienzo, tiles)
    _dibujar_bosque(lienzo, tiles)
    _tinte_estacion(lienzo, ancho, alto, estacion)
    _dibujar_parches(lienzo, parches)
    return lienzo


def _pintar_tiles(lienzo: pygame.Surface, tiles: Sequence[Sequence[TipoTile]]) -> None:
    """Los 2.040 blits del terreno: el trozo caro que se cachea."""
    for y, fila in enumerate(tiles):
        for x, tipo in enumerate(fila):
            hoja, mascara = _wang_en(tiles, x, y, tipo)
            lienzo.blit(_tile_vecino(tipo, hoja, mascara), (x * TILE_PX, y * TILE_PX))


def _tinte_estacion(lienzo: pygame.Surface, ancho: int, alto: int, estacion: str | None) -> None:
    """Velo de color sobre el mapa en otoño e invierno: la estación se ve."""
    tinte = _TINTE_ESTACION.get(estacion or "")
    if tinte is None:
        return
    color, alfa = tinte
    velo = pygame.Surface((ancho * TILE_PX, alto * TILE_PX), pygame.SRCALPHA)
    velo.fill((*color, alfa))
    lienzo.blit(velo, (0, 0))


def _dibujar_parches(
    lienzo: pygame.Surface, parches: Sequence[tuple[TipoRecurso, float, float, bool]]
) -> None:
    """Prop del kit en el centro de cada parche; punto 2×2 si no hay arte.

    El punto sigue siendo el respaldo (y la marca de parche agotado), así que
    sin `docs/art` el resultado es el de antes.
    """
    for tipo, x, y, lleno in parches:
        prop = None
        if lleno:
            nombre = _PROP_PARCHE.get(tipo)
            prop = assets.prop(nombre) if nombre else None
        if prop is not None:
            lienzo.blit(
                prop,
                (
                    int(x * TILE_PX) + (TILE_PX - prop.get_width()) // 2,
                    int(y * TILE_PX) + (TILE_PX - prop.get_height()) // 2,
                ),
            )
            continue
        color = _PARCHE[tipo] if lleno else _PARCHE_AGOTADO
        lienzo.fill(color, pygame.Rect(int(x * TILE_PX), int(y * TILE_PX), 2, 2))


def _mascara(norte: bool, sur: bool, este: bool, oeste: bool) -> int:
    """Máscara Wang de las esquinas `upper`: bit0 = SE, bit1 = SO, bit2 = NE, bit3 = NO.

    Una esquina es `upper` si lo son las dos direcciones que la tocan: con solo
    los cuatro vecinos, un borde recto no puede pintarse como esquina.
    Es el mismo orden con el que el JSON del tileset nombra los tiles `wang_N`.
    """
    return (
        (1 if sur and este else 0)
        | (2 if sur and oeste else 0)
        | (4 if norte and este else 0)
        | (8 if norte and oeste else 0)
    )


def _vecino(tiles: Sequence[Sequence[TipoTile]], x: int, y: int, tipo: TipoTile) -> TipoTile:
    """Tile en (x, y); fuera del mapa cuenta como el propio `tipo`."""
    if 0 <= y < len(tiles) and 0 <= x < len(tiles[y]):
        return tiles[y][x]
    return tipo


def _wang(mundo: Mundo, x: int, y: int, tipo: TipoTile) -> tuple[str, int]:
    """Hoja Wang y máscara del tile: la esquina es `upper` si no toca el terreno inferior."""
    return _wang_en(mundo.tiles, x, y, tipo)


def _wang_en(
    tiles: Sequence[Sequence[TipoTile]], x: int, y: int, tipo: TipoTile
) -> tuple[str, int]:
    """`_wang` sobre un mapa ya materializado (la clave cacheada, no el `Mundo`)."""
    if tipo == TipoTile.BOSQUE:
        hoja, inferior = "hierba-bosque", TipoTile.BOSQUE
    else:
        hoja, inferior = "agua-hierba", TipoTile.AGUA
    mascara = _mascara(
        _vecino(tiles, x, y - 1, tipo) != inferior,
        _vecino(tiles, x, y + 1, tipo) != inferior,
        _vecino(tiles, x + 1, y, tipo) != inferior,
        _vecino(tiles, x - 1, y, tipo) != inferior,
    )
    return hoja, mascara


def _dibujar_bosque(lienzo: pygame.Surface, tiles: Sequence[Sequence[TipoTile]]) -> None:
    """Acacia determinista en el bosque: un árbol cada `(x*31 + y*17) % 3 == 0`."""
    arbol = assets.prop("acacia")
    if arbol is None:
        arbol = _arbol()
    for y, fila in enumerate(tiles):
        for x, tipo in enumerate(fila):
            if tipo != TipoTile.BOSQUE or (x * 31 + y * 17) % 3:
                continue
            lienzo.blit(
                arbol,
                (
                    x * TILE_PX + (TILE_PX - arbol.get_width()) // 2,
                    y * TILE_PX + (TILE_PX - arbol.get_height()) // 2,
                ),
            )


def _dibujar_hud(
    lienzo: pygame.Surface,
    mundo: Mundo,
    nodos: int | None = None,
    era: str | None = None,
    estado: str | None = None,
) -> None:
    """Dos líneas: las medidas arriba y la ayuda de teclas abajo, sobre el mapa."""
    fuente = _fuente()
    lienzo.blit(fuente.render(texto_hud(mundo, nodos, era, estado), False, COLOR_TEXTO), (3, 2))
    ayuda = fuente.render(AYUDA_TECLAS, False, COLOR_TEXTO)
    borde = pygame.Rect(
        0,
        lienzo.get_height() - ayuda.get_height() - 2,
        ayuda.get_width() + 6,
        ayuda.get_height() + 2,
    )
    lienzo.fill(COLOR_HUD, borde)
    lienzo.blit(ayuda, (3, borde.y + 1))


@cache
def _tile(tipo: TipoTile, variante: int) -> pygame.Surface:
    kit = assets.tile(_TILE_KIT[tipo])
    if kit is not None:
        return kit

    base = pygame.Surface((_LADO_BASE, _LADO_BASE))
    if tipo == TipoTile.AGUA:
        base.fill(_AGUA[variante % len(_AGUA)])
        for x in range(1, 7, 3):
            base.set_at((x, 2 + (variante % 2) * 3), _AGUA_BRILLO)
            base.set_at((x + 1, 2 + (variante % 2) * 3), _AGUA_BRILLO)
        return _escalar(base)

    base.fill(_HIERBA[variante % len(_HIERBA)])
    if tipo == TipoTile.HIERBA:
        for x, y in _PUNTOS_HIERBA[variante % len(_PUNTOS_HIERBA)]:
            base.set_at((x, y), _HIERBA_PUNTO)
        return _escalar(base)

    # Bosque: suelo de hierba con un árbol encima.
    pygame.draw.rect(base, _TRONCO, pygame.Rect(3, 5, 2, 3))
    pygame.draw.rect(base, _COPA[variante % len(_COPA)], pygame.Rect(1, 1, 6, 4))
    pygame.draw.rect(base, _COPA[(variante + 1) % len(_COPA)], pygame.Rect(2, 2, 4, 2))
    return _escalar(base)


@cache
def _tile_vecino(tipo: TipoTile, hoja: str, mascara: int) -> pygame.Surface:
    """Tile del kit elegido por los vecinos; procedural de siempre si falta el tileset."""
    kit = assets.tile_wang(hoja, mascara)
    if kit is not None:
        return kit
    return _tile(tipo, mascara % 3)


@cache
def _arbol() -> pygame.Surface:
    """Árbol procedural si falta `props/acacia.png`: la copa del tile de bosque."""
    base = pygame.Surface((_LADO_BASE, _LADO_BASE), pygame.SRCALPHA)
    pygame.draw.rect(base, _TRONCO, pygame.Rect(3, 5, 2, 3))
    pygame.draw.rect(base, _COPA[0], pygame.Rect(1, 1, 6, 4))
    pygame.draw.rect(base, _COPA[1], pygame.Rect(2, 2, 4, 2))
    return _escalar(base)


@cache
def _sprite(rol: str, rotacion: int = 0) -> pygame.Surface:
    """Adulto: celda del kit si existe, si no el humano procedural ampliado."""
    kit = assets.personaje(rol, rotacion)
    if kit is not None:
        return kit

    base = pygame.Surface((_LADO_BASE, _LADO_BASE + 1), pygame.SRCALPHA)
    tela = _TUNICA["f" if rol == "recolectora" else "m"]
    pygame.draw.rect(base, _PELO, pygame.Rect(3, 1, 2, 1))
    pygame.draw.rect(base, _PIEL, pygame.Rect(3, 2, 2, 2))
    pygame.draw.rect(base, tela, pygame.Rect(2, 4, 4, 3))
    pygame.draw.rect(base, _PIEL, pygame.Rect(1, 4, 1, 2))
    pygame.draw.rect(base, _PIEL, pygame.Rect(6, 4, 1, 2))
    pygame.draw.rect(base, _PIERNAS, pygame.Rect(2, 7, 1, 2))
    pygame.draw.rect(base, _PIERNAS, pygame.Rect(5, 7, 1, 2))
    return _escalar_personaje(base)


@cache
def _sprite_cria(sexo: str) -> pygame.Surface:
    """Cría: misma paleta que el adulto, un tercio más baja."""
    base = pygame.Surface((_LADO_BASE, _LADO_BASE), pygame.SRCALPHA)
    pygame.draw.rect(base, _PELO, pygame.Rect(3, 3, 2, 1))
    pygame.draw.rect(base, _PIEL, pygame.Rect(3, 4, 2, 1))
    pygame.draw.rect(base, _TUNICA[sexo], pygame.Rect(2, 5, 4, 2))
    pygame.draw.rect(base, _PIERNAS, pygame.Rect(3, 7, 1, 1))
    pygame.draw.rect(base, _PIERNAS, pygame.Rect(4, 7, 1, 1))
    return _escalar_personaje(base)


@cache
def _sprite_depredador() -> pygame.Surface:
    """Cuadrúpedo de 8x6: lomo oscuro, cabeza a la derecha y ojo rojo."""
    base = pygame.Surface((8, 6), pygame.SRCALPHA)
    pygame.draw.rect(base, _PELAJE, pygame.Rect(0, 2, 8, 3))
    pygame.draw.rect(base, _PELAJE_CLARO, pygame.Rect(0, 2, 5, 1))
    pygame.draw.rect(base, _PELAJE, pygame.Rect(5, 0, 3, 3))
    pygame.draw.rect(base, _PELAJE_CLARO, pygame.Rect(7, 0, 1, 1))
    pygame.draw.rect(base, _OJO, pygame.Rect(6, 1, 1, 1))
    pygame.draw.rect(base, _PELAJE, pygame.Rect(1, 4, 1, 2))
    pygame.draw.rect(base, _PELAJE, pygame.Rect(6, 4, 1, 2))
    return _escalar(base)


@cache
def _marcador_bayas() -> pygame.Surface:
    base = pygame.Surface((_LADO_BASE, 4), pygame.SRCALPHA)
    pygame.draw.rect(base, _BAYA, pygame.Rect(2, 1, 2, 2))
    pygame.draw.rect(base, _BAYA, pygame.Rect(5, 0, 1, 1))
    pygame.draw.rect(base, _BAYA, pygame.Rect(1, 2, 1, 1))
    return _escalar(base)


@cache
def _marcador_caza() -> pygame.Surface:
    base = pygame.Surface((_LADO_BASE, _LADO_BASE), pygame.SRCALPHA)
    pygame.draw.rect(base, _CAZA, pygame.Rect(1, 5, 5, 2))
    pygame.draw.rect(base, _CAZA, pygame.Rect(4, 4, 2, 1))
    return _escalar(base)


@lru_cache(maxsize=1)
def _fuente() -> pygame.font.Font:
    pygame.font.init()
    return pygame.font.SysFont(None, 14)
