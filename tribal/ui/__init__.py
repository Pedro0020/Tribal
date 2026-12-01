"""UI de Tribal (Fase 0): render del mapa y bucle de ventana."""

from __future__ import annotations


class ErrorVentana(RuntimeError):
    """No se pudo abrir la ventana: sin pantalla o sin driver de vídeo de SDL."""
