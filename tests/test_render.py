"""Render sin ventana: driver dummy, Surface del tamaño del mundo y PNG de humo."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import pygame
import pytest

from tribal.core.modelos import TipoTile

if TYPE_CHECKING:
    from tribal.core.modelos import Individuo, Mundo
    from tribal.culture.diario import Entrada
    from tribal.sim import Simulacion


@pytest.fixture
def pygame_dummy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fija el driver dummy y reinicia el display solo para este test."""
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame.display.quit()
    pygame.display.init()


def _limpiar_render(render: object) -> None:
    for nombre in (
        "_tile",
        "_tile_vecino",
        "_arbol",
        "_acacia",
        "_acacias",
        "_hierba_tile",
        "_con_sombra",
        "_punto_parche",
        "_tile_camino",
        "_campamento_de",
        "_prop_escena",
        "_prop_escena_procedural",
        "_sprite",
        "_sprite_cria",
        "_sprite_depredador",
        "_marcador_bayas",
        "_marcador_caza",
        "_capa_estatica",
    ):
        # Un test puede haber sustituido la función cacheada por un espía.
        limpiar = getattr(getattr(render, nombre), "cache_clear", None)
        if limpiar is not None:
            limpiar()


def _colores(superficie: pygame.Surface) -> set[tuple[int, ...]]:
    return {
        superficie.get_at((x, y))[:3]
        for x in range(superficie.get_width())
        for y in range(superficie.get_height())
        if superficie.get_at((x, y))[3] > 0
    }


def _paleta() -> dict[str, tuple[int, int, int]]:
    """Los 20 colores de `docs/art/palette.json`, por nombre."""
    import json

    ruta = Path(__file__).resolve().parents[1] / "docs" / "art" / "palette.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return {
        entrada["name"]: (
            int(entrada["hex"][1:3], 16),
            int(entrada["hex"][3:5], 16),
            int(entrada["hex"][5:7], 16),
        )
        for entrada in datos["colors"]
    }


def _fuera_de_paleta(
    superficie: pygame.Surface, permitidos: set[tuple[int, int, int]]
) -> set[tuple[int, int, int]]:
    datos = pygame.image.tobytes(superficie, "RGBA")
    fuera: set[tuple[int, int, int]] = set()
    for i in range(0, len(datos), 4):
        if datos[i + 3] == 0:
            continue
        color = (datos[i], datos[i + 1], datos[i + 2])
        if color not in permitidos:
            fuera.add(color)
    return fuera


@pytest.fixture(autouse=True)
def _caches_de_arte_limpias() -> Iterator[None]:
    """El kit se cachea: cada test empieza y acaba sin nada cargado."""
    from tribal.ui import assets, render

    assets.limpiar_cache()
    _limpiar_render(render)
    yield
    assets.limpiar_cache()
    _limpiar_render(render)


def test_dibujar_frame_devuelve_surface_con_varios_colores(
    pygame_dummy: None, tmp_path: Path
) -> None:
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import render

    simulacion = Simulacion(modulo_mundo.crear(seed=1, individuos=10))
    for _ in range(120):
        simulacion.step()

    superficie = render.dibujar_frame(simulacion.mundo)

    assert isinstance(superficie, pygame.Surface)
    assert superficie.get_size() == render.tamano_ventana(simulacion.mundo)
    colores = {
        superficie.get_at((x, y))[:3]
        for x in range(0, superficie.get_width(), 3)
        for y in range(0, superficie.get_height(), 3)
    }
    assert len(colores) >= 4

    destino = tmp_path / "fase0.png"
    pygame.image.save(superficie, str(destino))
    assert destino.stat().st_size > 0


@pytest.mark.parametrize(
    "evento",
    [
        pygame.event.Event(pygame.QUIT),
        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
    ],
)
def test_bucle_sale_con_la_x_o_con_escape(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch, evento: pygame.event.Event
) -> None:
    """La X (QUIT) y ESC cierran el bucle antes de simular un tick."""
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import app

    simulacion = Simulacion(modulo_mundo.crear(seed=1, individuos=4))
    monkeypatch.setattr(pygame.event, "get", lambda: [evento])

    app.bucle(simulacion, ticks_max=5)

    assert simulacion.mundo.tick == 0


def test_bucle_pinta_un_frame_por_tick(pygame_dummy: None, monkeypatch: pytest.MonkeyPatch) -> None:
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import app, render

    simulacion = Simulacion(modulo_mundo.crear(seed=1, individuos=8))
    pintados: list[pygame.Surface] = []
    dibujar_frame = render.dibujar_frame

    def espia(mundo: modulo_mundo.Mundo, **_datos: object) -> pygame.Surface:
        superficie = dibujar_frame(mundo)
        pintados.append(superficie)
        return superficie

    monkeypatch.setattr(render, "dibujar_frame", espia)

    app.bucle(simulacion, ticks_max=5)

    assert simulacion.mundo.tick == 5
    assert pintados
    assert pintados[-1].get_size() == render.tamano_ventana(simulacion.mundo)
    colores = {
        pintados[-1].get_at((x, y))[:3]
        for x in range(0, pintados[-1].get_width(), 4)
        for y in range(0, pintados[-1].get_height(), 4)
    }
    assert len(colores) >= 4


def test_usa_el_kit_y_dibuja_al_tamano_nuevo(pygame_dummy: None) -> None:
    """Con `docs/art` presente, tiles a 16 px y personajes a 24 px desde el kit."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TipoTile
    from tribal.ui import assets, render

    assert assets.tile("hierba") is not None
    assert render._tile(TipoTile.HIERBA, 0) is assets.tile("hierba")
    assert render._sprite("cazador") is assets.personaje("cazador", 0)
    assert render._tile(TipoTile.HIERBA, 0).get_size() == (render.TILE_PX, render.TILE_PX)
    assert render._sprite("cazador").get_size() == (render.LADO_SPRITE, render.LADO_SPRITE)

    mundo = modulo_mundo.crear(seed=1, individuos=4)
    # 60×34 tiles de 16 px + 14 de HUD + 60 de crónica + 14 de ayuda.
    assert render.tamano_ventana(mundo) == (960, 632)
    assert render.dibujar_frame(mundo).get_size() == (960, 632)


def test_sin_kit_cae_al_procedural_sin_reventar(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Sin `docs/art`, cada pieza vuelve al dibujo procedural de siempre."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TipoTile
    from tribal.ui import assets, render

    monkeypatch.setattr(assets, "KIT", tmp_path / "sin-arte")
    assets.limpiar_cache()
    _limpiar_render(render)

    assert assets.tile("hierba") is None
    tile = render._tile(TipoTile.AGUA, 0)
    assert tile.get_size() == (render.TILE_PX, render.TILE_PX)
    assert tile.get_at((0, 0))[:3] == render._AGUA[0]
    vecino = render._tile_vecino(TipoTile.HIERBA, "agua-hierba", 0)
    assert vecino.get_size() == (render.TILE_PX, render.TILE_PX)

    assert render._TUNICA["f"] in _colores(render._sprite("recolectora"))

    mundo = modulo_mundo.crear(seed=1, individuos=4)
    assert render.dibujar_frame(mundo).get_size() == render.tamano_ventana(mundo)


def test_mascara_wang_elige_el_tile_por_los_vecinos(pygame_dummy: None) -> None:
    """Cuatro vecindades conocidas → cuatro celdas distintas de la rejilla 4×4."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TipoTile
    from tribal.ui import assets, render

    # Máscara: bit0 = SE, bit1 = SO, bit2 = NE, bit3 = NO; esquina = los dos lados.
    assert render._mascara(False, False, False, False) == 0
    assert render._mascara(True, False, True, False) == 4  # solo NE
    assert render._mascara(True, True, True, False) == 5  # NE + SE
    assert render._mascara(True, True, True, True) == 15
    # El índice es la celda real del JSON (`wang_N` → `bounding_box`).
    assert [assets._TILE_WANG[i] for i in (0, 4, 5, 15)] == [(2, 1), (2, 0), (3, 2), (0, 3)]
    assert assets.tile_wang("agua-hierba", 15) is not None
    assert assets.tile_wang("agua-hierba", 0) is not None

    mundo = modulo_mundo.crear(seed=1, individuos=0)
    # Columna central de agua; el resto, hierba.
    mundo.tiles = [
        [TipoTile.HIERBA, TipoTile.AGUA, TipoTile.HIERBA],
        [TipoTile.HIERBA, TipoTile.AGUA, TipoTile.HIERBA],
        [TipoTile.HIERBA, TipoTile.AGUA, TipoTile.HIERBA],
    ]
    assert render._wang(mundo, 1, 1, TipoTile.AGUA) == ("agua-hierba", 0)
    assert render._wang(mundo, 0, 1, TipoTile.HIERBA) == ("agua-hierba", 10)
    assert render._wang(mundo, 2, 0, TipoTile.HIERBA) == ("agua-hierba", 5)


def test_bosque_dibuja_acacia_determinista_y_cae_al_arbol(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El bosque lleva árboles sin azar; sin `acacia.png` usa el procedural."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TipoTile
    from tribal.ui import assets, render

    mundo = modulo_mundo.crear(seed=1, individuos=0)
    mundo.tiles = [[TipoTile.BOSQUE] * 6 for _ in range(6)]
    mundo.recursos = []
    mundo.parches = []

    primera = pygame.image.tobytes(render.dibujar_frame(mundo), "RGBA")
    segunda = pygame.image.tobytes(render.dibujar_frame(mundo), "RGBA")
    assert primera == segunda

    monkeypatch.setattr(assets, "prop", lambda nombre: None)
    _limpiar_render(render)
    assert render._TRONCO in _colores(render._arbol())
    assert render.dibujar_frame(mundo).get_size() == render.tamano_ventana(mundo)
    # Devuelve `prop` antes del teardown, que limpia las cachés del kit.
    monkeypatch.undo()


def test_mapeo_de_personaje_es_determinista() -> None:
    """Edad, genoma, habilidad de lenguaje y sexo deciden el rol."""
    from tribal.core.genoma import Genoma
    from tribal.core.habilidades import Habilidades
    from tribal.core.modelos import Individuo, Necesidades
    from tribal.ui import render

    def uno(
        sexo: str = "m",
        edad: int = 0,
        ensenar: bool = False,
        velocidad: float = 1.0,
        divergencia: float = 0.5,
    ) -> Individuo:
        individuo = Individuo(
            id=1,
            sexo=sexo,  # type: ignore[arg-type]
            genoma=Genoma(velocidad=velocidad, divergencia=divergencia),
            necesidades=Necesidades(),
            x=0.0,
            y=0.0,
            edad=edad,
        )
        if ensenar:
            individuo.habilidades = Habilidades({"ensenar"})
        return individuo

    assert render.personaje_para(uno("m")) == "cazador"
    assert render.personaje_para(uno("f")) == "recolectora"
    assert render.personaje_para(uno("f", ensenar=True)) == "chaman"
    assert render.personaje_para(uno("m", edad=render.EDAD_ANCIANO)) == "anciano"
    assert render.personaje_para(uno("m", velocidad=2.0)) == "cazador"

    # Mismo sexo y edad: el genoma divergente es chamán, el neutro no.
    assert render.personaje_para(uno("f", divergencia=0.9)) == "chaman"
    assert render.personaje_para(uno("m", divergencia=0.9)) == "chaman"
    assert render.personaje_para(uno("f", divergencia=0.9)) != render.personaje_para(uno("f"))
    assert render.personaje_para(uno("m", divergencia=0.9)) != render.personaje_para(uno("m"))
    # La edad manda sobre el genoma.
    assert render.personaje_para(uno("m", edad=render.EDAD_ANCIANO, divergencia=0.9)) == "anciano"

    sujeto = uno("f")
    assert render.personaje_para(sujeto) == render.personaje_para(sujeto)


def test_hud_cuenta_nodos_era_y_pinta_la_ayuda(pygame_dummy: None) -> None:
    """El HUD publica lo que el proyecto mide y la tecla para salir."""
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=1, individuos=4)
    mundo.tick = 7
    mundo.estacion = "otono"

    texto = render.texto_hud(mundo, nodos=3, era="la tribu aprendio el fuego")

    for clave in ("tick 7", "pob 4", "energia", "sed", "est otono", "nodos 3"):
        assert clave in texto
    assert "era la tribu aprendio el fuego" in texto
    assert render.AYUDA_TECLAS == (
        "ESPACIO pausa  1/2/3 velocidad  +/- zoom  F5 guardar  ESC salir"
    )

    superficie = render.dibujar_frame(mundo, nodos=3, era="la tribu aprendio el fuego")
    # La ayuda va en su propia línea, abajo: la franja oscura está pintada.
    assert superficie.get_at((0, superficie.get_height() - 2))[:3] == render.COLOR_HUD


def test_hud_sin_era_ni_individuos_no_muestra_none(pygame_dummy: None) -> None:
    """Sin datos culturales ni población el HUD dice `—`/`n/a`, nunca `None` ni `era`."""
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=1, individuos=0)
    mundo.estacion = None

    texto = render.texto_hud(mundo)

    assert "None" not in texto
    assert "energia n/a" in texto and "sed n/a" in texto
    assert "nodos —" in texto and "era" not in texto
    assert render.dibujar_frame(mundo).get_size() == render.tamano_ventana(mundo)


def test_hud_omite_era_vacia_y_muestra_la_llena() -> None:
    """Con `era` vacía o `None` no sale el campo; con texto sí aparece."""
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=1, individuos=4)
    mundo.estacion = None
    for vacia in (None, ""):
        texto = render.texto_hud(mundo, nodos=3, era=vacia)
        assert "era" not in texto
        assert "—  era" not in texto
    llena = render.texto_hud(mundo, nodos=3, era="la tribu aprendio el fuego")
    assert "era la tribu aprendio el fuego" in llena


def test_hud_muestra_estacion_solo_cuando_esta_activa() -> None:
    """La estación es un campo vivo: sin estación no sale `est `."""
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=1, individuos=4)
    mundo.estacion = None
    assert "est " not in render.texto_hud(mundo)
    mundo.estacion = "otono"
    assert "est otono" in render.texto_hud(mundo)


def test_banda_de_ayuda_queda_fuera_del_mapa(pygame_dummy: None) -> None:
    """La ayuda vive en su banda inferior y no tapa ningún píxel del mapa."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TILE_PX
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=8)
    mapa = pygame.Rect(0, render.ALTO_HUD, mundo.ancho * TILE_PX, mundo.alto * TILE_PX)
    banda = render.banda_ayuda(mundo)
    assert banda.top >= render.ALTO_HUD + mundo.alto * TILE_PX
    assert not banda.colliderect(mapa)
    assert banda.left >= 0 and banda.right <= render.tamano_ventana(mundo)[0]
    assert banda.bottom <= render.tamano_ventana(mundo)[1]

    frame = render.dibujar_frame(mundo, nodos=3, era="la tribu aprendio el fuego")
    assert frame.get_size() == render.tamano_ventana(mundo)
    ultima = frame.subsurface(pygame.Rect(0, mapa.bottom - TILE_PX, mapa.width, TILE_PX))
    datos = pygame.image.tobytes(ultima, "RGB")
    fondo = bytes(render.COLOR_HUD)
    assert not any(datos[i : i + 3] == fondo for i in range(0, len(datos), 3))
    assert frame.get_at((banda.x + 1, banda.y + 1))[:3] == render.COLOR_HUD


def test_hud_no_cambia_el_resumen(pygame_dummy: None) -> None:
    """Pintar el HUD solo lee: `resumen()` queda byte-idéntico."""
    import json

    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import render

    simulacion = Simulacion(modulo_mundo.crear(seed=1, individuos=6))
    for _ in range(30):
        simulacion.step()
    antes = json.dumps(simulacion.resumen(), sort_keys=True)

    render.dibujar_frame(
        simulacion.mundo,
        nodos=simulacion.grafo.contar()["activos"],
        era=simulacion.era_texto,
    )

    assert json.dumps(simulacion.resumen(), sort_keys=True) == antes


# -- controles de la ventana: teclas simuladas -------------------------------


def _tecla(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def _guion(monkeypatch: pytest.MonkeyPatch, frames: list[list[pygame.event.Event]]) -> None:
    """`pygame.event.get()` devuelve el guion frame a frame; vacío al agotarse."""
    pendiente = list(frames)

    def get() -> list[pygame.event.Event]:
        return pendiente.pop(0) if pendiente else []

    monkeypatch.setattr(pygame.event, "get", get)


def _nueva(individuos: int = 4, db: Path | None = None) -> Simulacion:
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion

    return Simulacion(modulo_mundo.crear(seed=1, individuos=individuos), db=db)


def test_espacio_pausa_y_reanuda_sin_avanzar_ticks(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tribal.ui import app

    simulacion = _nueva()
    _guion(
        monkeypatch,
        [[_tecla(pygame.K_SPACE)], [], [], [_tecla(pygame.K_SPACE)], [_tecla(pygame.K_ESCAPE)]],
    )

    app.bucle(simulacion, ticks_max=99)

    # Cuatro frames en pausa no avanzan nada; al reanudar, solo el de la tecla.
    assert simulacion.mundo.tick == 1


def test_teclas_de_velocidad_cambian_los_steps_por_frame(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tribal.ui import app

    simulacion = _nueva()
    _guion(
        monkeypatch,
        [
            [_tecla(pygame.K_3)],
            [],
            [_tecla(pygame.K_2)],
            [],
            [_tecla(pygame.K_ESCAPE)],
        ],
    )

    app.bucle(simulacion, ticks_max=99)

    # 5 (3x) + 5 + 2 (2x) + 2 = 14 ticks; 1x habría dado 4.
    assert simulacion.mundo.tick == 14


def test_zoom_escala_la_surface_y_no_toca_el_mundo(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    from tribal.ui import app, render

    con_zoom = _nueva()
    _guion(
        monkeypatch,
        [
            [_tecla(pygame.K_PLUS)],
            [_tecla(pygame.K_PLUS)],
            [_tecla(pygame.K_MINUS)],
            [_tecla(pygame.K_ESCAPE)],
        ],
    )
    app.bucle(con_zoom, ticks_max=99)

    _guion(monkeypatch, [])
    sin_zoom = _nueva()
    app.bucle(sin_zoom, ticks_max=3)

    assert json.dumps(con_zoom.resumen(), sort_keys=True) == json.dumps(
        sin_zoom.resumen(), sort_keys=True
    )

    frame = render.dibujar_frame(con_zoom.mundo)
    antes = pygame.image.tobytes(frame, "RGBA")
    ampliada = app.para_pantalla(frame, 3, 1)
    assert ampliada.get_size() == (frame.get_width() * 3, frame.get_height() * 3)
    assert pygame.image.tobytes(frame, "RGBA") == antes


def test_f5_guarda_con_db_y_avisa_sin_db(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from tribal.ui import app, render

    estados: list[str] = []
    dibujar = render.dibujar_frame

    def espia(
        mundo: Mundo,
        nodos: int | None = None,
        era: str | None = None,
        estado: str | None = None,
        direcciones: dict[int, int] | None = None,
        diario: Sequence[Entrada] | None = None,
    ) -> pygame.Surface:
        if estado:
            estados.append(estado)
        return dibujar(
            mundo, nodos=nodos, era=era, estado=estado, direcciones=direcciones, diario=diario
        )

    monkeypatch.setattr(render, "dibujar_frame", espia)

    db = tmp_path / "partida.db"
    con_db = _nueva(db=db)
    _guion(monkeypatch, [[_tecla(pygame.K_F5)], [_tecla(pygame.K_ESCAPE)]])
    app.bucle(con_db, ticks_max=99)
    con_db.cerrar()
    assert db.is_file()
    assert any("guardado" in estado for estado in estados)

    # Sin `--db` no revienta y lo dice en pantalla.
    estados.clear()
    sin_db = _nueva()
    _guion(monkeypatch, [[_tecla(pygame.K_F5)], [_tecla(pygame.K_ESCAPE)]])
    app.bucle(sin_db, ticks_max=99)
    assert any("sin --db" in estado for estado in estados)


def test_esc_y_la_x_cierran(pygame_dummy: None, monkeypatch: pytest.MonkeyPatch) -> None:
    from tribal.ui import app

    _guion(monkeypatch, [[pygame.event.Event(pygame.QUIT)]])
    por_la_x = _nueva()
    app.bucle(por_la_x, ticks_max=99)
    assert por_la_x.mundo.tick == 0

    _guion(monkeypatch, [[_tecla(pygame.K_ESCAPE)]])
    por_esc = _nueva()
    app.bucle(por_esc, ticks_max=99)
    assert por_esc.mundo.tick == 0


def test_la_ventana_no_excede_la_pantalla() -> None:
    from tribal.ui.app import escala_que_cabe

    assert escala_que_cabe((960, 558), (1920, 1080)) == 1
    assert escala_que_cabe((960, 558), (960, 558)) == 1
    assert escala_que_cabe((960, 558), (800, 600)) == 2
    assert escala_que_cabe((960, 558), (480, 279)) == 2
    assert escala_que_cabe((960, 558), (0, 0)) == 1


def test_el_bucle_pasa_el_frame_por_para_pantalla(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El frame dibujado sale por `para_pantalla`, ya con el divisor de pantalla."""
    from types import SimpleNamespace

    from tribal.ui import app, render

    # Pantalla menor que el mundo: el divisor tiene que ser 2.
    monkeypatch.setattr(
        pygame.display,
        "Info",
        lambda: SimpleNamespace(current_w=800, current_h=600),
    )
    llamadas: list[tuple[tuple[int, int], tuple[int, int], int, int]] = []
    original = app.para_pantalla

    def espia(frame: pygame.Surface, zoom: int, divisor: int) -> pygame.Surface:
        salida = original(frame, zoom, divisor)
        llamadas.append((frame.get_size(), salida.get_size(), zoom, divisor))
        return salida

    monkeypatch.setattr(app, "para_pantalla", espia)
    _guion(monkeypatch, [])

    simulacion = _nueva()
    app.bucle(simulacion, ticks_max=2)

    assert llamadas, "el bucle pintó sin pasar el frame por para_pantalla"
    tamano = render.tamano_ventana(simulacion.mundo)
    frame, pintado, zoom, divisor = llamadas[-1]
    assert divisor == app.escala_que_cabe(tamano, (800, 600)) == 2
    assert zoom == 1
    assert frame == tamano
    assert pintado == (tamano[0] // 2, tamano[1] // 2)


# -- UI-FRAME: la capa de terreno se cachea --------------------------------


def test_dibujar_frame_cabe_en_el_presupuesto_de_60fps(pygame_dummy: None) -> None:
    """Criterio 1: 200 frames con 73 individuos, 3 ms de media como máximo."""
    import time

    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=73)
    assert len(mundo.individuos) == 73
    render.dibujar_frame(mundo)  # calienta la capa estática y las cachés de arte

    inicio = time.perf_counter()
    for _ in range(200):
        render.dibujar_frame(mundo)
    milisegundos = (time.perf_counter() - inicio) / 200 * 1000

    assert milisegundos <= 3.0, f"dibujar_frame tarda {milisegundos:.2f} ms; el tope es 3 ms"


def test_la_capa_estatica_no_redibuja_los_tiles_por_frame(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Criterio 3: los blits de tiles salen una vez, no una vez por frame."""
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=73)
    total_tiles = sum(len(fila) for fila in mundo.tiles)
    pasadas: list[int] = []
    original = render._pintar_tiles

    def espia(lienzo: pygame.Surface, tiles: Sequence[Sequence[TipoTile]]) -> None:
        pasadas.append(len(tiles) * len(tiles[0]))
        original(lienzo, tiles)

    monkeypatch.setattr(render, "_pintar_tiles", espia)

    for _ in range(5):
        render.dibujar_frame(mundo)

    # Cinco frames comparten la capa: 2.040 blits de tiles, no 10.200.
    assert pasadas == [total_tiles]


def test_la_capa_estatica_es_por_contenido_no_por_identidad(pygame_dummy: None) -> None:
    """Dos mundos con distinto mapa no comparten capa; dos iguales sí.

    Si la clave fuera `id(mundo)`, el gemelo de la misma semilla sería un fallo
    de caché (y un mundo nuevo podría heredar el terreno de uno muerto).
    """
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    primero = modulo_mundo.crear(seed=1, individuos=0)
    segundo = modulo_mundo.crear(seed=2, individuos=0)

    frame_primero = pygame.image.tobytes(render.dibujar_frame(primero), "RGBA")
    fallos_primero = render._capa_estatica.cache_info().misses
    frame_segundo = pygame.image.tobytes(render.dibujar_frame(segundo), "RGBA")
    fallos_segundo = render._capa_estatica.cache_info().misses

    assert frame_primero != frame_segundo  # el terreno de B no es el de A
    assert fallos_segundo == fallos_primero + 1  # contenido distinto, capa nueva

    gemelo = modulo_mundo.crear(seed=1, individuos=0)
    render.dibujar_frame(gemelo)
    assert render._capa_estatica.cache_info().misses == fallos_segundo  # mismo mapa, cache hit


def test_la_capa_estatica_se_repinta_si_cambia_la_estacion(pygame_dummy: None) -> None:
    """El tinte es estado del mundo y entra en la clave; los parches ya no.

    Árboles y parches se dibujan por frame ordenados por `y`: agotar un parche
    cambia la imagen (prop → punto gris) sin repintar el terreno cacheado.
    """
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TipoRecurso
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=0)
    mundo.estacion = None
    sin_tinte = pygame.image.tobytes(render.dibujar_frame(mundo), "RGBA")
    fallos = render._capa_estatica.cache_info().misses

    mundo.estacion = "invierno"
    con_tinte = pygame.image.tobytes(render.dibujar_frame(mundo), "RGBA")
    assert con_tinte != sin_tinte
    assert render._capa_estatica.cache_info().misses == fallos + 1

    parche = next(parche for parche in mundo.parches if parche.tipo != TipoRecurso.AGUA)
    for recurso in mundo.recursos:
        if recurso.id in parche.fuentes:
            recurso.cantidad = 0
    agotado = pygame.image.tobytes(render.dibujar_frame(mundo), "RGBA")
    assert agotado != con_tinte
    assert render._capa_estatica.cache_info().misses == fallos + 1


def test_un_step_mas_un_frame_caben_en_el_presupuesto_de_60fps(pygame_dummy: None) -> None:
    """Criterio 4: a 1x con 73 vivos, step + dibujar_frame <= 16,67 ms de media.

    Mide 3 lotes de 100 iteraciones y se queda con el **mejor** (mínimo): el
    mínimo descarta las interferencias puntuales de otros procesos, mientras
    que la media de los 3 sigue expuesta a que toda la máquina esté saturada.
    En vacío en esta máquina da ~10,6 ms (step ~9,5 ms + frame ~1,5 ms); el
    líder midió ~6,8 ms en la suya. El presupuesto del motor a 5x vive en
    MOTOR-RENDIMIENTO.
    """
    import time

    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import render

    simulacion = Simulacion(modulo_mundo.crear(seed=7, individuos=73))
    assert len(simulacion.mundo.individuos) == 73
    simulacion.step()
    render.dibujar_frame(simulacion.mundo)  # calienta la capa estática y las cachés

    lotes: list[float] = []
    for _ in range(3):
        inicio = time.perf_counter()
        for _ in range(100):
            simulacion.step()
            render.dibujar_frame(simulacion.mundo)
        lotes.append((time.perf_counter() - inicio) / 100 * 1000)
    milisegundos = min(lotes)

    assert milisegundos <= 16.67, (
        f"1x con {len(simulacion.mundo.individuos)} vivos tarda {milisegundos:.2f} ms"
    )


# -- UI-LEGIBILIDAD: personajes a 24 px, anclados por los pies y con 8 giros ---


def test_personaje_mide_24_px_y_se_ancla_por_los_pies(pygame_dummy: None) -> None:
    """Criterio 1: sprite de 24 px y borde inferior en el borde inferior del tile."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TILE_PX
    from tribal.ui import assets, render

    adulto = render._sprite("cazador")
    assert adulto.get_size() == (assets.LADO_SPRITE, assets.LADO_SPRITE) == (24, 24)
    # La caja de píxeles opacos llega al borde inferior del lienzo: los pies
    # pisan el fondo del tile, no flotan en su centro.
    assert adulto.get_bounding_rect().bottom == 24

    mundo = modulo_mundo.crear(seed=7, individuos=1)
    bicho = mundo.individuos[0]
    x, y = render._posicion_sprite(bicho)
    assert y + render.LADO_SPRITE == render.ALTO_HUD + int(bicho.y * TILE_PX) + TILE_PX
    assert x == int(bicho.x * TILE_PX) - (render.LADO_SPRITE - TILE_PX) // 2
    assert render.dibujar_frame(mundo).get_size() == render.tamano_ventana(mundo)


def test_cria_y_adulto_comparten_el_anclaje_de_24_px(pygame_dummy: None) -> None:
    """Criterio 4: no se mezclan escalas; la cría procedural va anclada igual."""
    from tribal.ui import assets, render

    for sexo in ("m", "f"):
        cria = render._sprite_cria(sexo)
        assert cria.get_size() == (assets.LADO_SPRITE, assets.LADO_SPRITE)
        assert cria.get_bounding_rect().bottom == 24
    assert render._sprite("anciano").get_bounding_rect().bottom == 24


def test_direccion_este_usa_la_celda_este_del_kit_y_mide_24(
    pygame_dummy: None,
) -> None:
    """Criterio 6: moverse al este elige la rotación 2 y el sprite mide 24 px."""
    from tribal.ui import assets, render

    assert render.direccion(1.0, 0.0) == 2  # este
    assert render.direccion(0.0, 0.0) is None  # sin desplazamiento no hay giro
    assert [render.direccion(*paso) for paso in ((0, 1), (1, 1), (1, 0), (1, -1))] == [
        0,
        1,
        2,
        3,
    ]
    assert [render.direccion(*paso) for paso in ((0, -1), (-1, -1), (-1, 0), (-1, 1))] == [
        4,
        5,
        6,
        7,
    ]

    este = render._sprite("cazador", 2)
    assert este is assets.personaje("cazador", 2)
    assert este.get_size() == (assets.LADO_SPRITE, assets.LADO_SPRITE)
    sur = render._sprite("cazador", 0)
    assert pygame.image.tobytes(este, "RGBA") != pygame.image.tobytes(sur, "RGBA")


def test_dibujar_frame_pinta_el_giro_que_le_pasan(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Criterio 2: el giro de `direcciones` llega al sprite, no se queda en el argumento.

    Mutación que caza: pasar `direcciones=None` dentro de `dibujar_frame` deja
    los 29 tests en verde si falta este.
    """
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=3)
    bicho = mundo.individuos[0]
    rol = render.personaje_para(bicho)
    pedidas: list[tuple[str, int]] = []
    original = render._sprite

    def espia(nombre: str, rotacion: int = 0) -> pygame.Surface:
        pedidas.append((nombre, rotacion))
        return original(nombre, rotacion)

    monkeypatch.setattr(render, "_sprite", espia)
    render.dibujar_frame(mundo, direcciones={bicho.id: 2})

    assert (rol, 2) in pedidas, f"el sprite de {bicho.id} no pidió la rotación este: {pedidas}"
    assert pedidas.count((rol, 2)) == 1


def test_el_bucle_pasa_las_direcciones_a_dibujar_frame(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Criterio 2: `app.bucle` entrega a `dibujar_frame` una rotación por individuo vivo.

    Mutación que caza: quitar `direcciones=` de la llamada en `bucle` dejaba la
    suite entera en verde antes de este test.
    """
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import app, render

    _guion(monkeypatch, [])
    simulacion = Simulacion(modulo_mundo.crear(seed=7, individuos=8))
    recibidas: list[dict[int, int] | None] = []
    original = render.dibujar_frame

    def espia(
        mundo: Mundo,
        nodos: int | None = None,
        era: str | None = None,
        estado: str | None = None,
        direcciones: dict[int, int] | None = None,
        diario: Sequence[Entrada] | None = None,
    ) -> pygame.Surface:
        recibidas.append(direcciones)
        return original(
            mundo, nodos=nodos, era=era, estado=estado, direcciones=direcciones, diario=diario
        )

    monkeypatch.setattr(render, "dibujar_frame", espia)
    app.bucle(simulacion, ticks_max=5)

    assert recibidas, "el bucle no dibujó"
    assert all(isinstance(giros, dict) for giros in recibidas)
    vivos = {individuo.id for individuo in simulacion.mundo.individuos}
    assert recibidas[-1] is not None and set(recibidas[-1]) == vivos
    # Con 5 ticks ya hubo movimiento: algún giro distinto de sur (0).
    assert any(giro != 0 for giro in recibidas[-1].values()), recibidas


def test_parado_conserva_la_ultima_direccion(pygame_dummy: None) -> None:
    """Criterio 3: la app recuerda el giro y no lo borra cuando el individuo para."""
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import app

    mundo = modulo_mundo.crear(seed=7, individuos=1)
    bicho = mundo.individuos[0]
    vistas: dict[int, tuple[float, float, int]] = {}

    # Primer frame, sin memoria: mira al sur.
    assert app.direcciones(mundo, vistas)[bicho.id] == 0

    bicho.x += 1.0  # se mueve al este
    assert app.direcciones(mundo, vistas)[bicho.id] == 2
    # Se para: misma posición en el frame siguiente, conserva el este.
    assert app.direcciones(mundo, vistas)[bicho.id] == 2
    # Y si ahora sube mientras avanza, gira al noreste.
    bicho.x += 1.0
    bicho.y -= 1.0
    assert app.direcciones(mundo, vistas)[bicho.id] == 3


def test_la_direccion_es_de_la_vista_y_no_cambia_la_partida(pygame_dummy: None) -> None:
    """Criterio 5: ni el individuo ni el JSON de la partida llevan la dirección."""
    import dataclasses
    import json

    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import Individuo
    from tribal.sim import Simulacion
    from tribal.ui import app, render

    campos = {campo.name for campo in dataclasses.fields(Individuo)}
    assert not campos & {"direccion", "rotacion", "giro", "mirando"}

    con_vista = Simulacion(modulo_mundo.crear(seed=7, individuos=8))
    sin_vista = Simulacion(modulo_mundo.crear(seed=7, individuos=8))
    vistas: dict[int, tuple[float, float, int]] = {}
    for _ in range(40):
        con_vista.step()
        sin_vista.step()
        rotaciones = app.direcciones(con_vista.mundo, vistas)
        render.dibujar_frame(con_vista.mundo, direcciones=rotaciones)

    assert json.dumps(con_vista.resumen(), sort_keys=True) == json.dumps(
        sin_vista.resumen(), sort_keys=True
    )


# -- ART-DIRECCION: textura de hierba, paleta cerrada, sombras y profundidad ---


def test_histograma_del_frame_baja_el_color_dominante(pygame_dummy: None) -> None:
    """Criterio 1: el color más frecuente del frame (muestreo 1/4, seed 7) <= 55 %."""
    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=73)
    frame = render.dibujar_frame(mundo)
    conteo: Counter[tuple[int, int, int]] = Counter()
    for x in range(0, frame.get_width(), 4):
        for y in range(0, frame.get_height(), 4):
            pixel = frame.get_at((x, y))
            if pixel[3] > 0:
                conteo[(pixel[0], pixel[1], pixel[2])] += 1
    total = sum(conteo.values())
    dominante, veces = conteo.most_common(1)[0]
    assert veces / total <= 0.55, (
        f"{dominante} ocupa {veces / total:.1%} del frame; el tope es 55 %"
    )


def test_hierba_usa_los_tres_verdes_repartidos_por_hash(pygame_dummy: None) -> None:
    """Criterio 2: la hierba pura usa los 3 verdes, repartidos por hash de (x, y)."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TILE_PX, TipoTile
    from tribal.ui import render

    paleta = _paleta()
    verdes = {paleta["grass-dark"], paleta["grass-light"], paleta["leaf"]}
    mundo = modulo_mundo.crear(seed=1, individuos=0)
    tiles = [[TipoTile.HIERBA] * mundo.ancho for _ in range(mundo.alto)]
    lienzo = pygame.Surface((mundo.ancho * TILE_PX, mundo.alto * TILE_PX))
    render._pintar_tiles(lienzo, tiles)

    datos = pygame.image.tobytes(lienzo, "RGBA")
    conteo = Counter((datos[i], datos[i + 1], datos[i + 2]) for i in range(0, len(datos), 4))
    total = sum(conteo.values())
    assert set(conteo) == verdes
    for verde in verdes:
        cuota = conteo[verde] / total
        assert cuota >= 0.08, f"{verde} solo ocupa el {cuota:.1%} de la hierba"
    assert max(conteo.values()) / total <= 0.60, "un verde se come la hierba"

    # Ningún nivel es un tile plano: el dithering es grano dentro de los 16 px.
    for variante in range(render._NIVELES_HIERBA * 2):
        assert len(_colores(render._hierba_tile(variante))) == 2

    # Determinista: mismo mapa, mismos bytes.
    otro = pygame.Surface((mundo.ancho * TILE_PX, mundo.alto * TILE_PX))
    render._pintar_tiles(otro, tiles)
    assert pygame.image.tobytes(otro, "RGBA") == datos

    # El hash se usa de verdad: no todas las celdas eligen la misma variante.
    variantes = {
        render._variante_hierba(x, y) for x in range(mundo.ancho) for y in range(mundo.alto)
    }
    assert len(variantes) >= 6


def test_todo_pixel_opaco_de_terreno_props_y_personajes_es_de_la_paleta(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Criterio 3: terreno, props, marcadores y personajes solo usan palette.json."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TipoTile
    from tribal.ui import assets, render

    paleta = set(_paleta().values())
    permitidos = paleta | {render.COLOR_HUD, render.COLOR_TEXTO}
    for estacion in (None, "otono", "invierno"):
        mundo = modulo_mundo.crear(seed=7, individuos=73)
        mundo.estacion = estacion
        frame = render.dibujar_frame(mundo)
        fuera = _fuera_de_paleta(frame, permitidos)
        assert not fuera, f"colores fuera de paleta (estacion={estacion}): {sorted(fuera)}"

    # Sin kit, todo lo procedural de respaldo también sale de la paleta.
    monkeypatch.setattr(assets, "KIT", tmp_path / "sin-arte")
    assets.limpiar_cache()
    _limpiar_render(render)
    procedurales = (
        render._tile(TipoTile.HIERBA, 0),
        render._tile(TipoTile.AGUA, 0),
        render._tile(TipoTile.BOSQUE, 0),
        render._arbol(),
        render._sprite("cazador"),
        render._sprite("recolectora"),
        render._sprite("anciano"),
        render._sprite("chaman"),
        render._sprite_cria("m"),
        render._sprite_cria("f"),
        render._sprite_depredador(),
        render._marcador_bayas(),
        render._marcador_caza(),
    )
    for superficie in procedurales:
        assert _colores(superficie) <= paleta


def test_cada_personaje_y_prop_proyecta_sombra_1px_abajo_derecha(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Criterio 4a: personaje, acacia y prop llevan sombra a (+1, +1)."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TipoRecurso, TipoTile
    from tribal.ui import assets, render

    def _pixel_sombra(
        frame: pygame.Surface, sprite: pygame.Surface, pos: tuple[int, int]
    ) -> tuple[int, int]:
        """Primer píxel opaco del sprite con el (+1, +1) transparente."""
        for sy in range(sprite.get_height() - 1):
            for sx in range(sprite.get_width() - 1):
                if sprite.get_at((sx, sy))[3] > 0 and sprite.get_at((sx + 1, sy + 1))[3] == 0:
                    assert frame.get_at((pos[0] + sx + 1, pos[1] + sy + 1))[:3] == (render._SOMBRA)
                    return (pos[0] + sx + 1, pos[1] + sy + 1)
        raise AssertionError("el sprite no tiene un borde con hueco abajo-derecha")

    # Personaje sobre hierba lisa, sin árboles ni parches.
    mundo = modulo_mundo.crear(seed=1, individuos=1)
    mundo.tiles = [[TipoTile.HIERBA] * 6 for _ in range(6)]
    mundo.recursos = []
    mundo.parches = []
    mundo.depredadores = []
    bicho = mundo.individuos[0]
    bicho.x, bicho.y = 2.0, 2.0
    sprite = (
        render._sprite_cria(bicho.sexo)
        if bicho.edad < bicho.madurez
        else render._sprite(render.personaje_para(bicho), 0)
    )
    _pixel_sombra(render.dibujar_frame(mundo), sprite, render._posicion_sprite(bicho))

    # Acacia procedural (sin kit) en un bosque de una sola celda.
    monkeypatch.setattr(assets, "prop", lambda nombre: None)
    _limpiar_render(render)
    mundo.tiles = [[TipoTile.HIERBA] * 6 for _ in range(6)]
    mundo.tiles[1][1] = TipoTile.BOSQUE  # (1*31 + 1*17) % 3 == 0
    mundo.individuos = []
    arbol = render._arbol()
    pos_arbol = (
        1 * render.TILE_PX + (render.TILE_PX - arbol.get_width()) // 2,
        render.ALTO_HUD + 1 * render.TILE_PX + (render.TILE_PX - arbol.get_height()) // 2,
    )
    _pixel_sombra(render.dibujar_frame(mundo), arbol, pos_arbol)
    monkeypatch.undo()

    # Prop de parche (bayas) en una celda aislada.
    assets.limpiar_cache()
    _limpiar_render(render)
    mundo = modulo_mundo.crear(seed=1, individuos=0)
    mundo.tiles = [[TipoTile.HIERBA] * 6 for _ in range(6)]
    mundo.recursos = []
    mundo.parches = []
    mundo.depredadores = []
    from tribal.core.modelos import Parche, Recurso

    mundo.parches = [Parche(id=1, tipo=TipoRecurso.BAYAS, x=2.0, y=2.0, radio=1.0, fuentes=[1])]
    mundo.recursos = [
        Recurso(
            id=1,
            tipo=TipoRecurso.BAYAS,
            x=5,
            y=5,
            cantidad=5,
            capacidad=10,
            regeneracion=1,
            alcance=1.0,
        )
    ]
    prop = assets.prop("bayas")
    assert prop is not None
    pos_prop = (
        2 * render.TILE_PX + (render.TILE_PX - prop.get_width()) // 2,
        render.ALTO_HUD + 2 * render.TILE_PX + (render.TILE_PX - prop.get_height()) // 2,
    )
    _pixel_sombra(render.dibujar_frame(mundo), prop, pos_prop)


def test_lo_de_abajo_tapa_a_lo_de_arriba(pygame_dummy: None) -> None:
    """Criterio 4b: se dibuja ordenado por la y de la base, no por tipo."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.genoma import Genoma
    from tribal.core.habilidades import Habilidades
    from tribal.core.modelos import TipoTile
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=2)
    mundo.tiles = [[TipoTile.HIERBA] * 6 for _ in range(6)]
    mundo.recursos = []
    mundo.parches = []
    mundo.depredadores = []
    # El de arriba es el segundo de la lista: sin `sorted` se dibuja después y
    # taparía al de abajo, así que el test cae si no se ordena por y.
    abajo, arriba = mundo.individuos[0], mundo.individuos[1]
    arriba.sexo = "m"
    abajo.sexo = "f"
    for individuo in (arriba, abajo):
        individuo.edad = 1
        individuo.madurez = 1
        individuo.genoma = Genoma(velocidad=1.0, divergencia=0.5)
        individuo.habilidades = Habilidades()
    arriba.x = abajo.x = 2.0
    arriba.y = 1.0
    abajo.y = 1.5

    def sprite_de(individuo: Individuo) -> pygame.Surface:
        if individuo.edad < individuo.madurez:
            return render._sprite_cria(individuo.sexo)
        return render._sprite(render.personaje_para(individuo), 0)

    s_arriba, s_abajo = sprite_de(arriba), sprite_de(abajo)
    p_arriba, p_abajo = render._posicion_sprite(arriba), render._posicion_sprite(abajo)
    frame = render.dibujar_frame(mundo)

    solapes: list[tuple[int, int, tuple[int, int, int]]] = []
    for sy in range(s_abajo.get_height()):
        for sx in range(s_abajo.get_width()):
            color_abajo = s_abajo.get_at((sx, sy))
            if color_abajo[3] == 0:
                continue
            fx, fy = p_abajo[0] + sx, p_abajo[1] + sy
            ax, ay = fx - p_arriba[0], fy - p_arriba[1]
            if not (0 <= ax < s_arriba.get_width() and 0 <= ay < s_arriba.get_height()):
                continue
            color_arriba = s_arriba.get_at((ax, ay))
            if color_arriba[3] == 0 or color_arriba[:3] == color_abajo[:3]:
                continue
            solapes.append((fx, fy, (color_abajo[0], color_abajo[1], color_abajo[2])))
    assert solapes, "los dos sprites no se solapan con colores distintos"
    fx, fy, esperado = solapes[0]
    assert frame.get_at((fx, fy))[:3] == esperado, "lo de arriba tapó a lo de abajo"


def test_prop_y_personaje_se_ordenan_por_la_base_en_ambos_sentidos(
    pygame_dummy: None,
) -> None:
    """Criterio 4c: props y actores se mezclan por y, no unos siempre debajo."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.genoma import Genoma
    from tribal.core.habilidades import Habilidades
    from tribal.core.modelos import Parche, Recurso, TipoRecurso, TipoTile
    from tribal.ui import assets, render

    mundo = modulo_mundo.crear(seed=1, individuos=1)
    mundo.tiles = [[TipoTile.HIERBA] * 6 for _ in range(6)]
    mundo.depredadores = []
    mundo.parches = [Parche(id=1, tipo=TipoRecurso.BAYAS, x=2.0, y=2.5, radio=1.0, fuentes=[1])]
    mundo.recursos = [
        Recurso(
            id=1,
            tipo=TipoRecurso.BAYAS,
            x=5,
            y=5,
            cantidad=5,
            capacidad=10,
            regeneracion=1,
            alcance=1.0,
        )
    ]
    bicho = mundo.individuos[0]
    bicho.sexo = "m"
    bicho.edad = 1
    bicho.madurez = 1
    bicho.genoma = Genoma(velocidad=1.0, divergencia=0.5)
    bicho.habilidades = Habilidades()
    bicho.x = 2.0
    bicho.y = 2.0
    prop = assets.prop("bayas")
    assert prop is not None
    sprite = render._sprite(render.personaje_para(bicho), 0)

    def comprobar(prop_y: float, bicho_y: float, gana: str) -> None:
        mundo.parches[0].y = prop_y
        bicho.y = bicho_y
        pos_prop = (
            int(2.0 * render.TILE_PX) + (render.TILE_PX - prop.get_width()) // 2,
            render.ALTO_HUD
            + int(prop_y * render.TILE_PX)
            + (render.TILE_PX - prop.get_height()) // 2,
        )
        pos_bicho = render._posicion_sprite(bicho)
        base_prop = pos_prop[1] + prop.get_height()
        base_bicho = pos_bicho[1] + sprite.get_height()
        assert (base_prop > base_bicho) == (gana == "prop"), "el caso no es el pedido"
        frame = render.dibujar_frame(mundo)
        for py in range(prop.get_height()):
            for px in range(prop.get_width()):
                color_prop = prop.get_at((px, py))
                if color_prop[3] == 0:
                    continue
                fx, fy = pos_prop[0] + px, pos_prop[1] + py
                bx, by = fx - pos_bicho[0], fy - pos_bicho[1]
                if not (0 <= bx < sprite.get_width() and 0 <= by < sprite.get_height()):
                    continue
                color_bicho = sprite.get_at((bx, by))
                if color_bicho[3] == 0 or color_bicho[:3] == color_prop[:3]:
                    continue
                ganador = color_prop if gana == "prop" else color_bicho
                esperado = (ganador[0], ganador[1], ganador[2])
                assert frame.get_at((fx, fy))[:3] == esperado, (
                    f"base prop={base_prop} vs bicho={base_bicho}: ganó el que no debía"
                )
                return
        raise AssertionError("no hay solape opaco con colores distintos")

    # Prop más abajo (base_y 70) tapa al personaje (base_y 62).
    comprobar(prop_y=2.5, bicho_y=2.0, gana="prop")
    # Personaje más abajo (base_y 62) tapa al prop (base_y 54).
    comprobar(prop_y=1.5, bicho_y=2.0, gana="bicho")


def test_hash_de_la_hierba_tiene_valores_dorados(pygame_dummy: None) -> None:
    """El hash es entero y determinista, no `hash(str(...))` ni `random`.

    Valores fijados con el `_hash_entero` propio; si alguien lo cambia por un
    hash salteado por proceso (PYTHONHASHSEED) o por azar, estos fallan.
    """
    from tribal.ui import render

    dorados = (
        ((0, 0), 0.28662546730754557, 1),
        ((7, 3), 0.21479865745021748, 0),
        ((19, 11), 0.36845018362706955, 2),
        ((41, 27), 0.031750078217746246, 0),
        ((59, 33), 0.7431896556038757, 12),
    )
    for (x, y), ruido, variante in dorados:
        assert render._valor_noise(x, y) == pytest.approx(ruido, abs=1e-12), (x, y)
        assert render._variante_hierba(x, y) == variante, (x, y)


# -- UI-CRONICA: el diario en pantalla ---------------------------------------


def _entradas(*datos: tuple[int, str, str]) -> list[Entrada]:
    from tribal.culture.diario import Entrada

    return [Entrada(tick=tick, tipo=tipo, texto=texto) for tick, tipo, texto in datos]


def test_cronica_visible_muestra_tick_y_tipo_y_caduca_a_los_180_ticks() -> None:
    """3 entradas nuevas → 3 líneas con tick y tipo; cada una vive 180 ticks."""
    from tribal.ui import render

    entradas = _entradas(
        (10, "primer_fuego", "primer fuego"),
        (11, "primera_caza_grupo", ""),
        (12, "primera_tradicion", "la tribu recuerda"),
    )

    visibles = render.cronica_visible(entradas, 12)
    assert len(visibles) == 3
    assert visibles[0].startswith("tick 10  primer_fuego")
    assert visibles[1] == "tick 11  primera_caza_grupo"
    assert visibles[2].startswith("tick 12  primera_tradicion")

    # A edad 179 sigue; a edad 180 desaparece. Cada una con su propio tick.
    assert len(render.cronica_visible(entradas, 189)) == 3  # tick 10 → edad 179
    assert [linea.split()[1] for linea in render.cronica_visible(entradas, 190)] == ["11", "12"]
    assert [linea.split()[1] for linea in render.cronica_visible(entradas, 191)] == ["12"]
    assert render.cronica_visible(entradas, 192) == []

    # No muta la lista de entradas.
    assert [entrada.tick for entrada in entradas] == [10, 11, 12]


def test_cronica_visible_pone_en_cola_las_sobrantes() -> None:
    """7 activas → 5 líneas (las más antiguas); las otras 2 esperan su turno."""
    from tribal.ui import render

    assert render.LINEAS_CRONICA == 5
    entradas = _entradas(*[(tick, "dialogo", f"frase {tick}") for tick in range(7)])

    visibles = render.cronica_visible(entradas, 10)
    assert len(visibles) == 5
    assert [linea.split()[1] for linea in visibles] == ["0", "1", "2", "3", "4"]

    # A tick 180 caduca la de tick 0: entra la de tick 5; la de 6 sigue esperando.
    visibles = render.cronica_visible(entradas, 180)
    assert [linea.split()[1] for linea in visibles] == ["1", "2", "3", "4", "5"]
    # A tick 181 caduca la de tick 1: entra la última.
    visibles = render.cronica_visible(entradas, 181)
    assert [linea.split()[1] for linea in visibles] == ["2", "3", "4", "5", "6"]


def test_cronica_visible_no_pierde_las_entradas_de_seed_7() -> None:
    """Las entradas de los primeros 18 ticks aparecen todas, sin perder ninguna."""
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import render

    simulacion = Simulacion(modulo_mundo.crear(seed=7, individuos=8))
    for _ in range(18):
        simulacion.step()
    entradas = simulacion.diario.entradas
    assert entradas

    vistas: set[str] = set()
    for tick in range(0, 19):
        vistas.update(render.cronica_visible(entradas, tick))
    for entrada in entradas:
        prefijo = f"tick {entrada.tick}  {entrada.tipo}"
        assert any(linea.startswith(prefijo) for linea in vistas), prefijo


def test_cronica_visible_recorta_el_texto_largo() -> None:
    """El texto se recorta a un ancho razonable sin perder tick ni tipo."""
    from tribal.ui import render

    largo = "a" * 200
    entradas = _entradas((3, "dialogo", largo))
    linea = render.cronica_visible(entradas, 3)[0]
    assert linea.startswith("tick 3  dialogo  ")
    assert len(linea) <= len("tick 3  dialogo  ") + 90


def test_banda_de_cronica_no_tapa_el_mapa_ni_el_hud(pygame_dummy: None) -> None:
    """La crónica vive entre el mapa y la ayuda; el mapa no cambia por pintarla."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TILE_PX
    from tribal.ui import render

    mundo = modulo_mundo.crear(seed=7, individuos=8)
    mundo.tick = 30
    mapa = pygame.Rect(0, render.ALTO_HUD, mundo.ancho * TILE_PX, mundo.alto * TILE_PX)
    hud = pygame.Rect(0, 0, mundo.ancho * TILE_PX, render.ALTO_HUD)
    banda = render.banda_cronica(mundo)
    ayuda = render.banda_ayuda(mundo)

    assert render.ALTO_CRONICA == render.LINEAS_CRONICA * render.ALTO_LINEA == 60
    assert banda.top >= render.ALTO_HUD + mundo.alto * TILE_PX
    assert not banda.colliderect(mapa) and not banda.colliderect(hud)
    assert ayuda.top == banda.bottom
    assert banda.bottom <= render.tamano_ventana(mundo)[1]

    diario = _entradas((29, "primer_fuego", "el fuego nace"))
    sin = render.dibujar_frame(mundo)
    con = render.dibujar_frame(mundo, diario=diario)
    assert sin.get_size() == con.get_size() == render.tamano_ventana(mundo)

    area_sin = pygame.image.tobytes(sin.subsurface(mapa), "RGBA")
    area_con = pygame.image.tobytes(con.subsurface(mapa), "RGBA")
    assert area_sin == area_con

    franja_con = pygame.image.tobytes(con.subsurface(banda), "RGBA")
    franja_sin = pygame.image.tobytes(sin.subsurface(banda), "RGBA")
    assert franja_con != franja_sin


def test_cronica_envuelve_el_texto_vacio_con_tick_y_tipo() -> None:
    """Sin narración (`--llm off`) la línea sigue llevando tick y tipo."""
    from tribal.ui import render

    entradas = _entradas((0, "muerte_ancestro", ""))
    assert render.cronica_visible(entradas, 0) == ["tick 0  muerte_ancestro"]


def test_cronica_no_cambia_el_resumen(pygame_dummy: None) -> None:
    """Dibujar la crónica solo lee: `resumen()` queda byte-idéntico."""
    import json

    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import render

    simulacion = Simulacion(modulo_mundo.crear(seed=7, individuos=8))
    for _ in range(18):
        simulacion.step()
    assert simulacion.diario.entradas
    antes = json.dumps(simulacion.resumen(), sort_keys=True)

    render.dibujar_frame(simulacion.mundo, diario=simulacion.diario.entradas)

    assert json.dumps(simulacion.resumen(), sort_keys=True) == antes


def test_el_bucle_pasa_el_diario_a_dibujar_frame(
    pygame_dummy: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Criterio 1: `app.bucle` entrega las entradas del diario a `dibujar_frame`."""
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import app, render

    _guion(monkeypatch, [])
    simulacion = Simulacion(modulo_mundo.crear(seed=7, individuos=8))
    recibidos: list[Sequence[Entrada] | None] = []
    original = render.dibujar_frame

    def espia(
        mundo: Mundo,
        nodos: int | None = None,
        era: str | None = None,
        estado: str | None = None,
        direcciones: dict[int, int] | None = None,
        diario: Sequence[Entrada] | None = None,
    ) -> pygame.Surface:
        recibidos.append(diario)
        return original(
            mundo, nodos=nodos, era=era, estado=estado, direcciones=direcciones, diario=diario
        )

    monkeypatch.setattr(render, "dibujar_frame", espia)
    app.bucle(simulacion, ticks_max=20)

    assert recibidos and recibidos[-1] is not None
    assert len(recibidos[-1]) == len(simulacion.diario.entradas)
    assert recibidos[-1]


# -- UI-ESCENA: campamento y caminos solo visuales ---------------------------


def test_los_cuatro_props_aparecen_en_600_ticks(pygame_dummy: None) -> None:
    """Criterio 1: tipi, campfire, cueva y silex se ven en seed 7 tras 600 ticks."""
    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import assets, render

    simulacion = Simulacion(modulo_mundo.crear(seed=7, individuos=12))
    for _ in range(600):
        simulacion.step()

    props = render.campamento(simulacion.mundo)
    assert {prop.nombre for prop in props} >= {"tipi", "campfire", "cueva", "silex"}

    frame = render.dibujar_frame(simulacion.mundo)
    for prop in props:
        sprite = assets.prop(prop.nombre)
        assert sprite is not None
        pos = render._posicion_prop(sprite, prop.x, prop.y)
        colores_sprite = {
            sprite.get_at((px, py))[:3]
            for py in range(sprite.get_height())
            for px in range(sprite.get_width())
            if sprite.get_at((px, py))[3] > 0
        }
        colores_frame = {
            frame.get_at((pos[0] + px, pos[1] + py))[:3]
            for py in range(sprite.get_height())
            for px in range(sprite.get_width())
        }
        assert colores_sprite & colores_frame, f"{prop.nombre} no aparece en el frame"


def test_campamento_es_determinista_por_seed(pygame_dummy: None) -> None:
    """Criterio 3: mismo seed → mismo campamento, aunque cambie PYTHONHASHSEED."""
    import json
    import os
    import subprocess
    import sys

    from tribal.core import mundo as modulo_mundo
    from tribal.ui import render

    primero = render.campamento(modulo_mundo.crear(seed=7, individuos=12))
    gemelo = render.campamento(modulo_mundo.crear(seed=7, individuos=12))
    otro = render.campamento(modulo_mundo.crear(seed=8, individuos=12))
    assert primero == gemelo
    assert primero != otro

    codigo = (
        "import json; from tribal.core import mundo; from tribal.ui import render; "
        "print(json.dumps([list(p) for p in render.campamento("
        "mundo.crear(seed=7, individuos=12))]))"
    )
    esperado = json.dumps([list(prop) for prop in primero])
    for semilla_hash in ("1", "12345"):
        entorno = dict(os.environ, PYTHONHASHSEED=semilla_hash)
        salida = (
            subprocess.check_output([sys.executable, "-c", codigo], env=entorno, text=True)
            .strip()
            .splitlines()[-1]
        )
        assert salida == esperado


def test_dibujar_frame_no_cambia_el_resumen_ni_el_mapa(pygame_dummy: None) -> None:
    """Criterios 3 y 4: JSON byte-idéntico, TipoTile y pisable intactos."""
    import json

    from tribal.core import mundo as modulo_mundo
    from tribal.sim import Simulacion
    from tribal.ui import render

    simulacion = Simulacion(modulo_mundo.crear(seed=7, individuos=12))
    for _ in range(600):
        simulacion.step()
    mundo = simulacion.mundo

    antes = json.dumps(simulacion.resumen(), sort_keys=True)
    claves = set(simulacion.resumen())
    tiles = [fila[:] for fila in mundo.tiles]
    tipos = set(TipoTile)
    pisables = tuple(mundo.pisable(x, y) for y in range(mundo.alto) for x in range(mundo.ancho))

    for _ in range(3):
        render.dibujar_frame(mundo, diario=simulacion.diario.entradas)

    assert json.dumps(simulacion.resumen(), sort_keys=True) == antes
    assert set(simulacion.resumen()) == claves
    assert mundo.tiles == tiles
    assert set(TipoTile) == tipos
    assert (
        tuple(mundo.pisable(x, y) for y in range(mundo.alto) for x in range(mundo.ancho))
        == pisables
    )


def test_los_caminos_son_tierra_en_el_frame_sin_tocar_los_tiles(pygame_dummy: None) -> None:
    """Criterio 2: el sendero sale del tileset de tierra; el mapa sigue igual."""
    from tribal.core import mundo as modulo_mundo
    from tribal.core.modelos import TILE_PX
    from tribal.ui import assets, render

    mundo = modulo_mundo.crear(seed=7, individuos=0)
    props = render.campamento(mundo)
    caminos = render._caminos(mundo, props)
    assert caminos

    tiles = [fila[:] for fila in mundo.tiles]
    frame = render.dibujar_frame(mundo)
    tierra = assets.tile("tierra")
    assert tierra is not None
    color_tierra = tierra.get_at((0, 0))[:3]
    for x, y in caminos:
        assert 0 <= x < mundo.ancho and 0 <= y < mundo.alto
        assert mundo.tiles[y][x] == tiles[y][x]
        assert mundo.pisable(x, y)
        esquinas = (
            (x * TILE_PX + 1, render.ALTO_HUD + y * TILE_PX + 1),
            (x * TILE_PX + TILE_PX - 2, render.ALTO_HUD + y * TILE_PX + TILE_PX - 2),
        )
        assert any(frame.get_at(pixel)[:3] == color_tierra for pixel in esquinas)
