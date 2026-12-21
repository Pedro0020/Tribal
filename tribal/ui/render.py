"""
Render top-down en pixel art. Los tiles, personajes y props salen del kit de
`docs/art` si está; si falta un PNG, cada pieza cae al dibujo procedural de 8 px
(ampliado ×2) que había antes. Todas las superficies se cachean. La UI solo lee
el mundo y devuelve una `Surface`; quién la pinta en pantalla es `tribal.ui.app`.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterator, Sequence
from functools import cache, lru_cache
from itertools import combinations
from typing import NamedTuple

import pygame

from tribal.core import mundo as nucleo_mundo
from tribal.core.genoma import temperamento
from tribal.core.modelos import MADUREZ_TICKS, TILE_PX, Individuo, Mundo, TipoRecurso, TipoTile
from tribal.culture.diario import Entrada
from tribal.ui import assets

#: Franja superior con tick, población y medias.
ALTO_HUD = 14
#: Banda inferior con la ayuda de teclas, fuera del mapa.
ALTO_AYUDA = 14
#: Banda de crónica entre el mapa y la ayuda: `LINEAS_CRONICA` líneas de 12 px.
LINEAS_CRONICA = 5
ALTO_LINEA = 12
ALTO_CRONICA = LINEAS_CRONICA * ALTO_LINEA
#: Ticks que una entrada del diario sigue en pantalla (3 s a 60 fps).
DURACION_CRONICA = 180
#: Caracteres máximos del texto de una entrada en la banda de crónica.
ANCHO_TEXTO_CRONICA = 90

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
#: Tres tipis alrededor del fuego, como en el mockup del kit (docs/art/README.md §5.3).
N_TIPIS = 3
#: Sales distintas para que cueva y sílex no elijan la misma celda por hash.
_HASH_CUEVA = 0x4355
_HASH_SILEX = 0x5349


class PropEscena(NamedTuple):
    """Prop del campamento: nombre de sprite del kit y celda donde se ancla."""

    nombre: str
    x: int
    y: int


COLOR_HUD = (26, 26, 30)
COLOR_TEXTO = (232, 226, 210)
#: Teclas que atiende `tribal.ui.app.bucle`.
AYUDA_TECLAS = "ESPACIO pausa  1/2/3 velocidad  +/- zoom  F5 guardar  ESC salir"

#: Los 20 colores de `docs/art/palette.json` (Paleolítico 20). Todo lo que se
#: dibuja procedural —terreno, props, marcadores y personajes— sale de aquí.
_INK = (24, 16, 16)
_SOMBRA = (48, 32, 32)
_CORTEZA = (88, 56, 48)
_CUERO = (144, 112, 64)
_TAN = (176, 112, 56)
_ARENA = (200, 128, 64)
_HUESO = (224, 195, 154)
_HUESO_CLARO = (242, 230, 201)
_BOSQUE = (40, 64, 40)
_HIERBA_OSCURA = (72, 96, 40)
_HIERBA_CLARA = (112, 140, 60)
_HOJA = (154, 174, 62)
_AGUA_OSCURA = (48, 80, 88)
_AGUA_COLOR = (56, 104, 120)
_AGUA_CLARA = (112, 160, 176)
_PIEDRA_OSCURA = (94, 90, 82)
_PIEDRA = (141, 138, 128)
_TIERRA_ROJA = (168, 64, 44)
_BRASA = (224, 144, 64)
_LLAMA = (244, 201, 93)

_HIERBA = [_HIERBA_CLARA, _HIERBA_OSCURA, _HOJA]
_HIERBA_PUNTO = _HIERBA_OSCURA
#: Matas de hierba por variante: puntos sueltos, no una trama repetida.
_PUNTOS_HIERBA = (
    ((1, 3), (5, 6), (3, 1)),
    ((6, 2), (2, 6), (4, 4)),
    ((0, 5), (4, 0), (7, 3)),
)
_AGUA = [_AGUA_OSCURA, _AGUA_COLOR]
_AGUA_BRILLO = _AGUA_CLARA
_TRONCO = _CORTEZA
_COPA = [_BOSQUE, _HIERBA_OSCURA]
_BAYA = _TIERRA_ROJA
_CAZA = _CUERO
_PIEL = _HUESO
_PELO = _SOMBRA
_PIERNAS = _CORTEZA
_TUNICA = {"m": _TAN, "f": _TIERRA_ROJA}
#: Depredador: pelaje oscuro y ojo rojo, para no confundirlo con la tribu.
_PELAJE = _PIEDRA_OSCURA
_PELAJE_CLARO = _PIEDRA
_OJO = _TIERRA_ROJA
#: Tinte de estación sobre el mapa: mapa de color a color dentro de la paleta,
#: sin alfa ni mezcla (regla 2 del kit). Primavera y verano no llevan.
_TINTE_ESTACION = {
    "otono": {
        _HIERBA_CLARA: _CUERO,
        _HIERBA_OSCURA: _CORTEZA,
        _HOJA: _ARENA,
        _BOSQUE: _CORTEZA,
    },
    "invierno": {
        _HIERBA_CLARA: _PIEDRA,
        _HIERBA_OSCURA: _PIEDRA_OSCURA,
        _HOJA: _HUESO,
        _BOSQUE: _PIEDRA_OSCURA,
    },
}
#: Marcador del centro de cada parche; gris si está agotado (no da de comer).
_PARCHE = {
    TipoRecurso.AGUA: _AGUA_CLARA,
    TipoRecurso.BAYAS: _TIERRA_ROJA,
    TipoRecurso.CAZA: _CUERO,
}
_PARCHE_AGOTADO = _PIEDRA_OSCURA

#: Tonos de la hierba, de oscuro a claro: los tres verdes de la paleta.
_TONOS_HIERBA = (_HIERBA_OSCURA, _HIERBA_CLARA, _HOJA)
#: Niveles de dithering por pareja de tonos (8 oscuro→claro + 8 claro→hoja).
_NIVELES_HIERBA = 8
#: Desviación con la que se normaliza el ruido a uniforme (CDF normal): el
#: ruido de valor se concentra en 0,5 y sin esto los niveles se apelmazaban
#: en los extremos y grass-light se comía más de la mitad del mapa.
_SIGMA_HIERBA = 0.20
#: Corte entre la pareja oscuro→claro y la pareja claro→hoja, ya normalizado.
#: En 0,75 los tres verdes quedan ~37,5 / 50 / 12,5 % de la hierba.
_CORTE_HIERBA = 0.75
#: Lado de una celda de hierba procedural; coincide con el tile del kit.
_LADO_HIERBA = 16
#: Anchura (en tiles) de la mancha de ruido que guía el dithering.
_MANCHA_HIERBA = 10


def _hash_entero(x: int, y: int, semilla: int) -> int:
    """Hash entero determinista: no depende de `hash()`, que cambia por proceso."""
    n = (x * 374761393 + y * 668265263 + semilla * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return n ^ (n >> 16)


def _valor_noise(x: int, y: int) -> float:
    """Ruido de valor interpolado en [0, 1): manchas coherentes de `_MANCHA_HIERBA`."""
    gx, gy = x // _MANCHA_HIERBA, y // _MANCHA_HIERBA
    fx = (x % _MANCHA_HIERBA) / _MANCHA_HIERBA
    fy = (y % _MANCHA_HIERBA) / _MANCHA_HIERBA
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)

    def esquina(ix: int, iy: int) -> float:
        return (_hash_entero(ix, iy, 7) & 0xFFFF) / 0xFFFF

    arriba = esquina(gx, gy) * (1.0 - sx) + esquina(gx + 1, gy) * sx
    abajo = esquina(gx, gy + 1) * (1.0 - sx) + esquina(gx + 1, gy + 1) * sx
    return arriba * (1.0 - sy) + abajo * sy


def _variante_hierba(x: int, y: int) -> int:
    """Nivel de dithering (0..15) de la hierba en (x, y).

    0..7 mezclan grass-dark → grass-light; 8..15, grass-light → leaf. La
    probabilidad del segundo tono sale del ruido continuo de (x, y),
    normalizado a uniforme (CDF normal) para que los 16 niveles se repartan
    de forma pareja y ningún extremo se coma el mapa.
    """
    ruido = _valor_noise(x, y)
    uniforme = 0.5 * (1.0 + math.erf((ruido - 0.5) / (_SIGMA_HIERBA * math.sqrt(2.0))))
    if uniforme < _CORTE_HIERBA:
        p = uniforme / _CORTE_HIERBA
        return min(_NIVELES_HIERBA - 1, int(p * _NIVELES_HIERBA))
    p = (uniforme - _CORTE_HIERBA) / (1.0 - _CORTE_HIERBA)
    return _NIVELES_HIERBA + min(_NIVELES_HIERBA - 1, int(p * _NIVELES_HIERBA))


@cache
def _hierba_tile(variante: int) -> pygame.Surface:
    """Tile de 16×16 de hierba con dithering por píxel entre dos verdes.

    Cada píxel elige el segundo tono con la probabilidad del nivel, por hash
    determinista de (px, py, nivel): el reparto es grano dentro del tile, no
    un color de tile entero.
    """
    nivel = variante % _NIVELES_HIERBA
    if variante < _NIVELES_HIERBA:
        tono_a, tono_b = _HIERBA_OSCURA, _HIERBA_CLARA
    else:
        tono_a, tono_b = _HIERBA_CLARA, _HOJA
    probabilidad = (nivel + 0.5) / _NIVELES_HIERBA
    tile = pygame.Surface((_LADO_HIERBA, _LADO_HIERBA))
    for py in range(_LADO_HIERBA):
        for px in range(_LADO_HIERBA):
            # La misma matriz de umbrales en todos los niveles: los granos de
            # tiles vecinos encajan y no se ve la costura del tile.
            dado = (_hash_entero(px, py, 101) & 0xFFFF) / 0xFFFF
            tile.set_at((px, py), tono_b if dado < probabilidad else tono_a)
    return tile


def tamano_ventana(mundo: Mundo) -> tuple[int, int]:
    return (
        mundo.ancho * TILE_PX,
        mundo.alto * TILE_PX + ALTO_HUD + ALTO_CRONICA + ALTO_AYUDA,
    )


def banda_cronica(mundo: Mundo) -> pygame.Rect:
    """Franja de crónica justo debajo del mapa: todo el ancho, fuera del mapa."""
    return pygame.Rect(0, ALTO_HUD + mundo.alto * TILE_PX, mundo.ancho * TILE_PX, ALTO_CRONICA)


def banda_ayuda(mundo: Mundo) -> pygame.Rect:
    """Franja inferior de la ayuda de teclas: todo el ancho, fuera del mapa."""
    banda = banda_cronica(mundo)
    return pygame.Rect(0, banda.bottom, mundo.ancho * TILE_PX, ALTO_AYUDA)


def cronica_visible(
    entradas: Sequence[Entrada], tick: int, lineas: int = LINEAS_CRONICA
) -> list[str]:
    """Líneas de crónica visibles en `tick`: cola FIFO de lo más antiguo primero.

    Una entrada está activa mientras `0 <= tick - entrada.tick < DURACION_CRONICA`;
    al llegar a la edad límite desaparece. Si hay más activas que `lineas`, las
    sobrantes esperan su turno y salen cuando caducan las de delante. Es pura:
    no muta `entradas`.
    """
    activas = sorted(
        (entrada for entrada in entradas if 0 <= tick - entrada.tick < DURACION_CRONICA),
        key=lambda entrada: entrada.tick,
    )
    visibles: list[str] = []
    for entrada in activas[: max(lineas, 0)]:
        linea = f"tick {entrada.tick}  {entrada.tipo}"
        if entrada.texto:
            texto = " ".join(entrada.texto.split())[:ANCHO_TEXTO_CRONICA]
            linea += f"  {texto}"
        visibles.append(linea)
    return visibles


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
    if era:
        texto += f"  era {era}"
    if estado:
        texto += f"  {estado}"
    return texto


def dibujar_frame(
    mundo: Mundo,
    nodos: int | None = None,
    era: str | None = None,
    estado: str | None = None,
    direcciones: dict[int, int] | None = None,
    diario: Sequence[Entrada] | None = None,
) -> pygame.Surface:
    """Dibuja el mundo entero en una Surface nueva (no toca el estado del mundo).

    `nodos` y `era` son datos culturales que solo se pintan; sin ellos el HUD
    muestra `—` y el frame es el mismo que sin HUD cultural. `estado` añade a
    la línea la pausa, la velocidad y el zoom que lleva la app. `direcciones` es
    la rotación de 8 de cada individuo (`id` → 0..7) que recuerda la app; sin
    ella todos miran al sur, la celda 0 del kit. `diario` son las entradas
    append-only del diario que pinta la banda de crónica; sin ellas la banda
    queda vacía.
    """
    lienzo = pygame.Surface(tamano_ventana(mundo))
    lienzo.fill(COLOR_HUD)

    tiles = tuple(tuple(fila) for fila in mundo.tiles)
    props = _campamento_de(mundo.seed, tiles)
    clave = _clave_capa(mundo, props, tiles)
    lienzo.blit(_capa_estatica(*clave), (0, ALTO_HUD))
    objetos = _objetos_del_frame(mundo, direcciones or {}, clave[2], props)
    for _, _, _, sprite, pos in sorted(objetos, key=lambda objeto: objeto[:3]):
        lienzo.blit(sprite, pos)

    _dibujar_hud(lienzo, mundo, nodos, era, estado)
    _dibujar_cronica(lienzo, mundo, diario or ())
    return lienzo


def _objetos_del_frame(
    mundo: Mundo,
    giros: dict[int, int],
    tiles: tuple[tuple[TipoTile, ...], ...],
    props: Sequence[PropEscena],
) -> list[tuple[int, int, int, pygame.Surface, tuple[int, int]]]:
    """Lo que va por encima del terreno, con la y de su base para ordenarlos.

    Cada entrada es `(base_y, x, orden, sprite_con_sombra, posición)`: lo que
    pisa más abajo se dibuja después y tapa a lo de arriba. El `orden` solo
    desempata de forma determinista.
    """
    objetos: list[tuple[int, int, int, pygame.Surface, tuple[int, int]]] = []
    orden = 0

    arbol = _acacia()
    arbol_con_sombra = _con_sombra(arbol)
    for ax, ay in _acacias(tiles):
        pos = (
            ax * TILE_PX + (TILE_PX - arbol.get_width()) // 2,
            ALTO_HUD + ay * TILE_PX + (TILE_PX - arbol.get_height()) // 2,
        )
        objetos.append((pos[1] + arbol.get_height(), pos[0], orden, arbol_con_sombra, pos))
        orden += 1

    for tipo, x, y, lleno in _parches_visibles(mundo):
        prop = None
        if lleno:
            nombre = _PROP_PARCHE.get(tipo)
            prop = assets.prop(nombre) if nombre else None
        if prop is not None:
            pos = (
                int(x * TILE_PX) + (TILE_PX - prop.get_width()) // 2,
                ALTO_HUD + int(y * TILE_PX) + (TILE_PX - prop.get_height()) // 2,
            )
            objetos.append((pos[1] + prop.get_height(), pos[0], orden, _con_sombra(prop), pos))
        else:
            color = _PARCHE[tipo] if lleno else _PARCHE_AGOTADO
            pos = (int(x * TILE_PX), ALTO_HUD + int(y * TILE_PX))
            objetos.append((pos[1] + 2, pos[0], orden, _punto_parche(color), pos))
        orden += 1

    for escena in props:
        sprite = _prop_escena(escena.nombre)
        pos = _posicion_prop(sprite, escena.x, escena.y)
        objetos.append((pos[1] + sprite.get_height(), pos[0], orden, _con_sombra(sprite), pos))
        orden += 1

    for recurso in mundo.recursos:
        if recurso.tipo == TipoRecurso.BAYAS and recurso.cantidad > 0:
            marcador = _marcador_bayas()
        elif recurso.tipo == TipoRecurso.CAZA and recurso.cantidad > 0:
            marcador = _marcador_caza()
        else:
            continue
        pos = (recurso.x * TILE_PX, ALTO_HUD + recurso.y * TILE_PX)
        objetos.append((pos[1] + marcador.get_height(), pos[0], orden, _con_sombra(marcador), pos))
        orden += 1

    for individuo in mundo.individuos:
        cria = individuo.edad < individuo.madurez
        if cria:
            sprite = _sprite_cria(individuo.sexo)
        else:
            sprite = _sprite(personaje_para(individuo), giros.get(individuo.id, 0))
        pos = _posicion_sprite(individuo)
        objetos.append((pos[1] + sprite.get_height(), pos[0], orden, _con_sombra(sprite), pos))
        orden += 1

    depredador_base = _sprite_depredador()
    depredador_sprite = _con_sombra(depredador_base)
    for depredador in mundo.depredadores:
        pos = (int(depredador.x * TILE_PX), ALTO_HUD + int(depredador.y * TILE_PX))
        objetos.append(
            (
                pos[1] + depredador_base.get_height(),
                pos[0],
                orden,
                depredador_sprite,
                pos,
            )
        )
        orden += 1

    return objetos


def _clave_capa(
    mundo: Mundo, props: Sequence[PropEscena], tiles: tuple[tuple[TipoTile, ...], ...]
) -> tuple[
    int,
    int,
    tuple[tuple[TipoTile, ...], ...],
    str | None,
    tuple[tuple[int, int], ...],
]:
    """Lo que identifica la capa estática: su **contenido**, no el objeto mundo.

    `id(mundo)` sería una trampa: la dirección de un `Mundo` liberado se
    reutiliza y dos partidas distintas acabarían compartiendo terreno. La
    clave es el mapa de tiles, la estación (el tinte) y los caminos del
    campamento; los props, parches, árboles y actores se dibujan por frame
    porque van ordenados por profundidad.
    """
    return (
        mundo.ancho,
        mundo.alto,
        tiles,
        mundo.estacion,
        _caminos(mundo, props),
    )


def _parches_visibles(mundo: Mundo) -> tuple[tuple[TipoRecurso, float, float, bool], ...]:
    """Tipo, centro y si conserva comida de cada parche: lo que se pinta de él."""
    con_comida = {recurso.id for recurso in mundo.recursos if recurso.cantidad > 0}
    return tuple(
        (parche.tipo, parche.x, parche.y, any(fuente in con_comida for fuente in parche.fuentes))
        for parche in mundo.parches
    )


def campamento(mundo: Mundo) -> tuple[PropEscena, ...]:
    """Campamento de la vista, derivado de `seed` y del mapa.

    Los centros salen de `_centros_familia` de `tribal.core.mundo` con un
    `Random(seed)` nuevo:
    nunca se toca `mundo.azar` (el render no muta la partida) y nada depende de
    `hash()` ni del orden de un conjunto, así que dos procesos coinciden. El
    fuego va en el centroide de los centros ponderado por tierra habitable —
    entre los tipis, no encima de uno—; cueva y sílex se eligen por hash sobre
    celdas estables del mapa. Todo se ancla en hierba despejada: una acacia
    dibujada después taparía el fuego. Sin tres zonas separadas no hay campamento.
    """
    return _campamento_de(mundo.seed, tuple(tuple(fila) for fila in mundo.tiles))


@lru_cache(maxsize=8)
def _campamento_de(seed: int, tiles: tuple[tuple[TipoTile, ...], ...]) -> tuple[PropEscena, ...]:
    """Cálculo cacheado por semilla y mapa: no se repite una vez por frame."""
    libres = [
        (x, y)
        for y, fila in enumerate(tiles)
        for x, tipo in enumerate(fila)
        if tipo == TipoTile.HIERBA
    ]
    if not libres:
        return ()
    centros = nucleo_mundo._centros_familia(random.Random(seed), libres, N_TIPIS)
    if len(centros) < N_TIPIS or any(
        abs(a[0] - b[0]) + abs(a[1] - b[1]) < nucleo_mundo.DISTANCIA_ENTRE_FAMILIAS
        for a, b in combinations(centros, 2)
    ):
        return ()

    pesos = tuple(
        sum(1 for x, y in libres if abs(x - cx) + abs(y - cy) <= nucleo_mundo.RADIO_FAMILIA)
        for cx, cy in centros
    )
    if not sum(pesos):
        return ()
    fuego = _celda_cercana(
        libres,
        round(sum(cx * peso for (cx, _), peso in zip(centros, pesos, strict=True)) / sum(pesos)),
        round(sum(cy * peso for (_, cy), peso in zip(centros, pesos, strict=True)) / sum(pesos)),
    )
    if fuego is None:
        return ()

    ocupadas = {*centros, fuego}
    lejanas = [
        (x, y)
        for x, y in libres
        if (x, y) not in ocupadas and abs(x - fuego[0]) + abs(y - fuego[1]) >= 10
    ]
    cueva = _celda_por_hash(lejanas, seed, _HASH_CUEVA)
    cercanas = [
        (x, y)
        for x, y in libres
        if (x, y) not in ocupadas
        and (x, y) != cueva
        and 1 <= abs(x - fuego[0]) + abs(y - fuego[1]) <= 4
    ]
    silex = _celda_por_hash(cercanas, seed, _HASH_SILEX)

    props = [PropEscena("campfire", *fuego)]
    props += [PropEscena("tipi", cx, cy) for cx, cy in centros]
    if cueva is not None:
        props.append(PropEscena("cueva", *cueva))
    if silex is not None:
        props.append(PropEscena("silex", *silex))
    return tuple(props)


def _celda_cercana(libres: Sequence[tuple[int, int]], x: int, y: int) -> tuple[int, int] | None:
    """Celda habitable más cercana a (x, y); desempata por (y, x)."""
    if not libres:
        return None
    return min(
        libres, key=lambda celda: (abs(celda[0] - x) + abs(celda[1] - y), celda[1], celda[0])
    )


def _celda_por_hash(
    celdas: Sequence[tuple[int, int]], semilla: int, sal: int
) -> tuple[int, int] | None:
    """Elige una celda por hash entero: estable entre procesos y sin azar compartido."""
    if not celdas:
        return None
    return min(
        celdas,
        key=lambda celda: (_hash_entero(celda[0], celda[1], semilla ^ sal), celda[1], celda[0]),
    )


def _linea(x0: int, y0: int, x1: int, y1: int) -> Iterator[tuple[int, int]]:
    """Celdas de Bresenham entre dos centros, extremos incluidos."""
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    error = dx - dy
    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            return
        doble = 2 * error
        if doble > -dy:
            error -= dy
            x0 += sx
        if doble < dx:
            error += dx
            y0 += sy


def _caminos(mundo: Mundo, props: Sequence[PropEscena]) -> tuple[tuple[int, int], ...]:
    """Sendero visual del fuego a cada tipi; nunca toca `mundo.tiles`."""
    fuego = next((prop for prop in props if prop.nombre == "campfire"), None)
    if fuego is None:
        return ()
    celdas: set[tuple[int, int]] = set()
    for prop in props:
        if prop.nombre != "tipi":
            continue
        for x, y in _linea(fuego.x, fuego.y, prop.x, prop.y):
            if 0 <= x < mundo.ancho and 0 <= y < mundo.alto and mundo.tiles[y][x] != TipoTile.AGUA:
                celdas.add((x, y))
    return tuple(sorted(celdas))


def _posicion_prop(sprite: pygame.Surface, x: int, y: int) -> tuple[int, int]:
    """Esquina del sprite anclado al tile: centrado y con los pies abajo."""
    return (
        x * TILE_PX + (TILE_PX - sprite.get_width()) // 2,
        ALTO_HUD + y * TILE_PX + TILE_PX - sprite.get_height(),
    )


@lru_cache(maxsize=4)
def _capa_estatica(
    ancho: int,
    alto: int,
    tiles: tuple[tuple[TipoTile, ...], ...],
    estacion: str | None,
    caminos: tuple[tuple[int, int], ...],
) -> pygame.Surface:
    """Terreno ya pintado: tiles, senderos y tinte, sin HUD ni actores.

    Se dibuja **una vez por contenido** y se reutiliza entre frames. Lo que
    cambia cada tick (props, árboles, parches, individuos, depredadores,
    marcadores y HUD) queda fuera, ordenado por `y` en cada frame.
    """
    lienzo = pygame.Surface((ancho * TILE_PX, alto * TILE_PX))
    _pintar_tiles(lienzo, tiles)
    _pintar_caminos(lienzo, caminos)
    _tinte_estacion(lienzo, estacion)
    return lienzo


@cache
def _tile_camino() -> pygame.Surface:
    """Celda pura de `tierra-hierba.png`, o tierra procedural sin kit."""
    kit = assets.tile("tierra")
    if kit is not None:
        return kit
    base = pygame.Surface((assets.LADO_TILE, assets.LADO_TILE))
    base.fill(_CUERO)
    for px, py in ((3, 4), (10, 2), (6, 11), (13, 9)):
        base.set_at((px, py), _TAN)
    return base


def _pintar_caminos(lienzo: pygame.Surface, caminos: Sequence[tuple[int, int]]) -> None:
    """Los pocos blits del sendero, dentro de la capa cacheada."""
    imagen = _tile_camino()
    for x, y in caminos:
        lienzo.blit(imagen, (x * TILE_PX, y * TILE_PX))


def _pintar_tiles(lienzo: pygame.Surface, tiles: Sequence[Sequence[TipoTile]]) -> None:
    """Los 2.040 blits del terreno: el trozo caro que se cachea.

    La hierba pura (máscara Wang 15) usa las variantes de tres verdes; las de
    transición siguen saliendo tal cual del kit.
    """
    for y, fila in enumerate(tiles):
        for x, tipo in enumerate(fila):
            hoja, mascara = _wang_en(tiles, x, y, tipo)
            if tipo == TipoTile.HIERBA and mascara == 15:
                imagen = _hierba_tile(_variante_hierba(x, y))
            else:
                imagen = _tile_vecino(tipo, hoja, mascara)
            lienzo.blit(imagen, (x * TILE_PX, y * TILE_PX))


def _tinte_estacion(lienzo: pygame.Surface, estacion: str | None) -> None:
    """Recolorea el mapa con la paleta en otoño e invierno: la estación se ve."""
    cambios = _TINTE_ESTACION.get(estacion or "")
    if not cambios:
        return
    pixeles = pygame.PixelArray(lienzo)
    for origen, destino in cambios.items():
        pixeles.replace(origen, destino)
    del pixeles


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


@lru_cache(maxsize=4)
def _acacias(tiles: tuple[tuple[TipoTile, ...], ...]) -> tuple[tuple[int, int], ...]:
    """Posiciones de acacia del bosque: un árbol cada `(x*31 + y*17) % 3 == 0`."""
    return tuple(
        (x, y)
        for y, fila in enumerate(tiles)
        for x, tipo in enumerate(fila)
        if tipo == TipoTile.BOSQUE and (x * 31 + y * 17) % 3 == 0
    )


@cache
def _acacia() -> pygame.Surface:
    """Acacia del kit si existe; si no, el árbol procedural."""
    return assets.prop("acacia") or _arbol()


@cache
def _prop_escena(nombre: str) -> pygame.Surface:
    """Prop del campamento del kit, con respaldo procedural si falta el PNG."""
    return assets.prop(nombre) or _prop_escena_procedural(nombre)


@cache
def _prop_escena_procedural(nombre: str) -> pygame.Surface:
    """Los cuatro props del campamento dibujados solo con la paleta del kit."""
    if nombre == "tipi":
        base = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.polygon(base, _CUERO, [(4, 22), (12, 3), (20, 22)])
        pygame.draw.polygon(base, _TAN, [(12, 3), (20, 22), (12, 22)])
        pygame.draw.polygon(base, _SOMBRA, [(9, 22), (12, 13), (15, 22)])
        pygame.draw.line(base, _CORTEZA, (3, 22), (21, 22))
        return base
    if nombre == "campfire":
        base = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(base, _PIEDRA, pygame.Rect(1, 10, 14, 5))
        pygame.draw.line(base, _CORTEZA, (3, 12), (13, 10), 2)
        pygame.draw.line(base, _CORTEZA, (3, 10), (13, 12), 2)
        pygame.draw.polygon(base, _BRASA, [(6, 11), (8, 3), (10, 11)])
        pygame.draw.polygon(base, _LLAMA, [(8, 10), (8, 5), (10, 10)])
        return base
    if nombre == "cueva":
        base = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(base, _PIEDRA, pygame.Rect(1, 8, 22, 15))
        pygame.draw.ellipse(base, _PIEDRA_OSCURA, pygame.Rect(5, 10, 14, 13))
        pygame.draw.ellipse(base, _SOMBRA, pygame.Rect(8, 14, 8, 9))
        return base
    base = pygame.Surface((16, 16), pygame.SRCALPHA)
    pygame.draw.polygon(base, _PIEDRA, [(3, 12), (6, 5), (11, 4), (14, 11)])
    pygame.draw.line(base, _HUESO, (6, 5), (11, 4))
    return base


@cache
def _con_sombra(sprite: pygame.Surface) -> pygame.Surface:
    """Sprite con su silueta sombreada 1 px hacia abajo-derecha.

    La sombra es la máscara del sprite en color `shadow` de la paleta, bajo la
    silueta: un blit por objeto en vez de dos.
    """
    mascara = pygame.mask.from_surface(sprite)
    sombra = mascara.to_surface(setcolor=(*_SOMBRA, 255), unsetcolor=(0, 0, 0, 0))
    lienzo = pygame.Surface((sprite.get_width() + 1, sprite.get_height() + 1), pygame.SRCALPHA)
    lienzo.blit(sombra, (1, 1))
    lienzo.blit(sprite, (0, 0))
    return lienzo


@cache
def _punto_parche(color: tuple[int, int, int]) -> pygame.Surface:
    """Punto 2×2 de parche con su sombra de 1 px abajo-derecha."""
    punto = pygame.Surface((3, 3), pygame.SRCALPHA)
    punto.fill(_SOMBRA)
    punto.fill(color, pygame.Rect(0, 0, 2, 2))
    return punto


def _dibujar_hud(
    lienzo: pygame.Surface,
    mundo: Mundo,
    nodos: int | None = None,
    era: str | None = None,
    estado: str | None = None,
) -> None:
    """Dos líneas: las medidas arriba y la ayuda de teclas en la banda inferior."""
    fuente = _fuente()
    lienzo.blit(fuente.render(texto_hud(mundo, nodos, era, estado), False, COLOR_TEXTO), (3, 2))
    ayuda = fuente.render(AYUDA_TECLAS, False, COLOR_TEXTO)
    banda = banda_ayuda(mundo)
    lienzo.fill(COLOR_HUD, banda)
    lienzo.blit(ayuda, (3, banda.y + 1))


def _dibujar_cronica(lienzo: pygame.Surface, mundo: Mundo, diario: Sequence[Entrada]) -> None:
    """Pinta la banda de crónica con las entradas vivas del diario."""
    fuente = _fuente()
    banda = banda_cronica(mundo)
    lienzo.fill(COLOR_HUD, banda)
    for indice, linea in enumerate(cronica_visible(diario, mundo.tick)):
        pos = (3, banda.y + 1 + indice * ALTO_LINEA)
        lienzo.blit(fuente.render(linea, False, COLOR_TEXTO), pos)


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
