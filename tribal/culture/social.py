"""
Información social: experiencia local del demostrador y fiabilidad de la copia.

Deffner, Kleinow & McElreath (2020) separan dos cambios del entorno —temporal
(lo que conviene cambia en el sitio) y espacial (lo que conviene está en otro
lugar)— y muestran que tras migrar sube el uso de información social. Copiar
no garantiza acertar: el valor de una copia depende de que el demostrador
conociera de verdad el sitio y de que su información siga siendo cierta.

Este registro mide las dos cosas en el motor, sin fijarlas de antemano:

- **experiencia local del demostrador**: ticks que llevaba con el parche que
  enseñó a la vista o usado (`Individuo.experiencia_local`) sumados en cada
  copia;
- **fiabilidad**: fracción de copias cuya memoria apuntaba a un parche que no
  había migrado y todavía tenía comida.

No decide nada: es telemetría del aprendizaje social, como `transmision.Registro`
lo es de la fidelidad por canal.
"""

from __future__ import annotations

from typing import Any

#: Ticks tras una migración en los que una copia cuenta como «posterior». Una
#: estación corta: sirve para comparar la conducta social inmediatamente después
#: de que la comida se mueva con la del resto de la partida.
VENTANA_TRAS_MIGRACION = 300


class RegistroSocial:
    """Copias de memoria ajena, su fiabilidad y la experiencia del demostrador."""

    def __init__(self) -> None:
        self.copias = 0
        self.utiles = 0
        self.tras_migracion = 0
        self.experiencia_demostradores = 0

    def anotar(
        self,
        *,
        copias: int,
        utiles: int,
        experiencia: int,
        tras_migracion: bool,
    ) -> None:
        """Suma las copias de un tick; `experiencia` es la suma de los demostradores."""
        self.copias += copias
        self.utiles += utiles
        self.experiencia_demostradores += experiencia
        if tras_migracion:
            self.tras_migracion += copias

    def fiabilidad(self) -> float:
        """Fracción de copias con información vigente (0.0 sin copias)."""
        return self.utiles / self.copias if self.copias else 0.0

    def a_json(self) -> dict[str, Any]:
        """Lo que publica `resumen()`: recuentos, fiabilidad y experiencia media.

        Sin copias no hay denominador: `fiabilidad` y
        `experiencia_media_demostrador` salen `None` («no disponible»), no
        `0.0`, que parecería una medición de cero aciertos.
        """
        if not self.copias:
            fiabilidad: float | None = None
            media: float | None = None
        else:
            fiabilidad = round(self.fiabilidad(), 3)
            media = round(self.experiencia_demostradores / self.copias, 2)
        return {
            "copias": self.copias,
            "utiles": self.utiles,
            "fiabilidad": fiabilidad,
            "tras_migracion": self.tras_migracion,
            "experiencia_media_demostrador": media,
        }

    def a_contadores(self) -> dict[str, Any]:
        return {
            "copias": self.copias,
            "utiles": self.utiles,
            "tras_migracion": self.tras_migracion,
            "experiencia_demostradores": self.experiencia_demostradores,
        }

    @classmethod
    def desde_contadores(cls, datos: Any) -> RegistroSocial:
        """Reconstruye el registro de una partida guardada; sin datos, vacío."""
        registro = cls()
        if not isinstance(datos, dict):
            return registro
        registro.copias = int(datos.get("copias", 0))
        registro.utiles = int(datos.get("utiles", 0))
        registro.tras_migracion = int(datos.get("tras_migracion", 0))
        registro.experiencia_demostradores = int(datos.get("experiencia_demostradores", 0))
        return registro
