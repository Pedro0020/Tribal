"""
Bucle de ventana: dibuja cada frame y avanza `step()` según la velocidad.

ESPACIO pausa, 1/2/3 cambian los ticks por frame, +/- escalan la vista y F5
vuelca la partida a SQLite si hay `--db`. Nada de esto toca el mundo: la pausa
deja de llamar a `step()` y el zoom escala la Surface ya dibujada.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from tribal.sim import Simulacion
from tribal.ui import ErrorVentana, render

if TYPE_CHECKING:
    from tribal.core.modelos import Mundo

FPS = 60

#: Ticks por frame de cada tecla de velocidad: `1x`, `2x`, `5x`.
VELOCIDADES = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 5}
#: Factores de zoom sobre la Surface dibujada, de `-` a `+`.
ZOOM_MIN = 1
ZOOM_MAX = 3


def direcciones(mundo: Mundo, vistas: dict[int, tuple[float, float, int]]) -> dict[int, int]:
    """Rotación de 8 de cada individuo según su último movimiento.

    `vistas` es la memoria del bucle (id → última posición y rotación): quien no
    se ha movido desde el frame anterior conserva la rotación, así que parado
    sigue mirando hacia donde iba. Quien aún no se ha movido mira al sur, la
    celda 0 del kit. Es estado de la vista: no toca el mundo ni la partida.
    """
    rotaciones: dict[int, int] = {}
    for individuo in mundo.individuos:
        previa = vistas.get(individuo.id)
        giro = previa[2] if previa is not None else 0
        if previa is not None:
            nueva = render.direccion(individuo.x - previa[0], individuo.y - previa[1])
            if nueva is not None:
                giro = nueva
        vistas[individuo.id] = (individuo.x, individuo.y, giro)
        rotaciones[individuo.id] = giro
    return rotaciones


def escala_que_cabe(tamano: tuple[int, int], pantalla: tuple[int, int]) -> int:
    """Divisor entero mínimo con el que la ventana deja de exceder la pantalla.

    Sin tamaño de pantalla fiable (0 o negativo) no se reduce nada.
    """
    if pantalla[0] <= 0 or pantalla[1] <= 0:
        return 1
    ancho, alto = tamano
    factor = 1
    while ancho // factor > pantalla[0] or alto // factor > pantalla[1]:
        factor += 1
    return factor


def para_pantalla(frame: pygame.Surface, zoom: int, divisor: int) -> pygame.Surface:
    """Escala la Surface ya dibujada por `zoom` y la ajusta al divisor de ventana."""
    if zoom == 1 and divisor == 1:
        return frame
    ancho, alto = frame.get_size()
    return pygame.transform.scale(frame, (ancho * zoom // divisor, alto * zoom // divisor))


def _guardar(simulacion: Simulacion) -> str:
    """F5: vuelca la partida si hay `--db`; si no, solo devuelve el aviso."""
    if getattr(simulacion, "_repositorio", None) is None:
        return "sin --db: no se guarda"
    simulacion._guardar()  # noqa: SLF001 - volcar es lo único que pide F5
    return "guardado"


def bucle(simulacion: Simulacion, ticks_max: int = 0) -> None:
    """Corre la simulación en ventana hasta ESC, cierre, o `ticks_max` ticks."""
    try:
        pygame.display.init()
        pygame.font.init()
        info = pygame.display.Info()
        tamano = render.tamano_ventana(simulacion.mundo)
        divisor = escala_que_cabe(tamano, (info.current_w, info.current_h))
        pantalla = pygame.display.set_mode((tamano[0] // divisor, tamano[1] // divisor))
    except pygame.error as exc:
        pygame.display.quit()
        raise ErrorVentana(str(exc) or "sin driver de vídeo") from exc
    pygame.display.set_caption("Tribal (Fase 0)")
    reloj = pygame.time.Clock()

    pausa = False
    velocidad = 1
    zoom = 1
    aviso = ""
    hechos = 0
    vistas: dict[int, tuple[float, float, int]] = {}
    try:
        while True:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    return
                if evento.type != pygame.KEYDOWN:
                    continue
                if evento.key == pygame.K_ESCAPE:
                    return
                if evento.key == pygame.K_SPACE:
                    pausa = not pausa
                    aviso = ""
                elif evento.key in VELOCIDADES:
                    velocidad = VELOCIDADES[evento.key]
                    aviso = ""
                elif evento.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
                    zoom = min(ZOOM_MAX, zoom + 1)
                    aviso = ""
                elif evento.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    zoom = max(ZOOM_MIN, zoom - 1)
                    aviso = ""
                elif evento.key == pygame.K_F5:
                    aviso = _guardar(simulacion)

            if not pausa:
                for _ in range(velocidad):
                    simulacion.step()
                    hechos += 1
                    if ticks_max and hechos >= ticks_max:
                        return

            estado = f"{'PAUSA' if pausa else 'jugando'}  vel {velocidad}x  zoom {zoom}x"
            if aviso:
                estado += f"  {aviso}"
            frame = render.dibujar_frame(
                simulacion.mundo,
                nodos=simulacion.grafo.contar()["activos"],
                era=simulacion.era_texto,
                estado=estado,
                direcciones=direcciones(simulacion.mundo, vistas),
                diario=simulacion.diario.entradas,
            )
            pantalla.blit(para_pantalla(frame, zoom, divisor), (0, 0))
            pygame.display.flip()
            reloj.tick(FPS)
    finally:
        pygame.display.quit()
