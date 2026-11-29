"""
El criterio de hecho de `objetivo.md` §3, medido sobre una partida guardada.

Una partida está hecha cuando su grafo de cultura contiene al menos un nodo
activo de cada uno de los **cuatro hitos** (§3.1) y, además, se cumplen los dos
umbrales del **50 %** de §3.2: nodos activos fuera del **seed inicial** y nodos
con `origen` no-`arbol` (`combinacion`+`interaccion`+`llm`). Las dos cifras son
**procedencia**, no emergencia: miden de dónde viene el nodo. La emergencia
cultural exige además novedad estructural, retención y efecto conductual
(`vault/01_PROYECTO/kpi-emergencia.md`), que este módulo no calcula. Este módulo
no simula ni escribe: abre la base con `Repositorio`, reconstruye el grafo y
publica el veredicto.

El seed es lo que la tribu ya sabía al empezar —los nodos sin prerrequisitos,
`ramas.nodos_semilla`— y viaja **persistido en la partida** (`mundo.nodos_semilla`),
no se recalcula: una base vieja se mide contra el arranque que tuvo, no contra la
tabla de hoy, y si no lo tenía persistido la migración se lo escribe al abrirla
(`repositorio._migrar_nodos_semilla`), nunca `[]`. La métrica es la del SQL de
`objetivo.md` §3.2, sin interpretaciones:

```sql
SELECT
    ROUND(100.0 * SUM(CASE WHEN n.id NOT IN (
               SELECT value FROM json_each(
                   (SELECT nodos_semilla FROM mundo ORDER BY tick DESC LIMIT 1)
               )
           ) THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_fuera_seed,
    ROUND(100.0 * SUM(CASE WHEN n.origen IN ('combinacion', 'interaccion', 'llm')
           THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_emergentes
FROM nodos n
WHERE n.estado = 'activo';
```

Hasta RAMAS-EMERGENTES el numerador era `origen IN ('combinacion','interaccion','llm')`:
eso medía contra un árbol fijo, y los escalones del catálogo que la tribu
descubría jugando no contaban como cultura ganada. Ese numerador no se tira: es
el **segundo** umbral (`pct_emergentes`) y el criterio exige los dos. Motivos:

- `pct_fuera_seed` solo es **trivialmente alto** —85-88 % con el backend
  guionizado— porque el grafo nace casi vacío: mide contra un arranque mínimo.
- `pct_emergentes` es la **fórmula anterior**, así que mantiene la continuidad
  con el 14.8 % histórico y con el 50-55 % del mecanismo: la serie publicada no
  se rompe.
- exigir los dos evita que bajar el listón del seed convierta en verde lo que
  antes era rojo.

El denominador es **todos** los nodos activos, incluidos los del seed; excluirlos
daría 100 % por construcción. `tests/test_kpi.py` ejecuta la consulta literal
sobre la misma base
y compara con `evaluar`.

La **era** (auditoría F3) también se publica aquí: es la última frase que el
modelo puso a lo que ya pasó, guardada con los contadores de la partida. Sin LLM
está vacía y no invalida nada.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tribal.culture.grafo import Grafo
from tribal.store.repositorio import Repositorio

#: Umbral de `objetivo.md` §3.2: mínimo de los dos porcentajes de procedencia
#: (fuera del seed y por origen) sobre todos los nodos activos.
UMBRAL_PCT = 50.0


@dataclass(frozen=True, slots=True)
class Hitos:
    """Los cuatro hitos de `objetivo.md` §3.1, uno por uno y sin promedios."""

    fuego: bool
    herramienta_compuesta: bool
    proto_lenguaje: bool
    mito: bool

    def todos(self) -> bool:
        """True solo si están los cuatro; tres de cuatro no es el criterio."""
        return self.fuego and self.herramienta_compuesta and self.proto_lenguaje and self.mito

    def a_json(self) -> dict[str, bool]:
        return {
            "fuego": self.fuego,
            "herramienta_compuesta": self.herramienta_compuesta,
            "proto_lenguaje": self.proto_lenguaje,
            "mito": self.mito,
        }


@dataclass(frozen=True, slots=True)
class KPI:
    """Los hitos, los dos porcentajes de procedencia de §3.2, la era y el veredicto."""

    hitos: Hitos
    pct_fuera_seed: float
    fuera_seed: int
    pct_emergentes: float
    emergentes: int
    activos: int
    era: str = ""

    @property
    def veredicto(self) -> bool:
        """El criterio doble de `objetivo.md` §3: hitos y los dos umbrales."""
        return (
            self.hitos.todos()
            and self.pct_fuera_seed >= UMBRAL_PCT
            and self.pct_emergentes >= UMBRAL_PCT
        )

    def a_json(self) -> dict[str, Any]:
        return {
            "hitos": self.hitos.a_json(),
            "pct_fuera_seed": self.pct_fuera_seed,
            "fuera_seed": self.fuera_seed,
            "pct_emergentes": self.pct_emergentes,
            "emergentes": self.emergentes,
            "activos": self.activos,
            "umbral": UMBRAL_PCT,
            "era": self.era,
            "veredicto": self.veredicto,
        }

    def texto(self, db: Path) -> str:
        """Tabla de texto del informe: hitos, porcentajes, era y veredicto."""
        lineas = [f"db {db}"]
        for nombre, cumplido in self.hitos.a_json().items():
            lineas.append(f"  {nombre:<22} {'si' if cumplido else 'no'}")
        lineas.append(
            f"  pct_fuera_seed         {self.pct_fuera_seed:5.1f} % "
            f"({self.fuera_seed}/{self.activos}, umbral {UMBRAL_PCT:.1f} %)"
        )
        lineas.append(
            f"  pct_emergentes         {self.pct_emergentes:5.1f} % "
            f"({self.emergentes}/{self.activos}, umbral {UMBRAL_PCT:.1f} %)"
        )
        lineas.append(f"  era                    {self.era or '(sin era: sin LLM)'}")
        lineas.append(f"  veredicto              {self.veredicto}")
        return "\n".join(lineas)


def evaluar_grafo(grafo: Grafo, era: str = "") -> KPI:
    """La fórmula vigente de §3 sobre un grafo en memoria: hitos y los dos umbrales.

    Es el **único** dueño de los umbrales: `evaluar` abre la base y delega aquí.
    """
    activos = [nodo for nodo in grafo.nodos.values() if nodo.estado == "activo"]
    entrantes: dict[str, int] = {}
    for arista in grafo.aristas:
        entrantes[arista.destino] = entrantes.get(arista.destino, 0) + 1

    hitos = Hitos(
        # Nodo activo de la rama fuego, que es lo que mira la tabla de §3.1.
        fuego=any(nodo.rama == "fuego" for nodo in activos),
        # Útil construido a partir de dos o más nodos previos.
        herramienta_compuesta=any(
            nodo.rama == "litica" and entrantes.get(nodo.id, 0) >= 2 for nodo in activos
        ),
        # Un paso de lenguaje posterior a gestos/grunidos.
        proto_lenguaje=any(nodo.rama == "lenguaje" and nodo.nivel > 0 for nodo in activos),
        # El esquema no guarda un `tipo` aparte de la rama: el mito es el nodo
        # `mito` del árbol (rama simbolico) y exige palabras + ritual.
        mito=any(nodo.rama == "simbolico" and nodo.id == "mito" for nodo in activos),
    )
    # La cuenta vive en `Grafo.cuenta_kpi`: aquí solo se publica, para que el
    # informe y `report culture` no puedan dar números distintos.
    fuera, emergentes, total = grafo.cuenta_kpi()
    return KPI(
        hitos=hitos,
        pct_fuera_seed=grafo.pct_fuera_seed(),
        fuera_seed=fuera,
        pct_emergentes=grafo.pct_emergentes(),
        emergentes=emergentes,
        activos=total,
        era=era,
    )


def evaluar(db: str | Path) -> KPI:
    """Mide `objetivo.md` §3 sobre la partida guardada en `db`; no simula.

    Lanza `BaseInvalida` si el fichero no es una partida de la tribu.
    """
    repositorio = Repositorio(db, crear=False)
    try:
        estado = repositorio.cargar()
    finally:
        repositorio.cerrar()

    era = ""
    if estado.partida is not None:
        era = str(estado.partida.contadores.get("era", {}).get("texto", ""))
    return evaluar_grafo(estado.grafo, era)
