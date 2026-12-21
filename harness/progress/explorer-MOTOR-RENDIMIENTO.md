# explorer · MOTOR-RENDIMIENTO

- **Fecha:** 2026-12-21
- **Veredicto:** ok

# explorer MOTOR-RENDIMIENTO — 2026-12-21 — veredicto: ok

## Respuesta
`step()` está en `tribal/sim.py:383`; por tick: tick/estación → decaimiento saliencia/prestigio → crisis y regeneración → migración → utilidades/beneficios → depredador, muertes y red → decisiones y crías → social, tradiciones y métricas. Línea base real sin perfilador: **5,03 ms/tick** (seed 7, 40 fundadores → 74 vivos en tick 1800, media de 200 ticks); el objetivo es 2,9 ms, falta ~42 %. Con 73 fundadores en tick 0: 9,28 ms; tras 1800 ticks ese mundo tiene **122 vivos**, no 73 — el enunciado de la feature no fija cómo se obtiene esa población. cProfile (mismo mundo de 74 vivos, 200 ticks): 14,41 ms/tick con perfilador; 1.736.243 llamadas a `distancia` y 1.756.346 a `math.hypot`. El 60 % de `distancia` viene de tres sitios que recalculan las mismas parejas: `_medir_red`, `_saciar_social` y `acciones.vecino`. Los tests byte a byte son `tests/test_semillas.py:33`, `tests/test_final.py:37` y `tests/test_save.py:48`; verifiqué los dos primeros grupos con `uv run pytest tests/test_semillas.py tests/test_save.py -q` → **19 passed in 27.29s**. Prohibido cambiar orden de iteración o consumo de `mundo.azar`: el JSON se rompe sin que ningún test deje de pasar «porque sí».

## Dónde está
- `tribal/sim.py:383-595` — `step()`, con el reloj en 391 y 590. Orden de las fases en 393-588.
- `tribal/sim.py:1643-1670` — `_medir_red()`: todas las parejas, `recursos.distancia` en 1662.
- `tribal/sim.py:1765-1778` — `_saciar_social()`: `any(...distancia...)` en 1772-1777.
- `tribal/core/acciones.py:370-384` — `vecino()`: distancia a todos los vivos, desempate `(distancia, id)`.
- `tribal/core/recursos.py:190-191` — `distancia()` → `math.hypot`; `205-232` — `mas_cercano_en_radio()` (ya usa distancia²).
- `tribal/sim.py:2816-2824` + `1635-1641` — `_cerca_de_agua()`: 25 tiles por vivo por tick.
- `tribal/culture/beneficios.py:277-289` — `utilidades()`, un `portadores_de()` por nodo; `305-321` y `354-372` — `conocidos()` y `_componer()` por vivo.
- `tribal/sim.py:1695`, `tribal/culture/novedad.py:52` — descriptor reconstruido cada tick.
- `tribal/core/mundo.py:189` — orden canónico `individuos.sort(key=id)`; `tribal/sim.py:689` — `sorted(_pares_contacto)` al publicar.

### cProfile literal (resumido a 10 filas por `tottime`, 200 ticks, 74 vivos)
```
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
  1736243    0.498    0.000    0.779    0.000 tribal/core/recursos.py:190(distancia)
  1756346    0.286    0.000    0.286    0.000 {built-in method math.hypot}
    29042    0.188    0.000    0.188    0.000 tribal/core/recursos.py:205(mas_cercano_en_radio)
      200    0.173    0.001    0.466    0.002 tribal/sim.py:1643(_medir_red)
     7634    0.169    0.000    0.416    0.000 tribal/core/acciones.py:370(vecino)
   395960    0.164    0.000    0.337    0.000 tribal/sim.py:1772(<genexpr>)
    29775    0.105    0.000    0.515    0.000 {built-in method builtins.any}
    14886    0.094    0.000    0.966    0.000 tribal/agents/instinto.py:127(_elegir_base)
      200    0.087    0.000    2.881    0.014 tribal/sim.py:383(step)
   327079    0.075    0.000    0.077    0.000 tribal/sim.py:2820(<genexpr>)
```
`print_callers("distancia")`: `_medir_red` 546.920, `acciones.vecino` 561.231, `_saciar_social` 376.082, `_practicantes_visibles_nodo` 141.067, `instinto` ~72k, sobre 1.736.243.

### Candidatas (ahorro = estimación, no medida con prototipo)
| Candidata (archivo:línea) | Ahorro estimado | Test que la protege |
|---|---|---|
| Compartir la matriz de distancias de `_medir_red` (`sim.py:1659-1668`) y `_saciar_social` (`sim.py:1772`), calculada una vez tras el movimiento de acciones; conservar `math.hypot` exacto y el orden de parejas | 923k hipots/200 ticks → **~0,6-1,2 ms/tick reales** | `tests/test_red_garg.py:155`, `tests/test_social.py:70`, `tests/test_semillas.py:33` |
| Reutilizar en `acciones.hablar` el `vecino` ya calculado por `instinto._practicas_disponibles` (`instinto.py:451`, `acciones.py:370`, `acciones.py:411`) | 5.690+1.944 llamadas/200 → **~0,3-0,5 ms/tick** | `tests/test_practicas.py:132`, `tests/test_habilidades.py:206`, `tests/test_semillas.py:33` |
| Precalcular por habilidad los `portadores_de` y el `perfil_de` de cada nodo, en vez de por nodo+vivo (`beneficios.py:280-288`, `305-321`, `354-372`) | 14.891 `conocidos`/200 → **~0,2-0,5 ms/tick** | `tests/test_utilidad.py:136,196,214`, `tests/test_divergencia.py:396` |
| Evitar el escaneo 5×5 repetido en `_cerca_de_agua` (`sim.py:2816-2824`): tabla de desplazamientos agua→distancia válida, sin cambiar la comparación float | 395.960 genexpr/200 → **~0,2-0,4 ms/tick** | `tests/test_puerta_f0.py:85`, `tests/test_semillas.py:33` |
| Cachear `novedad.descriptor` por revisión del grafo (`sim.py:1695`, `novedad.py:52`) | 200 llamadas/200 ticks → **<0,05 ms/tick**; no merece el riesgo | `tests/test_emergencia.py:61`, `tests/test_semillas.py:33` |

## Riesgos y sorpresas
- **RNG:** todo azar sale de un único `random.Random` (`mundo.py:54`). Se consume en decisiones y crías: `instinto.py:523,541,556-557`, `recursos.py:94,326`, `sim.py:1611,1875-1887`. Reordenar, paralelizar o saltar una llamada cambia la partida; `test_final.py:37` y `test_semillas.py:33` lo detectan.
- **Orden de iteración:** `beneficios.utilidades` (`beneficios.py:280`) define el orden de inserción de `utilidades_tick`; `_componer` (`beneficios.py:356-371`) multiplica en ese orden. Cambiar `grafo.nodos.values()` por un set/dict reordenado altera los floats y el JSON. `mundo.individuos.sort(key=id)` (`mundo.py:189`) es el contrato; el bucle de decisiones (`sim.py:483`) además comparte `descubierto` y `_movidos`, así que no es paralelizable.
- **Sustituir `hypot` por distancia²** en `recursos.distancia` cambiaría comparaciones en la frontera de `DISTANCIA_SOCIAL`/`RADIO_IMITACION`; aunque la mayoría de los casos coincida, un solo tick distinto rompe byte a byte. Cualquier caché debe devolver el mismo float y calcularse en el mismo punto del tick (las posiciones se mueven durante `sim.py:483-543`, así que la matriz de red/social solo es válida al final).
- La feature no especifica el montaje de «73 vivos tras 1800 ticks»: seed 7 con 73 fundadores da 122; con 40 da 74. El implementer debe fijar el montaje antes de medir.

## Sin verificar
- Los ahorros de la tabla son extrapolaciones de `cProfile`, no mediciones de una versión optimizada; el perfilador infla el tick de 5,03 a 14,41 ms.
- No corrí la suite completa ni `tests/test_final.py`; sí `tests/test_semillas.py` + `tests/test_save.py` (19 passed).
- No produje una comparación byte a byte antes/después porque no modifiqué código.
- No comprobé si algún optimizador externo (`PYTHONHASHSEED`, `-O`, JIT) está activo en el entorno del líder.
