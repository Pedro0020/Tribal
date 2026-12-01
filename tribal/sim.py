"""
La simulación: reloj, población y resumen de una partida.

Este módulo es el pegamento de la Fase 0 y no importa Pygame. `run()` con
`headless=False` importa `tribal.ui.app` en ese momento y solo entonces, así
que el motor se puede ejercitar y medir sin abrir ventana ni cargar SDL.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, cast

from tribal.agents import instinto, necesidades, prestigio, saliencia
from tribal.config import SimConfig
from tribal.core import acciones, recursos
from tribal.core import depredador as modulo_depredador
from tribal.core import genoma as modulo_genoma
from tribal.core import mundo as modulo_mundo
from tribal.core.acciones import Accion, NombreAccion
from tribal.core.habilidades import Habilidades
from tribal.core.modelos import (
    LONGEVIDAD_TICKS,
    Individuo,
    Mundo,
    Necesidades,
    TipoTile,
)
from tribal.culture import beneficios as modulo_beneficios
from tribal.culture import (
    difusion,
    lenguaje,
    novedad,
    ramas,
    social,
    tradiciones,
    transmision,
    trayectoria,
)
from tribal.culture import efecto as modulo_efecto
from tribal.culture import era as modulo_era
from tribal.culture import propuestas as modulo_propuestas
from tribal.culture import relato as modulo_relato
from tribal.culture.arbol import Nodo
from tribal.culture.combinaciones import COMBINACIONES
from tribal.culture.diario import Diario
from tribal.culture.grafo import Grafo
from tribal.culture.propuestas import PropuestaInvalida
from tribal.culture.relato import RelatoInvalido
from tribal.llm import candidatas as modulo_candidatas
from tribal.llm.cola import (
    ColaLLM,
    Peticion,
    PeticionDialogo,
    PeticionEra,
    PeticionNarracion,
    PeticionNodo,
    PeticionRelato,
    PropuestaNodo,
    Respuesta,
    TextoDialogo,
    TextoEra,
    TextoRelato,
)
from tribal.llm.embeddings import IndiceRecuerdos, Recuerdo, embedder_por_defecto
from tribal.store.repositorio import BaseInvalida, Repositorio

#: Presupuesto de frame a 60 fps.
MS_FRAME = 16.67
#: Energía mínima de los dos progenitores para tener cría, y distancia máxima entre ellos.
UMBRAL_REPRODUCCION = 65.0
DISTANCIA_PAREJA = 2.0
#: Energía con la que nace una cría. La paga la madre **entera**, y nunca más de
#: lo que tiene: el nacimiento no inyecta energía neta en la población (concepto
#: §13: una sequía no puede ser el régimen favorable por subsidio reproductivo).
ENERGIA_CRIA = 50.0
#: Se reexporta desde `tribal.core.genoma`; los tests de F0 fijan aquí el límite.
MUTACION = modulo_genoma.MUTACION
#: Radio (en tiles) dentro del cual se considera que alguien está junto al agua.
RADIO_AGUA = 2.0
#: Verbos que `acciones.aplicar` resuelve con solo el nombre: sin destino ni
#: objetivo. `huir` no está aquí porque necesita la amenaza, que resuelve
#: `_intencion_llm` con el depredador del momento.
ACCIONES_SIN_PARAMETROS = frozenset(
    {"beber", "comer", "descansar", "hablar", "tallar", "frotar_madera", "pintar"}
)


@dataclass(frozen=True, slots=True)
class Practica:
    """Qué rama hace avanzar una conducta y qué habilidad exige, si alguna.

    `habilidad` vacía significa que la condición de la práctica es la situación
    (un vecino, un bosque, un aprendiz) y la valida el propio verbo. El árbol
    sigue decidiendo el nivel: una práctica solo descubre el siguiente escalón
    si sus prerrequisitos ya están activos.
    """

    rama: str
    habilidad: str | None = None


#: Qué práctica hace avanzar qué rama del árbol (F1-002 y CONNECT-001).
#: Comer y tallar alimentan la lítica; frotar madera, el fuego; hablar, el
#: lenguaje; enseñar y cuidar, los roles; pintar, lo simbólico. Beber,
#: descansar, huir y moverse no dejan cultura.
PRACTICAS: dict[str, Practica] = {
    "comer": Practica("litica", "recolectar"),
    "tallar": Practica("litica"),
    "frotar_madera": Practica("fuego"),
    "hablar": Practica("lenguaje"),
    "ensenar": Practica("roles"),
    "cuidar": Practica("roles"),
    "pintar": Practica("simbolico"),
}
#: Sequía de concepto §13: el agua y las bayas reducen su capacidad de carga a
#: la mitad **y** su regeneración se espacia. Sin lo segundo, la capacidad
#: recortada no cambia el flujo de comida a largo plazo (la regeneración manda)
#: y la sequía no llega a vaciar los parches ni a hacerlos migrar; con lo
#: segundo, la comida local se agota de verdad y buscarla lejos paga.
PENALIZACION_SEQUIA = 2.0
FACTOR_REGENERACION_SEQUIA = 0.75
FACTOR_SED_SEQUIA = 1.1
#: Gradiente ambiental (eje 3): ciclo de estaciones y su efecto. En invierno la
#: regeneración baja a la mitad; con `ticks_por_estacion=0` no hay estaciones y
#: el mundo es el de la Fase 0.
ESTACIONES = ("primavera", "verano", "otono", "invierno")
REGENERACION_INVIERNO = 0.5
#: Un divergente experimenta con probabilidad proporcional a lo que se desvía
#: (máximo 15 % por tick) y completa el cruce la mitad de las veces.
PROB_INTENTO_DIVERGENTE = 0.15
PROB_COMPLETAR_COMBINACION = 0.5
#: Ticks mínimos entre dos propuestas de nodo al LLM (F2-006/F3-006). El
#: inventor no puede inundar el grafo, pero el nivel 1 real necesita más que
#: las cinco del catálogo: una propuesta cada 100 ticks ≈ 30 por partida de
#: 3000, y el motor valida cada cruce antes de inscribirlo.
PROPUESTA_CADA_TICKS = 100
#: Ticks mínimos entre dos resúmenes de era (RAMAS-EMERGENTES, F3). La era es
#: un resumen de lo que ya pasó, no una etapa: basta con mirar el grafo cada
#: `ERA_CADA_TICKS` para que el informe no repita la misma frase de hace 3000
#: ticks. Sin LLM no hay era, y no pasa nada: el grafo sigue ahí.
ERA_CADA_TICKS = 500
#: Ticks mínimos entre dos réplicas pedidas al LLM. Un diálogo son dos
#: inferencias que compiten con decisiones, narraciones y propuestas en el mismo
#: presupuesto en vuelo: sin cadencia, un grupo de vecinos pediría una réplica
#: por tick y las decisiones se morirían de hambre. Los gestos del nivel 0 no
#: gastan cola y no esperan turno.
DIALOGO_CADA_TICKS = 30
#: Un muerto con esta edad o más es un anciano: su muerte entra en el diario.
UMBRAL_ANCIANO = 1500
#: Ticks tras una migración en los que una copia social cuenta como posterior a
#: ella (Deffner et al., 2020). Se publica como tasa para no confundir volumen
#: con probabilidad: una partida más larga tiene más copias, no más copias por
#: tick.
VENTANA_TRAS_MIGRACION = social.VENTANA_TRAS_MIGRACION
#: Recuerdos que viajan en cada contexto y tope de texto por recuerdo (O4).
MAX_RECUERDOS_CONTEXTO = 3
#: Nodo del árbol que dispara cada hito de "primera vez" (concepto §10). Se ata
#: al nodo que representa el hecho y no al primer escalón de su rama: `gestos` no
#: es una palabra y `arte_rupestre` no es todavía un rito.
HITO_POR_NODO: dict[str, str] = {
    "observar_rayo": "primer_fuego",
    "proto_palabras": "primera_palabra",
    "ritual": "primer_rito",
    "caza_cooperativa": "primera_caza_grupo",
}


class Simulacion:
    """Estado de una partida: mundo + contadores que no viven en el mundo."""

    def __init__(
        self,
        mundo: Mundo,
        config: SimConfig | None = None,
        cola: ColaLLM | None = None,
        db: Path | None = None,
        *,
        repositorio: Repositorio | None = None,
    ) -> None:
        self.mundo = mundo
        #: Capa LLM activa, si la hay. Sin ella el tick es el de siempre.
        self.cola = cola
        #: Espejo en SQLite (`run --db`). `None` = partida solo en RAM.
        self._repositorio = (
            repositorio
            if repositorio is not None
            else (Repositorio(db) if db is not None else None)
        )
        #: Muestras de telemetría que se escriben con la partida (una por
        #: `ticks_telemetria`, más el cierre si cae fuera de intervalo).
        self._telemetria: list[dict[str, Any]] = []
        #: Memoria recuperable por similitud. Solo existe si hay capa LLM: sin
        #: LLM nadie consulta recuerdos y no se paga el coste de indexarlos.
        self.recuerdos = IndiceRecuerdos(embedder_por_defecto()) if cola is not None else None
        self._recuperaciones = 0
        self._peticion_id = 0
        self.config = config or SimConfig(
            seed=mundo.seed,
            individuos=len(mundo.individuos),
            ancho=mundo.ancho,
            alto=mundo.alto,
        )
        self.poblacion_inicial = len(mundo.individuos)
        self.muertes = 0
        self.nacimientos = 0
        self.agrupamiento_max = 0
        self.huidas = 0
        #: Experimentos de los divergentes y cruces que llegaron a nodo (§9b).
        self.intentos_divergentes = 0
        self.combinaciones_logradas = 0
        #: Acciones de búsqueda propia (`explora=True`): viajar fuera de lo que
        #: se ve es la experimentación individual que se compara con la copia
        #: social (Morgan et al., 2022).
        self.exploraciones = 0
        #: Tradiciones nacidas de la imitación (nivel 2 de §8b).
        self.tradiciones = 0
        #: Parches de comida que se han reubicado por agotamiento local (eje 3).
        self.migraciones = 0
        self._movidos = 0
        self._ms_acumulados = 0.0
        #: Lo que la tribu ha descubierto. Vive aquí y no en el mundo.
        #: El seed —el arranque mínimo, persistido con la partida— es contra lo
        #: que se mide `pct_fuera_seed`: no contra un árbol fijo.
        self.nodos_semilla: tuple[str, ...] = ramas.nodos_semilla()
        self.grafo = Grafo(self.nodos_semilla)
        #: Novedad estructural (Lehman & Stanley, 2011): archivo acotado de las
        #: formas del grafo ya vistas. Cada tick se mide la distancia Jaccard
        #: mínima del estado actual al archivo; añadir un nodo a una rama
        #: existente no la mueve, abrir un clúster o una relación entre ramas sí.
        self.novedad = novedad.ArchivoNovedad()
        self._ultima_novedad: float | None = None
        self._ultimo_aporte: bool | None = None
        #: Trayectoria (Dolson et al., 2019): serie acotada de novedad,
        #: complejidad y nichos ocupados, más el acumulado de patrones no
        #: redundantes. Sin ella solo se vería una foto del último tick, y un
        #: sistema que dejó de producir novedad puede seguir teniendo un grafo
        #: grande.
        self.trayectoria = trayectoria.Trayectoria()
        #: Difusión (Garg et al., 2021): cuántos vivos saben la habilidad del
        #: primer nodo con habilidad y en cuántos ticks llega a la mitad. Solo
        #: lectura: se muestrea cada `difusion.TICKS_MUESTREO` sin azar.
        self.difusion = difusion.Difusion()
        #: Fidelidad de la transmisión por evento y canal (Lewis & Laland, 2012):
        #: cada intento de enseñar o imitar deja su resultado. Viaja con la
        #: partida guardada para que reanudar no reinicie la cuenta.
        self.transmision = transmision.Registro()
        #: Información social (Deffner et al., 2020): copias de memoria ajena, su
        #: fiabilidad —cuántas apuntaban a un parche vigente con comida— y la
        #: experiencia local de los demostradores. También viaja con la partida.
        self.social = social.RegistroSocial()
        #: Último total absorbido por individuo: `instinto` acumula en el
        #: individuo y el tick suma aquí solo lo nuevo.
        self._social_visto: dict[int, tuple[int, int, int]] = {}
        #: Tick de la última migración y ticks contados como «tras migración».
        self._ultima_migracion_tick = -1
        self._ticks_tras_migracion = 0
        #: Ticks de cada régimen de crisis; con `crisis=False` los dos quedan a 0.
        self._ticks_crisis_temporal = 0
        self._ticks_crisis_espacial = 0
        #: Reparto de riesgo (Winterhalder, 1986): transferencias de energía,
        #: consumo neto por individuo (lo que comió más lo que recibió menos lo
        #: que dio) y ticks vividos, para comparar la dispersión con y sin
        #: reparto. `muertes_inanicion` cuenta las muertes con energía o agua a
        #: cero, que son las que el reparto puede evitar.
        self.repartos = 0
        self.energia_repartida = 0.0
        self.muertes_inanicion = 0
        self._consumo: dict[int, float] = {}
        self._ticks_vivo: dict[int, int] = {}
        #: Red de interacción (Garg et al., 2021): parejas distintas que
        #: coincidieron a distancia social, contactos por tick y la densidad
        #: media del tick. Se mide sobre las posiciones al final del tick, no
        #: sobre la población: así la densidad no la fija el tamaño del grupo.
        self._pares_contacto: set[tuple[int, int]] = set()
        self._contactos = 0
        self._densidad_suma = 0.0
        self._ticks_densidad = 0
        self._poblacion_suma = 0
        self._ticks_red = 0
        self._hetero_suma = 0.0
        #: Historia de la tribu (concepto §10): hitos y diálogos, con su frase si
        #: el LLM la puso. La entrada se registra siempre; narrar es opcional.
        self.diario = Diario()
        #: Tipos de hito de "primera vez" ya anotados: cada uno entra una sola vez.
        self._hitos_vistos: set[str] = set()
        #: Hitos propios por individuo (`saliencia.SUBIDA`), sin repetir: lo que
        #: su persona lleva al prompt del decididor (auditoría C1).
        self._hitos_individuo: dict[int, list[str]] = {}
        #: Quién ha descubierto una combinación y quién ha existido alguna vez.
        #: Con los dos conjuntos, `resumen` mide la supervivencia de cada grupo
        #: (eje 6: no se puede refinar lo que no se mide).
        self._descubridores: set[int] = set()
        self._registrados: set[int] = {individuo.id for individuo in mundo.individuos}
        #: Respuesta en la descendencia: el rasgo de todos los nacidos y el de
        #: los individuos que se reprodujeron (una vez por individuo). `S` es la
        #: media de los reproductores menos la media de la población inicial, que
        #: es el mismo punto de partida en calma y en crisis (los fundadores).
        self._div_inicial = _media_divergencia_inicial(mundo)
        self._div_nacidos: list[float] = []
        self._div_reproductores: dict[int, float] = {}
        #: Telemetría de la ronda 6: inventos por temperamento, imitaciones,
        #: longevidad de descubridores y conformistas. No decide nada.
        self._tramo_registrados: dict[str, int] = {"divergente": 0, "conformista": 0, "neutro": 0}
        for individuo in mundo.individuos:
            self._tramo_registrados[_tramo(individuo)] += 1
        self._descubrimientos_tramo: dict[str, int] = {
            "divergente": 0,
            "conformista": 0,
            "neutro": 0,
        }
        self._longevidad_descubridores: list[int] = []
        self._longevidad_conformistas: list[int] = []
        #: Utilidad situacional aplicada a cada nodo (eje 1): suma y número de
        #: ticks con el nodo activo, para publicar `utilidad_media` en `resumen`.
        self._utilidad_suma: dict[str, float] = {}
        self._utilidad_cuenta: dict[str, int] = {}
        #: Beneficios de cada vivo en el tick en curso; los usa el depredador.
        self._beneficios_tick: dict[int, modulo_beneficios.Beneficios] = {}
        #: Peticiones LLM aceptadas por individuo y máximos observados del
        #: presupuesto de pensamiento: cuántos pensaron en un tick y cuántas
        #: había en vuelo a la vez (concepto §10b).
        self._pensamientos: dict[int, int] = {}
        self._max_pensando_visto = 0
        self._max_en_vuelo_visto = 0
        #: Acciones decididas por el LLM frente al instinto (MEDIR-LLM). Una
        #: acción cuenta para el LLM solo si aplicó una `intencion_llm` vigente:
        #: encolar una petición no decide nada y corregirla tampoco. El
        #: experimento de un divergente y el respaldo del motor cuentan instinto.
        self.acciones_llm = 0
        self.acciones_instinto = 0
        self.acciones_totales = 0
        #: Mismo recuento por tramo de `ticks_telemetria`, en orden de aparición.
        self._acciones_tramo: dict[int, tuple[int, int]] = {}
        #: Ticks de crisis seguidos; al llegar a `saliencia.TICKS_CRISIS` los
        #: supervivientes ganan el hito y el contador vuelve a cero.
        self._crisis_ticks = 0
        self._agua_tiles = {
            (x, y)
            for y, fila in enumerate(mundo.tiles)
            for x, tipo in enumerate(fila)
            if tipo == TipoTile.AGUA
        }
        #: Propuestas de nodo pedidas al LLM y cómo acabaron (F2-006). El motor
        #: las valida con `tribal.culture.propuestas`: aceptar no es deber del
        #: modelo, sino de la regla de plausibilidad.
        self.propuestas_solicitadas = 0
        self.propuestas_aceptadas = 0
        self.propuestas_rechazadas = 0
        self.propuestas_por_origen: dict[str, int] = {"combinacion": 0, "llm": 0}
        self._propuestas_rechazos: dict[str, int] = {}
        self._propuesta_pedida_tick = -PROPUESTA_CADA_TICKS
        #: Relatos de mito y rito (E3): cuántos se pidieron y cuántos llegaron a
        #: escribir el nodo. El motor valida con `tribal.culture.relato`; un
        #: texto vacío o un nodo que ya tiene relato no toca el grafo.
        self.relatos_solicitados = 0
        self.relatos_aplicados = 0
        self.relatos_rechazados = 0
        #: Era (RAMAS-EMERGENTES, F3): la última frase que el modelo puso a lo
        #: que ya pasó, con el tick que resume. Es un resumen, no una etapa: no
        #: decide nada y sin LLM se queda vacía.
        self._era: dict[str, Any] = {}
        self.eras_solicitadas = 0
        self.eras_aplicadas = 0
        self.eras_rechazadas = 0
        self._era_pedida_tick = -ERA_CADA_TICKS
        #: Último tick en que se pidió una réplica de diálogo (cadencia propia:
        #: una conversación son dos inferencias y no puede comerse la cola).
        self._dialogo_pedido_tick = -DIALOGO_CADA_TICKS
        #: Peso narrativo acumulado (F2-006): área bajo la curva de saliencia con
        #: el mismo olvido que la saliencia (`DECAIMIENTO`). A diferencia de la
        #: saliencia instantánea, no se satura en `SALIENCIA_MAX`, así que sirve
        #: para ordenar a los narradores sin empates arbitrarios.
        self._saliencia_acumulada: dict[int, float] = {}
        #: Nodo → tick en que se quedó sin portadores vivos. Lo consume
        #: `culture.transmision.sostener` para apagar la técnica si nadie la
        #: transmite (concepto §9).
        self._sin_portadores: dict[str, int] = {}

    def step(self) -> None:
        """Un tick: reloj, homeostasis, depredador y muertes, decisiones y crías.

        El orden importa: la homeostasis corre primero y luego el depredador
        muerde; la muerte se comprueba al final de esa secuencia. Si se
        comprobara antes del mordisco, la recuperación de salud del tick
        siguiente devolvería la vida a una presa que se quedó a 0.
        """
        inicio = time.perf_counter()

        self.mundo.tick += 1
        self.mundo.estacion = self._estacion()
        #: El protagonismo se gasta: un tick de olvido por individuo antes de
        #: que los hitos de este tick vuelvan a sumar. Determinista y sin azar.
        for individuo in self.mundo.individuos:
            saliencia.decaer(individuo)
            prestigio.decaer(individuo)
        en_crisis = self._en_crisis()
        #: Dos crisis separadas (Deffner et al., 2020): la temporal cambia el
        #: sitio (capacidad y regeneración) y la espacial mueve los recursos.
        #: `crisis=False` apaga las dos; cada una se puede medir por separado.
        en_crisis_temporal = self._en_crisis_temporal()
        en_crisis_espacial = self._en_crisis_espacial()
        if en_crisis_temporal:
            self._ticks_crisis_temporal += 1
        if en_crisis_espacial:
            self._ticks_crisis_espacial += 1
        recursos.regenerar(
            self.mundo,
            PENALIZACION_SEQUIA if en_crisis_temporal else 1.0,
            self._factor_regeneracion(),
        )
        #: El gradiente ambiental va antes de decidir: quien mire el mundo este
        #: tick ya ve la comida donde está, no donde estaba.
        if self.config.migracion and en_crisis_espacial:
            # En calma el parche agotado se regenera **en el sitio**: la memoria
            # del conformista sigue siendo válida porque el recurso vuelve donde
            # estaba. Solo la crisis espacial muda la comida, y entonces la copia
            # envejece. `migracion=false` apaga la migración en todos los casos.
            minimo, maximo = self._cooldowns_migracion()
            migrados = recursos.migrar(
                self.mundo,
                umbral=self.config.umbral_agotamiento,
                cooldown_min=minimo,
                cooldown_max=maximo,
            )
            self.migraciones += len(migrados)
            if migrados:
                self._ultima_migracion_tick = self.mundo.tick
        tras_migracion = (
            self._ultima_migracion_tick > 0
            and self.mundo.tick - self._ultima_migracion_tick <= VENTANA_TRAS_MIGRACION
        )
        if tras_migracion:
            self._ticks_tras_migracion += 1

        #: La utilidad de cada técnica depende del mundo de este tick (escasez
        #: del recurso que explota, cuántos saben usarla y la estación), no de
        #: un +X % fijo, y no del temperamento (eje 1).
        estado = modulo_beneficios.situacion(self.mundo, estacion=self.mundo.estacion)
        utilidades = modulo_beneficios.utilidades(self.grafo, self.mundo, estado)
        for nodo_id, valor in utilidades.items():
            self._utilidad_suma[nodo_id] = self._utilidad_suma.get(nodo_id, 0.0) + valor
            self._utilidad_cuenta[nodo_id] = self._utilidad_cuenta.get(nodo_id, 0) + 1

        #: Beneficios que disfruta cada vivo este tick, según lo que sabe. La
        #: crisis no cambia el temperamento de nadie: cambia la capacidad de
        #: carga del mundo y, con ella, cuánto importa saber una técnica.
        beneficios: dict[int, modulo_beneficios.Beneficios] = {}
        for individuo in self.mundo.individuos:
            efecto = modulo_beneficios.conocidos(
                self.grafo, individuo.habilidades.conocidas, utilidades
            )
            beneficios[individuo.id] = efecto
            necesidades.evolucionar(
                individuo.necesidades,
                individuo.genoma,
                self.config.tasa_sed
                * (FACTOR_SED_SEQUIA if en_crisis_temporal else 1.0)
                * efecto.tasa_sed,
                self.config.tasa_energia,
                self.config.tasa_salud,
            )
            individuo.edad += 1
            if individuo.cooldown_reproduccion > 0:
                individuo.cooldown_reproduccion -= 1

        self._beneficios_tick = beneficios
        modulo_depredador.mover(self.mundo, self._factor_dano)
        self._enterrar()
        for individuo in self.mundo.individuos:
            self._ticks_vivo[individuo.id] = self._ticks_vivo.get(individuo.id, 0) + 1
        # La técnica vive mientras quede quien la sepa: un nodo que lleva
        # `TICKS_SIN_PORTADOR` ticks sin portador se apaga, no se borra (§9).
        transmision.sostener(self.grafo, self.mundo, self._sin_portadores, self.mundo.tick)
        self._hito_crisis(en_crisis)

        self._encolar_dilema()

        descubierto = False
        for individuo in self.mundo.individuos:
            # Experimentar consume el tick: el divergente que prueba un cruce
            # no come ni bebe en ese tick (concepto §9b). Lo decide el motor,
            # así que cuenta como acción de instinto (MEDIR-LLM).
            if self.config.combinacion and self._intentar_combinacion(individuo):
                self._contar_accion(False)
                continue
            efecto = beneficios[individuo.id]
            ya_se_movio = individuo.movido
            intencion = self._intencion_llm(individuo)
            accion = intencion if intencion is not None else self._elegir(individuo)
            huyendo_antes = individuo.huyendo
            individuo.huyendo = accion.nombre == "huir"
            if individuo.huyendo and not huyendo_antes:
                self.huidas += 1
            aplicada = self._aplicar_accion(individuo, accion, efecto)
            decidida_llm = intencion is not None and aplicada
            if intencion is not None:
                if aplicada and self.cola is not None:
                    self.cola.registrar_aplicada()
                else:
                    # El modelo eligió algo que aquí no se puede hacer: manda el
                    # instinto. La intención no puede congelar al individuo.
                    accion = self._elegir(individuo)
                    aplicada = self._aplicar_accion(individuo, accion, efecto)
            self._contar_accion(decidida_llm)
            # Explorar es viaje: el tick de búsqueda cuesta energía de más. Lo
            # paga la conducta, no el rasgo: un conformista que se ve obligado a
            # buscar lejos paga lo mismo.
            if aplicada and accion.explora:
                self.exploraciones += 1
                individuo.necesidades.energia = max(
                    0.0, individuo.necesidades.energia - acciones.COSTE_EXPLORAR
                )
            # Una enseñanza que no prende no debe clavar al individuo: deambula.
            if not aplicada and accion.nombre == "ensenar":
                acciones.aplicar(
                    individuo,
                    self.mundo,
                    instinto.deambular(individuo, self.mundo),
                    bonus_bayas=efecto.bayas,
                    bonus_caza=efecto.caza,
                    lenguaje=self.grafo.activo("proto_palabras"),
                    movilidad=self.config.movilidad,
                )
            if individuo.movido and not ya_se_movio:
                self._movidos += 1
            # Hitos narrativos (§10b): enseñar una técnica y sacar a un herido
            # del pozo suman saliencia a quien los hace. El que la recibe no
            # gana peso por que le ayuden.
            if aplicada and accion.nombre == "ensenar":
                self._premiar(individuo, "ensenanza")
                prestigio.subir(individuo, "ensenanza")
            elif aplicada and accion.nombre == "cuidar":
                self._premiar(individuo, "rescate")
                prestigio.subir(individuo, "rescate")
            # Un nodo nuevo como mucho por tick: el árbol avanza al ritmo de la
            # tribu, no de golpe en el primer tick en que alguien come. Practicar
            # se cuenta siempre, descubra nodo o no: así se mide la imitación.
            if aplicada and self._practicar(individuo, accion.nombre, descubrir=not descubierto):
                descubierto = True

        self._absorber_social(tras_migracion)
        self._saciar_social()
        self._proponer_si_toca()
        tradicion = (
            tradiciones.evaluar(self.grafo, self.mundo.tick) if self.config.interaccion else None
        )
        if tradicion is not None:
            self.tradiciones += 1
            autor = next(
                (
                    individuo
                    for individuo in self.mundo.individuos
                    if individuo.id == tradicion.autor
                ),
                None,
            )
            if autor is not None:
                self._premiar(autor, "tradicion")
            if "primera_tradicion" not in self._hitos_vistos:
                self._hitos_vistos.add("primera_tradicion")
                self._hito("primera_tradicion", autor, f"{tradicion.titulo} ({tradicion.id})")
            self._registrar_recuerdo(
                tradicion.id,
                f"tradicion {tradicion.rama} {tradicion.id} {tradicion.titulo}",
                tipo="tradicion",
            )
        tradiciones.sostener(self.grafo, self.mundo.tick)
        self._reproducir()
        self._medir_red()
        self._medir_difusion()
        self.agrupamiento_max = max(self.agrupamiento_max, self._junto_al_agua())
        self._pedir_era_si_toca()

        #: Protagonismo acumulado del tick: la puerta F2→F3 mide la narración
        #: contra el área real bajo la curva, no contra un top instantáneo
        #: empatado en `SALIENCIA_MAX`. La saliencia instantánea decae; el área
        #: que mide el protagonismo de toda la partida no se descuenta.
        for individuo in self.mundo.individuos:
            self._saliencia_acumulada[individuo.id] = (
                self._saliencia_acumulada.get(individuo.id, 0.0) + individuo.saliencia
            )

        self._drenar()
        self._medir_novedad()

        self._ms_acumulados += (time.perf_counter() - inicio) * 1000.0

        if self._repositorio is not None and self.mundo.tick % self.config.ticks_telemetria == 0:
            self._telemetria.append(self.muestra())
        if self._repositorio is not None and self.mundo.tick % self.config.ticks_guardado == 0:
            self._guardar()

    def _guardar(self) -> None:
        """Vuelca la partida entera a SQLite; no-op sin `--db`.

        Las muestras de telemetría se acumulan en `step` cada
        `ticks_telemetria` ticks y se escriben con cada volcado; no se muestrea
        aquí, para que un volcado no añada una fila fuera de intervalo.
        """
        if self._repositorio is None:
            return
        self._repositorio.guardar(
            self.mundo,
            self.grafo,
            self.diario,
            self._telemetria,
            config=self.config,
            contadores=self._contadores_a_json(),
        )

    def _contadores_a_json(self) -> dict[str, Any]:
        """Estado de la simulación que no vive en el `Mundo`, serializable.

        Es lo que hace que 300 + reanudar 300 dé el mismo `resumen()` que 600
        seguidos: contadores, conjuntos y medias acumuladas viajan con la
        partida. Las claves de diccionarios con id se escriben como texto
        (JSON no admite claves enteras) y se restauran al leer.
        """
        return {
            "poblacion_inicial": self.poblacion_inicial,
            "muertes": self.muertes,
            "nacimientos": self.nacimientos,
            "agrupamiento_max": self.agrupamiento_max,
            "huidas": self.huidas,
            "intentos_divergentes": self.intentos_divergentes,
            "combinaciones_logradas": self.combinaciones_logradas,
            "exploraciones": self.exploraciones,
            "tradiciones": self.tradiciones,
            "migraciones": self.migraciones,
            "movidos": self._movidos,
            "hitos_vistos": sorted(self._hitos_vistos),
            "hitos_individuo": {str(k): list(v) for k, v in self._hitos_individuo.items()},
            "descubridores": sorted(self._descubridores),
            "registrados": sorted(self._registrados),
            "div_inicial": self._div_inicial,
            "div_nacidos": list(self._div_nacidos),
            "div_reproductores": {str(k): v for k, v in self._div_reproductores.items()},
            "tramo_registrados": dict(self._tramo_registrados),
            "descubrimientos_tramo": dict(self._descubrimientos_tramo),
            "longevidad_descubridores": list(self._longevidad_descubridores),
            "longevidad_conformistas": list(self._longevidad_conformistas),
            "utilidad_suma": dict(self._utilidad_suma),
            "utilidad_cuenta": dict(self._utilidad_cuenta),
            "pensamientos": {str(k): v for k, v in self._pensamientos.items()},
            "max_pensando_visto": self._max_pensando_visto,
            "max_en_vuelo_visto": self._max_en_vuelo_visto,
            "acciones_llm": self.acciones_llm,
            "acciones_instinto": self.acciones_instinto,
            "acciones_totales": self.acciones_totales,
            "acciones_tramo": {str(k): list(v) for k, v in self._acciones_tramo.items()},
            "crisis_ticks": self._crisis_ticks,
            "propuestas_solicitadas": self.propuestas_solicitadas,
            "propuestas_aceptadas": self.propuestas_aceptadas,
            "propuestas_rechazadas": self.propuestas_rechazadas,
            "propuestas_por_origen": dict(self.propuestas_por_origen),
            "propuestas_rechazos": dict(self._propuestas_rechazos),
            "propuesta_pedida_tick": self._propuesta_pedida_tick,
            "relatos_solicitados": self.relatos_solicitados,
            "relatos_aplicados": self.relatos_aplicados,
            "relatos_rechazados": self.relatos_rechazados,
            "era": dict(self._era),
            "eras_solicitadas": self.eras_solicitadas,
            "eras_aplicadas": self.eras_aplicadas,
            "eras_rechazadas": self.eras_rechazadas,
            "era_pedida_tick": self._era_pedida_tick,
            "nodos_semilla": list(self.nodos_semilla),
            "dialogo_pedido_tick": self._dialogo_pedido_tick,
            "saliencia_acumulada": {str(k): v for k, v in self._saliencia_acumulada.items()},
            "sin_portadores": dict(self._sin_portadores),
            "recuperaciones": self._recuperaciones,
            "peticion_id": self._peticion_id,
            "transmision": self.transmision.a_contadores(),
            # Claves nuevas desde PAPER-003: la crisis se mide por separado y el
            # aprendizaje social conserva copias, fiabilidad y experiencia.
            "social": self.social.a_contadores(),
            "social_visto": {
                str(quien): list(valores) for quien, valores in self._social_visto.items()
            },
            "ultima_migracion_tick": self._ultima_migracion_tick,
            "ticks_tras_migracion": self._ticks_tras_migracion,
            "ticks_crisis_temporal": self._ticks_crisis_temporal,
            "ticks_crisis_espacial": self._ticks_crisis_espacial,
            # Claves nuevas desde PAPER-004: la red de contactos viaja con la
            # partida para que reanudar no reinicie la densidad ni las aristas.
            "red_pares": [list(par) for par in sorted(self._pares_contacto)],
            "red_contactos": self._contactos,
            "red_densidad_suma": self._densidad_suma,
            "red_ticks_densidad": self._ticks_densidad,
            "red_poblacion_suma": self._poblacion_suma,
            "red_ticks": self._ticks_red,
            "red_hetero_suma": self._hetero_suma,
            # Claves nuevas desde PAPER-008: el reparto y el consumo neto por
            # individuo viajan con la partida para que reanudar no los reinicie.
            "repartos": self.repartos,
            "energia_repartida": self.energia_repartida,
            "muertes_inanicion": self.muertes_inanicion,
            "consumo": {str(quien): valor for quien, valor in self._consumo.items()},
            "ticks_vivo": {str(quien): ticks for quien, ticks in self._ticks_vivo.items()},
            # Claves nuevas desde PAPER-011: el archivo de formas y la última
            # medida viajan con la partida para que reanudar no reinicie la
            # novedad ni borre lo que ya se había visto.
            "novedad_archivo": self.novedad.a_contadores(),
            "novedad_ultima": self._ultima_novedad,
            "novedad_aporta": self._ultimo_aporte,
            # Claves nuevas desde PAPER-013: la serie temporal viaja con la
            # partida para que reanudar 300 + 300 dé la misma trayectoria que
            # 600 seguidos, incluido el acumulado de patrones nuevos.
            "trayectoria": self.trayectoria.a_contadores(),
            # Clave nueva desde DIFUSION: la serie viaja con la partida para que
            # reanudar no reinicie el alcance ni la velocidad.
            "difusion": self.difusion.a_contadores(),
        }

    def _aplicar_contadores(self, datos: dict[str, Any]) -> None:
        """Restaura `_contadores_a_json`; claves ausentes conservan el default."""
        if not datos:
            return
        self.poblacion_inicial = int(datos["poblacion_inicial"])
        self.muertes = int(datos["muertes"])
        self.nacimientos = int(datos["nacimientos"])
        self.agrupamiento_max = int(datos["agrupamiento_max"])
        self.huidas = int(datos["huidas"])
        self.intentos_divergentes = int(datos["intentos_divergentes"])
        self.combinaciones_logradas = int(datos["combinaciones_logradas"])
        # Clave nueva desde PAPER-007: una partida guardada antes no trae el
        # contador de exploraciones y arranca a cero, como una partida nueva.
        self.exploraciones = int(datos.get("exploraciones", 0))
        self.tradiciones = int(datos["tradiciones"])
        self.migraciones = int(datos["migraciones"])
        self._movidos = int(datos["movidos"])
        self._hitos_vistos = set(datos["hitos_vistos"])
        self._hitos_individuo = {
            int(quien): list(hitos) for quien, hitos in datos.get("hitos_individuo", {}).items()
        }
        self._descubridores = {int(quien) for quien in datos["descubridores"]}
        self._registrados = {int(quien) for quien in datos["registrados"]}
        self._div_inicial = float(datos["div_inicial"])
        self._div_nacidos = [float(valor) for valor in datos["div_nacidos"]]
        self._div_reproductores = {
            int(quien): float(valor) for quien, valor in datos["div_reproductores"].items()
        }
        self._tramo_registrados = {
            str(clave): int(valor) for clave, valor in datos["tramo_registrados"].items()
        }
        self._descubrimientos_tramo = {
            str(clave): int(valor) for clave, valor in datos["descubrimientos_tramo"].items()
        }
        self._longevidad_descubridores = [int(valor) for valor in datos["longevidad_descubridores"]]
        self._longevidad_conformistas = [int(valor) for valor in datos["longevidad_conformistas"]]
        self._utilidad_suma = {
            str(clave): float(valor) for clave, valor in datos["utilidad_suma"].items()
        }
        self._utilidad_cuenta = {
            str(clave): int(valor) for clave, valor in datos["utilidad_cuenta"].items()
        }
        self._pensamientos = {
            int(quien): int(valor) for quien, valor in datos["pensamientos"].items()
        }
        self._max_pensando_visto = int(datos["max_pensando_visto"])
        self._max_en_vuelo_visto = int(datos["max_en_vuelo_visto"])
        self.acciones_llm = int(datos["acciones_llm"])
        self.acciones_instinto = int(datos["acciones_instinto"])
        self.acciones_totales = int(datos["acciones_totales"])
        self._acciones_tramo = {
            int(tramo): (int(valores[0]), int(valores[1]))
            for tramo, valores in datos["acciones_tramo"].items()
        }
        self._crisis_ticks = int(datos["crisis_ticks"])
        self.propuestas_solicitadas = int(datos["propuestas_solicitadas"])
        self.propuestas_aceptadas = int(datos["propuestas_aceptadas"])
        self.propuestas_rechazadas = int(datos["propuestas_rechazadas"])
        self.propuestas_por_origen = {
            str(clave): int(valor) for clave, valor in datos["propuestas_por_origen"].items()
        }
        self._propuestas_rechazos = {
            str(clave): int(valor) for clave, valor in datos["propuestas_rechazos"].items()
        }
        self._propuesta_pedida_tick = int(datos["propuesta_pedida_tick"])
        # Claves nuevas desde CONTENIDO: una partida guardada antes las tiene a
        # cero, que es el estado de una partida recién creada.
        self.relatos_solicitados = int(datos.get("relatos_solicitados", 0))
        self.relatos_aplicados = int(datos.get("relatos_aplicados", 0))
        self.relatos_rechazados = int(datos.get("relatos_rechazados", 0))
        # Clave nueva desde RAMAS-EMERGENTES: una partida guardada antes no
        # tiene era ni seed; se quedan como en una partida recién creada.
        self._era = dict(datos.get("era", {}))
        self.eras_solicitadas = int(datos.get("eras_solicitadas", 0))
        self.eras_aplicadas = int(datos.get("eras_aplicadas", 0))
        self.eras_rechazadas = int(datos.get("eras_rechazadas", 0))
        self._era_pedida_tick = int(datos.get("era_pedida_tick", -ERA_CADA_TICKS))
        self.nodos_semilla = tuple(datos.get("nodos_semilla", self.nodos_semilla))
        self.grafo.semilla = self.nodos_semilla
        # Clave nueva desde HABLA: una partida guardada antes no la tiene y la
        # cadencia arranca como en una partida recién creada.
        self._dialogo_pedido_tick = int(datos.get("dialogo_pedido_tick", -DIALOGO_CADA_TICKS))
        self._saliencia_acumulada = {
            int(quien): float(valor) for quien, valor in datos["saliencia_acumulada"].items()
        }
        self._sin_portadores = {
            str(nodo): int(tick) for nodo, tick in datos["sin_portadores"].items()
        }
        self._recuperaciones = int(datos["recuperaciones"])
        self._peticion_id = int(datos["peticion_id"])
        # Clave nueva desde PAPER-001: una partida anterior no trae el registro
        # de transmisión y arranca con el contador a cero, no con un error.
        self.transmision = transmision.Registro.desde_contadores(datos.get("transmision"))
        # Claves nuevas desde PAPER-003: sin ellas la partida vieja arranca como
        # una nueva (registro vacío, contadores a cero), no como un error.
        self.social = social.RegistroSocial.desde_contadores(datos.get("social"))
        self._ultima_migracion_tick = int(datos.get("ultima_migracion_tick", -1))
        self._ticks_tras_migracion = int(datos.get("ticks_tras_migracion", 0))
        self._ticks_crisis_temporal = int(datos.get("ticks_crisis_temporal", 0))
        self._ticks_crisis_espacial = int(datos.get("ticks_crisis_espacial", 0))
        # Claves nuevas desde PAPER-004: una partida guardada antes no trae la
        # red y arranca sin aristas ni densidades, como una partida nueva.
        self._pares_contacto = {
            (int(par[0]), int(par[1])) for par in datos.get("red_pares", []) if len(par) == 2
        }
        self._contactos = int(datos.get("red_contactos", 0))
        self._densidad_suma = float(datos.get("red_densidad_suma", 0.0))
        self._ticks_densidad = int(datos.get("red_ticks_densidad", 0))
        self._poblacion_suma = int(datos.get("red_poblacion_suma", 0))
        self._ticks_red = int(datos.get("red_ticks", 0))
        self._hetero_suma = float(datos.get("red_hetero_suma", 0.0))
        # Los totales por individuo se guardan con la partida: si la clave falta
        # (partida anterior), se reconstruyen desde los propios individuos para
        # que el primer tick no vuelva a contar lo que ya estaba contado.
        visto = datos.get("social_visto")
        if isinstance(visto, dict):
            self._social_visto = {
                int(quien): (int(valores[0]), int(valores[1]), int(valores[2]))
                for quien, valores in visto.items()
            }
        else:
            self._social_visto = {
                individuo.id: (
                    individuo.copias_sociales,
                    individuo.copias_utiles,
                    individuo.experiencia_demostradores,
                )
                for individuo in self.mundo.individuos
            }
        # Claves nuevas desde PAPER-008: una partida guardada antes arranca a
        # cero, sin reparto, que es el estado de una partida nueva.
        self.repartos = int(datos.get("repartos", 0))
        self.energia_repartida = float(datos.get("energia_repartida", 0.0))
        self.muertes_inanicion = int(datos.get("muertes_inanicion", 0))
        self._consumo = {
            int(quien): float(valor) for quien, valor in datos.get("consumo", {}).items()
        }
        self._ticks_vivo = {
            int(quien): int(valor) for quien, valor in datos.get("ticks_vivo", {}).items()
        }
        # Claves nuevas desde PAPER-011: una partida guardada antes arranca con
        # el archivo vacío, como una partida nueva; la primera medida sin
        # archivo es None, no un cero inventado.
        self.novedad = novedad.ArchivoNovedad.desde_contadores(datos.get("novedad_archivo"))
        self._ultima_novedad = datos.get("novedad_ultima")
        self._ultimo_aporte = datos.get("novedad_aporta")
        # Clave nueva desde PAPER-013: una partida guardada antes arranca con la
        # serie vacía y su primer tramo sin datos, como una partida nueva.
        self.trayectoria = trayectoria.Trayectoria.desde_contadores(datos.get("trayectoria"))
        # Clave nueva desde DIFUSION: una partida guardada antes arranca con la
        # serie vacía, que es justo lo que publica «sin nodo con habilidad».
        self.difusion = difusion.Difusion.desde_contadores(datos.get("difusion"))

    @classmethod
    def reanudar(
        cls,
        db: str | Path,
        config: SimConfig | None = None,
        cola: ColaLLM | None = None,
    ) -> Simulacion:
        """Abre una partida guardada y devuelve la simulación en su tick.

        La semilla, la config y el estado del RNG salen de la base: reanudar no
        admite cambiarlos, porque dejarían de ser la misma partida. La base se
        abre sin DDL destructivo (`crear=False`) y el repositorio queda dentro
        de la simulación, que lo cerrará en `cerrar()`.
        """
        repositorio = Repositorio(db, crear=False)
        try:
            estado = repositorio.cargar()
            if estado.partida is None:
                raise BaseInvalida(
                    f"{db}: la partida no tiene volcado completo; no se puede reanudar"
                )
            if config is None:
                config = SimConfig(**estado.config)
            simulacion = cls(
                estado.partida.mundo,
                config,
                cola,
                repositorio=repositorio,
            )
        except BaseException:
            repositorio.cerrar()
            raise
        simulacion.grafo = estado.partida.grafo
        simulacion.diario = estado.partida.diario
        simulacion._telemetria = estado.partida.telemetria
        simulacion._aplicar_contadores(estado.partida.contadores)
        return simulacion

    def cerrar(self) -> None:
        """Vuelca el estado final y cierra la base. Sin `--db` no hace nada."""
        if self._repositorio is None:
            return
        # Si la partida termina fuera de intervalo, el estado final se conserva
        # como última muestra; si el tick ya está muestreado, no se duplica.
        if not self._telemetria or self._telemetria[-1]["tick"] != self.mundo.tick:
            self._telemetria.append(self.muestra())
        try:
            self._guardar()
        finally:
            self._repositorio.cerrar()
            self._repositorio = None

    def _encolar_dilema(self) -> None:
        """Hasta `max_pensando` peticiones por tick, por saliencia (concepto §10b).

        Un dilema es un conflicto de necesidades (sed y energía a la vez) o la
        salud por los suelos. Los individuos con dilema se ordenan por
        `(-saliencia, id)`: los de más peso narrativo piensan primero y, si el
        presupuesto se agota, los demás siguen por instinto y se reevalúan el
        tick siguiente (§3). El otro tope es el de la cola: `encolar` devuelve
        `False` cuando ya hay `max_en_vuelo` peticiones sin respuesta y ese tick
        no se ofrece ninguna más.
        """
        if self.cola is None:
            return
        con_dilema: list[tuple[Individuo, list[Accion]]] = []
        for individuo in self.mundo.individuos:
            opciones = modulo_candidatas.candidatas(individuo, self.mundo)
            if _hay_dilema(individuo, self.mundo, opciones):
                con_dilema.append((individuo, opciones))
        con_dilema.sort(key=lambda par: (-par[0].saliencia, par[0].id))

        encoladas = 0
        for individuo, opciones in con_dilema:
            if encoladas >= self.config.max_pensando:
                break
            nombres = tuple(opcion.nombre for opcion in opciones)
            contexto = modulo_candidatas.estado_para(
                individuo,
                self.mundo,
                hitos=self._hitos_individuo.get(individuo.id, ()),
            )
            # `persona=False` quita del prompt quién decide; la conducta del
            # individuo sigue siendo la suya (ABLACION-001).
            if not self.config.persona:
                contexto.pop("persona", None)
            #: GraphRAG ligero: los recuerdos relevantes viajan como datos del
            #: contexto, nunca dentro del hilo del LLM ni del render. El texto
            #: va en el contexto (D1) y solo lo propio y lo tribal (D3).
            contexto["memoria"] = [
                recuerdo.a_contexto() for recuerdo in self._recuperar_memoria(individuo, nombres)
            ]
            peticion = Peticion(
                id=self._peticion_id + 1,
                tick=self.mundo.tick,
                individuo_id=individuo.id,
                contexto=contexto,
                candidatas=nombres,
                valida_hasta=self.mundo.tick + self.cola.ventana,
            )
            if not self.cola.encolar(peticion):
                break
            self._peticion_id += 1
            self._pensamientos[individuo.id] = self._pensamientos.get(individuo.id, 0) + 1
            encoladas += 1
            self._max_en_vuelo_visto = max(
                self._max_en_vuelo_visto, self.cola.estadisticas["en_vuelo"]
            )
        self._max_pensando_visto = max(self._max_pensando_visto, encoladas)

    def _recuperar_memoria(self, individuo: Individuo, acciones: tuple[str, ...]) -> list[Recuerdo]:
        """Top-3 de recuerdos visibles para el individuo; vacío sin capa LLM.

        La consulta son las acciones candidatas y la estación: lo que un nodo
        de cultura comparte con el momento que se está decidiendo. El filtro
        por individuo vive en `IndiceRecuerdos.recuperar`: propios y tribales,
        nunca los de otro sin vínculo (D3; los vínculos llegan con SOCIAL).
        """
        if self.recuerdos is None:
            return []
        consulta = f"{self.mundo.estacion or ''} {' '.join(acciones)}"
        self._recuperaciones += 1
        return self.recuerdos.recuperar(consulta, individuo.id, k=MAX_RECUERDOS_CONTEXTO)

    def _registrar_recuerdo(
        self,
        id: str | int,
        texto: str,
        *,
        individuo_id: int | None = None,
        tipo: str = "hito",
        tick: int | None = None,
    ) -> None:
        """Indexa un recuerdo; no-op sin LLM.

        `individuo_id=None` es memoria tribal (visible para todos); un id es la
        memoria de alguien, que otro individuo no recupera. `tipo` distingue
        hitos de cultura, narraciones y diálogos.
        """
        if self.recuerdos is not None:
            self.recuerdos.agregar(
                id,
                texto,
                individuo_id=individuo_id,
                tick=self.mundo.tick if tick is None else tick,
                tipo=tipo,
            )

    def _contar_accion(self, decidida_llm: bool) -> None:
        """Suma una acción decidida al total y al tramo de `ticks_telemetria`.

        MEDIR-LLM: el denominador son acciones, no peticiones. Una intención
        encolada que no llega a aplicarse (fuera de ventana, verbo inválido o
        corrección del motor) no es una decisión del LLM.
        """
        tramo = (self.mundo.tick - 1) // self.config.ticks_telemetria
        llm, instinto = self._acciones_tramo.get(tramo, (0, 0))
        if decidida_llm:
            self.acciones_llm += 1
            llm += 1
        else:
            self.acciones_instinto += 1
            instinto += 1
        self.acciones_totales += 1
        self._acciones_tramo[tramo] = (llm, instinto)

    def _intencion_llm(self, individuo: Individuo) -> Accion | None:
        """Intención forzada si sigue dentro de su ventana; se consume al usarse.

        Solo se aceptan verbos sin parámetros: `Accion(nombre)` no lleva destino
        ni objetivo, y aplicar `moverse`/`ensenar`/`cuidar`/`huir` sin ellos
        lanzaría `ValueError` desde el bucle. Las candidatas de `_candidatas_llm`
        ya lo cumplen; el guard cierra la puerta a candidatas futuras.
        """
        if individuo.intencion_llm is None:
            return None
        nombre, hasta = individuo.intencion_llm
        individuo.intencion_llm = None
        if self.mundo.tick > hasta:
            return None
        if nombre == "huir":
            amenaza = instinto.depredador_cercano(individuo, self.mundo)
            if amenaza is None:  # la elección ya no vale: manda el instinto
                return None
            return Accion("huir", amenaza=(amenaza.x, amenaza.y))
        if nombre == "moverse":
            # El nombre viaja en la petición; el destino lo resuelve el instinto
            # con el mundo de este tick, igual que un paseo normal.
            return instinto.deambular(individuo, self.mundo)
        if nombre not in ACCIONES_SIN_PARAMETROS:
            return None
        return Accion(cast(NombreAccion, nombre))

    def _drenar(self) -> None:
        """Recoge lo que llegue y lo aplica como intención futura (paso 7 de §3).

        El orden no depende de la carrera: `drenar` ya devuelve por `(tick, id)`.
        Las narraciones llegan por su propia cola y se aplican a la entrada que
        las pidió, sin tocar la decisión: el diario ya tenía el hito.
        """
        if self.cola is None:
            return
        for texto in self.cola.drenar_textos():
            #: La frase del cronista se indexa en cuanto entra en el diario
            #: (D2): el bucle se cierra y el recuerdo es recuperable después.
            if self.diario.narrar(texto.entrada, texto.texto):
                entrada = self.diario.entradas[texto.entrada]
                self._registrar_recuerdo(
                    f"narracion_{texto.entrada}",
                    texto.texto,
                    individuo_id=entrada.individuo_id,
                    tipo="narracion",
                    tick=entrada.tick,
                )
        for propuesta in self.cola.drenar_propuestas(self.mundo.tick):
            self._aplicar_propuesta(propuesta)
        for relato in self.cola.drenar_relatos():
            self._aplicar_relato(relato)
        for era in self.cola.drenar_eras():
            self._aplicar_era(era)
        vivos = {individuo.id: individuo for individuo in self.mundo.individuos}
        for respuesta in self.cola.drenar(self.mundo.tick):
            if respuesta.decision is None:
                continue
            individuo = vivos.get(respuesta.individuo_id)
            if respuesta.decision.dialogo:
                # Habló antes de morir: el diálogo se anota aunque su emisor ya
                # no esté entre los vivos del tick. Su texto es memoria de quien
                # lo dijo (D2/D3), recuperable en ticks posteriores.
                self._anotar_dialogo(individuo, respuesta)
            if individuo is None:
                continue
            individuo.intencion_llm = (
                respuesta.decision.accion,
                respuesta.tick + self.cola.ventana,
            )
        # La réplica pedida en este mismo `_drenar` (modo síncrono) o en un tick
        # anterior cierra el intercambio y entra en el diario con los dos turnos.
        for dialogo in self.cola.drenar_dialogos():
            self._cerrar_dialogo(dialogo)

    def _anotar_dialogo(self, hablante: Individuo | None, respuesta: Respuesta) -> None:
        """Turno 1 de un intercambio; la réplica lo completa si llega.

        El turno 1 es el `dialogo` que ya traía la decisión y se anota **ya**
        recortado al registro de la rama `lenguaje`: lo que se lee depende del
        grafo, no del hueco que dejó el modelo ni de que la réplica llegue.
        Con vecino y nivel ≥ 1 se pide una réplica con presupuesto propio; en el
        nivel 0 los dos gestos los pone el motor sin gastar cola.
        """
        if respuesta.decision is None:  # el llamante ya comprobó que habló
            return
        decision = respuesta.decision
        texto = decision.dialogo
        hablante_id = respuesta.individuo_id
        nivel = lenguaje.nivel(self.grafo)
        if hablante is None:
            # Habló antes de morir: no queda interlocutor que buscar, pero el
            # registro lo impone el motor igual. Sus últimas palabras tampoco
            # adelantan el lenguaje de la tribu.
            if decision.accion == "hablar":
                texto = lenguaje.formatear(nivel, texto, hablante_id)
            self._anotar_turno(respuesta.tick, hablante_id, texto)
            return
        # Solo `hablar` abre un intercambio: es la práctica que hace avanzar la
        # rama `lenguaje`. Un texto en una decisión de otra acción se queda en
        # el monólogo que ya era.
        oyente = acciones.vecino(hablante, self.mundo) if decision.accion == "hablar" else None
        if oyente is None:
            self._anotar_turno(respuesta.tick, hablante_id, texto)
            return

        turno1 = lenguaje.formatear(nivel, texto, hablante_id, oyente.id)
        if nivel == lenguaje.GESTOS:
            # Sin palabras no hay nada que preguntar: el motor pone los dos
            # turnos y el intercambio queda cerrado en el acto.
            turno2 = lenguaje.formatear(nivel, texto, oyente.id, hablante_id, replica=True)
            completo = lenguaje.intercambio(hablante_id, oyente.id, turno1, turno2)
            entrada = self._anotar_turno(respuesta.tick, hablante_id, completo)
            self._anotar_oyente(entrada, respuesta.tick, oyente.id, completo)
            return
        entrada = self._anotar_turno(
            respuesta.tick, hablante_id, lenguaje.turno(hablante_id, turno1)
        )
        self._solicitar_dialogo(hablante, oyente, turno1, nivel, entrada)

    def _anotar_turno(self, tick: int, individuo_id: int, texto: str) -> int:
        """Anota una entrada `dialogo` y la indexa para quien la dijo."""
        indice = self.diario.registrar(tick, "dialogo", individuo_id=individuo_id, texto=texto)
        self._registrar_recuerdo(
            f"dialogo_{indice}", texto, individuo_id=individuo_id, tipo="dialogo", tick=tick
        )
        return indice

    def _anotar_oyente(self, entrada: int, tick: int, oyente: int, texto: str) -> None:
        """El oyente guarda el intercambio con id propio: `dialogo_N_b`.

        `Entrada` y `Recuerdo` no admiten dos sujetos, así que el texto nombra a
        los dos y se indexa dos veces: cada participante lo recupera con el
        filtro por individuo que ya existe (D3). Los ids son deterministas
        (`dialogo_{indice}` y `dialogo_{indice}_b`), no dependen del orden de
        llegada de las respuestas.
        """
        self._registrar_recuerdo(
            f"dialogo_{entrada}_b", texto, individuo_id=oyente, tipo="dialogo", tick=tick
        )

    def _solicitar_dialogo(
        self, hablante: Individuo, oyente: Individuo, previo: str, nivel: int, entrada: int
    ) -> None:
        """Pide la réplica con la cadencia y el presupuesto de la cola.

        Si la cadencia aún no toca o no hay hueco en vuelo, no se pide nada: el
        turno 1 ya está anotado y el motor no inventa la respuesta.
        """
        if self.cola is None:
            return
        if self.mundo.tick - self._dialogo_pedido_tick < DIALOGO_CADA_TICKS:
            return
        contexto = {
            "seed": self.mundo.seed,
            "tick": self.mundo.tick,
            "hablante": hablante.id,
            "oyente": oyente.id,
            "registro": lenguaje.registro(nivel),
            "memoria": [
                recuerdo.a_contexto() for recuerdo in self._recuperar_memoria(oyente, ("hablar",))
            ],
        }
        peticion = PeticionDialogo(
            id=self._peticion_id + 1,
            tick=self.mundo.tick,
            hablante_id=hablante.id,
            oyente_id=oyente.id,
            entrada=entrada,
            previo=previo,
            nivel=nivel,
            contexto=contexto,
        )
        if not self.cola.solicitar_dialogo(peticion):
            return
        self._peticion_id += 1
        self._dialogo_pedido_tick = self.mundo.tick

    def _cerrar_dialogo(self, dialogo: TextoDialogo) -> None:
        """Añade la réplica al turno 1 ya anotado; sin texto no hay turno 2.

        Una inferencia caída o vacía no inventa una contestación: el diario se
        queda con lo que de verdad ocurrió, que es el turno 1.
        """
        if not dialogo.texto.strip():
            return
        replica = lenguaje.formatear(
            dialogo.nivel, dialogo.texto, dialogo.oyente_id, dialogo.hablante_id, replica=True
        )
        if not self.diario.completar(dialogo.entrada, lenguaje.turno(dialogo.oyente_id, replica)):
            return
        texto = self.diario.entradas[dialogo.entrada].texto
        self._registrar_recuerdo(
            f"dialogo_{dialogo.entrada}",
            texto,
            individuo_id=dialogo.hablante_id,
            tipo="dialogo",
            tick=dialogo.tick,
        )
        self._anotar_oyente(dialogo.entrada, dialogo.tick, dialogo.oyente_id, texto)

    def _proponer_si_toca(self) -> None:
        """Un turno de invención por reloj, no solo cuando un divergente prueba.

        Sin esto, una tribu pequeña con pocos divergentes pedía muy pocas
        propuestas y el nivel 1 dependía del censo. El motor sigue validando
        cada propuesta; el inventor es cualquier vivo, no siempre un divergente
        que haya gastado el tick experimentando.

        El reloj pide en el primer tick de cada ventana de `PROPUESTA_CADA_TICKS`
        y corre después del bucle de individuos, así que en la práctica se lleva
        casi todas las peticiones: el experimento de un divergente abre el turno
        solo cuando cae en ese mismo tick (semilla 1: 0 de 6 a 600 ticks, 2 de
        30 a 3000). Es el mismo canal en los dos casos; el reloj existe para que
        el invento no dependa de que haya un divergente sano.
        """
        if self.cola is None or not self._en_crisis():
            return
        if self.mundo.tick - self._propuesta_pedida_tick < PROPUESTA_CADA_TICKS:
            return
        inventor = next((individuo for individuo in self.mundo.individuos if individuo.vivo), None)
        if inventor is None:
            return
        self._propuesta_pedida_tick = self.mundo.tick
        self._solicitar_propuesta_llm(inventor)

    def _solicitar_propuesta_llm(self, individuo: Individuo) -> None:
        """Pide al inventor un cruce (F2-006/F3-006).

        La dispara el experimento de un divergente o el turno de invención por
        reloj; una petición por tick como mucho. El contexto son datos planos
        —los ids de lo que la tribu ya tiene— sin `rama` ni `nivel`: la rama la
        deriva `ramas.etiquetar` al nacer y no es una categoría que el modelo
        elija (SESGO-PROPUESTA). El catálogo **no** viaja en el prompt: se queda
        en la validación del motor (`propuestas.validar`), para que el inventor
        proponga en vez de copiar la lista curada.
        """
        if self.cola is None:
            return
        activos = sorted(
            (nodo for nodo in self.grafo.nodos.values() if nodo.estado == "activo"),
            key=lambda nodo: nodo.id,
        )
        contexto = {
            "seed": self.mundo.seed,
            "tick": self.mundo.tick,
            "individuo": individuo.id,
            "nodos_activos": [{"id": nodo.id} for nodo in activos],
            "nodos": sorted(self.grafo.nodos),
        }
        peticion = PeticionNodo(
            id=self._peticion_id + 1,
            tick=self.mundo.tick,
            individuo_id=individuo.id,
            contexto=contexto,
            valida_hasta=self.mundo.tick + self.cola.ventana,
        )
        if self.cola.solicitar_nodo(peticion):
            self._peticion_id += 1
            self.propuestas_solicitadas += 1

    def _aplicar_propuesta(self, respuesta: PropuestaNodo) -> None:
        """Valida la propuesta contra el grafo del tick y, si pasa, la inscribe.

        El motor no confía en el modelo: `propuestas.parsear` valida la forma y
        `propuestas.validar` decide la plausibilidad. Un rechazo no toca el
        grafo; solo suma un motivo al informe.
        """
        if respuesta.propuesta is None:
            self._rechazar_propuesta(respuesta.error or "sin propuesta")
            return
        try:
            propuesta = modulo_propuestas.parsear(respuesta.propuesta)
            nodo = modulo_propuestas.validar(
                propuesta,
                self.grafo,
                autor=respuesta.individuo_id,
                tick=respuesta.tick,
            )
        except (PropuestaInvalida, ValueError) as exc:
            self._rechazar_propuesta(str(exc))
            return

        self.propuestas_aceptadas += 1
        # Canal de la propuesta aceptada: un cruce del catálogo curado, que la
        # validación reconoce como un caso particular, o un nodo inventado por
        # el modelo. `llm` aquí se refiere al canal, no al origen del nodo: un
        # `comb_*` de la regla de plausibilidad cuenta como `combinacion`.
        canal = "combinacion" if nodo.id in COMBINACIONES else "llm"
        self.propuestas_por_origen[canal] = self.propuestas_por_origen.get(canal, 0) + 1
        self._registrar_nodo_propuesto(nodo, respuesta.individuo_id)

    def _registrar_nodo_propuesto(self, nodo: Nodo, autor_id: int) -> None:
        """Lo que cambia en la tribu cuando un nodo propuesto pasa la validación."""
        autor = next(
            (individuo for individuo in self.mundo.individuos if individuo.id == autor_id),
            None,
        )
        if nodo.origen == "combinacion":
            self.combinaciones_logradas += 1
        # El catálogo curado enseña su habilidad al descubridor, como siempre.
        # Las combinaciones dinámicas tienen efecto para quien ya sepa la
        # habilidad de su rama; no se la regalan al autor, para no alterar la
        # dinámica social de enseñar/cuidar que mide la puerta F2.
        if nodo.id in modulo_beneficios.HABILIDAD_POR_COMBINACION and autor is not None:
            autor.habilidades.aprender(modulo_beneficios.HABILIDAD_POR_COMBINACION[nodo.id])
        self._descubridores.add(autor_id)
        if autor is not None:
            self._descubrimientos_tramo[_tramo(autor)] += 1
            # El peso narrativo es del acto físico de probar un cruce del
            # catálogo. Las combinaciones dinámicas cuentan para el KPI, pero
            # no reparten saliencia: con 17-22 por partida convertirían el
            # top-3 de la puerta F2 en un empate.
            if nodo.id in COMBINACIONES:
                self._premiar(autor, "combinacion")
        self._registrar_recuerdo(
            nodo.id,
            f"{nodo.origen} {nodo.rama} {nodo.id} {nodo.titulo}",
            tipo="nodo",
        )

    def _rechazar_propuesta(self, motivo: str) -> None:
        """Cuenta un rechazo por su causa de primer nivel (`rama`, `duplicado`…)."""
        self.propuestas_rechazadas += 1
        clave = motivo.split(":", 1)[0].strip() or "otro"
        self._propuestas_rechazos[clave] = self._propuestas_rechazos.get(clave, 0) + 1

    def _solicitar_relato(self, nodo: Nodo, individuo: Individuo) -> None:
        """Pide al modelo el relato de un mito o un rito recién nacido (E3).

        El motor no lo escribe: encola el nodo y la historia de esta partida
        —qué hitos han pasado, cuántos viven, en qué tick— para que el texto
        dependa de lo que ocurrió y no del azar del muestreo. Sin hueco en la
        cola, el nodo se queda con su descripción del árbol.
        """
        if self.cola is None or not self.config.relato or nodo.id not in modulo_relato.NODOS:
            return
        peticion = PeticionRelato(
            id=self._peticion_id + 1,
            tick=self.mundo.tick,
            individuo_id=individuo.id,
            nodo_id=nodo.id,
            contexto={
                "seed": self.mundo.seed,
                "tick": self.mundo.tick,
                "nodo": {
                    "id": nodo.id,
                    "titulo": nodo.titulo,
                    "rama": nodo.rama,
                    "requisitos": list(nodo.requisitos),
                },
                "hitos": sorted(self._hitos_vistos),
                "poblacion": self.poblacion,
                "estacion": self.mundo.estacion,
            },
        )
        if self.cola.solicitar_relato(peticion):
            self._peticion_id += 1
            self.relatos_solicitados += 1

    def _aplicar_relato(self, respuesta: TextoRelato) -> None:
        """Escribe el relato en su nodo y lo indexa como memoria tribal (E3).

        El motor no confía en el modelo: `culture.relato` comprueba que el nodo
        sea simbólico, que siga activo y que no tenga ya relato. Un texto que
        no pasa no toca el grafo; solo suma un rechazo.
        """
        try:
            nodo = modulo_relato.validar(self.grafo, respuesta.nodo_id, respuesta.texto)
        except RelatoInvalido:
            self.relatos_rechazados += 1
            return
        self.relatos_aplicados += 1
        # El mito es de la tribu, no de quien lo pidió: memoria tribal (D1/D3)
        # para que cualquiera lo recupere. No sustituye al recuerdo del nodo.
        self._registrar_recuerdo(
            f"relato_{nodo.id}",
            nodo.contenido,
            tipo="relato",
            tick=respuesta.tick,
        )

    @property
    def relatos_llm(self) -> dict[str, Any]:
        """Resumen serializable del canal de contenido simbólico (E3)."""
        return {
            "solicitados": self.relatos_solicitados,
            "aplicados": self.relatos_aplicados,
            "rechazados": self.relatos_rechazados,
        }

    def _pedir_era_si_toca(self) -> None:
        """Pide una era cada `ERA_CADA_TICKS` ticks (RAMAS-EMERGENTES, F3).

        La era **resume lo que ya pasó**: el contexto son los clústeres del
        grafo, los hitos vistos y la población, nunca una etapa que el motor
        vaya a imponer. Sin cola no se pide nada y el informe se queda sin era;
        con la cola llena, esa era se pierde y el motor no la inventa.
        """
        if self.cola is None or not self.config.relato or self.mundo.tick <= 0:
            return
        if self.mundo.tick - self._era_pedida_tick < ERA_CADA_TICKS:
            return
        self._era_pedida_tick = self.mundo.tick
        peticion = PeticionEra(
            id=self._peticion_id + 1,
            tick=self.mundo.tick,
            contexto={
                "seed": self.mundo.seed,
                "tick": self.mundo.tick,
                "poblacion": self.poblacion,
                "hitos": sorted(self._hitos_vistos),
                "clusters": modulo_era.clusters(self.grafo),
                "tradiciones": self.tradiciones,
                "nodos_activos": sum(
                    1 for nodo in self.grafo.nodos.values() if nodo.estado == "activo"
                ),
                "pct_fuera_seed": self.grafo.pct_fuera_seed(),
                "estacion": self.mundo.estacion,
            },
        )
        if self.cola.solicitar_era(peticion):
            self._peticion_id += 1
            self.eras_solicitadas += 1

    def _aplicar_era(self, respuesta: TextoEra) -> None:
        """Guarda la frase de la era; si no pasa la validación, no cambia nada.

        No toca el grafo ni el mundo: la era describe lo que ya ocurrió. Una
        respuesta vacía se cuenta como rechazo y la anterior sigue vigente.
        """
        try:
            texto = modulo_era.validar(respuesta.texto)
        except modulo_era.EraInvalida:
            self.eras_rechazadas += 1
            return
        self.eras_aplicadas += 1
        self._era = {"texto": texto, "tick": respuesta.tick}

    @property
    def eras_llm(self) -> dict[str, Any]:
        """Resumen serializable del canal de eras (RAMAS-EMERGENTES, F3)."""
        return {
            "solicitadas": self.eras_solicitadas,
            "aplicadas": self.eras_aplicadas,
            "rechazadas": self.eras_rechazadas,
        }

    @property
    def era_texto(self) -> str:
        """Última era narrativa (`""` sin LLM); el HUD la pinta tal cual."""
        return str(self._era.get("texto", ""))

    @property
    def propuestas_llm(self) -> dict[str, Any]:
        """Resumen serializable del canal de propuestas de nodo (F2-006)."""
        return {
            "solicitadas": self.propuestas_solicitadas,
            "aceptadas": self.propuestas_aceptadas,
            "rechazadas": self.propuestas_rechazadas,
            "por_origen": dict(sorted(self.propuestas_por_origen.items())),
            "rechazos": dict(sorted(self._propuestas_rechazos.items())),
        }

    @property
    def saliencia_acumulada(self) -> dict[int, float]:
        """Área bajo la curva de saliencia por individuo (medida de la puerta F2)."""
        return dict(self._saliencia_acumulada)

    def _factor_dano(self, presa: Individuo) -> float:
        """Cuánto le muerde el depredador: la utilidad de vigilia del tick."""
        efecto = self._beneficios_tick.get(presa.id)
        return efecto.dano_depredador if efecto is not None else 1.0

    def _utilidad_media(self) -> dict[str, float]:
        """Media de la utilidad aplicada a cada nodo durante la corrida."""
        return {
            nodo_id: round(suma / self._utilidad_cuenta[nodo_id], 4)
            for nodo_id, suma in self._utilidad_suma.items()
            if self._utilidad_cuenta.get(nodo_id)
        }

    def _enterrar(self) -> None:
        """Retira a quien se quedó sin salud o sin edad. Un contador por individuo."""
        vivos = []
        for individuo in self.mundo.individuos:
            if individuo.necesidades.salud <= 0.0 or individuo.edad >= _longevidad(individuo):
                individuo.vivo = False
                self.muertes += 1
                # Inanición: salud a cero con la energía o el agua agotadas. Es
                # la muerte que el reparto puede evitar; la del depredador no.
                if individuo.necesidades.salud <= 0.0 and (
                    individuo.necesidades.energia <= 0.0 or individuo.necesidades.sed >= 100.0
                ):
                    self.muertes_inanicion += 1
                if individuo.edad >= UMBRAL_ANCIANO:
                    self._hito("muerte_ancestro", individuo, f"edad {individuo.edad}")
                if individuo.id in self._descubridores:
                    self._longevidad_descubridores.append(individuo.edad)
                elif _tramo(individuo) == "conformista":
                    self._longevidad_conformistas.append(individuo.edad)
            else:
                vivos.append(individuo)
        self.mundo.individuos = vivos

    def _hito_crisis(self, en_crisis: bool) -> None:
        """Sobrevivir `TICKS_CRISIS` ticks de sequía seguidos suma saliencia.

        El hito es de bloque: lo ganan los vivos que llegaron al final del
        tramo, no cada uno por su cuenta, y el contador vuelve a cero. Fuera de
        crisis el contador se reinicia, así que hacen falta ticks seguidos.
        """
        if not en_crisis:
            self._crisis_ticks = 0
            return
        self._crisis_ticks += 1
        if self._crisis_ticks < saliencia.TICKS_CRISIS:
            return
        for individuo in self.mundo.individuos:
            self._premiar(individuo, "crisis")
        self._crisis_ticks = 0

    def _premiar(self, individuo: Individuo, motivo: str) -> None:
        """Sube la saliencia y anota el hito propio una sola vez (auditoría C1).

        La saliencia se suma siempre —su techo y su decaimiento no cambian—;
        el motivo entra en la persona solo la primera vez para que el prompt
        cuente la historia sin repetir la misma crisis.
        """
        saliencia.subir(individuo, motivo)
        hitos = self._hitos_individuo.setdefault(individuo.id, [])
        if motivo not in hitos:
            hitos.append(motivo)

    def _reproducir(self) -> None:
        """Una cría por pareja disponible y tick; el cooldown evita la explosión."""
        candidatos = [
            individuo for individuo in self.mundo.individuos if self._puede_reproducir(individuo)
        ]
        madres = [individuo for individuo in candidatos if individuo.sexo == "f"]
        padres = [individuo for individuo in candidatos if individuo.sexo == "m"]
        for madre in madres:
            if madre.cooldown_reproduccion != 0:
                continue
            for padre in padres:
                if padre.cooldown_reproduccion != 0:
                    continue
                if recursos.distancia(madre.x, madre.y, padre.x, padre.y) > DISTANCIA_PAREJA:
                    continue
                self._nacer(madre, padre)
                break

    def _umbral_reproduccion(self) -> float:
        """El mismo umbral en calma y en crisis: la sequía no subvenciona la cría."""
        return UMBRAL_REPRODUCCION

    def _puede_reproducir(self, individuo: Individuo) -> bool:
        return (
            individuo.edad >= individuo.madurez
            and individuo.cooldown_reproduccion == 0
            and individuo.necesidades.energia > self._umbral_reproduccion()
        )

    def _nacer(self, madre: Individuo, padre: Individuo) -> None:
        x, y = _posicion_cria(self.mundo, madre)
        # La cría nace con energía que sale de la madre, y con exactamente lo que
        # la madre puede pagar: el balance es cero aunque se llegue aquí sin pasar
        # por el umbral. Así una cría no es comida gratis y la crisis no dispara
        # un baby-boom.
        aportado = min(ENERGIA_CRIA, madre.necesidades.energia)
        madre.necesidades.energia -= aportado
        hijo = Individuo(
            id=max(individuo.id for individuo in self.mundo.individuos) + 1,
            sexo="f" if self.nacimientos % 2 == 0 else "m",
            genoma=modulo_genoma.heredar(madre.genoma, padre.genoma, self.mundo.azar),
            necesidades=Necesidades(energia=aportado),
            x=x,
            y=y,
            # Las habilidades no se heredan: la cría solo trae lo de la tribu.
            habilidades=Habilidades.iniciales(),
            # El parche de la madre es el territorio que la cría conoce al nacer;
            # no es un rasgo, es la memoria del sitio donde creció.
            ultimo_recurso=madre.ultimo_recurso,
            ultimo_parche=madre.ultimo_parche,
            ultimo_parche_migracion=madre.ultimo_parche_migracion,
        )
        madre.cooldown_reproduccion = self.config.cooldown_reproduccion
        padre.cooldown_reproduccion = self.config.cooldown_reproduccion
        self.mundo.individuos.append(hijo)
        self._registrados.add(hijo.id)
        # Respuesta en la descendencia: rasgo del nacido y de quien lo tuvo.
        # Una vez por individuo reproductor, no por cría.
        self._div_nacidos.append(hijo.genoma.divergencia)
        self._tramo_registrados[_tramo(hijo)] += 1
        self._div_reproductores[madre.id] = madre.genoma.divergencia
        self._div_reproductores[padre.id] = padre.genoma.divergencia
        self.nacimientos += 1

    def _junto_al_agua(self) -> int:
        """Cuántos individuos están a `RADIO_AGUA` tiles o menos de un tile de agua."""
        if not self._agua_tiles:
            return 0
        return sum(
            1 for individuo in self.mundo.individuos if _cerca_de_agua(individuo, self._agua_tiles)
        )

    def _medir_red(self) -> None:
        """Contactos del tick y heterogeneidad de los recursos (Garg et al., 2021).

        La red no se inventa: se miran las posiciones ya resueltas al final del
        tick. Una arista es una pareja que coincidió al menos una vez a
        `DISTANCIA_SOCIAL`; la densidad del tick es las aristas de ese tick
        sobre las parejas posibles, así que el tamaño del grupo no la fabrica.
        La heterogeneidad es el coeficiente de variación de la abundancia de
        los parches: 0 significa todos iguales.
        """
        vivos = self.mundo.individuos
        n = len(vivos)
        self._ticks_red += 1
        self._poblacion_suma += n
        if n >= 2:
            pares = 0
            for i, uno in enumerate(vivos):
                for otro in vivos[i + 1 :]:
                    if (
                        recursos.distancia(uno.x, uno.y, otro.x, otro.y)
                        <= acciones.DISTANCIA_SOCIAL
                    ):
                        pares += 1
                        self._pares_contacto.add((min(uno.id, otro.id), max(uno.id, otro.id)))
            self._contactos += pares
            self._densidad_suma += pares / (n * (n - 1) / 2)
            self._ticks_densidad += 1
        self._hetero_suma += _heterogeneidad_parches(self.mundo)

    def _medir_difusion(self) -> None:
        """Anota la difusión del primer nodo con habilidad cada `TICKS_MUESTREO`.

        Muestrea después de la red y de la reproducción, sobre las posiciones y
        habilidades ya resueltas del tick. Es solo lectura: no consume azar ni
        cambia el estado, así que la trayectoria de la partida no depende de que
        esta instrumentación esté encendida.
        """
        if not self.difusion.toca(self.mundo.tick):
            return
        self.difusion.observar(self.grafo, self.mundo, self.mundo.tick)

    def _medir_novedad(self) -> None:
        """Novedad del estado actual frente al archivo de formas anteriores.

        Se mide después del grafo del tick (incluidas propuestas y tradiciones)
        y antes de guardar. La distancia se toma contra el archivo previo: el
        primer tick no tiene denominador (`None`); a partir de ahí, `aporta`
        solo es True si la huella cambió (más de lo mismo no es estructura
        nueva). Después se archiva la huella si no estaba ya: el retorno de
        `registrar` —que incluye la primera forma, cuyo `aporta` es `None`— es
        lo que cuenta la trayectoria.
        """
        actual = novedad.descriptor(self.grafo)
        self._ultima_novedad = self.novedad.novedad(actual)
        self._ultimo_aporte = None if self._ultima_novedad is None else self._ultima_novedad > 0.0
        registrada = self.novedad.registrar(actual)
        self._medir_trayectoria(actual, registrada)

    def _medir_trayectoria(self, actual: frozenset[str], registrada: bool) -> None:
        """Suma la forma registrada y, cada `trayectoria.TICKS_MUESTREO`, la anota.

        El acumulado se lleva en todos los ticks y solo sube cuando el archivo
        ganó una forma nueva: archivar una huella repetida devuelve `False` y no
        cuenta. Los nichos ocupados solo se calculan cuando el tick entra en la
        serie, porque recorrer nodos y portadores no hace falta para saber si la
        huella cambió.
        """
        self.trayectoria.contar(registrada)
        if not self.trayectoria.toca(self.mundo.tick):
            return
        self.trayectoria.observar(
            self.mundo.tick,
            novedad=self._ultima_novedad,
            complejidad=len(actual),
            potencial_ecologico=trayectoria.potencial_ecologico(self.grafo, self.mundo),
        )

    def _en_crisis(self) -> bool:
        """True mientras dure la sequía: sin límite (`sequia_ticks=0`) o hasta su tick."""
        if not self.config.crisis:
            return False
        return self.config.sequia_ticks <= 0 or self.mundo.tick <= self.config.sequia_ticks

    def _en_crisis_temporal(self) -> bool:
        """Crisis temporal: el sitio cambia de capacidad y regeneración, sin moverse."""
        return self._en_crisis() and self.config.crisis_temporal

    def _en_crisis_espacial(self) -> bool:
        """Crisis espacial: los parches agotados se reubican y hay que migrar."""
        return self._en_crisis() and self.config.crisis_espacial

    def _absorber_social(self, tras_migracion: bool) -> None:
        """Suma a `social` las copias que hicieron los vivos este tick.

        `instinto` deja en cada individuo cuántas copias hizo, cuántas eran
        fiables y con cuánta experiencia local contaba el demostrador; aquí se
        pasan los deltas, no los totales, para no contar dos veces el mismo
        evento. El régimen de la copia lo decide el tick: cuenta como posterior
        a una migración mientras siga abierta `VENTANA_TRAS_MIGRACION`.
        """
        for individuo in self.mundo.individuos:
            previo = self._social_visto.get(individuo.id, (0, 0, 0))
            actual = (
                individuo.copias_sociales,
                individuo.copias_utiles,
                individuo.experiencia_demostradores,
            )
            copias = actual[0] - previo[0]
            if copias > 0:
                self.social.anotar(
                    copias=copias,
                    utiles=actual[1] - previo[1],
                    experiencia=actual[2] - previo[2],
                    tras_migracion=tras_migracion,
                )
            self._social_visto[individuo.id] = actual
        # La fuerza de la mayoría viaja aparte, ya apuntada por `instinto` en el
        # mundo al copiar: se suma aquí y se vacía para que no cuente dos veces.
        if self.mundo.margenes_copia:
            self.social.anotar_margenes(self.mundo.margenes_copia)
            self.mundo.margenes_copia = []

    def _saciar_social(self) -> None:
        """Sacia la carencia social de quien tiene un congénere a distancia social.

        Se mide al final del tick, sobre las posiciones ya movidas: acercarse
        tiene que servir para algo en el mismo tick en que se llega.
        """
        for individuo in self.mundo.individuos:
            cerca = any(
                otro.id != individuo.id
                and recursos.distancia(individuo.x, individuo.y, otro.x, otro.y)
                <= acciones.DISTANCIA_SOCIAL
                for otro in self.mundo.individuos
            )
            necesidades.saciar_social(individuo.necesidades, cerca)

    def _cooldowns_migracion(self) -> tuple[int, int]:
        """Espera (mínima, máxima) entre migraciones de un mismo parche.

        El máximo es `ticks_migracion` con el parche lleno; el mínimo, una
        quinta parte con el parche agotado. `recursos.migrar` interpola según la
        abundancia: no hay salto por régimen, la escasez acelera el entorno.
        """
        maximo = self.config.ticks_migracion
        return max(1, maximo // 5), maximo

    def _estacion(self) -> str | None:
        """Estación del tick, o `None` si la partida no tiene estaciones.

        Cicla en el orden de `ESTACIONES` cada `ticks_por_estacion` ticks. El
        reloj es el del mundo, así que dos partidas con la misma semilla y la
        misma config pasan por las mismas estaciones en los mismos ticks.
        """
        if self.config.ticks_por_estacion <= 0:
            return None
        return ESTACIONES[(self.mundo.tick // self.config.ticks_por_estacion) % len(ESTACIONES)]

    def _factor_regeneracion(self) -> float:
        """Ritmo de regeneración del tick: invierno y sequía lo espacian.

        En invierno la mitad (estación), y en crisis otro tanto sobre lo que
        quede: la sequía no solo recorta el techo, también hace que la reserva
        se rellene más despacio. Es el acoplamiento que convierte «buscar lejos»
        en una decisión con consecuencia.
        """
        factor = REGENERACION_INVIERNO if self.mundo.estacion == "invierno" else 1.0
        if self._en_crisis_temporal():
            factor *= FACTOR_REGENERACION_SEQUIA
        return factor

    def _supervivencia(self, ids: set[int]) -> float:
        """Fracción de esos ids —que alguna vez vivieron— que sigue viva."""
        if not ids:
            return 0.0
        vivos = {individuo.id for individuo in self.mundo.individuos}
        return len(ids & vivos) / len(ids)

    def _diferencial_seleccion(self) -> float:
        """Supervivencia de los descubridores menos la de los demás.

        La ventaja del descubridor, si existe, viene de la habilidad que
        aprendió al descubrir (y de que su técnica sirva bajo escasez), no del
        rasgo: por eso el diferencial compara conducta —descubrir— y no
        temperamento. Sin descubridores o sin grupo de comparación vale 0.0.
        """
        resto = self._registrados - self._descubridores
        if not self._descubridores or not resto:
            return 0.0
        return self._supervivencia(self._descubridores) - self._supervivencia(resto)

    def _intentar_combinacion(self, individuo: Individuo) -> bool:
        """Un divergente gasta el tick probando un cruce. True si lo intentó.

        Solo pasa en crisis (concepto §9b y §13): en calma la tradición basta y
        el motor no gasta ticks en experimentar, así que sin crisis no aparece
        ningún nodo `combinacion`. El experimento se ofrece al inventor
        (`_solicitar_propuesta_llm`) siempre que la cola tenga turno, haya o no
        cruces del catálogo disponibles: el catálogo es un caso particular de la
        validación (`propuestas.validar`), no la primera opción. En el mismo
        experimento, y con la probabilidad de siempre, el divergente puede
        completar un cruce del catálogo cuyos dos nodos ya estén activos. Si el
        cruce no cuaja, el intento se cuenta igual, porque el experimento
        ocurrió. Descubrirlo enseña al autor la habilidad de la técnica: el nodo
        es de la tribu, pero la ventaja es de quien la sabe usar (concepto §9b).
        """
        if not self._en_crisis():
            return False
        if modulo_genoma.temperamento(individuo.genoma) != "divergente":
            return False
        if necesidades.sed_critica(individuo.necesidades) or necesidades.energia_baja(
            individuo.necesidades
        ):
            return False
        candidatas = [
            combinacion
            for combinacion in COMBINACIONES.values()
            if combinacion.id not in self.grafo.nodos
            and all(self.grafo.activo(requisito) for requisito in combinacion.requisitos)
        ]
        # El catálogo no habilita ni bloquea el experimento: sin cruce curado
        # pendiente, el divergente igual prueba si el inventor tiene turno; sin
        # turno ni catálogo, come o bebe como cualquier otro (la dinámica de F1
        # sin LLM no cambia).
        puede_proponer = (
            self.cola is not None
            and self.mundo.tick - self._propuesta_pedida_tick >= PROPUESTA_CADA_TICKS
        )
        if not puede_proponer and not candidatas:
            return False
        exceso = individuo.genoma.divergencia - modulo_genoma.UMBRAL_DIVERGENTE
        margen = modulo_genoma.DIVERGENCIA_MAX - modulo_genoma.UMBRAL_DIVERGENTE
        if self.mundo.azar.random() >= PROB_INTENTO_DIVERGENTE * exceso / margen:
            return False

        self.intentos_divergentes += 1
        # Primero el inventor: el experimento es del modelo aunque el catálogo
        # todavía tenga cruces por probar. Una petición cada
        # `PROPUESTA_CADA_TICKS` como mucho, y el motor valida lo que vuelve.
        if puede_proponer:
            self._propuesta_pedida_tick = self.mundo.tick
            self._solicitar_propuesta_llm(individuo)
        if candidatas:
            candidata = self.mundo.azar.choice(candidatas)
            if self.mundo.azar.random() < PROB_COMPLETAR_COMBINACION:
                self.grafo.descubrir(
                    candidata.id,
                    autor=individuo.id,
                    tick=self.mundo.tick,
                    origen="combinacion",
                )
                individuo.habilidades.aprender(
                    modulo_beneficios.HABILIDAD_POR_COMBINACION[candidata.id]
                )
                self.combinaciones_logradas += 1
                self._descubridores.add(individuo.id)
                self._descubrimientos_tramo[_tramo(individuo)] += 1
                # Hito narrativo: el cruce es de la tribu, pero el peso es de
                # quien lo hizo (concepto §10b). No depende de su divergencia:
                # la experimentación sí, la saliencia no.
                self._premiar(individuo, "combinacion")
                self._registrar_recuerdo(
                    candidata.id,
                    f"combinacion {candidata.rama} {candidata.id} {candidata.titulo}",
                    tipo="combinacion",
                )
        return True

    def _elegir(self, individuo: Individuo) -> Accion:
        """Política del tick: la de siempre o la que incluye reparto.

        Se decide aquí y no dentro de `instinto.elegir` para que el mecanismo
        dependa de `SimConfig.reparto` sin cambiar la firma que algunos tests
        sustituyen con `monkeypatch`. `ensenanza` se propaga igual: apagarlo
        quita el canal de enseñar sin tocar el resto de la política.
        """
        if self.config.necesidad_social:
            return instinto.elegir_con_grupo(
                individuo,
                self.mundo,
                reparto=self.config.reparto,
                ensenanza=self.config.ensenanza,
            )
        if self.config.reparto:
            return instinto.elegir_con_reparto(
                individuo, self.mundo, ensenanza=self.config.ensenanza
            )
        if self.config.ensenanza:
            return instinto.elegir(individuo, self.mundo)
        return instinto.elegir_sin_ensenanza(individuo, self.mundo)

    def _aplicar_accion(
        self,
        individuo: Individuo,
        accion: Accion,
        efecto: modulo_beneficios.Beneficios,
    ) -> bool:
        """Aplica la acción del tick y mide el consumo neto y el reparto.

        El consumo de `comer` es la energía que de verdad entra (con el tope de
        100 ya aplicado). El de `compartir` suma al receptor y resta al dador:
        el reparto no crea energía, solo la mueve. Esas dos series son las que
        `resumen()["reparto"]` compara con y sin mecanismo (Winterhalder, 1986).
        """
        energia_antes = individuo.necesidades.energia
        receptor = (
            next(
                (otro for otro in self.mundo.individuos if otro.id == accion.objetivo),
                None,
            )
            if accion.nombre == "compartir"
            else None
        )
        receptor_antes = receptor.necesidades.energia if receptor is not None else 0.0
        aplicada = acciones.aplicar(
            individuo,
            self.mundo,
            accion,
            bonus_bayas=efecto.bayas,
            bonus_caza=efecto.caza,
            lenguaje=self.grafo.activo("proto_palabras"),
            anotar=self.transmision,
            movilidad=self.config.movilidad,
            ensenanza=self.config.ensenanza,
            imitar=self.config.imitacion,
        )
        if not aplicada:
            return False
        if accion.nombre == "comer":
            self._consumo[individuo.id] = self._consumo.get(individuo.id, 0.0) + max(
                0.0, individuo.necesidades.energia - energia_antes
            )
        elif accion.nombre == "compartir" and receptor is not None:
            dado = max(0.0, energia_antes - individuo.necesidades.energia)
            recibido = max(0.0, receptor.necesidades.energia - receptor_antes)
            self.repartos += 1
            self.energia_repartida += dado
            self._consumo[individuo.id] = self._consumo.get(individuo.id, 0.0) - dado
            self._consumo[receptor.id] = self._consumo.get(receptor.id, 0.0) + recibido
        return True

    def _practicar(self, individuo: Individuo, accion: str, *, descubrir: bool) -> bool:
        """Registra la práctica de `accion` y, si toca, avanza su rama del árbol.

        Solo cuenta quien **sabe** la habilidad de la práctica, si la práctica
        exige una (concepto §5: la cultura sale de lo que ya se sabe hacer); en
        las que se definen por situación, el verbo ya comprobó la condición.
        El uso se anota en **todos** los nodos activos de la rama —la técnica que
        está funcionando y lo que la sostiene— y un conformista que la usa sin
        haberla descubierto suma una imitación (§9b). Anotarlo solo en la punta
        dejaba sin imitar cada escalón en cuanto la rama avanzaba, y las
        tradiciones (nivel 2) no pasaban de una por rama. El nodo nuevo nace con
        su origen escrito por `Grafo.descubrir`, que valida los prerrequisitos.
        """
        practica = PRACTICAS.get(accion)
        if practica is None:
            return False
        if practica.habilidad is not None and not individuo.habilidades.sabe(practica.habilidad):
            return False
        rama = practica.rama
        # `imitacion=False` quita el canal de copia sin apagar el uso: el nodo
        # se sigue practicando, pero nadie cuenta como imitador y no nacen
        # tradiciones de ahí (ABLACION-001).
        conformista = (
            self.config.imitacion and modulo_genoma.temperamento(individuo.genoma) == "conformista"
        )
        for en_uso in self.grafo.activos_en_rama(rama):
            imito = self.grafo.registrar_uso(
                en_uso.id,
                usuario=individuo.id,
                es_conformista=conformista,
                tick=self.mundo.tick,
            )
            if imito:
                # Copia de un nodo: íntegra si quien imita puede ejercer la
                # técnica —sabe su habilidad o no necesita ninguna— y degradada
                # si copia la práctica sin el oficio que la sostiene. Es la
                # fidelidad baja de la imitación que describe Lewis & Laland
                # (2012), a nivel de nodo y sin tocar el efecto del mundo.
                habilidad = transmision.HABILIDAD_POR_NODO.get(en_uso.id)
                fiel = habilidad is None or individuo.habilidades.sabe(habilidad)
                # Mismo mecanismo de elección que `core.acciones._imitar`: con
                # ≥2 practicantes visibles del nodo se copia al de más prestigio
                # y se cuenta; con uno, el emisor es el autor del nodo, como
                # siempre. No consume azar, así que no mueve las tiradas.
                emisor = en_uso.autor
                visibles = self._practicantes_visibles_nodo(individuo, en_uso.id)
                if len(visibles) > 1:
                    elegido, por_prestigio = acciones.elegir_practicante(individuo, visibles)
                    self.transmision.anotar_eleccion(por_prestigio=por_prestigio)
                    emisor = elegido.id
                self.transmision.anotar(
                    canal="imitacion",
                    rasgo=en_uso.id,
                    emisor=emisor,
                    receptor=individuo.id,
                    resultado="integro" if fiel else "degradado",
                    tick=self.mundo.tick,
                )
        # Ver practicar un oficio es lo que lo transmite: quien mira a un
        # vecino tallar, frotar madera, hablar, cuidar o pintar puede copiar el
        # oficio de esa rama aunque nadie esté comiendo. Sin esto la imitación de
        # habilidad solo existía pegada a `comer` y en calma no había canal.
        #
        # TRANSMISION-VIVA nace apagada: encendida solo en calma, porque en
        # crisis la transmisión ya tiene sus dos fuentes (las combinaciones
        # reparten habilidad y `comer` imita), y añadir ahí tiradas nuevas
        # desplazaba la medición de crisis publicada (PAPER-001: 8 eventos,
        # fidelidad 0.375) y la puerta de extinciones de `test_divergencia`.
        oficio = modulo_beneficios.HABILIDAD_POR_FAMILIA.get(rama)
        viva = self.config.transmision_viva and not self._en_crisis()
        if (
            viva
            and self.config.imitacion
            and oficio is not None
            and individuo.habilidades.sabe(oficio)
        ):
            acciones._imitar(individuo, oficio, self.mundo, self.transmision)
        if not descubrir:
            return False
        nodo = self.grafo.avanzar(rama, autor=individuo.id, tick=self.mundo.tick)
        if nodo is None:
            return False
        # Descubrir una técnica enseña su oficio a quien la descubrió: es la
        # única fuente de heterogeneidad en calma, porque sin crisis no hay
        # combinaciones que repartan habilidades. Con ella hay algo que enseñar
        # y que imitar; sin ella el canal nace seco.
        if viva and oficio is not None:
            individuo.habilidades.aprender(oficio)
        # Hito narrativo: ser el primero de la tribu en un escalón de la rama
        # —el primer fuego, la primera palabra, el primer líder— (concepto §10b).
        self._premiar(individuo, "primer_nodo")
        # Efecto cultural de una tradición viva: el descubrimiento de su rama
        # pesa un poco más en la memoria del grupo.
        if tradiciones.activa_en(self.grafo, rama):
            self._premiar(individuo, "tradicion_practica")
        self._hito_nodo(nodo, individuo)
        self._registrar_recuerdo(
            nodo.id,
            f"{nodo.rama} {nodo.id} {nodo.titulo} practicando {accion}",
            tipo="nodo",
        )
        # Un mito o un rito no nacen con la descripción del árbol: el relato lo
        # pone el modelo (E3) y el motor lo valida al aplicarlo.
        self._solicitar_relato(nodo, individuo)
        return True

    def _practicantes_visibles_nodo(self, observador: Individuo, nodo_id: str) -> list[Individuo]:
        """Vivos al alcance que pueden ejercer el nodo, como `transmision.portadores`.

        Un nodo sin habilidad lo puede ejercer cualquiera (práctica situacional):
        es el mismo criterio con el que `sostener` decide si la técnica sigue
        viva. El radio es el de imitación, medido desde quien imita.
        """
        habilidad = transmision.HABILIDAD_POR_NODO.get(nodo_id)
        return [
            otro
            for otro in self.mundo.individuos
            if otro.id != observador.id
            and (habilidad is None or otro.habilidades.sabe(habilidad))
            and recursos.distancia(observador.x, observador.y, otro.x, otro.y)
            <= acciones.RADIO_IMITACION
        ]

    def _hito_nodo(self, nodo: Nodo, individuo: Individuo) -> None:
        """El nodo que representa el hecho —fuego, palabra, rito o caza— (§10)."""
        tipo = HITO_POR_NODO.get(nodo.id)
        if tipo is None or tipo in self._hitos_vistos:
            return
        self._hitos_vistos.add(tipo)
        self._hito(tipo, individuo, f"{nodo.titulo} ({nodo.id})")

    def _narrador(self, sujeto: Individuo | None) -> int | None:
        """Quién cuenta el hito: el sujeto si es saliente, o el más saliente.

        Concepto §10b: la saliencia concentra la narración. El peso es el área
        con olvido **hasta este tick**, el mismo criterio con el que la puerta
        ordena el top-3 final: si se usara solo el valor instantáneo, el techo
        `SALIENCIA_MAX` empataría a media tribu y el cronista cambiaría a
        cualquier recién llegado. Solo se narra si algún vivo tiene peso
        positivo; el sujeto cuenta su propio hito si está en el top-3 y, si no,
        lo cuenta el individuo con más peso.
        """
        if self.cola is None or not self.config.relato:
            return None
        candidatos = [
            individuo
            for individuo in self.mundo.individuos
            if individuo.vivo and self._peso_narrativo(individuo) > 0.0
        ]
        if not candidatos:
            return None
        top3 = sorted(
            candidatos, key=lambda individuo: (-self._peso_narrativo(individuo), individuo.id)
        )[:3]
        if sujeto is not None and any(individuo.id == sujeto.id for individuo in top3):
            return sujeto.id
        return top3[0].id

    def _peso_narrativo(self, individuo: Individuo) -> float:
        """Área acumulada hasta el tick anterior, más la saliencia de este."""
        return self._saliencia_acumulada.get(individuo.id, 0.0) + individuo.saliencia

    def _hito(self, tipo: str, individuo: Individuo | None, detalle: str) -> int:
        """Anota el hito en el diario y pide su frase. Nunca espera al LLM.

        La entrada existe con o sin modelo: la narración es un adorno opcional y
        llega después, cuando la cola la resuelve. `narrador_id` lo elige la
        saliencia (`_narrador`); sin nadie con peso no se pide frase y la
        entrada queda `narrada=false`.
        """
        narrador = self._narrador(individuo)
        entrada = self.diario.registrar(
            self.mundo.tick,
            tipo,
            individuo_id=None if individuo is None else individuo.id,
            narrador_id=narrador,
        )
        if (
            self.cola is not None
            and narrador is not None
            and not self.cola.narrar(
                PeticionNarracion(
                    entrada=entrada,
                    tick=self.mundo.tick,
                    hito=tipo,
                    contexto={
                        "seed": self.mundo.seed,
                        "tick": self.mundo.tick,
                        "poblacion": len(self.mundo.individuos),
                        "estacion": self.mundo.estacion,
                        "detalle": detalle,
                        "narrador": narrador,
                    },
                )
            )
        ):
            # Sin hueco en la cola: la entrada se queda sin cronista.
            self.diario.entradas[entrada].narrador_id = None
        return entrada

    @property
    def poblacion(self) -> int:
        return len(self.mundo.individuos)

    @property
    def ms_tick_medio(self) -> float:
        return self._ms_acumulados / self.mundo.tick if self.mundo.tick else 0.0

    def muestra(self) -> dict[str, Any]:
        """Foto del estado para la telemetría por intervalo.

        Una fila por muestra, no por tick: es lo que publica `report telemetry`
        y lo que la Fase 3 escribirá en la tabla `telemetria`. La última
        muestra de una corrida coincide con su `resumen()`.
        """
        vivos = self.mundo.individuos
        temperamentos = [modulo_genoma.temperamento(individuo.genoma) for individuo in vivos]
        media_energia = (
            sum(individuo.necesidades.energia for individuo in vivos) / len(vivos) if vivos else 0.0
        )
        media_sed = (
            sum(individuo.necesidades.sed for individuo in vivos) / len(vivos) if vivos else 0.0
        )
        muestra: dict[str, Any] = {
            "tick": self.mundo.tick,
            "poblacion": len(vivos),
            "divergentes": temperamentos.count("divergente"),
            "conformistas": temperamentos.count("conformista"),
            "neutros": temperamentos.count("neutro"),
            "nodos": len(self.grafo.nodos),
            "aristas": len(self.grafo.aristas),
            "media_energia": round(media_energia, 2),
            "media_sed": round(media_sed, 2),
        }
        if self.cola is not None:
            estadisticas = self.cola.estadisticas
            muestra["llm"] = {
                "peticiones": estadisticas["enviadas"],
                "aplicadas": estadisticas["aplicadas"],
                "descartadas": estadisticas["descartadas"],
                "fallos": estadisticas["fallos"],
                "latencia_ms_media": self.cola.latencia_ms_media,
            }
        return muestra

    def _reparto_json(self) -> dict[str, Any]:
        """Reparto de riesgo (Winterhalder, 1986): transferencias y dispersión.

        No publica una media que el reparto pudiera inflar: publica cuánta
        energía se movió, la varianza del consumo neto por individuo y el CV de
        la energía entre vivos. Sin dos individuos medidos no hay varianza y
        sale `None`, no `0.0` (cero dispersión sería una medición, no una
        ausencia). Las muertes por inanición son las que el reparto puede
        evitar; la del depredador no entra.
        """
        tasas = [
            self._consumo.get(quien, 0.0) / ticks
            for quien, ticks in self._ticks_vivo.items()
            if ticks > 0
        ]
        varianza_consumo, cv_consumo = _varianza_y_cv(tasas)
        energias = [individuo.necesidades.energia for individuo in self.mundo.individuos]
        varianza_energia, cv_energia = _varianza_y_cv(energias)
        return {
            "activo": self.config.reparto,
            "eventos": self.repartos,
            "energia_transferida": round(self.energia_repartida, 2),
            "consumo_medio": round(sum(tasas) / len(tasas), 4) if tasas else None,
            "consumo_varianza": varianza_consumo,
            "consumo_cv": cv_consumo,
            "energia_varianza": varianza_energia,
            "energia_cv": cv_energia,
            "muertes_inanicion": self.muertes_inanicion,
        }

    def resumen(self) -> dict[str, Any]:
        """Dict serializable y determinista: no incluye tiempos de reloj de pared."""
        vivos = self.mundo.individuos
        media_energia = (
            sum(individuo.necesidades.energia for individuo in vivos) / len(vivos) if vivos else 0.0
        )
        media_sed = (
            sum(individuo.necesidades.sed for individuo in vivos) / len(vivos) if vivos else 0.0
        )
        media_social = (
            sum(individuo.necesidades.social for individuo in vivos) / len(vivos) if vivos else 0.0
        )
        prestigio_medio = (
            sum(individuo.prestigio for individuo in vivos) / len(vivos) if vivos else 0.0
        )
        prestigio_max = max((individuo.prestigio for individuo in vivos), default=0.0)
        media_genes = {
            rasgo: round(
                sum(getattr(individuo.genoma, rasgo) for individuo in vivos) / len(vivos), 3
            )
            if vivos
            else 0.0
            for rasgo in modulo_genoma.RASGOS
        }
        habilidades = {individuo.id: sorted(individuo.habilidades.conocidas) for individuo in vivos}
        temperamentos = [modulo_genoma.temperamento(individuo.genoma) for individuo in vivos]
        estado = modulo_beneficios.situacion(self.mundo, estacion=self.mundo.estacion)
        div_nacidos = sum(self._div_nacidos) / len(self._div_nacidos) if self._div_nacidos else 0.0
        div_reproductores = (
            sum(self._div_reproductores.values()) / len(self._div_reproductores)
            if self._div_reproductores
            else 0.0
        )
        seleccion_s = div_reproductores - self._div_inicial if self._div_reproductores else 0.0
        div_media_vivos = (
            sum(individuo.genoma.divergencia for individuo in vivos) / len(vivos) if vivos else 0.0
        )
        descubrimientos = sum(
            1 for nodo in self.grafo.nodos.values() if nodo.origen == "combinacion"
        )
        imitaciones = sum(self.grafo.imitado.values())
        tasa_imitacion = imitaciones / descubrimientos if descubrimientos else 0.0
        registrados_div = self._tramo_registrados["divergente"]
        registrados_conf = self._tramo_registrados["conformista"]
        desc_div = self._descubrimientos_tramo["divergente"]
        desc_conf = self._descubrimientos_tramo["conformista"]
        longevidad_div = (
            sum(self._longevidad_descubridores) / len(self._longevidad_descubridores)
            if self._longevidad_descubridores
            else 0.0
        )
        longevidad_conf = (
            sum(self._longevidad_conformistas) / len(self._longevidad_conformistas)
            if self._longevidad_conformistas
            else 0.0
        )
        ticks_tras = self._ticks_tras_migracion
        ticks_fuera = max(0, self.mundo.tick - ticks_tras)
        copias_fuera = max(0, self.social.copias - self.social.tras_migracion)
        copias_obsoletas = self.social.copias - self.social.utiles
        experimentos = self.intentos_divergentes + self.exploraciones
        datos: dict[str, Any] = {
            "seed": self.mundo.seed,
            "ticks": self.mundo.tick,
            "poblacion_inicial": self.poblacion_inicial,
            "poblacion_final": len(vivos),
            "nacimientos": self.nacimientos,
            "coste_reproduccion": ENERGIA_CRIA,
            "muertes": self.muertes,
            "media_energia": round(media_energia, 2),
            "media_sed": round(media_sed, 2),
            "media_social": round(media_social, 2),
            "prestigio_medio": round(prestigio_medio, 3),
            "prestigio_max": round(prestigio_max, 3),
            "media_genes": media_genes,
            "habilidades_distintas": len({h for skills in habilidades.values() for h in skills}),
            "habilidades": habilidades,
            "individuos_movidos": self._movidos,
            "depredador": {
                "activos": len(self.mundo.depredadores),
                "ataques": sum(depredador.ataques for depredador in self.mundo.depredadores),
                "muertes": sum(depredador.muertes for depredador in self.mundo.depredadores),
            },
            "agrupamiento_max": self.agrupamiento_max,
            "huidas": self.huidas,
            "n_divergentes": temperamentos.count("divergente"),
            "n_conformistas": temperamentos.count("conformista"),
            "n_neutros": temperamentos.count("neutro"),
            #: Respuesta en la descendencia (medida primaria de F1-005): rasgo
            #: medio de los nacidos, de los reproductores y diferencial S contra
            #: la población inicial del brazo.
            "mean_divergencia_inicial": round(self._div_inicial, 4),
            "mean_divergencia_nacidos": round(div_nacidos, 4),
            "mean_divergencia_reproductores": round(div_reproductores, 4),
            "reproductores": len(self._div_reproductores),
            "S": round(seleccion_s, 4),
            "S_fecundidad": round(seleccion_s, 4),
            "S_viabilidad": round(div_media_vivos - self._div_inicial, 4) if vivos else 0.0,
            #: Telemetría de la ronda 6: invención e imitación por temperamento y
            #: longevidad. Las tasas se publican por individuo registrado.
            "descubrimientos": descubrimientos,
            "descubrimientos_divergentes": desc_div,
            "descubrimientos_conformistas": desc_conf,
            "divergentes_registrados": registrados_div,
            "conformistas_registrados": registrados_conf,
            "tasa_descubrimiento_divergente": round(desc_div / max(1, registrados_div), 4),
            "tasa_descubrimiento_conformista": round(desc_conf / max(1, registrados_conf), 4),
            "tasa_imitacion": round(tasa_imitacion, 4),
            "longevidad_media_descubridores": round(longevidad_div, 1),
            "longevidad_media_conformistas": round(longevidad_conf, 1),
            "muertes_descubridores": len(self._longevidad_descubridores),
            "muertes_conformistas": len(self._longevidad_conformistas),
            "intentos_divergentes": self.intentos_divergentes,
            "combinaciones_logradas": self.combinaciones_logradas,
            "descubridores": sorted(self._descubridores),
            "supervivencia_descubridores": round(self._supervivencia(self._descubridores), 3),
            "supervivencia_no_descubridores": round(
                self._supervivencia(self._registrados - self._descubridores), 3
            ),
            "diferencial_seleccion": round(self._diferencial_seleccion(), 3),
            "tradiciones": self.tradiciones,
            "imitaciones": imitaciones,
            #: Copias de una técnica con más de un practicante visible: cuántas
            #: hubo y cuántas eligió por prestigio (criterio SOCIAL-2).
            "imitaciones_con_eleccion": self.transmision.imitaciones_con_eleccion,
            "imitaciones_por_prestigio": self.transmision.imitaciones_por_prestigio,
            #: Fidelidad y pérdida por evento y canal —enseñanza e imitación
            #: separadas— y la genealogía de las combinaciones (Lewis & Laland,
            #: 2012): de qué rasgos nace cada cruce, no solo cuántos hay.
            "transmision": {
                **self.transmision.a_json(),
                "genealogia": self.grafo.genealogia(),
            },
            "beneficios": modulo_beneficios.activos(self.grafo, self.mundo, estado).a_json(),
            "utilidad_media": self._utilidad_media(),
            **estado.a_json(),
            #: Gradiente ambiental (eje 3): estación, parches con su abundancia y
            #: migraciones. Sin `estacion` no hay ciclo; los parches están siempre.
            "parches": self._parches(),
            "migraciones": self.migraciones,
            #: Red de interacción (Garg et al., 2021): densidad de contactos
            #: por tick (aristas / parejas posibles), no solo cuántos
            #: individuos hay. `densidad` es None si nunca hubo dos vivos: sin
            #: denominador no se publica 0.0. `heterogeneidad` mide el CV de
            #: abundancia de los parches, que mueve la red además de la
            #: movilidad (`migraciones`).
            "red": {
                "nodos": len(self._registrados),
                "poblacion_media": (
                    round(self._poblacion_suma / self._ticks_red, 2) if self._ticks_red else None
                ),
                "aristas": len(self._pares_contacto),
                "pares_posibles": _pares_posibles(len(self._registrados)),
                "aristas_por_individuo": (
                    round(len(self._pares_contacto) / len(self._registrados), 4)
                    if self._registrados
                    else None
                ),
                "densidad_global": (
                    round(
                        len(self._pares_contacto) / _pares_posibles(len(self._registrados)),
                        4,
                    )
                    if _pares_posibles(len(self._registrados))
                    else None
                ),
                "contactos": self._contactos,
                "densidad": (
                    round(self._densidad_suma / self._ticks_densidad, 4)
                    if self._ticks_densidad
                    else None
                ),
                "heterogeneidad": (
                    round(self._hetero_suma / self._ticks_red, 4) if self._ticks_red else None
                ),
                #: Difusión (Garg et al., 2021): alcance, primer portador, tick
                #: al 50 % y velocidad del primer nodo con habilidad. Vacío y
                #: `alcance_max=None` si la partida no descubrió ninguno.
                "difusion": self.difusion.a_json(),
            },
            #: Crisis separadas (Deffner et al., 2020): cada eje con sus ticks y
            #: las migraciones, que son la medida de la espacial. La temporal no
            #: mueve nada: recorta capacidad y regeneración en el sitio.
            "crisis": {
                "temporal": self._en_crisis_temporal(),
                "espacial": self._en_crisis_espacial(),
                "ticks_temporal": self._ticks_crisis_temporal,
                "ticks_espacial": self._ticks_crisis_espacial,
                "migraciones": self.migraciones,
            },
            #: Información social (Deffner et al., 2020): copias de memoria ajena,
            #: cuántas eran fiables y con cuánta experiencia local contaba el
            #: demostrador. Las tasas separan los ticks con una migración reciente
            #: del resto, para comparar conducta y no volumen.
            "social": {
                **self.social.a_json(),
                "ticks_tras_migracion": ticks_tras,
                "tasa_fuera_migracion": (
                    round(copias_fuera / ticks_fuera, 4) if ticks_fuera else None
                ),
                "tasa_tras_migracion": (
                    round(self.social.tras_migracion / ticks_tras, 4) if ticks_tras else None
                ),
            },
            #: Reparto de riesgo (Winterhalder, 1986): la energía se mueve del
            #: excedente al hambre sin crear nada. Se publican transferencias,
            #: varianza del consumo neto, CV de la energía y muertes por
            #: inanición para comparar la misma partida con y sin mecanismo.
            "reparto": self._reparto_json(),
            #: Conformidad (Morgan, Suchow & Griffiths, 2022): la copia social,
            #: la experimentación individual y el cambio ambiental se publican
            #: por separado, no fundidas en un índice. `obsoletas` son las
            #: copias cuya memoria no era fiable; la comparación con la
            #: experimentación se deja medida, no impuesta: si la copia vieja
            #: supera a la prueba propia, ése es el resultado y se publica.
            "conformidad": {
                "copia_social": {
                    "eventos": self.social.copias,
                    "utiles": self.social.utiles,
                    "obsoletas": copias_obsoletas,
                },
                "experimentacion_individual": {
                    "intentos": self.intentos_divergentes,
                    "exploraciones": self.exploraciones,
                    "descubrimientos": self.combinaciones_logradas,
                    "total": experimentos,
                },
                "cambio_ambiental": {
                    "temporal": self._en_crisis_temporal(),
                    "espacial": self._en_crisis_espacial(),
                    "ticks_temporal": self._ticks_crisis_temporal,
                    "ticks_espacial": self._ticks_crisis_espacial,
                    "migraciones": self.migraciones,
                },
                "obsoletas_no_superan_experimentacion": (
                    None
                    if not self.social.copias and not experimentos
                    else copias_obsoletas <= experimentos
                ),
                #: Fuerza de la conformidad: qué mayoría había al copiar, no
                #: cuántas copias hubo. Un margen de 0 es un empate entre
                #: memorias y se publica tal cual; sin eventos, `None`.
                "fuerza_mayoria": self.social.a_json_fuerza(),
            },
            **self.grafo.a_json(),
            #: Novedad estructural (Lehman & Stanley, 2011): distancia Jaccard
            #: mínima del estado actual al archivo de formas ya vistas, si el
            #: último tick aportó estructura nueva y el tamaño del archivo. Un
            #: nodo redundante en una rama existente no mueve la huella; un
            #: clúster nuevo o una arista entre ramas sí. Sin archivo previo la
            #: distancia es `None`, no 0.0.
            "novedad": novedad.a_json(
                self.novedad,
                novedad.descriptor(self.grafo),
                ultima=self._ultima_novedad,
                aporta=self._ultimo_aporte,
            ),
            #: Trayectoria (Dolson et al., 2019): la serie temporal de novedad,
            #: complejidad y nichos ocupados, con la pendiente del acumulado de
            #: patrones no redundantes. `pendiente` en estructuras nuevas por
            #: 100 ticks: 0 significa que la cultura dejó de producir formas
            #: distintas; `None`, que la partida aún no tiene dos ventanas.
            "trayectoria": self.trayectoria.a_json(),
            #: Efecto conductual (Pugh, Soros & Stanley, 2016): el otro eje de la
            #: calidad-diversidad, publicado aparte de la novedad y sin índice
            #: que los funda. Utilidad media aplicada por nodo, portadores vivos
            #: y su energía; es asociación, no atribución (ver `atribucion`).
            "efecto": modulo_efecto.reporte(self.grafo, self.mundo, self._utilidad_media()),
            #: Era (RAMAS-EMERGENTES, F3): el resumen narrativo de lo que ya
            #: pasó y los clústeres de los que sale. Sin LLM, `texto` vacío.
            "era": {
                "texto": str(self._era.get("texto", "")),
                "tick": int(self._era.get("tick", 0)),
                "clusters": modulo_era.clusters(self.grafo),
            },
            #: Memoria recuperable: cuántos hitos hay indexados y cuántas
            #: consultas hizo el tick al construir contextos de LLM.
            "memoria": {
                "recuerdos": 0 if self.recuerdos is None else len(self.recuerdos),
                "recuperaciones": self._recuperaciones,
            },
            #: Protagonismo emergente (concepto §10b): quién ha ganado peso
            #: narrativo y cuántas veces ha pensado. Se publica siempre porque
            #: la saliencia no depende de que haya LLM; sin cola, `pensamientos`
            #: está vacío. Los `max_*` acotan el presupuesto de pensamiento.
            "saliencia": self._saliencia_json(),
            #: Diario (concepto §10): el hito se registra siempre; `narradas`
            #: cuenta las frases que puso el LLM y `dialogos` lo que dijo alguien.
            "diario": {
                **self.diario.a_json(),
                "ultimas": [entrada.a_json() for entrada in self.diario.ultimas(3)],
            },
            "config": self.config.a_json(),
        }
        if self.cola is not None:
            estadisticas = self.cola.estadisticas
            datos["llm"] = {
                "peticiones": estadisticas["enviadas"],
                "aplicadas": estadisticas["aplicadas"],
                "descartadas": estadisticas["descartadas"],
                "fallos": estadisticas["fallos"],
                "corregidas": estadisticas["corregidas"],
                "en_vuelo": estadisticas["en_vuelo"],
                "acciones": self._acciones_json(),
            }
        return datos

    def _acciones_json(self) -> dict[str, Any]:
        """Decisiones del LLM frente al instinto, en total y por tramo (MEDIR-LLM).

        El tramo es la ventana de `ticks_telemetria` (60 por defecto), la misma
        granularidad con la que se muestrea la partida. `pct_llm` es el
        porcentaje de acciones decididas por el LLM sobre las decididas en ese
        tramo. Los tramos sin acciones (tribu extinta) también aparecen, con
        total 0 y `pct_llm` 0.0, para que el eje temporal no tenga huecos.
        """
        tramos = (self.mundo.tick - 1) // self.config.ticks_telemetria + 1 if self.mundo.tick else 0
        por_tramo = []
        for tramo in range(tramos):
            llm, instinto = self._acciones_tramo.get(tramo, (0, 0))
            por_tramo.append(
                {
                    "tramo": tramo,
                    "llm": llm,
                    "instinto": instinto,
                    "pct_llm": _pct(llm, llm + instinto),
                }
            )
        return {
            "llm": self.acciones_llm,
            "instinto": self.acciones_instinto,
            "total": self.acciones_totales,
            "pct_llm": _pct(self.acciones_llm, self.acciones_totales),
            "por_tramo": por_tramo,
        }

    def _saliencia_json(self) -> dict[str, Any]:
        """Top-3 de peso narrativo y peticiones pensadas por individuo (§10b).

        `top` sale de los vivos con saliencia positiva, ordenado por valor y, a
        igualdad, por id. `pensamientos` acumula las peticiones aceptadas —vacío
        sin capa LLM— y los dos `max_*` son la cota observada del presupuesto:
        individuos que pensaron en un mismo tick y peticiones en vuelo (este
        último solo puede ser > 0 con la cola asíncrona; la síncrona resuelve
        dentro de `encolar`).
        """
        con_peso = sorted(
            (individuo for individuo in self.mundo.individuos if individuo.saliencia > 0.0),
            key=lambda individuo: (-individuo.saliencia, individuo.id),
        )
        return {
            "top": [(individuo.id, round(individuo.saliencia, 3)) for individuo in con_peso[:3]],
            "pensamientos": dict(sorted(self._pensamientos.items())),
            "max_pensando": self._max_pensando_visto,
            "max_en_vuelo": self._max_en_vuelo_visto,
        }

    def _parches(self) -> list[dict[str, Any]]:
        """Cada parche con su tipo, su abundancia y si está activo (da de comer)."""
        resumen = []
        for parche in self.mundo.parches:
            abundancia = recursos.abundancia(self.mundo, parche)
            resumen.append(
                {
                    "id": parche.id,
                    "tipo": parche.tipo.name.lower(),
                    "activo": abundancia >= self.config.umbral_agotamiento,
                    "abundancia": round(abundancia, 3),
                    "x": round(parche.x, 1),
                    "y": round(parche.y, 1),
                }
            )
        return resumen


def crear(
    seed: int,
    individuos: int = 12,
    config: SimConfig | None = None,
    cola: ColaLLM | None = None,
    db: Path | None = None,
) -> Simulacion:
    """Partida nueva. `seed` e `individuos` mandan sobre lo que diga `config`."""
    if config is None:
        config = SimConfig(seed=seed, individuos=individuos)
    else:
        config = replace(config, seed=seed, individuos=individuos)
    return Simulacion(modulo_mundo.crear(seed, individuos, config=config), config, cola, db)


def run(
    ticks: int,
    seed: int,
    headless: bool,
    individuos: int = 12,
    config: SimConfig | None = None,
    cola: ColaLLM | None = None,
    db: Path | None = None,
    resume: bool = False,
    pausa_s: float = 0.0,
) -> Simulacion:
    """Corre la partida `ticks` ticks (`0` = sin límite) y devuelve la simulación.

    En modo ventana el límite lo pone el usuario con ESC o cerrando la ventana;
    `ticks` sigue sirviendo como tope opcional. Si hay cola LLM, se cierra aquí:
    al volver no queda hilo vivo y `resumen()` publica `en_vuelo` a 0. Con `db`
    la partida se vuelca al cerrar (y cada `config.ticks_guardado` ticks). Con
    `resume` la partida se reanuda desde `db` (el tick guardado) y `ticks` se
    suman a los ya vividos; `seed`, `individuos` y `config` se ignoran porque
    salen de la base. `pausa_s` duerme ese tiempo entre ticks en headless: con
    `1/60` la ventana de 180 ticks dura 3 s, como en el juego, y las respuestas
    del modelo real llegan a tiempo (`0.0` = sin pausa, el comportamiento de
    siempre).
    """
    if resume:
        if db is None:
            raise ValueError("reanudar necesita una base de datos")
        simulacion = Simulacion.reanudar(db, config=config, cola=cola)
    else:
        simulacion = crear(seed, individuos, config, cola, db)
    try:
        if headless:
            for _ in range(ticks):
                simulacion.step()
                if pausa_s > 0:
                    time.sleep(pausa_s)
            return simulacion

        from tribal.ui import app  # import perezoso: Pygame no entra en el motor

        app.bucle(simulacion, ticks)
        return simulacion
    finally:
        if cola is not None:
            cola.cerrar()
        simulacion.cerrar()


def run_muestreado(
    ticks: int,
    seed: int,
    intervalo: int,
    individuos: int = 12,
    config: SimConfig | None = None,
    cola: ColaLLM | None = None,
) -> tuple[Simulacion, list[dict[str, Any]]]:
    """Corre la partida y toma una muestra cada `intervalo` ticks.

    El último tramo puede ser más corto si `ticks` no es múltiplo de
    `intervalo`; así la última muestra es siempre el estado final y coincide
    con el `resumen()` de la misma corrida. Si hay cola LLM, se cierra al
    terminar: `report telemetry` no deja hilo vivo.
    """
    if intervalo <= 0:
        raise ValueError("intervalo debe ser mayor que 0")
    simulacion = crear(seed, individuos, config, cola)
    muestras: list[dict[str, Any]] = []
    try:
        restantes = ticks
        while restantes > 0:
            paso = min(intervalo, restantes)
            for _ in range(paso):
                simulacion.step()
            restantes -= paso
            muestras.append(simulacion.muestra())
        return simulacion, muestras
    finally:
        if cola is not None:
            cola.cerrar()


def _tramo(individuo: Individuo) -> str:
    """Temperamento para telemetría (no decide nada del motor)."""
    return modulo_genoma.temperamento(individuo.genoma)


def _pct(parte: int, total: int) -> float:
    """Porcentaje redondeado a una décima; 0.0 si no hubo acciones (MEDIR-LLM)."""
    return round(100.0 * parte / total, 1) if total else 0.0


def _pares_posibles(nodos: int) -> int:
    """Parejas no ordenadas de una red de `nodos` individuos."""
    return nodos * (nodos - 1) // 2


def _heterogeneidad_parches(mundo: Mundo) -> float:
    """Coeficiente de variación de la abundancia de los parches (0 = homogéneo)."""
    abundancias = [recursos.abundancia(mundo, parche) for parche in mundo.parches]
    if len(abundancias) < 2:
        return 0.0
    media = sum(abundancias) / len(abundancias)
    if media <= 0.0:
        return 0.0
    varianza = sum((valor - media) ** 2 for valor in abundancias) / len(abundancias)
    return math.sqrt(varianza) / media


def _varianza_y_cv(valores: list[float]) -> tuple[float | None, float | None]:
    """Varianza poblacional y coeficiente de variación; `None` sin denominador.

    Con menos de dos observaciones no hay dispersión que medir y con media cero
    el CV no está definido: ambos casos salen `None`, que es «no disponible»,
    no un cero que parecería una medición (mismo criterio que `social`).
    """
    if len(valores) < 2:
        return None, None
    media = sum(valores) / len(valores)
    varianza = sum((valor - media) ** 2 for valor in valores) / len(valores)
    cv = math.sqrt(varianza) / abs(media) if media else None
    return round(varianza, 4), (round(cv, 4) if cv is not None else None)


def _hay_dilema(
    individuo: Individuo,
    mundo: Mundo,
    opciones: list[Accion] | None = None,
) -> bool:
    """True si el estado merece inferencia y deja al menos dos candidatas.

    El filtro de qué se ofrece vive en `tribal.llm.candidatas`; si el mundo no
    deja dos acciones viables, no se pide decisión: el instinto cubre el tick.
    `opciones` evita recalcular la lista cuando el llamante ya la tiene.
    """
    nec = individuo.necesidades
    if not (
        (necesidades.sed_critica(nec) and necesidades.energia_baja(nec))
        or necesidades.salud_critica(nec)
    ):
        return False
    if opciones is None:
        opciones = modulo_candidatas.candidatas(individuo, mundo)
    return len(opciones) >= 2


def _media_divergencia_inicial(mundo: Mundo) -> float:
    """Media del rasgo en los fundadores: línea base de S (medición, no conducta)."""
    if not mundo.individuos:
        return 0.0
    return sum(individuo.genoma.divergencia for individuo in mundo.individuos) / len(
        mundo.individuos
    )


def _longevidad(individuo: Individuo) -> int:
    """Ticks que vive: la base por el multiplicador heredado."""
    return int(LONGEVIDAD_TICKS * individuo.genoma.longevidad)


def _posicion_cria(mundo: Mundo, madre: Individuo) -> tuple[float, float]:
    """Al lado de la madre; si está rodeada de agua, en su misma casilla."""
    for dx, dy in ((0.6, 0.0), (-0.6, 0.0), (0.0, 0.6), (0.0, -0.6)):
        if mundo.pisable(madre.x + dx, madre.y + dy):
            return madre.x + dx, madre.y + dy
    return madre.x, madre.y


def _cerca_de_agua(individuo: Individuo, agua: set[tuple[int, int]]) -> bool:
    """True si hay un tile de agua a `RADIO_AGUA` tiles o menos."""
    tile_x = int(individuo.x)
    tile_y = int(individuo.y)
    return any(
        (x, y) in agua and math.hypot(x + 0.5 - individuo.x, y + 0.5 - individuo.y) <= RADIO_AGUA
        for x in range(tile_x - 2, tile_x + 3)
        for y in range(tile_y - 2, tile_y + 3)
    )
