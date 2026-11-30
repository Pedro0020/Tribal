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
        #: Fuerza de la mayoría en el momento de copiar: copias con un grupo
        #: estrictamente mayoritario, copias en empate y suma de los márgenes.
        self.estrictas = 0
        self.empates = 0
        self.margen_suma = 0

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

    def anotar_margenes(self, margenes: list[int]) -> None:
        """Suma la fuerza de las mayorías copiadas este tick.

        Un margen de 0 es un empate entre memorias; positivo, un grupo
        estrictamente mayoritario. No hay margen negativo: el que se copia es
        siempre el mayoritario (o el desempate por energía si hay empate).
        """
        for margen in margenes:
            if margen > 0:
                self.estrictas += 1
            else:
                self.empates += 1
            self.margen_suma += margen

    def a_json_fuerza(self) -> dict[str, Any]:
        """Fuerza de la conformidad: cómo de mayoritaria era la copia.

        `pct_mayoria_estricta` y `margen_medio` no tienen denominador sin
        eventos: salen `None` («no disponible»), nunca 0.0, que parecería una
        medición de fuerza nula.
        """
        eventos = self.estrictas + self.empates
        return {
            "eventos_con_mayoria_estricta": self.estrictas,
            "eventos_con_empate": self.empates,
            "margen_medio": round(self.margen_suma / eventos, 3) if eventos else None,
            "pct_mayoria_estricta": round(self.estrictas / eventos, 3) if eventos else None,
        }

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
            "estrictas": self.estrictas,
            "empates": self.empates,
            "margen_suma": self.margen_suma,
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
        registro.estrictas = int(datos.get("estrictas", 0))
        registro.empates = int(datos.get("empates", 0))
        registro.margen_suma = int(datos.get("margen_suma", 0))
        return registro
