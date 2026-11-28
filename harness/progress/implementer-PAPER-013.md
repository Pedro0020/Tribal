# implementer · PAPER-013

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié (ronda 2)

- `tribal/sim.py` — el acumulado cuenta con el retorno de `novedad.registrar`, no con `_ultimo_aporte`: la primera forma (tick 1, novedad `None`) también suma. `_medir_trayectoria` recibe ese booleano.
- `tribal/culture/trayectoria.py` — docstring de `estructuras` y de `contar` corregidos: formas distintas registradas en el archivo, la primera incluida.
- `tests/test_paper_dolson_2019.py` — cinco tests nuevos/ampliados:
  - `test_la_complejidad_del_motor_es_la_huella_no_el_numero_de_nodos` (B1.1),
  - `test_el_acumulado_solo_cuenta_formas_nuevas` (B1.2 + B2),
  - `test_un_volcado_viejo_sin_trayectoria_reanuda_con_defecto` (B1.3),
  - `test_una_sola_muestra_no_da_tasa` (no bloqueante `_tasa`),
  - `test_la_complejidad_y_los_nichos_se_miden_sobre_lo_que_hay` ampliado con el filtro `activo` (nodo apagado no ocupa nicho).
- `README.md` y `vault/01_PROYECTO/veredicto-dolson-2019.md` — cifra corregida de 6 a **7** formas; el hallazgo (pendiente 0.0, cambio −4.0, complejidad 3→9) no cambia.

## Mutación → test que la mata

| Mutación | Test | Resultado con la mutación |
|---|---|---|
| `complejidad=len(actual)` → `len(self.grafo.nodos)` | `test_la_complejidad_del_motor_es_la_huella_no_el_numero_de_nodos` | `assert 3 == 2` → FAILED |
| `contar(registrada)` → `contar(True)` | `test_el_acumulado_solo_cuenta_formas_nuevas` | estructuras 4 ≠ 1 → FAILED |
| `datos.get("trayectoria")` → `datos["trayectoria"]` | `test_un_volcado_viejo_sin_trayectoria_reanuda_con_defecto` | `KeyError: 'trayectoria'` → FAILED |

Verificado aplicando cada mutación a mano, corriendo el test, y restaurando el fichero (la suite completa posterior vuelve a verde).

## Criterios de aceptación

1. **Metadatos verificados en la copia** — `test_los_metadatos_de_la_copia_coinciden_con_la_cita`: título, autores, año, revista y DOI leídos en `docs/papers/md/dolson-2019.md` (L1-65), manifest y vault.
2. **Trayectorias de novedad y complejidad** — `test_el_motor_guarda_la_trayectoria_y_la_publica`: 12 muestras (ticks 10..120), muestreo cada 10, persistencia y reanudación idénticas. Complejidad = tamaño de la huella, probado contra el número de nodos.
3. **Estancamiento vs crecimiento** — `test_un_sistema_estancado_tiene_pendiente_cero` (`0.0`, `estanca`) y `test_un_sistema_que_sigue_produciendo_tiene_pendiente_positiva` (`100.0`, `crece`).
4. **Copia mala sin borrar** — el test de metadatos comprueba que `descartados/dolson-2019.pdf` sigue existiendo y que el motivo lo nombra.
5. **Veredicto en vault y manifiesto** — `manifest.json` con `status: descargado`, `metadata_verificados` a `true` y veredicto `encaja`; `vault/01_PROYECTO/veredicto-dolson-2019.md`.
6. **`pytest -q` verde y `harness gate` success=true** — salidas abajo.

Números corregidos (semilla 42, 12 individuos, crisis, 1200 ticks): 33 nodos, 35 aristas, **7 formas** no redundantes (coincide con las 7 huellas del archivo), producidas en los primeros ~50 ticks; primera ventana (10–110) 4.0/100, última (1100–1200) 0.0 → `pendiente 0.0`, `cambio -4.0`, `veredicto estanca`; complejidad 3 → 9; potencial ecológico 0 → 3.

## Evidencia

```
$ uv run pytest -q
...
1313 passed, 15 skipped in 575.83s (0:09:35)
```

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/
118 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 118 source files
```

```
$ uv run python -m agents --json run harness gate
success True
message ENTORNO LISTO — se puede trabajar.
ok pytest - 657 passed in 491.97s (0:08:11)
```

Partida real tras el arreglo:

```
nodos 33   aristas 35
muestras 120   intervalo 10   tope 300   ventana 100
estructuras 7
primera (10-110):   4 estructuras -> 4.0 por 100 ticks
ultima (1100-1200): 0 estructuras -> 0.0 por 100 ticks
pendiente 0.0   cambio -4.0   veredicto estanca
complejidad 3 -> 9   potencial_ecologico 0 -> 3
serie[0]  [10, 0.0, 3, 0, 3]      serie[-1] [1200, 0.0, 9, 3, 7]
```

## Qué falta

- La pendiente y las ventanas no cambian respecto de la ronda 1: la forma extra se cuenta en el tick 1, antes de la primera muestra (tick 10), así que primera/última ventana y `cambio` son los mismos.
- La trayectoria sigue mirando solo la cola (300 muestras / ventana 100 ticks); el acumulado no se pierde.
- Sin `shadow runs` ni componentes comparables: la medida es forma del grafo y nichos ocupados, no apertura evolutiva del paper.
- Cierre, bump de versión y commit: del líder.
