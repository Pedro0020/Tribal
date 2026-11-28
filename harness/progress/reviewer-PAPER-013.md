# reviewer · PAPER-013

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-013 — ronda 2

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

Los dos bloqueantes de la ronda 1 están cerrados y comprobados con mutaciones
una a una sobre el árbol restaurado (hashes `tribal/sim.py
414d42d85aab2879`, `tribal/culture/trayectoria.py 101e7a3ab608ce22` después de
cada restauración). Los dos no bloqueantes también quedan cubiertos.

## Criterios

1. **Metadatos verificados en la copia — cumplido.** Releídos del PDF con
   `pypdf`: `Title: The MODES Toolbox: Measurements of Open-Ended Dynamics in
   Evolving Systems`, 25 páginas, y en la página 1 `Artificial Life 25: 50–73
   (2019) doi:10.1162/artl_a_00280` con Dolson, Vostinar, Wiser y Ofria.
   `manifest.json` apunta a `docs\papers\pdf\dolson-2019-modes.pdf`
   (`status=descargado`, cuatro `metadata_verificados=true`, motivo que nombra
   la copia equivocada) y `descartados/dolson-2019.pdf` sigue en su sitio.
2. **Trayectorias temporales — cumplido.** Partida real (42/12/crisis/1200):
   120 muestras ticks 10..1200 cada 10, tope 300, primera ventana 4.0/100
   (10–110), última 0.0/100 (1100–1200), `pendiente 0.0`, `cambio -4.0`,
   `veredicto estanca`, complejidad 3→9, nichos 0→3. La complejidad es la
   huella: el test nuevo la ata al motor y un nodo redundante agranda el grafo
   (3 nodos) sin subirla (2). FIFO y persistencia siguen verdes.
3. **Test de estancamiento — cumplido y muerde.** Las dos direcciones siguen
   fijadas (`tasa 90.0 → 0.0`, `pendiente 0.0`, `estanca`; y `100.0`,
   `pendiente > 0`, `crece`). Mutaciones de la ronda 2, cada una tumba **sólo**
   su test:
   - `complejidad=len(actual)` → `len(self.grafo.nodos)`:
     `test_la_complejidad_del_motor_es_la_huella_no_el_numero_de_nodos` FAILED
     (`assert 3 == 2`).
   - `contar(registrada)` → `contar(True)`:
     `test_el_acumulado_solo_cuenta_formas_nuevas` FAILED (estructuras 4 ≠ 1).
   - `datos.get("trayectoria")` → `datos["trayectoria"]`:
     `test_un_volcado_viejo_sin_trayectoria_reanuda_con_defecto` FAILED
     (`KeyError`).
   - Volver al contador viejo (`_ultimo_aporte is True`): cae el test del
     acumulado (la primera forma vuelve a perderse).
   Las mutaciones de la ronda 1 siguen mordiendo (contar, FIFO, nicho sin
   portador, veredicto `>= 0.0`, muestreo); algunas afectan a varios tests
   porque son guardias del núcleo, no del enganche — correcto.
4. **Descartar el PDF si no encaja — no aplica.** El veredicto es `encaja`; la
   copia mala se conserva con su motivo.
5. **Veredicto en `vault/` y manifiesto — cumplido.** La cifra es **7**, no 6:
   `len(s.novedad.descriptores) == 7` y `trayectoria.estructuras == 7`
   (coinciden). `serie[0] = [10, 0.0, 3, 0, 3]` y `serie[-1] = [1200, 0.0, 9, 3,
   7]`; README L851 y `vault/01_PROYECTO/veredicto-dolson-2019.md` L91 dicen 7.
   Ventanas y pendiente no cambiaron (la forma extra entra en el tick 1, antes
   de la primera muestra).
6. **`pytest` y `harness gate` — cumplido.** `harness gate` ejecutado en esta
   sesión, sin redirección: `success: true`, `ready: true`, `errors: 0`,
   `pytest: 657 passed in 488.17s (0:08:08)`. `pytest
   tests/test_paper_dolson_2019.py -q` → 12 passed; con `tests/test_cli_run.py`
   → 17 passed. `ruff check tribal/ tests/ agents/ tools/` → All checks passed;
   `ruff format --check tribal/ tests/` → 118 files already formatted;
   `mypy tribal/ tests/` → Success, 118 files. Determinismo: dos `report culture
   --json --ticks 300` con hash idéntico.

## Certeza

Certeza: 0.9

Confío porque la puerta se ejecutó de verdad sobre el árbol restaurado, los tres
bloqueantes tienen una mutación que los mata y sólo a su test, y el 7 cuadra con
el archivo de novedad y con los documentos. Bajaría si el test de complejidad
del motor se considerara insuficiente por llamar a `_medir_novedad` en vez de a
`step()`; cubre exactamente la línea mutada, pero no el paso completo.

## Bloqueantes

_(ninguno)_

## No bloqueante

- `test_la_complejidad_del_motor_es_la_huella_no_el_numero_de_nodos` llama a
  `_medir_novedad` y fija `mundo.tick` a mano: pincha la línea exacta que falló
  en la ronda 1, pero no recorre `step()`. Suficiente para el bloqueante; si se
  quiere blindar el paso completo, un test de 120 ticks que compare la última
  muestra con `len(descriptor(sim.grafo))` lo haría sin coste.
- `test_una_sola_muestra_no_da_tasa` ejercita la privada `_tasa`; es la única
  forma directa de cubrir el tramo de una muestra, aceptable.
- `estructuras` cuenta la reentrada de una huella que se cayó del archivo
  (TOPE 200 de `novedad`), límite ya documentado en PAPER-011; no aparece con
  las 7 formas de esta partida.
- `secrets scan` sigue marcando 13 fixtures preexistentes de `agents/tests/`;
  nada en el diff.
- `harness/progress/current.md` mantiene la bitácora «(pendiente)»; es del
  dueño `harness`.
