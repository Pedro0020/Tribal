# explorer · UI-FOCO

- **Fecha:** 2026-12-21
- **Veredicto:** ok

## Respuesta

1. `app.bucle()` procesa `pygame.event.get()` una vez por frame (`tribal/ui/app.py:103-124`): QUIT → descarta todo lo que no sea KEYDOWN → ESCAPE → SPACE (pausa) → 1/2/3 (velocidad) → +/= → - (zoom) → F5 (guardar). No hay ningún `MOUSEBUTTONDOWN`, ni conversión de posición de ratón a celda. No existe `tile_de_pixel` ni helper equivalente en `tribal/`; la única relación pixel→tile es inversa de la práctica actual: `TILE_PX=16`, `ALTO_HUD=14`, y el frame se escala antes de blitear (`para_pantalla`), así que un `pos` de ratón está en coordenadas de pantalla y hay que deshacer `zoom`/`divisor` antes de dividir por 16 y restar 14 en y.
2. `dibujar_frame` se llama en `app.py:136-143` con `mundo`, `nodos`, `era`, `estado`, `direcciones`, `diario`; la firma está en `tribal/ui/render.py:370-377`. Después el frame pasa por `para_pantalla(frame, zoom, divisor)` y `pantalla.blit` (`app.py:144-145`).
3. No existe `IndividuoVista` ni `app.vistas` por individuo: `vistas` (`app.py:30-48`, inicializado en `:101`) es un dict `id → (x, y, rotación)` solo para el giro del sprite. Los datos del panel están en `Individuo` (`tribal/core/modelos.py:74-123`): `id`, `edad`, `necesidades.energia/sed`, `habilidades.conocidas`; el `rol` no es campo del modelo, se deriva con `render.personaje_para()` (`render.py:288-302`).
4. `tests/test_render.py` espía eventos con `_guion()` (`:441-452`, monkeypatch de `pygame.event.get` por frames) y `dibujar_frame` con spies en `:157-177` y `:544-556`; el driver dummy está en `:21-27`. Para un clic sintético basta `pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(px, py))` inyectado con `_guion`; hoy ningún test usa eventos de ratón.

## Dónde está

- Eventos y bucle: `tribal/ui/app.py:81-148` (get en `:104`, sin ratón entre `:105-124`).
- Escalado que afecta al `pos` del clic: `tribal/ui/app.py:51-70`, `:144`; divisor en `:86-89`.
- Constantes de conversión: `tribal/core/modelos.py:26` (`TILE_PX=16`), `tribal/ui/render.py:26` (`ALTO_HUD=14`), `:332-341` (`_posicion_sprite`, anclaje forward).
- Firma y cuerpo de `dibujar_frame`: `tribal/ui/render.py:370-401`; HUD: `:344-367`; crónica: `:253-285`, `:864`.
- Datos del individuo: `tribal/core/modelos.py:45-58` (necesidades), `:73-123` (Individuo); habilidades en `tribal/core/habilidades.py:42-63`; rol visual en `tribal/ui/render.py:288-302`.
- Tests: `tests/test_render.py:21-27`, `:134-154`, `:157-177`, `:441-452`, `:536-573`, `:600-628`. Criterios de la feature: `harness/featureslist.json:2154-2167`.

## Riesgos y sorpresas

- El spy de F5 (`tests/test_render.py:544-556`) declara los 6 parámetros actuales de `dibujar_frame` uno por uno: añadir un kwarg nuevo (p. ej. `seleccion`) lo rompe con `TypeError` si no se actualiza el test.
- No hay helper de conversión: implementar el clic exige decidir dónde vive la inversa del escalado (`zoom`/`divisor`), y eso hoy solo está en `app.py`; el `pos` del evento NO son coordenadas del tilemap.
- `vistas` no se poda y es estado de vista; la selección debe ser un estado paralelo, sin tocar `mundo`, `resumen()` ni el determinismo (criterio 4 de UI-FOCO).
- Seis campos (id, edad, energía, sed, rol, habilidades) en 5 líneas como máximo: hay que agruparlos; el rol debe salir de `personaje_para`, no de un campo inexistente.
- Criterio «clic en vacío deselecciona»: con sprites de 24 px que desbordan el tile (`render.py:332-341`), «tile con individuo» debe definirse por coordenada de celda, no por rectángulo de sprite.

## Sin verificar

- No comprobé ejecución de tests ni branch/wip con cambios sin commitear; el informe refleja solo el árbol leído ahora.
- No verifiqué el significado de `pos` con `SDL_VIDEODRIVER=dummy` más allá de la semántica estándar de pygame (coordenadas de la ventana ya escalada); tampoco si el marco de selección debe dibujarse en `render.py` o superponerse en `app.py`.
- No busqué en histórico de git/vault una definición previa de `IndividuoVista`: en el árbol actual no aparece en `.py` ni en `.md`.
