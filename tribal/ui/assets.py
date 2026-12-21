"""Carga perezosa del kit de pixel art de `docs/art/kit-16px`, con fallback.

Nada se ejecuta al importar: cada función carga su PNG la primera vez que
`render` la pide y devuelve `None` si el fichero no existe o no se puede leer.
`render` interpreta ese `None` como «dibuja el sprite procedural de siempre»,
así que un clon sin `docs/art` sigue funcionando igual.

`convert_alpha()` no se usa a propósito: falla sin display inicializado y
`pygame.image.load` ya conserva `SRCALPHA` en los PNG del kit.
"""

from __future__ import annotations

import sys
from functools import cache
from pathlib import Path

import pygame

from tribal.paths import DOCS_DIR


def _directorio_kit() -> Path:
    """`docs/art/kit-16px` en el repo; empaquetado, bajo `sys._MEIPASS/art/`."""
    empaquetado = getattr(sys, "_MEIPASS", None)
    if empaquetado is not None:
        return Path(empaquetado) / "art" / "kit-16px"
    return DOCS_DIR / "art" / "kit-16px"


#: Kit nativo a 16 px. El de 8 px (`kit-8px/`) no se usa: `TILE_PX` es 16.
KIT = _directorio_kit()

#: Tile puro de cada terreno dentro de su sheet Wang (4×4 de celdas de 16 px).
#: Coordenadas sacadas de `raw/tilesets/*.json`: las cuatro esquinas `upper`
#: caen en (col 0, fila 3) y las cuatro `lower` en (col 2, fila 1). `tierra` no
#: es un `TipoTile`: es la celda llena de sendero para el overlay visual.
_TILE = {
    "hierba": ("agua-hierba", 0, 3),
    "agua": ("agua-hierba", 2, 1),
    "bosque": ("hierba-bosque", 2, 1),
    "tierra": ("tierra-hierba", 2, 1),
}

#: Celda (columna, fila) de la rejilla 4×4 para cada máscara Wang. Los 16 tiles
#: del JSON se llaman `wang_N` y `N` es la máscara de esquinas `upper`:
#: bit0 = SE, bit1 = SO, bit2 = NE, bit3 = NO. La celda sale de su `bounding_box`.
_TILE_WANG = {
    0: (2, 1),
    1: (3, 1),
    2: (2, 2),
    3: (1, 2),
    4: (2, 0),
    5: (3, 2),
    6: (0, 1),
    7: (3, 3),
    8: (1, 1),
    9: (2, 3),
    10: (1, 0),
    11: (0, 2),
    12: (3, 0),
    13: (0, 0),
    14: (1, 3),
    15: (0, 3),
}

#: Lado de la celda del kit y lado de la celda de personaje.
LADO_TILE = 16
LADO_CELDA = 48

#: Lado del personaje ya visible: la celda se reduce 2:1 y se ancla por los pies.
LADO_SPRITE = 24

#: Rotaciones por hoja de personaje, en el orden del kit: sur, sureste, este,
#: noreste, norte, noroeste, oeste, suroeste (`docs/art/README.md` §6.4).
ROTACIONES = 8


@cache
def _cargar(relativa: str) -> pygame.Surface | None:
    """Carga un PNG relativo a `KIT`; `None` si falta o está corrupto."""
    try:
        return pygame.image.load(str(KIT / relativa))
    except (OSError, pygame.error):
        return None


@cache
def tile(terreno: str) -> pygame.Surface | None:
    """Tile puro de 16×16 (`hierba`, `agua`, `bosque` o el sendero `tierra`)."""
    hoja, columna, fila = _TILE[terreno]
    sheet = _cargar(f"tilesets/{hoja}.png")
    if sheet is None:
        return None
    try:
        return sheet.subsurface((columna * LADO_TILE, fila * LADO_TILE, LADO_TILE, LADO_TILE))
    except ValueError:
        return None


@cache
def tile_wang(hoja: str, mascara: int) -> pygame.Surface | None:
    """Celda de la rejilla Wang 4×4 (`hoja`) para la máscara de esquinas `upper`."""
    columna, fila = _TILE_WANG[mascara]
    sheet = _cargar(f"tilesets/{hoja}.png")
    if sheet is None:
        return None
    try:
        return sheet.subsurface((columna * LADO_TILE, fila * LADO_TILE, LADO_TILE, LADO_TILE))
    except ValueError:
        return None


def anclar(imagen: pygame.Surface) -> pygame.Surface:
    """Centra el contenido de `imagen` en un lienzo de `LADO_SPRITE` con los pies abajo.

    Se centra por la caja de píxeles opacos, no por el lienzo: la celda del kit
    trae aire alrededor y el personaje tiene que pisar el borde inferior del
    tile, no flotar sobre su centro. Lo que no cabe por arriba se recorta (en el
    procedural es la fila vacía de encima del pelo).
    """
    caja = imagen.get_bounding_rect()
    lienzo = pygame.Surface((LADO_SPRITE, LADO_SPRITE), pygame.SRCALPHA)
    if caja.width and caja.height:
        lienzo.blit(
            imagen,
            ((LADO_SPRITE - caja.width) // 2 - caja.x, LADO_SPRITE - caja.height - caja.y),
        )
    return lienzo


@cache
def personaje(nombre: str, rotacion: int = 0) -> pygame.Surface | None:
    """Rotación `rotacion` de un personaje, reducida a `LADO_SPRITE` y anclada.

    `rotacion` es el índice del kit: 0 sur, 1 sureste, 2 este, 3 noreste, 4
    norte, 5 noroeste, 6 oeste, 7 suroeste.
    """
    sheet = _cargar(f"personajes/{nombre}.png")
    if sheet is None:
        return None
    try:
        celda = sheet.subsurface(((rotacion % ROTACIONES) * LADO_CELDA, 0, LADO_CELDA, LADO_CELDA))
    except ValueError:
        return None
    return anclar(pygame.transform.scale(celda, (LADO_SPRITE, LADO_SPRITE)))


@cache
def prop(nombre: str) -> pygame.Surface | None:
    """Prop escalado a 16 px (lienzo de 32) o 24 px (lienzo de 48)."""
    imagen = _cargar(f"props/{nombre}.png")
    if imagen is None:
        return None
    lado = LADO_TILE if max(imagen.get_size()) <= 2 * LADO_TILE else 3 * LADO_TILE // 2
    return pygame.transform.scale(imagen, (lado, lado))


def limpiar_cache() -> None:
    """Olvida lo cargado. Para tests que cambian `KIT` o simulan que falta."""
    _cargar.cache_clear()
    tile.cache_clear()
    tile_wang.cache_clear()
    personaje.cache_clear()
    prop.cache_clear()
