"""
tribal.cli — punto de entrada del proyecto: `python -m tribal` o `make run`.

argparse de la stdlib. `hello` se mantiene como humo del renombrado; `run`
arranca la simulación en ventana o en modo headless, `report culture` resume
el árbol de conocimiento de una corrida headless corta, `report diary` publica
los últimos hitos narrados, `report gate-f1` / `report gate-f2` publican los
barridos de las puertas F1→F2 y F2→F3 con su veredicto, `report kpi` publica el
criterio de hecho de `objetivo.md` §3, `report ablacion` mide un canal cultural
con y sin él, `world reset` archiva o borra la partida
y crea una tribu nueva (§17) y `export obsidian` vuelca el grafo de una partida
a Markdown para la bóveda de la tribu.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from tribal import __version__
from tribal import reset as modulo_reset
from tribal.calibracion import (
    CANDIDATAS_CALIBRACION,
    MUESTREO_SEMILLA,
    SEMILLAS_CALIBRACION,
    TICKS_F1_CALIBRACION,
    TICKS_F2_CALIBRACION,
)
from tribal.calibracion import calibrar as calibrar_abc
from tribal.config import MAX_INDIVIDUOS, MIN_INDIVIDUOS, SimConfig
from tribal.culture import emergencia, graphlets
from tribal.culture.ablacion import CANALES, TICKS_POR_DEFECTO
from tribal.culture.ablacion import correr as correr_ablacion
from tribal.culture.consulta import consultar
from tribal.culture.kpi import KPI
from tribal.culture.kpi import evaluar as evaluar_kpi
from tribal.culture.memoria import CATEGORIAS as CATEGORIAS_MEMORIA
from tribal.culture.memoria import evaluar as evaluar_memoria
from tribal.gate_f1 import (
    MAX_INDIVIDUOS_BARRIDO,
    SEMILLAS_PUERTA,
    TICKS_PUERTA,
    medir_barrido,
    parsear_semillas,
)
from tribal.gate_f2 import SEMILLAS_PUERTA_F2, TICKS_PUERTA_F2, medir_puerta
from tribal.llm import benchmark as modulo_benchmark
from tribal.llm import replay as modulo_replay
from tribal.llm.cliente import (
    ENDPOINT_POR_DEFECTO,
    MODELO_POR_DEFECTO,
    TIMEOUT_POR_DEFECTO,
    ClienteLLM,
    backend_stub,
)
from tribal.llm.cola import MAX_EN_VUELO_POR_DEFECTO, ColaLLM
from tribal.llm.embeddings import embedder_por_defecto
from tribal.llm.eval import ESCENARIOS_POR_DEFECTO, backend_competente, escenarios, evaluar
from tribal.llm.http import transporte_http
from tribal.sensibilidad import (
    NS_SENSIBILIDAD,
    SEMILLAS_SENSIBILIDAD,
    TICKS_F1_SENSIBILIDAD,
    TICKS_F2_SENSIBILIDAD,
    parsear_enteros,
    parsear_reales,
)
from tribal.sensibilidad import tabla as tabla_sensibilidad
from tribal.sensibilidad_metodo import (
    SEMILLAS_CRIBADO,
    TICKS_CRIBADO_F1,
    TICKS_CRIBADO_F2,
    TICKS_FACTORIAL,
)
from tribal.sensibilidad_metodo import dos_etapas as sensibilidad_dos_etapas
from tribal.sim import MS_FRAME, run_muestreado
from tribal.sim import run as run_sim
from tribal.store.export import ExportInvalido, exportar_obsidian
from tribal.store.repositorio import BaseInvalida, Repositorio
from tribal.ui import ErrorVentana

#: Ticks por defecto de `report culture`: con 600 la tribu ya comió y el árbol
#: tiene nodos. La corrida es headless, corta y determinista — ver `_report`.
TICKS_INFORME = 600
#: `report memoria` necesita una partida larga: con 600 ticks ningún nodo se
#: apaga y la rama de sustitución no se ejecuta. A 2000 la semilla 42 pierde
#: `tradicion_roles_1` en el tick 1711 y el caso existe.
TICKS_MEMORIA = 2000
#: `report emergencia` corre la partida que fija el documento de medición:
#: semilla 42 y 1200 ticks (la misma que usan los veredictos de los papers).
TICKS_EMERGENCIA = 1200
#: Cada cuántos ticks muestrea `report telemetry`: 10 filas para 600 ticks.
INTERVALO_TELEMETRIA = 60
#: Columnas del CSV de telemetría, en el orden en que se escriben.
CAMPOS_TELEMETRIA = (
    "tick",
    "poblacion",
    "divergentes",
    "conformistas",
    "neutros",
    "nodos",
    "aristas",
    "media_energia",
    "media_sed",
)
#: Entradas de diario que publica `report diary` si no se pide otra cosa.
DIARIO_ULTIMAS = 5


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tribal", description="La Tribu.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)
    hello = sub.add_parser("hello", help="Comando de ejemplo: saluda y sale.")
    hello.add_argument("--name", default="mundo", help="A quién saludar.")

    run = sub.add_parser("run", help="Ejecuta la simulación de Fase 0.")
    run.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla del mundo; manda sobre la del --config (default 42).",
    )
    run.add_argument(
        "--individuos",
        type=int,
        default=None,
        help=f"Población inicial, {MIN_INDIVIDUOS}-{MAX_INDIVIDUOS}; manda sobre el --config "
        "(default 12).",
    )
    run.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Fichero JSON con los parámetros de la partida (ver docs/config-ejemplo.json).",
    )
    run.add_argument("--ticks", type=int, default=0, help="Ticks a simular; 0 = sin límite.")
    run.add_argument(
        "--crisis",
        action="store_true",
        help="Sequía (concepto §13): menos agua y bayas, más sed y más intentos divergentes.",
    )
    run.add_argument(
        "--transmision-viva",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Transmisión viva (TRANSMISION-VIVA): en calma, descubrir un nodo enseña el "
        "oficio de su rama y verlo practicar permite imitarlo. `--no-transmision-viva` "
        "(default) no mueve ninguna trayectoria.",
    )
    run.add_argument("--headless", action="store_true", help="Sin ventana.")
    run.add_argument("--json", action="store_true", help="Resumen como un único objeto JSON.")
    run.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Escribe la partida en esa base SQLite (se vuelca al cerrar y cada "
        "`ticks_guardado` ticks). Si ya existe, se reanuda; `--fresh` la borra.",
    )
    run.add_argument(
        "--fresh",
        action="store_true",
        help="Borra la base indicada por --db antes de empezar una partida nueva.",
    )
    run.add_argument(
        "--resume",
        action="store_true",
        help="Reanuda la partida de --db desde el tick guardado y suma --ticks.",
    )
    run.add_argument("--benchmark", action="store_true", help="Falla si no cabe en 16.67 ms/tick.")
    run.add_argument(
        "--llm",
        choices=("off", "stub", "http"),
        default="off",
        help="Capa LLM: `off` (instinto, default), `stub` (backend falso determinista) "
        "o `http` (Ollama en 127.0.0.1:11434).",
    )
    run.add_argument(
        "--llm-sincrono",
        action="store_true",
        help="Sin hilo: la petición se resuelve en el tick. Determinista; para tests.",
    )
    run.add_argument(
        "--llm-max-en-vuelo",
        type=int,
        default=MAX_EN_VUELO_POR_DEFECTO,
        help=f"Peticiones aceptadas sin respuesta (default {MAX_EN_VUELO_POR_DEFECTO}).",
    )
    run.add_argument(
        "--warmup",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Con `--llm http`, carga el modelo con una inferencia trivial al arrancar "
        "(~3 s medidos) para que la primera decisión no se pierda por el cold start; "
        "`--no-warmup` lo desactiva.",
    )

    world = sub.add_parser("world", help="El mundo guardado: empezar de cero.")
    world_sub = world.add_subparsers(dest="world", required=True)
    reset = world_sub.add_parser(
        "reset",
        help="Nuevo mundo: archiva o borra la partida y crea una tribu nueva.",
        description=(
            "Archiva (default) o borra la partida de --db (con sus sidecars -wal/-shm y "
            "su save_meta.json) y crea un mundo nuevo en tick 0 con una tribu de 12 "
            "individuos (8-15). Archivar mueve la partida a archivo/ junto a la base; si "
            "no había partida, no se crea archivo/. La semilla nueva sale de "
            "random.SystemRandom() si no se pasa --seed, y se imprime para poder repetir "
            "el mundo. Es destructivo: sin --yes no toca nada y sale con 2 (concepto §17)."
        ),
    )
    reset.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Base de la partida (default data/world.db, relativo al directorio actual).",
    )
    reset.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla del mundo nuevo; si no se pasa, una aleatoria que se imprime.",
    )
    modo = reset.add_mutually_exclusive_group()
    modo.add_argument(
        "--archivar",
        action="store_true",
        help="Mueve la partida vieja a archivo/ junto a la base (default).",
    )
    modo.add_argument(
        "--borrar",
        action="store_true",
        help="Elimina la partida vieja en vez de archivarla.",
    )
    reset.add_argument(
        "--yes",
        action="store_true",
        help="Confirma la acción destructiva; sin esto el comando no toca nada.",
    )

    culture = sub.add_parser(
        "culture",
        help="Consulta el grafo de cultura de una partida guardada.",
    )
    culture_sub = culture.add_subparsers(dest="culture", required=True)
    ask = culture_sub.add_parser(
        "ask",
        help="Pregunta al grafo: ruta hasta un nodo/rama o nodos apagados.",
        description=(
            "Responde a una pregunta sobre la partida guardada, sin simular: "
            "`que ruta llevo al fuego` devuelve el camino mínimo de nodos con su "
            "origen, autor y tick; `que nodos se apagaron` lista las técnicas "
            "perdidas con su portador. Una pregunta sin respuesta no es un error "
            "(exit 0); una base inválida sí (exit 2)."
        ),
    )
    ask.add_argument("--db", type=Path, required=True, help="Base SQLite de la partida.")
    ask.add_argument("--query", required=True, help="La pregunta en lenguaje natural.")
    ask.add_argument("--json", action="store_true", help="Respuesta como un único objeto JSON.")

    report = sub.add_parser("report", help="Informes de la tribu, sin abrir ventana.")
    informes = report.add_subparsers(dest="report", required=True)
    culture = informes.add_parser(
        "culture",
        help="Árbol de conocimiento: nodos, aristas y porcentaje fuera del árbol.",
        description=(
            "Corre una partida headless corta (--ticks, 600 por defecto) y resume el "
            "grafo de cultura de esa corrida. Todavía no hay partida persistida: "
            "cuando exista `tribu.db`, este comando leerá el grafo guardado en vez "
            "de simular."
        ),
    )
    culture.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla del mundo; manda sobre la del --config (default 42).",
    )
    culture.add_argument(
        "--ticks",
        type=int,
        default=TICKS_INFORME,
        help=f"Ticks a simular antes del informe (default {TICKS_INFORME}).",
    )
    culture.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Fichero JSON con los parámetros de la partida (ver docs/config-ejemplo.json).",
    )
    culture.add_argument(
        "--crisis",
        action="store_true",
        help="Simula la crisis (sequía) antes de resumir el grafo.",
    )
    culture.add_argument("--json", action="store_true", help="Informe como un único objeto JSON.")

    telemetria = informes.add_parser(
        "telemetry",
        help="Telemetría por intervalo: población, temperamentos, grafo y medias.",
        description=(
            "Corre una partida headless y toma una muestra cada --intervalo ticks "
            "(población, divergentes, conformistas, neutros, nodos, aristas y medias "
            "de energía y sed). Con --llm añade a cada muestra peticiones, aplicadas, "
            "descartadas, fallos y latencia media del LLM. Determinista: mismo seed, "
            "ticks e intervalo, mismas muestras. Con --db no simula: lee la tabla "
            "`telemetria` de una partida guardada; --csv la vuelca en CSV y --json "
            "devuelve la lista de muestras."
        ),
    )
    telemetria.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla del mundo; manda sobre la del --config (default 42).",
    )
    telemetria.add_argument(
        "--ticks",
        type=int,
        default=TICKS_INFORME,
        help=f"Ticks a simular (default {TICKS_INFORME}).",
    )
    telemetria.add_argument(
        "--intervalo",
        type=int,
        default=INTERVALO_TELEMETRIA,
        help=f"Ticks entre muestras (default {INTERVALO_TELEMETRIA}).",
    )
    telemetria.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Fichero JSON con los parámetros de la partida (ver docs/config-ejemplo.json).",
    )
    telemetria.add_argument(
        "--crisis",
        action="store_true",
        help="Simula la crisis (sequía) durante la toma de muestras.",
    )
    telemetria.add_argument(
        "--llm",
        choices=("off", "stub", "http"),
        default="off",
        help="Capa LLM cuyos contadores se muestrean: `off` (default), `stub` o `http`.",
    )
    telemetria.add_argument(
        "--llm-sincrono",
        action="store_true",
        help="Sin hilo: la petición se resuelve en el tick. Determinista; para tests.",
    )
    telemetria.add_argument(
        "--json", action="store_true", help="Muestras como un único objeto JSON."
    )
    telemetria.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Lee la telemetría de esa base SQLite en vez de simular.",
    )
    telemetria.add_argument(
        "--csv",
        type=Path,
        nargs="?",
        const=Path("-"),
        default=None,
        metavar="PATH",
        help="Escribe CSV con cabecera (sin PATH, a stdout); implica --db.",
    )

    diario = informes.add_parser(
        "diary",
        help="Diario: los últimos hitos de una corrida y su frase, si la hubo.",
        description=(
            "Corre una partida headless (--ticks, 600 por defecto) y publica las "
            "últimas --last entradas del diario: tick, tipo, individuo, texto y si "
            "la frase la puso el LLM. Sin capa LLM el hito se registra igual, sin "
            "narración; `--llm stub --llm-sincrono` es el modo reproducible."
        ),
    )
    diario.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla del mundo; manda sobre la del --config (default 42).",
    )
    diario.add_argument(
        "--ticks",
        type=int,
        default=TICKS_INFORME,
        help=f"Ticks a simular (default {TICKS_INFORME}).",
    )
    diario.add_argument(
        "--last",
        type=int,
        default=DIARIO_ULTIMAS,
        help=f"Entradas más recientes a mostrar (default {DIARIO_ULTIMAS}).",
    )
    diario.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Fichero JSON con los parámetros de la partida (ver docs/config-ejemplo.json).",
    )
    diario.add_argument(
        "--crisis",
        action="store_true",
        help="Simula la crisis (sequía) antes de leer el diario.",
    )
    diario.add_argument(
        "--llm",
        choices=("off", "stub", "http"),
        default="off",
        help="Capa LLM que narra los hitos: `off` (default), `stub` o `http`.",
    )
    diario.add_argument(
        "--llm-sincrono",
        action="store_true",
        help="Sin hilo: la frase se resuelve en el tick. Determinista; para tests.",
    )
    diario.add_argument("--json", action="store_true", help="Diario como un único objeto JSON.")

    memoria = informes.add_parser(
        "memoria",
        help="Memoria cultural: recuperación, atribución de origen y contradicciones.",
        description=(
            "Corre una partida headless (--ticks, 2000 por defecto) y mide la memoria "
            "cultural sobre el grafo y el diario: quién descubrió cada nodo y cuándo, "
            "de quién se aprendió cada rasgo y si dos recuerdos se contradicen. "
            "Publica top1 (el reclamo bueno es el primero) y topk (está en los tres "
            "recuperados) por separado. Una sonda tribal que contradice al diario se "
            "marca; no se elige un valor."
        ),
    )
    memoria.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla del mundo; manda sobre la del --config (default 42).",
    )
    memoria.add_argument(
        "--ticks",
        type=int,
        default=TICKS_MEMORIA,
        help=f"Ticks a simular (default {TICKS_MEMORIA}: hace falta una partida larga "
        "para que existan nodos apagados).",
    )
    memoria.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Fichero JSON con los parámetros de la partida (ver docs/config-ejemplo.json).",
    )
    memoria.add_argument(
        "--crisis",
        action="store_true",
        help="Simula la crisis (sequía) antes de medir la memoria.",
    )
    memoria.add_argument("--json", action="store_true", help="Benchmark como un único objeto JSON.")

    base_datos = informes.add_parser(
        "db",
        help="Partida persistida: población, nodos por origen, aristas, diario y telemetría.",
        description=(
            "Abre una base escrita por `run --db` y cuenta lo que hay dentro: "
            "individuos vivos, nodos por origen, aristas, diario, telemetría y "
            "recursos. No simula ni modifica nada; sale con 2 si el fichero no "
            "es una partida SQLite válida."
        ),
    )
    base_datos.add_argument("--db", type=Path, required=True, help="Base SQLite de la partida.")
    base_datos.add_argument(
        "--json", action="store_true", help="Informe como un único objeto JSON."
    )

    kpi = informes.add_parser(
        "kpi",
        help="Criterio de hecho de objetivo.md §3: cuatro hitos y los dos umbrales del 50 %.",
        description=(
            "Ejecuta la comprobación de `objetivo.md` §3 sobre una partida guardada, "
            "sin simular ni escribir: los cuatro hitos de §3.1 (fuego, herramienta "
            "compuesta, proto-lenguaje y mito), el porcentaje de nodos activos que no "
            "estaban en el seed inicial que guarda la partida (§3.2, `pct_fuera_seed`), "
            "el porcentaje de nodos de procedencia por origen (`pct_emergentes`) "
            "y la última era narrativa, con el veredicto global. "
            "Sale con 2 si el fichero no es una partida SQLite válida."
        ),
    )
    kpi.add_argument("--db", type=Path, required=True, help="Base SQLite de la partida.")
    kpi.add_argument("--json", action="store_true", help="Informe como un único objeto JSON.")

    emergencia = informes.add_parser(
        "emergencia",
        help="Las tres dimensiones: novedad estructural, retención y efecto conductual.",
        description=(
            "Mide las tres dimensiones de `vault/01_PROYECTO/kpi-emergencia.md` "
            "sobre una partida: graphlets 2-5 del grafo final contra el seed "
            "persistido y 20 nulos con semilla fija, nodos vivos con portador y "
            "vida activa, y energía de portadores frente a no portadores al "
            "terminar (asociación, no causalidad). Sin `--db` corre una partida "
            "headless determinista con `--seed/--ticks` y el LLM apagado por "
            "defecto; con `--db` lee el grafo y la población guardados."
        ),
    )
    emergencia.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla del mundo; manda sobre la del --config (default 42).",
    )
    emergencia.add_argument(
        "--ticks",
        type=int,
        default=TICKS_EMERGENCIA,
        help=f"Ticks a simular (default {TICKS_EMERGENCIA}).",
    )
    emergencia.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Fichero JSON con los parámetros de la partida (ver docs/config-ejemplo.json).",
    )
    emergencia.add_argument(
        "--crisis",
        action="store_true",
        help="Simula la crisis (sequía) durante la corrida.",
    )
    emergencia.add_argument(
        "--llm",
        choices=("off", "stub"),
        default="off",
        help="Capa LLM de la corrida: `off` (default, determinista) o `stub`.",
    )
    emergencia.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Lee el grafo y la población de esa base SQLite en vez de simular.",
    )
    emergencia.add_argument(
        "--json", action="store_true", help="Informe como un único objeto JSON."
    )

    ablacion = informes.add_parser(
        "ablacion",
        help="A/B de un canal cultural: KPI con el canal y sin él, semilla a semilla.",
        description=(
            "Corre la misma semilla y la misma configuración salvo el canal apagado "
            "y publica los hitos, `pct_fuera_seed`, `pct_emergentes`, el veredicto y "
            "los nodos por origen de los dos brazos. No promedia el veredicto: cada "
            "semilla va en su fila. Los canales son `llm`, `ensenanza`, `imitacion`, "
            "`combinacion`, `interaccion`, `persona` y `relato` (`todos` los recorre)."
        ),
    )
    ablacion.add_argument(
        "--canal",
        default="llm",
        choices=[*CANALES, "todos"],
        help="Canal a ablacionar, o `todos` (default llm).",
    )
    ablacion.add_argument(
        "--seeds",
        default="1-3",
        help="Semillas a correr: `1-3`, `1,3,5` o una mezcla (default 1-3).",
    )
    ablacion.add_argument(
        "--ticks",
        type=int,
        default=TICKS_POR_DEFECTO,
        help=f"Ticks por corrida (default {TICKS_POR_DEFECTO}).",
    )
    ablacion.add_argument(
        "--llm",
        choices=("off", "stub", "script", "http"),
        default=None,
        help=(
            "Capa del brazo encendido. Por defecto `off`; para `llm`, `persona` y "
            "`relato` el default es `stub` porque sin prompt no hay canal que apagar. "
            "`script` reproduce el backend guionizado de A6/A11."
        ),
    )
    ablacion.add_argument(
        "--crisis",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Corre en crisis (default). `--no-crisis` mide la calma.",
    )
    ablacion.add_argument(
        "--fps",
        type=float,
        default=0.0,
        help="Cadencia headless: `--fps 60` duerme 1/60 s entre ticks y da margen a que "
        "llegue la respuesta del modelo (default 0 = sin pausa).",
    )
    ablacion.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="Timeout de cada inferencia HTTP en segundos (default 3.0; con `--llm http` "
        "el cold start del modelo pide más, p. ej. 120).",
    )
    ablacion.add_argument("--json", action="store_true", help="Informe como JSON.")

    gate = informes.add_parser(
        "gate-f1",
        help="Barrido de la puerta F1→F2: proporción divergente en calma y en crisis.",
        description=(
            "Corre las dos ramas (calma y crisis, la misma configuración salvo `crisis`) "
            "sobre las semillas pedidas y publica div%, media y sigma, nacidos, nodos "
            "nuevos, población y extinciones, con un veredicto booleano por criterio. "
            "Los valores por defecto son el barrido que publica la puerta: 1-10 x 8000."
        ),
    )
    gate.add_argument(
        "--seeds",
        default=f"{SEMILLAS_PUERTA[0]}-{SEMILLAS_PUERTA[-1]}",
        help=f"Semillas a correr: `1-10`, `1,3,5` o una mezcla (default {SEMILLAS_PUERTA[0]}-{SEMILLAS_PUERTA[-1]}).",
    )
    gate.add_argument(
        "--ticks",
        type=int,
        default=TICKS_PUERTA,
        help=f"Ticks por corrida (default {TICKS_PUERTA}).",
    )
    gate.add_argument(
        "--individuos",
        type=int,
        default=12,
        help=(
            f"Población inicial del barrido, {MIN_INDIVIDUOS}-{MAX_INDIVIDUOS_BARRIDO} "
            "(el juego sigue 8-15; default 12)."
        ),
    )
    gate.add_argument(
        "--movilidad",
        type=float,
        default=1.0,
        help="Multiplicador del paso de cada individuo (1.0 = el de siempre; Page & French, 2020).",
    )
    gate.add_argument(
        "--familias",
        type=int,
        default=0,
        help="Zonas de residencia en que se reparten los fundadores (0 = dispersos).",
    )
    gate.add_argument("--json", action="store_true", help="Barrido como un único objeto JSON.")

    gate_f2 = informes.add_parser(
        "gate-f2",
        help="Puerta F2→F3: nodos fuera del árbol propuestos por el LLM y narración.",
        description=(
            "Corre una partida por semilla con un backend guionizado determinista y "
            "publica nodos totales y por origen, nodos fuera del árbol con autor y "
            "tick, el porcentaje fuera del seed y el de procedencia por origen, la era "
            "que puso el modelo, narraciones por individuo, concentración "
            "top-3 y el veredicto. Los valores por defecto son los de la puerta: "
            f"{SEMILLAS_PUERTA_F2[0]}-{SEMILLAS_PUERTA_F2[-1]} x {TICKS_PUERTA_F2} en crisis."
        ),
    )
    gate_f2.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Una sola semilla; manda sobre --seeds.",
    )
    gate_f2.add_argument(
        "--seeds",
        default=f"{SEMILLAS_PUERTA_F2[0]}-{SEMILLAS_PUERTA_F2[-1]}",
        help=(
            "Semillas a correr: `1-5`, `1,3,5` o una mezcla "
            f"(default {SEMILLAS_PUERTA_F2[0]}-{SEMILLAS_PUERTA_F2[-1]})."
        ),
    )
    gate_f2.add_argument(
        "--ticks",
        type=int,
        default=TICKS_PUERTA_F2,
        help=f"Ticks por corrida (default {TICKS_PUERTA_F2}).",
    )
    gate_f2.add_argument(
        "--individuos",
        type=int,
        default=12,
        help=(
            f"Población inicial de la puerta, {MIN_INDIVIDUOS}-{MAX_INDIVIDUOS_BARRIDO} "
            "(el juego sigue 8-15; default 12)."
        ),
    )
    gate_f2.add_argument(
        "--movilidad",
        type=float,
        default=1.0,
        help="Multiplicador del paso de cada individuo (1.0 = el de siempre; Page & French, 2020).",
    )
    gate_f2.add_argument(
        "--familias",
        type=int,
        default=0,
        help="Zonas de residencia en que se reparten los fundadores (0 = dispersos).",
    )
    gate_f2.add_argument(
        "--crisis",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Crisis (sequía) antes de medir; `--no-crisis` la apaga (default crisis).",
    )
    gate_f2.add_argument(
        "--llm",
        choices=("off", "stub", "http", "script"),
        default="script",
        help="Capa LLM de la puerta: `script` (guion determinista, default), `stub`, "
        "`http` u `off`.",
    )
    gate_f2.add_argument(
        "--llm-sincrono",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Resuelve la petición en el tick (default); `--no-llm-sincrono` usa la cola "
        "asíncrona.",
    )
    gate_f2.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="Timeout de cada inferencia HTTP en segundos (default 3.0; con --llm http "
        "el cold start del modelo pide más, p. ej. 120).",
    )
    gate_f2.add_argument(
        "--fps",
        type=float,
        default=0.0,
        help="Cadencia headless: `--fps 60` duerme 1/60 s entre ticks y hace que la ventana "
        "de 180 ticks dure 3 s, como en el juego (default 0 = sin pausa).",
    )
    gate_f2.add_argument(
        "--json", action="store_true", help="Tabla y veredicto como un único objeto JSON."
    )

    sensibilidad = informes.add_parser(
        "sensibilidad",
        help="Sensibilidad de las puertas al censo, la movilidad y las familias (Page & French).",
        description=(
            "Corre las puertas F1 y F2 en el producto cartesiano N × movilidad × "
            "familias y publica veredicto, recuentos y estabilidad (población y "
            "muertes) por celda. Sirve para saber si el veredicto depende del "
            "tamaño del grupo: en Tribal 12 es un escenario, no una constante."
        ),
    )
    sensibilidad.add_argument(
        "--seeds",
        default=f"{SEMILLAS_SENSIBILIDAD[0]}-{SEMILLAS_SENSIBILIDAD[-1]}",
        help=(
            "Semillas a correr: `1-10`, `1,3,5` o una mezcla "
            f"(default {SEMILLAS_SENSIBILIDAD[0]}-{SEMILLAS_SENSIBILIDAD[-1]}; con menos de 6 "
            "el veredicto de F1 sale n/d)."
        ),
    )
    sensibilidad.add_argument(
        "--ns",
        default=",".join(str(n) for n in NS_SENSIBILIDAD),
        help=(
            f"Valores de N a barrer, {MIN_INDIVIDUOS}-{MAX_INDIVIDUOS_BARRIDO} "
            f"(default {','.join(str(n) for n in NS_SENSIBILIDAD)})."
        ),
    )
    sensibilidad.add_argument(
        "--movilidades",
        default="1",
        help="Movilidades a barrer: `0.5,1,2` (default 1).",
    )
    sensibilidad.add_argument(
        "--familias",
        default="0",
        help="Composición familiar: zonas de residencia a barrer, `0,3` (default 0 = dispersos).",
    )
    sensibilidad.add_argument(
        "--ticks-f1",
        type=int,
        default=TICKS_F1_SENSIBILIDAD,
        help=f"Ticks del barrido F1 por corrida (default {TICKS_F1_SENSIBILIDAD}).",
    )
    sensibilidad.add_argument(
        "--ticks-f2",
        type=int,
        default=TICKS_F2_SENSIBILIDAD,
        help=f"Ticks de la puerta F2 por corrida (default {TICKS_F2_SENSIBILIDAD}).",
    )
    sensibilidad.add_argument(
        "--llm",
        choices=("off", "stub", "script"),
        default="script",
        help="Capa LLM de la puerta F2: `script` (guion determinista, default), `stub` u `off`.",
    )
    sensibilidad.add_argument(
        "--json", action="store_true", help="Tabla como un único objeto JSON."
    )

    cribado = informes.add_parser(
        "cribado",
        help="Sensibilidad en dos etapas: cribado OFAT y factorial de interacciones.",
        description=(
            "Etapa 1: mueve un parámetro cada vez (N, movilidad, familias, reparto) "
            "y mide el veredicto de F1, el ratio de F2 y la población/muertes. "
            "Etapa 2: factorial 2^k acotado sobre los supervivientes (N, "
            "movilidad) con crisis como contraste fijo, con tamaños de efecto "
            "por factor e interacción. No es Sobol: no descompone la varianza."
        ),
    )
    cribado.add_argument(
        "--seeds",
        default=f"{SEMILLAS_CRIBADO[0]}-{SEMILLAS_CRIBADO[-1]}",
        help=(
            "Semillas a correr: `1-6`, `1,3,5` o una mezcla "
            f"(default {SEMILLAS_CRIBADO[0]}-{SEMILLAS_CRIBADO[-1]}; con menos de 6 "
            "el veredicto de F1 sale n/d)."
        ),
    )
    cribado.add_argument(
        "--ticks-f1",
        type=int,
        default=TICKS_CRIBADO_F1,
        help=f"Ticks del barrido F1 del cribado (default {TICKS_CRIBADO_F1}).",
    )
    cribado.add_argument(
        "--ticks-f2",
        type=int,
        default=TICKS_CRIBADO_F2,
        help=f"Ticks de la puerta F2 del cribado (default {TICKS_CRIBADO_F2}).",
    )
    cribado.add_argument(
        "--ticks-factorial",
        type=int,
        default=TICKS_FACTORIAL,
        help=f"Ticks de cada celda del factorial (default {TICKS_FACTORIAL}).",
    )
    cribado.add_argument(
        "--llm",
        choices=("off", "stub", "script"),
        default="script",
        help="Capa LLM de la puerta F2: `script` (guion determinista, default), `stub` u `off`.",
    )
    cribado.add_argument(
        "--json", action="store_true", help="Cribado y factorial como un único objeto JSON."
    )

    calibracion = informes.add_parser(
        "calibracion",
        help="ABC por rechazo contra varios patrones simultáneos (De Visscher et al.).",
        description=(
            "Muestrea un prior acotado de N, movilidad y familias y puntúa cada "
            "candidata contra seis patrones a la vez: población final, muertes, "
            "pct_fuera_seed, pct_emergentes, div% y nodos activos. Una candidata "
            "que solo reproduce el porcentaje de nodos no previstos se rechaza "
            "aunque su distancia salga buena. No es ABC completo: no hay "
            "posterior ni verificación predictiva, y la referencia es "
            "pseudo-observada por el propio motor."
        ),
    )
    calibracion.add_argument(
        "--seeds",
        default=f"{SEMILLAS_CALIBRACION[0]}-{SEMILLAS_CALIBRACION[-1]}",
        help=(
            "Semillas a correr: `1-2`, `1,3,5` o una mezcla "
            f"(default {SEMILLAS_CALIBRACION[0]}-{SEMILLAS_CALIBRACION[-1]})."
        ),
    )
    calibracion.add_argument(
        "--candidatas",
        type=int,
        default=CANDIDATAS_CALIBRACION,
        help=f"Candidatas a muestrear del prior, 1-100 (default {CANDIDATAS_CALIBRACION}).",
    )
    calibracion.add_argument(
        "--muestreo-semilla",
        type=int,
        default=MUESTREO_SEMILLA,
        help=f"Semilla del muestreo del prior (default {MUESTREO_SEMILLA}).",
    )
    calibracion.add_argument(
        "--ticks-f1",
        type=int,
        default=TICKS_F1_CALIBRACION,
        help=f"Ticks del barrido F1 por corrida (default {TICKS_F1_CALIBRACION}).",
    )
    calibracion.add_argument(
        "--ticks-f2",
        type=int,
        default=TICKS_F2_CALIBRACION,
        help=f"Ticks de la puerta F2 por corrida (default {TICKS_F2_CALIBRACION}).",
    )
    calibracion.add_argument(
        "--llm",
        choices=("off", "stub", "script"),
        default="script",
        help="Capa LLM de la puerta F2: `script` (guion determinista, default), `stub` u `off`.",
    )
    calibracion.add_argument(
        "--json", action="store_true", help="Calibración como un único objeto JSON."
    )

    export = sub.add_parser("export", help="Exporta el grafo a Markdown para Obsidian.")
    export_sub = export.add_subparsers(dest="export", required=True)
    obsidian = export_sub.add_parser(
        "obsidian",
        help="Un .md por nodo con frontmatter y [[wikilinks]] por arista.",
        description=(
            "Vuelca nodos y aristas de una partida a Markdown: un fichero por "
            "nodo con frontmatter (origen, rama, estado, autor, tick) y una "
            "sección de relaciones con [[wikilinks]], más un index.md con el "
            "resumen. Es determinista e idempotente: dos ejecuciones seguidas "
            "dejan los mismos bytes. No borra .md viejos que ya no correspondan."
        ),
    )
    obsidian.add_argument("--db", type=Path, required=True, help="Base SQLite de la partida.")
    obsidian.add_argument(
        "--out",
        type=Path,
        default=Path("vault-tribu"),
        help="Carpeta del vault donde escribir el export (default vault-tribu/).",
    )

    llm = sub.add_parser("llm", help="Capa LLM local (Ollama).")
    llm_sub = llm.add_subparsers(dest="llm", required=True)
    selfcheck = llm_sub.add_parser(
        "selfcheck",
        help="Comprueba si el servicio y el modelo responden.",
        description=(
            "Hace `GET /api/tags` al endpoint de Ollama y publica disponible, "
            "latencia y error. Si no hay servicio no es un fallo del comando: "
            "la tribu funciona sin LLM por diseño."
        ),
    )
    selfcheck.add_argument(
        "--endpoint",
        default=ENDPOINT_POR_DEFECTO,
        help=f"Endpoint de Ollama (default {ENDPOINT_POR_DEFECTO}).",
    )
    selfcheck.add_argument(
        "--modelo",
        default=MODELO_POR_DEFECTO,
        help=f"Identificador del modelo (default {MODELO_POR_DEFECTO}).",
    )
    selfcheck.add_argument(
        "--timeout",
        type=float,
        default=TIMEOUT_POR_DEFECTO,
        help=f"Timeout en segundos (default {TIMEOUT_POR_DEFECTO}).",
    )
    selfcheck.add_argument("--json", action="store_true", help="Informe como un único objeto JSON.")

    evaluar_llm = llm_sub.add_parser(
        "eval",
        help="Acierto del contrato candidatas → elige → valida en escenarios simples.",
        description=(
            "Corre escenarios con una acción claramente correcta y publica el "
            "acierto. `--backend simulado` (default) usa un backend competente y "
            "prueba el contrato, no el modelo; `--backend http` mide el modelo "
            "real contra Ollama y no revienta si el servicio no está. La "
            "narración se cuenta en `narracion`, aparte de la elección."
        ),
    )
    evaluar_llm.add_argument(
        "--backend",
        choices=("simulado", "http"),
        default="simulado",
        help="`simulado` (contrato, CI) o `http` (Ollama real).",
    )
    evaluar_llm.add_argument(
        "--escenarios",
        type=int,
        default=ESCENARIOS_POR_DEFECTO,
        help=f"Cuántos escenarios correr (default {ESCENARIOS_POR_DEFECTO}).",
    )
    evaluar_llm.add_argument(
        "--replicas",
        type=int,
        default=1,
        help="Veces que se repite la batería; una sola pasada no es robusta (default 1).",
    )
    evaluar_llm.add_argument(
        "--endpoint",
        default=ENDPOINT_POR_DEFECTO,
        help=f"Endpoint de Ollama para `--backend http` (default {ENDPOINT_POR_DEFECTO}).",
    )
    evaluar_llm.add_argument(
        "--modelo",
        default=MODELO_POR_DEFECTO,
        help=f"Identificador del modelo (default {MODELO_POR_DEFECTO}).",
    )
    evaluar_llm.add_argument(
        "--timeout",
        type=float,
        default=TIMEOUT_POR_DEFECTO,
        help=f"Timeout en segundos (default {TIMEOUT_POR_DEFECTO}).",
    )
    evaluar_llm.add_argument("--json", action="store_true", help="Informe como objeto JSON.")

    benchmark_llm = llm_sub.add_parser(
        "benchmark",
        help="Corre los 20 dilemas congelados y publica cada caso.",
        description=(
            "Mide elección, acierto, cumplimiento, justificación y latencia por "
            "decisión sobre los 20 dilemas de `dilemas.json` (semilla fija). "
            "`--backend stub` es determinista y no toca la red; `--backend http` "
            "mide el modelo real contra Ollama. `--no-enum` omite la lista del "
            "esquema para medir cuánto constriñe el decodificador."
        ),
    )
    benchmark_llm.add_argument(
        "--backend",
        choices=("stub", "http"),
        default="stub",
        help="`stub` (control justificado, CI) o `http` (Ollama real).",
    )
    benchmark_llm.add_argument(
        "--enum",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Restringir `accion` a las candidatas en `format` (default sí).",
    )
    benchmark_llm.add_argument(
        "--endpoint",
        default=ENDPOINT_POR_DEFECTO,
        help=f"Endpoint de Ollama para `--backend http` (default {ENDPOINT_POR_DEFECTO}).",
    )
    benchmark_llm.add_argument(
        "--modelo",
        default=MODELO_POR_DEFECTO,
        help=f"Identificador del modelo (default {MODELO_POR_DEFECTO}).",
    )
    benchmark_llm.add_argument(
        "--timeout",
        type=float,
        default=TIMEOUT_POR_DEFECTO,
        help=f"Timeout en segundos (default {TIMEOUT_POR_DEFECTO}; con http suele hacer falta más).",
    )
    benchmark_llm.add_argument("--json", action="store_true", help="Informe como objeto JSON.")

    replay = sub.add_parser(
        "replay",
        help="Paquete de reproducción por experimento (Baltes et al., 2026).",
        description=(
            "`grabar` corre una partida y deja un directorio con tape.jsonl "
            "(prompt, candidatas, esquema, trazas y respuestas por petición), "
            "meta.json (modelo, versión, semilla, config y tamaños) y un README. "
            "`reproducir` repite la partida solo desde el tape: no consulta al LLM."
        ),
    )
    replay_sub = replay.add_subparsers(dest="replay", required=True)
    grabar_replay = replay_sub.add_parser(
        "grabar",
        help="Corre una partida y escribe el paquete de reproducción.",
    )
    grabar_replay.add_argument("--dir", type=Path, required=True, help="Directorio del paquete.")
    grabar_replay.add_argument(
        "--ticks",
        type=int,
        default=TICKS_INFORME,
        help=f"Ticks de la corrida (default {TICKS_INFORME}).",
    )
    grabar_replay.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Semilla; sin ella, la del fichero de config o 42.",
    )
    grabar_replay.add_argument(
        "--config",
        type=Path,
        default=None,
        help="SimConfig JSON de la corrida (opcional).",
    )
    grabar_replay.add_argument(
        "--llm",
        choices=("stub", "http"),
        default="stub",
        help="`stub` (determinista, CI) o `http` (Ollama real).",
    )
    grabar_replay.add_argument(
        "--modelo",
        default=MODELO_POR_DEFECTO,
        help=f"Identificador del modelo (default {MODELO_POR_DEFECTO}).",
    )
    grabar_replay.add_argument(
        "--timeout",
        type=float,
        default=TIMEOUT_POR_DEFECTO,
        help=(
            "Timeout por petición en segundos (default "
            f"{TIMEOUT_POR_DEFECTO}; con `--llm http` suele hacer falta más)."
        ),
    )
    grabar_replay.add_argument(
        "--maximo-decisiones",
        type=int,
        default=modulo_replay.MAXIMO_DECISIONES_POR_DEFECTO,
        help=(
            "Techo de decisiones grabadas; al alcanzarlo el paquete se marca "
            f"truncado y no se reproduce (default {modulo_replay.MAXIMO_DECISIONES_POR_DEFECTO})."
        ),
    )
    grabar_replay.add_argument("--json", action="store_true", help="Informe como objeto JSON.")
    reproducir_replay = replay_sub.add_parser(
        "reproducir",
        help="Repite la partida desde el tape, sin volver a consultar al LLM.",
    )
    reproducir_replay.add_argument(
        "--dir", type=Path, required=True, help="Directorio del paquete."
    )
    reproducir_replay.add_argument("--json", action="store_true", help="Informe como objeto JSON.")

    return parser


def hello(name: str) -> str:
    return f"Hola, {name}."


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "hello":
        print(hello(args.name))
        return 0
    if args.command == "run":
        return _run(args)
    if args.command == "world":
        return _world_reset(args)
    if args.command == "culture":
        return _culture_ask(args)
    if args.command == "report":
        if args.report == "gate-f1":
            return _report_gate_f1(args)
        if args.report == "gate-f2":
            return _report_gate_f2(args)
        if args.report == "sensibilidad":
            return _report_sensibilidad(args)
        if args.report == "cribado":
            return _report_cribado(args)
        if args.report == "calibracion":
            return _report_calibracion(args)
        if args.report == "telemetry":
            return _report_telemetry(args)
        if args.report == "diary":
            return _report_diary(args)
        if args.report == "memoria":
            return _report_memoria(args)
        if args.report == "db":
            return _report_db(args)
        if args.report == "kpi":
            return _report_kpi(args)
        if args.report == "emergencia":
            return _report_emergencia(args)
        if args.report == "ablacion":
            return _report_ablacion(args)
        return _report(args)
    if args.command == "export":
        return _export_obsidian(args)
    if args.command == "llm":
        if args.llm == "eval":
            return _llm_eval(args)
        if args.llm == "benchmark":
            return _llm_benchmark(args)
        return _llm_selfcheck(args)
    if args.command == "replay":
        if args.replay == "grabar":
            return _replay_grabar(args)
        return _replay_reproducir(args)
    return 1


def _run(args: argparse.Namespace) -> int:
    def error(mensaje: str) -> int:
        print(f"error: {mensaje}", file=sys.stderr)
        if not args.headless:
            # Lanzado sin consola (doble clic, pythonw) stderr no se ve; el
            # mismo texto va a stdout para que el lanzador pueda mostrarlo.
            print(f"error: {mensaje}")
        return 2

    try:
        base = SimConfig.desde_json(args.config) if args.config else SimConfig()
    except (OSError, ValueError) as exc:
        return error(str(exc))

    # Precedencia: CLI > fichero > defaults.
    individuos = base.individuos if args.individuos is None else args.individuos
    seed = base.seed if args.seed is None else args.seed

    if not MIN_INDIVIDUOS <= individuos <= MAX_INDIVIDUOS:
        return error(
            f"--individuos debe estar entre {MIN_INDIVIDUOS} y {MAX_INDIVIDUOS} "
            f"(recibido {individuos})"
        )
    if args.headless and args.ticks <= 0:
        return error("--headless necesita --ticks mayor que 0")
    if args.llm_max_en_vuelo < 1:
        return error("--llm-max-en-vuelo debe ser mayor que 0")
    if args.llm_sincrono and args.llm == "http":
        return error(
            "--llm-sincrono solo vale con --llm stub: resolver http en el tick "
            "congelaría el bucle hasta el timeout"
        )
    if args.db is None and not args.headless:
        # La sesión con ventana guarda por defecto en `data/world.db`; el modo
        # headless sin `--db` sigue siendo solo RAM (medición, tests).
        args.db = Path("data") / "world.db"
    if args.db is not None and not args.fresh and not args.resume and args.db.exists():
        # Segunda partida: la base ya existe y no se pidió empezar de cero, así
        # que se reanuda en vez de negarse a abrir. No se borra nada; `--fresh`
        # sigue siendo la única vía destructiva.
        args.resume = True
    if args.resume:
        if args.db is None:
            return error("--resume necesita --db")
        if args.fresh:
            return error("--resume y --fresh son excluyentes")
        if not args.db.exists():
            return error(f"no existe la base {args.db}")
        if args.seed is not None or args.individuos is not None or args.config is not None:
            return error(
                "al reanudar, semilla, poblacion y config salen de la base; no se pueden cambiar"
            )
    elif args.db is not None:
        if args.fresh:
            try:
                for sufijo in ("", "-wal", "-shm"):
                    Path(f"{args.db}{sufijo}").unlink(missing_ok=True)
                # La meta es por directorio: si sobrevive al borrado, describe
                # una partida que ya no existe hasta el primer guardado nuevo.
                (args.db.parent / "save_meta.json").unlink(missing_ok=True)
            except OSError as exc:
                return error(f"no puedo borrar {args.db}: {exc}")
    elif args.fresh:
        return error("--fresh necesita --db")

    cola = None
    if args.llm != "off":
        if args.llm == "stub":
            cliente = ClienteLLM(transporte=backend_stub())
        else:
            cliente = ClienteLLM()
            if args.warmup:
                calentado = cliente.precalentar()
                if calentado.ok:
                    print(f"llm: modelo caliente en {calentado.latencia_ms} ms", file=sys.stderr)
                else:
                    print(
                        f"warning: el modelo no se calentó ({calentado.motivo}); la primera "
                        "decisión puede perderse por el cold start",
                        file=sys.stderr,
                    )
        cola = ColaLLM(
            cliente,
            max_en_vuelo=args.llm_max_en_vuelo,
            sincrona=args.llm_sincrono,
        )

    config = replace(
        base,
        seed=seed,
        individuos=individuos,
        crisis=base.crisis or args.crisis,
        transmision_viva=(
            base.transmision_viva if args.transmision_viva is None else args.transmision_viva
        ),
    )
    try:
        simulacion = run_sim(
            args.ticks,
            seed,
            args.headless,
            individuos=individuos,
            config=None if args.resume else config,
            cola=cola,
            db=args.db,
            resume=args.resume,
        )
    except BaseInvalida as exc:
        return error(str(exc))
    except ErrorVentana as exc:
        return error(
            f"no se pudo abrir la ventana: {exc}\n"
            "  ¿Sin pantalla? Una sesión SSH, un servidor o CI no tienen driver de\n"
            "  vídeo. Ejecuta en una terminal con escritorio o usa el modo sin ventana:\n"
            "  uv run python -m tribal run --headless --ticks 600"
        )
    if cola is not None and not cola.cerrar():
        print(
            "warning: la capa LLM no cerró limpia: el hilo tribal-llm sigue vivo",
            file=sys.stderr,
        )
    resumen = simulacion.resumen()

    if args.json:
        print(json.dumps(resumen, ensure_ascii=True))
    else:
        print(_texto_resumen(resumen))

    if args.benchmark:
        return _benchmark(simulacion.ms_tick_medio)
    return 0


def _world_reset(args: argparse.Namespace) -> int:
    """`world reset`: archiva o borra la partida y crea una tribu nueva (§17).

    La acción es destructiva, así que sin `--yes` el comando solo dice qué haría
    y sale con 2 sin tocar nada. La puerta de permisos de `agents/contracts`
    protege a los agentes del arnés, no a la CLI del juego: la confirmación es
    esta. La semilla se sortea después de confirmar, para no anunciar una que
    no se llegó a usar.
    """
    db = args.db if args.db is not None else Path("data") / "world.db"
    if args.db is None:
        print(
            f"aviso: sin --db se usa {db} relativo al directorio actual",
            file=sys.stderr,
        )
    existia = db.is_file()

    if not args.yes:
        if not existia:
            print(
                f"error: no hay partida en {db}; `world reset` creará un mundo nuevo y no "
                "archiva nada; pasa --yes para confirmar",
                file=sys.stderr,
            )
            return 2
        accion = "borrar" if args.borrar else "archivar"
        destino = "" if args.borrar else " en archivo/"
        print(
            f"error: `world reset` va a {accion} {db} (con sus sidecars -wal/-shm y su "
            f"save_meta.json){destino} y a crear un mundo nuevo en su lugar; pasa --yes "
            "para confirmar",
            file=sys.stderr,
        )
        return 2

    seed = modulo_reset.semilla_nueva() if args.seed is None else args.seed
    try:
        if args.borrar:
            modulo_reset.borrar(db)
            origen = f"borrada {db}" if existia else "no habia partida previa"
        else:
            archivo = modulo_reset.archivar(db)
            origen = f"archivado en {archivo}" if archivo is not None else "no habia partida previa"
        modulo_reset.crear(db, seed)
    except OSError as exc:
        print(f"error: no puedo crear el mundo nuevo en {db}: {exc}", file=sys.stderr)
        return 2

    print(f"nuevo mundo: {origen}  seed {seed}  tick 0  -> {db}")
    return 0


def _culture_ask(args: argparse.Namespace) -> int:
    """`culture ask`: pregunta al grafo guardado, sin simular ni escribir.

    La respuesta vacía es legítima —una pregunta sin respuesta no es un fallo
    del comando— y sale con 0. Solo una base inexistente o inválida sale con 2.
    """
    if not args.db.is_file():
        if args.db.exists():
            print(f"error: {args.db} no es un fichero", file=sys.stderr)
        else:
            print(f"error: no existe la base {args.db}", file=sys.stderr)
        return 2
    try:
        repositorio = Repositorio(args.db, crear=False)
    except BaseInvalida as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        grafo = repositorio.cargar().grafo
    finally:
        repositorio.cerrar()

    respuesta = consultar(grafo, args.query)
    if args.json:
        print(json.dumps(respuesta.a_json(), ensure_ascii=True))
    else:
        print(respuesta.texto())
    return 0


def _report(args: argparse.Namespace) -> int:
    """`report culture`: grafo de una corrida headless determinista.

    En Fase 1 la cultura aún no se persiste, así que el informe sale de simular
    `--ticks` ticks con la semilla y la config pedidas. Mismo `--seed/--ticks`
    → mismo informe.
    """
    try:
        base = SimConfig.desde_json(args.config) if args.config else SimConfig()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    seed = base.seed if args.seed is None else args.seed
    if args.ticks <= 0:
        print("error: --ticks debe ser mayor que 0", file=sys.stderr)
        return 2

    config = replace(base, seed=seed, crisis=base.crisis or args.crisis)
    simulacion = run_sim(
        args.ticks, seed, headless=True, individuos=config.individuos, config=config
    )
    grafo = simulacion.grafo.a_json()
    conteo = simulacion.grafo.contar()
    resumen = simulacion.resumen()
    informe: dict[str, Any] = {
        "seed": seed,
        "ticks": args.ticks,
        "crisis": config.crisis,
        **grafo,
        #: Nodos activos y apagados: un nodo perdido se queda en el grafo (§9).
        "activos": conteo["activos"],
        "apagados": conteo["apagados"],
        "nodos_por_estado": {"activo": conteo["activos"], "apagado": conteo["apagados"]},
        #: Nodos que no son escalones del árbol, con su origen y su autor. La
        #: lista es de procedencia por `origen`; el KPI `pct_fuera_seed` mide otra
        #: cosa (lo que no estaba en el arranque), incluidos los escalones.
        "fuera_arbol": [
            nodo
            for nodo in grafo["nodos"]
            if nodo["origen"] in ("combinacion", "interaccion", "llm")
        ],
        #: Los dos ejes de Pugh, Soros & Stanley (2016), publicados aparte:
        #: `novedad` es la estructura (archivo de formas) y `efecto` la calidad
        #: conductual medida. No hay índice que los funda.
        "novedad": resumen["novedad"],
        "efecto": resumen["efecto"],
        #: Trayectoria (Dolson et al., 2019): la serie temporal y su pendiente.
        #: La foto del último tick no dice si el sistema dejó de producir.
        "trayectoria": resumen["trayectoria"],
        #: Motivos de 2-5 nodos (Pržulj, 2007): distribución tipada del grafo
        #: final, distancia al árbol del catálogo y z frente a nulos que
        #: conservan tamaño, tipos y grados. Sin el nulo, crecer parecería
        #: cambiar la forma aunque solo añada nodos.
        "graphlets": graphlets.informe(simulacion.grafo),
    }
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(_texto_cultura(informe))
    return 0


def _report_telemetry(args: argparse.Namespace) -> int:
    """`report telemetry`: una fila por intervalo, no por tick.

    Sin `--db` la corrida es la misma que la de `run --headless` con esos
    `--seed/--ticks` y esa `--config`; la última muestra es el estado final, así
    que coincide con el resumen de esa partida. Con `--db` no simula: lee la
    tabla `telemetria` que dejó `run --db` y la publica como tabla, CSV o JSON.
    """
    if args.db is not None:
        return _report_telemetry_db(args)
    if args.csv is not None:
        print("error: --csv necesita --db", file=sys.stderr)
        return 2

    try:
        base = SimConfig.desde_json(args.config) if args.config else SimConfig()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    seed = base.seed if args.seed is None else args.seed
    if args.ticks <= 0:
        print("error: --ticks debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.intervalo <= 0:
        print("error: --intervalo debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.llm_sincrono and args.llm == "http":
        print(
            "error: --llm-sincrono solo vale con --llm stub: resolver http en el tick "
            "congelaría el bucle hasta el timeout",
            file=sys.stderr,
        )
        return 2

    cola = None
    if args.llm != "off":
        cliente = ClienteLLM(transporte=backend_stub()) if args.llm == "stub" else ClienteLLM()
        cola = ColaLLM(cliente, sincrona=args.llm_sincrono)

    config = replace(base, seed=seed, crisis=base.crisis or args.crisis)
    _, muestras = run_muestreado(
        args.ticks,
        seed,
        args.intervalo,
        individuos=config.individuos,
        config=config,
        cola=cola,
    )
    informe: dict[str, Any] = {
        "seed": seed,
        "ticks": args.ticks,
        "intervalo": args.intervalo,
        "crisis": config.crisis,
        "llm": args.llm,
        "muestras": muestras,
    }
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(_texto_telemetria(informe))
    return 0


def _report_telemetry_db(args: argparse.Namespace) -> int:
    """`report telemetry --db`: lee la tabla, no resimula.

    Una base sin la tabla `telemetria` o con la tabla vacía sale con 2: no hay
    nada que publicar y fingir una partida vacía sería engañoso.
    """
    if not args.db.exists():
        print(f"error: no existe la base {args.db}", file=sys.stderr)
        return 2

    ignorados = [
        nombre
        for nombre, activo in (
            ("--seed", args.seed is not None),
            ("--ticks", args.ticks != TICKS_INFORME),
            ("--intervalo", args.intervalo != INTERVALO_TELEMETRIA),
            ("--config", args.config is not None),
            ("--crisis", args.crisis),
            ("--llm", args.llm != "off"),
            ("--llm-sincrono", args.llm_sincrono),
        )
        if activo
    ]
    if ignorados:
        print(
            f"warning: con --db se ignoran {', '.join(ignorados)}: no se resimula",
            file=sys.stderr,
        )

    try:
        repositorio = Repositorio(args.db, crear=False)
    except BaseInvalida as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        muestras = repositorio.telemetria()
    finally:
        repositorio.cerrar()

    if not muestras:
        print(f"error: la base {args.db} no tiene telemetria", file=sys.stderr)
        return 2

    if args.csv is not None:
        try:
            _escribir_csv_telemetria(muestras, args.csv)
        except OSError as exc:
            print(f"error: no puedo escribir el CSV {args.csv}: {exc}", file=sys.stderr)
            return 2
        return 0
    if args.json:
        print(json.dumps(muestras, ensure_ascii=True))
        return 0
    print(_texto_telemetria_db(args.db, muestras))
    return 0


def _escribir_csv_telemetria(muestras: list[dict[str, Any]], destino: Path) -> None:
    """CSV UTF-8 con cabecera y LF, una fila por muestra; `-` es stdout.

    Se escribe bytes a propósito: `sys.stdout` en Windows traduce `\n` a CRLF,
    y el CSV de una muestra por tick no debe cambiar de formato según la consola.
    """
    texto = io.StringIO()
    escritor = csv.writer(texto, lineterminator="\n")
    escritor.writerow(CAMPOS_TELEMETRIA)
    escritor.writerows([muestra[campo] for campo in CAMPOS_TELEMETRIA] for muestra in muestras)
    datos = texto.getvalue().encode("utf-8")

    if str(destino) == "-":
        sys.stdout.buffer.write(datos)
        return
    destino.write_bytes(datos)


def _texto_telemetria_db(ruta: Path, muestras: list[dict[str, Any]]) -> str:
    lineas = [
        f"db {ruta}  muestras {len(muestras)}  ticks {muestras[0]['tick']}..{muestras[-1]['tick']}",
        "  tick  pob  div  conf  neut  nodos  aristas  energia  sed",
    ]
    lineas.extend(
        f"  {muestra['tick']:>4}  {muestra['poblacion']:>3}  "
        f"{muestra['divergentes']:>3}  {muestra['conformistas']:>4}  "
        f"{muestra['neutros']:>4}  {muestra['nodos']:>5}  "
        f"{muestra['aristas']:>7}  {muestra['media_energia']:>7}  {muestra['media_sed']:>4}"
        for muestra in muestras
    )
    return "\n".join(lineas)


def _report_diary(args: argparse.Namespace) -> int:
    """`report diary`: los hitos de una corrida y la frase que les puso el LLM.

    La corrida es la misma que la de `run --headless`. Sin `--llm` no hay
    narraciones, pero los hitos se registran igual y salen con `narrada=false`.
    """
    try:
        base = SimConfig.desde_json(args.config) if args.config else SimConfig()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    seed = base.seed if args.seed is None else args.seed
    if args.ticks <= 0:
        print("error: --ticks debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.last <= 0:
        print("error: --last debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.llm_sincrono and args.llm == "http":
        print(
            "error: --llm-sincrono solo vale con --llm stub: resolver http en el tick "
            "congelaría el bucle hasta el timeout",
            file=sys.stderr,
        )
        return 2

    cola = None
    if args.llm != "off":
        cliente = ClienteLLM(transporte=backend_stub()) if args.llm == "stub" else ClienteLLM()
        cola = ColaLLM(cliente, sincrona=args.llm_sincrono)

    config = replace(base, seed=seed, crisis=base.crisis or args.crisis)
    try:
        simulacion = run_sim(
            args.ticks,
            seed,
            headless=True,
            individuos=config.individuos,
            config=config,
            cola=cola,
        )
    finally:
        if cola is not None:
            cola.cerrar()

    informe: dict[str, Any] = {
        "seed": seed,
        "ticks": args.ticks,
        "crisis": config.crisis,
        "llm": args.llm,
        **simulacion.diario.a_json(),
        "ultimas": [entrada.a_json() for entrada in simulacion.diario.ultimas(args.last)],
    }
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(_texto_diario(informe))
    return 0


def _report_memoria(args: argparse.Namespace) -> int:
    """`report memoria`: benchmark de memoria cultural sobre el grafo y el diario.

    La corrida es headless y determinista. El informe no mide reloj de pared:
    publica ticks, reclamos, consultas y el tope de eventos de transmisión, que
    es el coste que el benchmark puede reproducir.
    """
    try:
        base = SimConfig.desde_json(args.config) if args.config else SimConfig()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    seed = base.seed if args.seed is None else args.seed
    if args.ticks <= 0:
        print("error: --ticks debe ser mayor que 0", file=sys.stderr)
        return 2

    config = replace(base, seed=seed, crisis=base.crisis or args.crisis)
    simulacion = run_sim(
        args.ticks, seed, headless=True, individuos=config.individuos, config=config
    )
    informe: dict[str, Any] = {
        "seed": seed,
        "ticks": args.ticks,
        "crisis": config.crisis,
        **evaluar_memoria(simulacion.grafo, simulacion.diario, simulacion.transmision),
    }
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(_texto_memoria(informe))
    return 0


def _report_db(args: argparse.Namespace) -> int:
    """`report db`: recuentos de una partida escrita con `run --db`.

    No simula: abre la base en modo solo lectura lógica (`crear=False`, que
    valida las tablas sin ejecutar DDL) y publica lo que hay guardado. Un
    fichero que no es SQLite, o una base sin las tablas de la tribu, sale con 2.
    """
    if not args.db.exists():
        print(f"error: no existe la base {args.db}", file=sys.stderr)
        return 2
    try:
        repositorio = Repositorio(args.db, crear=False)
    except BaseInvalida as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        informe: dict[str, Any] = {"db": str(args.db), **repositorio.instantanea()}
    finally:
        repositorio.cerrar()

    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(_texto_db(informe))
    return 0


def _report_kpi(args: argparse.Namespace) -> int:
    """`report kpi`: el criterio de hecho de `objetivo.md` §3 sobre la partida.

    No simula: abre el grafo guardado con `Repositorio` y publica los cuatro
    hitos, los dos porcentajes de §3.2 (fuera del seed y procedencia por origen)
    con su numerador/denominador y el veredicto. Un fichero que no es una
    partida válida sale con 2.
    """
    if not args.db.exists():
        print(f"error: no existe la base {args.db}", file=sys.stderr)
        return 2
    try:
        kpi: KPI = evaluar_kpi(args.db)
    except BaseInvalida as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"db": str(args.db), **kpi.a_json()}, ensure_ascii=True))
    else:
        print(kpi.texto(args.db))
    return 0


def _report_emergencia(args: argparse.Namespace) -> int:
    """`report emergencia`: las tres dimensiones, sin fundirlas en una nota.

    Sin `--db` corre la partida determinista de `--seed/--ticks` y mide sobre la
    simulación viva; con `--db` lee el grafo y la población guardados. En ningún
    caso escribe en la base ni toca `run --json`: es un informe aparte.
    """
    if args.db is not None:
        return _report_emergencia_db(args)

    try:
        base = SimConfig.desde_json(args.config) if args.config else SimConfig()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    seed = base.seed if args.seed is None else args.seed
    if args.ticks <= 0:
        print("error: --ticks debe ser mayor que 0", file=sys.stderr)
        return 2

    cola = None
    if args.llm != "off":
        cola = ColaLLM(ClienteLLM(transporte=backend_stub()), sincrona=True)

    config = replace(base, seed=seed, crisis=base.crisis or args.crisis)
    simulacion = run_sim(
        args.ticks,
        seed,
        headless=True,
        individuos=config.individuos,
        config=config,
        cola=cola,
    )
    informe: dict[str, Any] = {
        "seed": seed,
        "ticks": args.ticks,
        "llm": args.llm,
        "crisis": config.crisis,
        "novedad_estructural": emergencia.novedad_estructural(
            simulacion.grafo, simulacion.nodos_semilla
        ),
        "retencion": emergencia.retencion(
            simulacion.grafo, simulacion.mundo.tick, mundo=simulacion.mundo
        ),
        "efecto_conductual": emergencia.efecto_conductual(simulacion),
    }
    informe["huella"] = emergencia.huella(informe)
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(_texto_emergencia(informe))
    return 0


def _report_emergencia_db(args: argparse.Namespace) -> int:
    """`report emergencia --db`: lee la partida, no resimula.

    La novedad y la retención salen del grafo y de las filas de individuos. El
    efecto necesita el mundo vivo completo: si la base no trae el volcado de
    reanudar, se publica `medible=False` con el motivo en vez de inventarlo.
    """
    if not args.db.exists():
        print(f"error: no existe la base {args.db}", file=sys.stderr)
        return 2
    try:
        repositorio = Repositorio(args.db, crear=False)
    except BaseInvalida as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        estado = repositorio.cargar()
    finally:
        repositorio.cerrar()

    informe: dict[str, Any] = {
        "db": str(args.db),
        "seed": estado.seed,
        "ticks": estado.tick,
        "novedad_estructural": emergencia.novedad_estructural(estado.grafo, estado.grafo.semilla),
        "retencion": emergencia.retencion(estado.grafo, estado.tick, poblacion=estado.poblacion),
        "efecto_conductual": _efecto_desde_estado(estado),
    }
    informe["huella"] = emergencia.huella(informe)
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(_texto_emergencia(informe))
    return 0


def _efecto_desde_estado(estado: Any) -> dict[str, Any]:
    """Efecto de una base leída: asociación si hay mundo completo, n/a si no."""
    if estado.partida is None:
        return {
            "medible": False,
            "motivo": (
                "la base no trae el volcado completo del mundo; `report emergencia "
                "--seed/--ticks` sí mide el efecto sobre la partida viva"
            ),
        }
    contadores = estado.partida.contadores
    sumas = contadores.get("utilidad_suma", {})
    cuentas = contadores.get("utilidad_cuenta", {})
    utilidad_media = {
        str(nodo_id): round(suma / cuentas[nodo_id], 4)
        for nodo_id, suma in sumas.items()
        if cuentas.get(nodo_id)
    }
    return emergencia.asociacion(estado.grafo, estado.partida.mundo, utilidad_media)


def _texto_emergencia(informe: dict[str, Any]) -> str:
    """Una línea por dimensión, con el número, su lectura y la huella."""
    novedad = informe["novedad_estructural"]
    retencion = informe["retencion"]
    efecto = informe["efecto_conductual"]
    con_verificable = retencion["con_portador_verificable"]
    verificable = (
        "n/a"
        if con_verificable is None
        else f"{con_verificable}/{retencion['nodos_con_habilidad']}"
    )
    pct_verificable = (
        "n/a"
        if retencion["pct_retenidos_verificable"] is None
        else f"{retencion['pct_retenidos_verificable']}%"
    )
    lineas = [
        f"emergencia: seed {informe['seed']}, {informe['ticks']} ticks",
        (
            f"novedad estructural: media {novedad['media']} al seed "
            f"(z {novedad['z']}, {novedad['pct_nulos_superados']}% de nulos superados)"
        ),
        (
            f"retencion: {retencion['vivos']}/{retencion['nodos_totales']} vivos "
            f"({retencion['pct_retenidos']}%, trivial), "
            f"vida media {retencion['vida_media']}"
        ),
        (
            f"retencion verificable: {verificable} con portador real, "
            f"{pct_verificable}; "
            f"{retencion['sin_habilidad']['nodos']} nodos sin HABILIDAD_POR_NODO (no medibles)"
        ),
        f"limite: {retencion['limite']}",
    ]
    if efecto.get("medible"):
        lineas.append(f"efecto conductual: asociacion en {len(efecto['por_nodo'])} nodos")
    else:
        lineas.append(f"efecto conductual: n/a ({efecto.get('motivo', 'sin datos')})")
    lineas.append(f"huella: {informe['huella']}")
    return "\n".join(lineas)


def _report_ablacion(args: argparse.Namespace) -> int:
    """`report ablacion`: A/B de un canal con semillas fijas y sin promedios.

    Cada canal se corre con la misma semilla y configuración salvo su flag. El
    canal `llm` compara su backend encendido contra `off`; `persona` y `relato`
    necesitan prompt en los dos brazos, así que por defecto usan `stub`. Con
    `--llm http` hace falta `--fps`: sin pausa la ventana de dilema dura décimas
    de segundo y la respuesta del modelo nunca llega.
    """
    if args.llm == "http" and args.fps == 0:
        print(
            "aviso: sin --fps la ventana de dilema dura décimas de segundo y las "
            "decisiones del modelo llegarán tarde; usa --fps 60 para medir en tiempo real",
            file=sys.stderr,
        )
    try:
        semillas = parsear_semillas(args.seeds)
        config = SimConfig(crisis=args.crisis)
        canales = list(CANALES) if args.canal == "todos" else [args.canal]
        resultados = []
        for canal in canales:
            llm = args.llm or ("stub" if canal in ("llm", "persona", "relato") else "off")
            resultados.append(
                correr_ablacion(
                    canal,
                    semillas,
                    args.ticks,
                    llm=llm,
                    config=config,
                    fps=args.fps,
                    timeout=args.timeout,
                )
            )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        payload = (
            resultados[0].a_json()
            if len(resultados) == 1
            else [resultado.a_json() for resultado in resultados]
        )
        print(json.dumps(payload, ensure_ascii=True))
    else:
        print("\n\n".join(resultado.texto() for resultado in resultados))
    return 0


def _export_obsidian(args: argparse.Namespace) -> int:
    """`export obsidian`: vuelca la partida a Markdown para el vault de la tribu."""
    if not args.db.exists():
        print(f"error: no existe la base {args.db}", file=sys.stderr)
        return 2
    try:
        repositorio = Repositorio(args.db, crear=False)
    except BaseInvalida as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        resumen = exportar_obsidian(repositorio, args.out)
    except ExportInvalido as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        repositorio.cerrar()
    print(
        f"export obsidian: {resumen.nodos} nodos, {resumen.aristas} aristas, "
        f"{resumen.ficheros} ficheros -> {resumen.out}"
    )
    return 0


def _report_gate_f1(args: argparse.Namespace) -> int:
    """`report gate-f1`: los dos brazos sobre las mismas semillas y su veredicto.

    No es un test: es la herramienta con la que el barrido se publica entero.
    Misma semilla y misma config salvo `crisis`; el barrido no elige semillas.
    """
    try:
        semillas = parsear_semillas(args.seeds)
        barrido = medir_barrido(
            semillas,
            ticks=args.ticks,
            individuos=args.individuos,
            movilidad=args.movilidad,
            familias=args.familias,
        )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(barrido.a_json(), ensure_ascii=True))
    else:
        print(barrido.texto())
    return 0


def _report_gate_f2(args: argparse.Namespace) -> int:
    """`report gate-f2`: nodos fuera del árbol y concentración de la narración.

    No es un test: es la herramienta con la que la puerta F2→F3 se publica
    entera. El backend `script` es determinista y no toca la red; `--llm-sincrono`
    (default) hace reproducible hasta el orden de las respuestas.
    """
    if args.llm_sincrono and args.llm == "http":
        print(
            "error: --llm-sincrono no vale con --llm http: resolver http en el tick "
            "congelaría el bucle hasta el timeout",
            file=sys.stderr,
        )
        return 2
    if args.llm == "http" and args.fps == 0:
        print(
            "aviso: sin --fps la ventana de 180 ticks dura ~0.4 s y las decisiones del "
            "modelo llegarán tarde; usa --fps 60 para medir en tiempo real",
            file=sys.stderr,
        )
    try:
        if args.fps != 0 and args.fps <= 0:
            raise ValueError(f"fps debe ser mayor que 0 (recibido {args.fps})")
        pausa_s = 1.0 / args.fps if args.fps > 0 else 0.0
        semillas = (args.seed,) if args.seed is not None else parsear_semillas(args.seeds)
        barrido = medir_puerta(
            semillas,
            ticks=args.ticks,
            crisis=args.crisis,
            llm=args.llm,
            sincrono=args.llm_sincrono,
            individuos=args.individuos,
            movilidad=args.movilidad,
            familias=args.familias,
            timeout=args.timeout,
            pausa_s=pausa_s,
        )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(barrido.a_json(), ensure_ascii=True))
    else:
        print(barrido.texto())
    return 0


def _report_sensibilidad(args: argparse.Namespace) -> int:
    """`report sensibilidad`: las puertas en N × movilidad × familias.

    No es un test: es la herramienta con la que la sensibilidad al censo se
    publica entera (Page & French, 2020). El backend `script` de la puerta F2 es
    determinista, así que dos ejecuciones con los mismos flags coinciden.
    """
    try:
        semillas = parsear_semillas(args.seeds)
        tabla = tabla_sensibilidad(
            semillas,
            ns=parsear_enteros(args.ns),
            movilidades=parsear_reales(args.movilidades),
            familias=parsear_enteros(args.familias),
            ticks_f1=args.ticks_f1,
            ticks_f2=args.ticks_f2,
            llm=args.llm,
        )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(tabla.a_json(), ensure_ascii=True))
    else:
        print(tabla.texto())
    return 0


def _report_cribado(args: argparse.Namespace) -> int:
    """`report cribado`: primero OFAT, después factorial 2^k sobre los supervivientes.

    El JSON no lleva el tiempo real para que dos ejecuciones con los mismos
    flags sean comparables byte a byte; el tiempo se publica en la tabla de
    texto, que es donde se lee el alcance.
    """
    try:
        semillas = parsear_semillas(args.seeds)
        tabla = sensibilidad_dos_etapas(
            semillas,
            ticks_f1=args.ticks_f1,
            ticks_f2=args.ticks_f2,
            ticks_factorial=args.ticks_factorial,
            llm=args.llm,
        )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(tabla.a_json(), ensure_ascii=True))
    else:
        print(tabla.texto())
    return 0


def _report_calibracion(args: argparse.Namespace) -> int:
    """`report calibracion`: ABC por rechazo contra seis patrones a la vez.

    La referencia es pseudo-observada por el propio motor; el informe lo dice.
    El JSON no lleva el tiempo real, para que dos ejecuciones con los mismos
    flags coincidan byte a byte.
    """
    try:
        semillas = parsear_semillas(args.seeds)
        tabla = calibrar_abc(
            semillas,
            candidatas=args.candidatas,
            muestreo_semilla=args.muestreo_semilla,
            ticks_f1=args.ticks_f1,
            ticks_f2=args.ticks_f2,
            llm=args.llm,
        )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(tabla.a_json(), ensure_ascii=True))
    else:
        print(tabla.texto())
    return 0


def _llm_selfcheck(args: argparse.Namespace) -> int:
    """`llm selfcheck`: informa del servicio sin convertir su ausencia en fallo."""
    cliente = ClienteLLM(endpoint=args.endpoint, modelo=args.modelo, timeout=args.timeout)
    servicio = cliente.disponible()
    embeddings = embedder_por_defecto()
    informe = {
        "disponible": servicio.disponible,
        "endpoint": cliente.endpoint,
        "modelo": cliente.modelo,
        "modelo_presente": servicio.modelo_presente,
        "latencia_ms": servicio.latencia_ms,
        "error": servicio.error,
        #: Backend determinista en CPU: misma dimensión en cualquier máquina.
        "embeddings": {
            "backend": "hashing",
            "usa_gpu": embeddings.usa_gpu,
            "dim": embeddings.dim,
        },
    }
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        estado = "disponible" if servicio.disponible else "no disponible"
        modelo = (
            ""
            if servicio.modelo_presente is None
            else (" (modelo presente)" if servicio.modelo_presente else " (modelo ausente)")
        )
        latencia = "" if servicio.latencia_ms is None else f" ({servicio.latencia_ms} ms)"
        error = "" if servicio.error is None else f": {servicio.error}"
        print(f"{cliente.modelo} en {cliente.endpoint}: {estado}{modelo}{latencia}{error}")
    return 0


def _llm_eval(args: argparse.Namespace) -> int:
    """`llm eval`: acierto del contrato, no de la calidad del modelo."""
    if args.escenarios <= 0:
        print("error: --escenarios debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.replicas <= 0:
        print("error: --replicas debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.backend == "http":
        cliente = ClienteLLM(endpoint=args.endpoint, modelo=args.modelo, timeout=args.timeout)
    else:
        cliente = ClienteLLM(transporte=backend_competente())

    casos = escenarios()
    if args.escenarios > len(casos):
        print(
            f"warning: la batería tiene {len(casos)} escenarios; se ejecutan {len(casos)}",
            file=sys.stderr,
        )
    informe = evaluar(cliente, casos[: args.escenarios], replicas=args.replicas)
    informe["backend"] = args.backend

    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        baseline = informe["baseline"]
        narracion = informe["narracion"]
        print(
            f"backend {informe['backend']}  escenarios {informe['escenarios']}  "
            f"replicas {informe['replicas']}  corridas {informe['corridas']}  "
            f"aciertos {informe['aciertos']}  acierto {informe['acierto'] * 100:.1f}%  "
            f"baseline {baseline['aciertos']}/{informe['escenarios']} "
            f"({baseline['acierto'] * 100:.1f}%)  "
            f"corregidas {informe['corregidas']}  sin_decision {informe['sin_decision']}  "
            f"narracion ok {narracion['ok']}/{narracion['corridas']}"
        )
    return 0


def _llm_benchmark(args: argparse.Namespace) -> int:
    """`llm benchmark`: los 20 dilemas con el backend elegido, caso a caso."""
    if args.timeout <= 0:
        print("error: --timeout debe ser mayor que 0", file=sys.stderr)
        return 2
    transporte = (
        transporte_http if args.backend == "http" else modulo_benchmark.backend_justificado()
    )
    cliente = ClienteLLM(
        endpoint=args.endpoint,
        modelo=args.modelo,
        timeout=args.timeout,
        transporte=transporte,
        enum=args.enum,
    )
    informe = modulo_benchmark.medir(cliente)
    informe["backend"] = args.backend
    informe["enum"] = args.enum

    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
        return 0

    print(
        f"backend {args.backend}  enum {args.enum}  casos {informe['casos']}  "
        f"corridas {informe['corridas']}  semilla {informe['semilla']}"
    )
    for fila in informe["detalle"]:
        print(
            f"  {fila['caso']}  accion {fila['accion'] or '-'}  "
            f"eligio {fila['eligio']}  acierto {fila['acierto']}  "
            f"cumple {fila['cumple']}  justifica {fila['justifica']}  "
            f"{fila['latencia_ms']} ms"
        )
    print(
        f"eleccion {informe['eleccion']['ok']}/{informe['eleccion']['total']}  "
        f"acierto {informe['acierto']['ok']}/{informe['acierto']['total']}  "
        f"cumplimiento {informe['cumplimiento']['ok']}/{informe['cumplimiento']['total']}  "
        f"justificacion {informe['justificacion']['ok']}/{informe['justificacion']['total']}  "
        f"fuera_de_candidatas {informe['fuera_de_candidatas']}  "
        f"abstenciones {informe['abstenciones']}"
    )
    latencia = informe["latencia_ms"]
    print(
        f"latencia n {latencia['muestras']}  primera {latencia['primera']} ms  "
        f"mediana {latencia['mediana']} ms  p95 {latencia['p95']} ms (sin primera)"
    )
    return 0


def _replay_grabar(args: argparse.Namespace) -> int:
    """`replay grabar`: una corrida, un directorio con tape, meta y README."""
    try:
        base = SimConfig.desde_json(args.config) if args.config else SimConfig()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.ticks <= 0:
        print("error: --ticks debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.maximo_decisiones < 1:
        print("error: --maximo-decisiones debe ser mayor que 0", file=sys.stderr)
        return 2
    if args.timeout <= 0:
        print("error: --timeout debe ser mayor que 0", file=sys.stderr)
        return 2
    seed = base.seed if args.seed is None else args.seed
    backend = backend_stub() if args.llm == "stub" else transporte_http
    try:
        meta = modulo_replay.grabar_partida(
            args.dir,
            ticks=args.ticks,
            seed=seed,
            config=base,
            modelo=args.modelo,
            timeout=args.timeout,
            backend=backend,
            origen=args.llm,
            maximo_decisiones=args.maximo_decisiones,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(meta, ensure_ascii=True))
    else:
        print(
            f"paquete {meta['id']}  motor {meta['motor']}  modelo {meta['modelo']}  "
            f"decisiones {meta['decisiones']}/{meta['entradas']} entradas  "
            f"tape {meta['tamano_tape_bytes']} bytes "
            f"({meta['bytes_por_100_decisiones']} por 100 decisiones)  "
            f"truncado {meta['truncado']}"
        )
    return 0


def _replay_reproducir(args: argparse.Namespace) -> int:
    """`replay reproducir`: repite la partida solo desde el tape."""
    try:
        _, informe = modulo_replay.reproducir(args.dir)
    except (
        OSError,
        ValueError,
        modulo_replay.TapeAgotada,
        modulo_replay.TapeDesalineada,
        modulo_replay.TapeIncompleta,
        modulo_replay.ReproduccionDivergente,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for advertencia in informe["advertencias"]:
        print(f"warning: {advertencia}", file=sys.stderr)
    if args.json:
        print(json.dumps(informe, ensure_ascii=True))
    else:
        print(
            f"reproducido {informe['id']}  motor {informe['motor']}  "
            f"decisiones {informe['decisiones']}/{informe['entradas']} entradas  "
            f"hash {str(informe['hash_resumen'])[:12]}  coincide {informe['coincide']}"
        )
    return 0


def _texto_cultura(informe: dict[str, Any]) -> str:
    novedad = informe["novedad"]
    efecto = informe["efecto"]
    trayectoria = informe["trayectoria"]
    graphlets = informe["graphlets"]
    lineas = [
        f"seed {informe['seed']}  ticks {informe['ticks']}",
        f"nodos {len(informe['nodos'])}  aristas {len(informe['aristas'])}  "
        f"activos {informe['activos']}  apagados {informe['apagados']}  "
        f"pct_fuera_seed {informe['pct_fuera_seed']}  nivel_max {informe['nivel_max']}",
        #: Los dos ejes, uno por línea: la novedad es del archivo y el efecto es
        #: conductual; no se suman ni se promedian.
        f"novedad  distancia_min {novedad['distancia_min']}  archivo {novedad['archivo']}",
        f"efecto   nodos_con_efecto {len(efecto['por_nodo'])}",
        #: La trayectoria responde a «¿sigue produciendo?»: pendiente del
        #: acumulado de patrones no redundantes por 100 ticks.
        f"trayectoria  estructuras {trayectoria['estructuras']}  "
        f"pendiente {trayectoria['pendiente']}  veredicto {trayectoria['veredicto']}",
        #: Motivos: distancia L1 al árbol inicial y al nulo de grados, por
        #: tamaño. Si la distancia al nulo es la típica, la forma la explican
        #: los grados; el z por motivo dice cuáles se separan.
        f"graphlets  nodos {graphlets['nodos']}  "
        f"d_inicial {graphlets['comparacion']['inicial']['distancia']['5']}  "
        f"d_nulo {graphlets['comparacion']['nulo']['distancia']['5']}  "
        f"z_loo {graphlets['comparacion']['nulo']['z_loo']['5']}  "
        f"fuera_banda {graphlets['comparacion']['nulo']['fuera_banda']['5']}",
    ]
    lineas.extend(
        f"  {nodo['rama']:<9} {nodo['nivel']}  {nodo['titulo']:<20} "
        f"({nodo['origen']}, autor {nodo['autor']}, tick {nodo['tick']})"
        + (
            f" — apagado en {nodo['tick_apagado']} ({nodo['motivo_apagado']})"
            if nodo["estado"] == "apagado"
            else ""
        )
        for nodo in informe["nodos"]
    )
    return "\n".join(lineas)


def _texto_telemetria(informe: dict[str, Any]) -> str:
    con_llm = any("llm" in muestra for muestra in informe["muestras"])
    cabecera_llm = "  pet  apl  des  fal  lat" if con_llm else ""
    lineas = [
        f"seed {informe['seed']}  ticks {informe['ticks']}  "
        f"intervalo {informe['intervalo']}  crisis {informe['crisis']}  llm {informe['llm']}",
        f"  tick  pob  div  conf  neut  nodos  aristas  energia  sed{cabecera_llm}",
    ]
    for muestra in informe["muestras"]:
        linea = (
            f"  {muestra['tick']:>4}  {muestra['poblacion']:>3}  "
            f"{muestra['divergentes']:>3}  {muestra['conformistas']:>4}  "
            f"{muestra['neutros']:>4}  {muestra['nodos']:>5}  "
            f"{muestra['aristas']:>7}  {muestra['media_energia']:>7}  {muestra['media_sed']:>4}"
        )
        if "llm" in muestra:
            llm = muestra["llm"]
            linea += (
                f"  {llm['peticiones']:>3}  {llm['aplicadas']:>3}  {llm['descartadas']:>3}  "
                f"{llm['fallos']:>3}  {llm['latencia_ms_media']:>3}"
            )
        lineas.append(linea)
    return "\n".join(lineas)


def _texto_diario(informe: dict[str, Any]) -> str:
    lineas = [
        f"seed {informe['seed']}  ticks {informe['ticks']}  llm {informe['llm']}  "
        f"entradas {informe['entradas']}  narradas {informe['narradas']}  "
        f"dialogos {informe['dialogos']}"
    ]
    for entrada in informe["ultimas"]:
        quien = entrada["individuo_id"] if entrada["individuo_id"] is not None else "-"
        texto = entrada["texto"] or "(sin narracion)"
        lineas.append(f"  {entrada['tick']:>5}  {entrada['tipo']:<18} ind {quien:<3} {texto}")
    return "\n".join(lineas)


def _texto_memoria(informe: dict[str, Any]) -> str:
    lineas = [f"memoria cultural  seed {informe['seed']}  ticks {informe['ticks']}"]

    def linea(nombre: str, metricas: dict[str, Any]) -> str:
        tasa = "None" if metricas["tasa"] is None else f"{metricas['tasa'] * 100:.1f}%"
        texto = f"  {nombre:<14}{metricas['aciertos']}/{metricas['casos']}  {tasa}"
        if metricas["consultadas"]:
            texto += (
                f"  top1 {metricas['top1']}/{metricas['consultadas']}"
                f"  topk {metricas['topk']}/{metricas['consultadas']}"
            )
        if metricas["abstenciones"]:
            texto += f"  abst {metricas['abstenciones']}"
        return texto

    for categoria in CATEGORIAS_MEMORIA:
        lineas.append(linea(categoria, informe["categorias"][categoria]))
    lineas.append(linea("total", informe["total"]))
    lineas.append(
        f"  reclamos {informe['reclamos']}  consultas {informe['consultas']}  "
        f"coste {informe['coste']['casos']} casos / "
        f"{informe['coste']['max_atribucion']} eventos de transmision"
    )
    for contradiccion in informe["contradicciones"]:
        detalles = ", ".join(
            f"{reclamo['fuente']} tick {reclamo['tick']}" for reclamo in contradiccion["reclamos"]
        )
        lineas.append(f"  contradiccion {contradiccion['clave']}: {detalles}")
    return "\n".join(lineas)


def _texto_db(informe: dict[str, Any]) -> str:
    origenes = "  ".join(
        f"{origen} {cuenta}" for origen, cuenta in informe["nodos_por_origen"].items()
    )
    return "\n".join(
        [
            f"seed {informe['seed']}  tick {informe['tick']}  "
            f"poblacion {informe['poblacion']}  estacion {informe['estacion'] or 'sin estacion'}",
            f"nodos {informe['nodos']}  aristas {informe['aristas']}  {origenes}",
            f"diario {informe['diario']}  telemetria {informe['telemetria']}  "
            f"recursos {informe['recursos']}  recuerdos {informe['recuerdos']}",
        ]
    )


def _benchmark(ms_tick_medio: float) -> int:
    """Presupuesto de frame. Va a stderr: no contamina la salida JSON ni la del resumen."""
    if ms_tick_medio >= MS_FRAME:
        print(
            f"benchmark: {ms_tick_medio:.2f} ms/tick, por encima de {MS_FRAME} ms", file=sys.stderr
        )
        return 1
    print(f"benchmark: {ms_tick_medio:.2f} ms/tick, cabe en {MS_FRAME} ms", file=sys.stderr)
    return 0


def _texto_resumen(resumen: dict[str, Any]) -> str:
    lineas = [
        f"seed {resumen['seed']}  ticks {resumen['ticks']}  "
        f"poblacion {resumen['poblacion_inicial']} -> {resumen['poblacion_final']}",
        f"muertes {resumen['muertes']}  nacimientos {resumen['nacimientos']}  "
        f"individuos movidos {resumen['individuos_movidos']}",
        f"depredadores {resumen['depredador']['activos']}  "
        f"ataques {resumen['depredador']['ataques']}  "
        f"agrupamiento max {resumen['agrupamiento_max']}  huidas {resumen['huidas']}",
        f"media energia {resumen['media_energia']}  media sed {resumen['media_sed']}",
        f"estacion {resumen['estacion'] or 'sin estacion'}  "
        f"parches {len(resumen['parches'])}  "
        f"migraciones {resumen['migraciones']}",
    ]
    if "llm" in resumen:
        llm = resumen["llm"]
        lineas.append(
            f"llm peticiones {llm['peticiones']}  aplicadas {llm['aplicadas']}  "
            f"descartadas {llm['descartadas']}  fallos {llm['fallos']}  "
            f"acciones {llm['acciones']['llm']}/{llm['acciones']['total']} "
            f"llm ({llm['acciones']['pct_llm']} %)"
        )
    diario = resumen.get("diario")
    if diario and diario["entradas"]:
        lineas.append(
            f"diario entradas {diario['entradas']}  narradas {diario['narradas']}  "
            f"dialogos {diario['dialogos']}"
        )
        lineas.extend(
            f"  {entrada['tick']:>5}  {entrada['tipo']:<18} {entrada['texto'] or '(sin narracion)'}"
            for entrada in diario["ultimas"]
        )
    return "\n".join(lineas)


if __name__ == "__main__":
    sys.exit(main())
