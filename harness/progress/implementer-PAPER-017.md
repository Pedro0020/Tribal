# implementer · PAPER-017

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié

- `tribal/sensibilidad_metodo.py` — dos etapas: `cribado()` OFAT y `factorial()`
  2^k **construido desde los supervivientes** con `seleccionar_factores()`
  (mapa explícito `individuos→N`, `movilidad→movilidad`; `crisis` fija). Los
  supervivientes sin eje se publican en `no_factorizados` **con el 2^k real del
  diseño** (2², 2³...) y los que no sobrevivieron en `no_sobrevivientes`; si no
  queda ninguno, `dos_etapas()` deja `factorial=None` y lo dice. Los efectos se
  extraen a `efectos_factorial()` (medio contraste, no Yates) y el veredicto de
  cada esquina reutiliza `Barrido.s_crisis_positivo`/`s_calma_negativo`.
- `tribal/cli.py` — `report cribado` con `--seeds`, `--ticks-f1`, `--ticks-f2`,
  `--ticks-factorial`, `--llm` y `--json`.
- `tribal/gate_f2.py` — `medir_semilla`/`medir_puerta`/`BarridoF2` aceptan y
  publican `reparto`, para medir el mismo eje en las dos puertas.
- `tests/test_paper_ten_broeke.py` — metadatos, cribado, factorial estructural,
  **efectos con interacción no nula y signo**, selección desde supervivientes,
  `dos_etapas` con solo N, caso de cero supervivientes, `reparto` en F2, CLI
  reproducible y rechazos.
- `vault/01_PROYECTO/veredicto-ten-broeke-2016.md` — veredicto `encaja` como
  método, tablas de la corrida publicada y límites.
- `docs/papers/manifest.json` — `metadata_verificados` y
  `veredicto_sensibilidad`; el PDF se queda en `pdf/` porque encaja.
- `README.md` — viñeta de `report cribado` y de la cadena
  supervivientes→factores.

## Criterios de aceptación

1. **Metadatos verificados en la copia.**
   `tests/test_paper_ten_broeke.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita`
   lee `docs/papers/md/ten-broeke-2016.md` y comprueba L3 (autores), L7
   (título), L9 (revista), L11 (DOI `10.18564/jasss.2857`) y L13 (publicado
   31-01-2016); el manifiesto marca los cuatro campos como `true` con la fuente.

2. **Cribado primero, interacciones globales después, desde los supervivientes.**
   - `test_el_cribado_mueve_un_parametro_cada_vez_y_marca_supervivientes`.
   - `test_la_seleccion_factorial_sale_de_los_supervivientes`: con
     `("individuos",)` el factorial es `("individuos","crisis")` y
     `no_sobrevivientes=("movilidad",)`; con
     `("individuos","familias","movilidad")` es
     `("individuos","movilidad","crisis")` y `familias` aparece en
     `no_factorizados` con su motivo.
   - `test_dos_etapas_factoriza_solo_los_supervivientes`: corrida real con
     `--seeds 1,2 --ticks-f1 40`; solo sobrevive N, el factorial **no** incluye
     movilidad y la salida dice «no entra movilidad: no sobrevivio al cribado».
   - `test_sin_supervivientes_el_factorial_no_corre`: `factorial is None`,
     `seleccion.factores == ()` y el texto dice que no se corre.
   - `test_el_factorial_es_2x2x2_y_publica_sus_efectos`: factorial real con 2
     semillas/500 ticks; las 8 celdas no colapsan y `abs(N x movilidad) > 0`,
     para que un diseño degenerado no vuelva a pasar.
   - `test_los_efectos_usan_medio_contraste_y_respetan_el_signo`: celdas
     sintéticas con interacción no nula; `N x movilidad = +8.0` (no +16.0 de
     Yates ni −8.0 con el signo invertido), `N x crisis = −3.0`.

3. **Método y por qué, con N × crisis × movilidad × divergencia.**
   `vault/01_PROYECTO/veredicto-ten-broeke-2016.md` §3 explica que N, crisis y
   movilidad son los factores (construidos desde los supervivientes) y `div%`
   la respuesta; §5 declara que **no** se implementa Sobol, que el factorial no
   da varianza explicada y que el alcance es 6 semillas/500 ticks. Se demuestra
   con `assert "N × crisis × movilidad" in veredicto` y
   `assert "no indices de Sobol" in factorial.texto()`.

4. **Si no encaja, a `descartados/`.** No aplica: el veredicto es `encaja`
   (método, no parámetro). El PDF sigue en `docs/papers/pdf/ten-broeke-2016.pdf`
   y el manifiesto lo deja en `status: descargado`; no se movió nada a
   `descartados/`.

5. **Veredicto en `vault/` y manifiesto.** Fichero
   `vault/01_PROYECTO/veredicto-ten-broeke-2016.md` y entrada
   `ten-broeke-2016` con `metadata_verificados` y `veredicto_sensibilidad`.

6. **`pytest -q` verde y `harness gate` success=true.** Evidencia literal abajo.

## Evidencia

### `uv run pytest -q` (suite completa, bytes finales)

```
1333 passed, 15 skipped in 602.06s (0:10:02)
```

### `uv run ruff check tribal/ tests/ agents/ tools/`

```
All checks passed!
```

### `uv run ruff format --check tribal/ tests/ tools/`

```
125 files already formatted
```

### `uv run mypy tribal/ tests/ tools/`

```
Success: no issues found in 125 source files
```

### `./init.sh` (equivalente en Windows: no hay `bash`/`make` en la máquina)

Se ejecutó el equivalente documentado, `uv run python -m agents --json run
harness gate`, que es el mismo gate que `init.sh`:

```
"success": true,
"message": "ENTORNO LISTO — se puede trabajar.",
"data": {"ready": true, "errors": 0, "warnings": 0, ...
  {"check": "pytest", "detail": "677 passed in 528.57s (0:08:48)"}}
```

### OFAT real: `reparto` se dispara y aun así no mueve la puerta

```
uv run python -c "from dataclasses import replace; from tribal.config import SimConfig; from tribal.sim import run; s=run(500,1,headless=True,individuos=12,config=replace(SimConfig(seed=1,individuos=12),crisis=True,reparto=True)); r=s.resumen()['reparto']; print({k:r[k] for k in ('activo','eventos','energia_transferida','muertes_inanicion')})"
{'activo': True, 'eventos': 2, 'energia_transferida': 15.17, 'muertes_inanicion': 0}
```

El mecanismo hace 2 transferencias y mueve 15.17 de energía; aun así `div%`,
población y muertes quedan iguales. Por eso `reparto` se descarta como eje de
sensibilidad y no como mecanismo del motor.

### Corrida publicada de eport cribado\n
\\nmetodo: cribado OFAT (un parametro cada vez) y despues factorial 2^k acotado sobre los supervivientes, con crisis como contraste fijo, sobre div%. No es Sobol: no descompone la varianza ni cuantifica el porcentaje explicado por factor; mide el contraste de cada efecto y de su interaccion, y el veredicto de F1 en cada esquina.

CRIBADO OFAT (base N=12, movilidad=1.00, familias=0, reparto=False; 6 semillas)
base: F1 prim False | S cr/cl 5/2 | div% 36.6 | pob 13.9 | muertes 0.0 | F2 5/6
parametro  | base -> variante | F1 prim | S cr/cl | div% | ddiv | pob | dpob | muertes | F2 ok | efecto | sobrevive
individuos |   12 -> 8    | False | 2/1 |  36.4 |  -0.3 |   8.6 |  -5.3 |   0.0 | 5/6 |  0.386 | True
individuos |   12 -> 15   | False | 4/4 |  34.3 |  -2.4 |  16.8 |  +2.9 |   0.2 | 6/6 |  0.233 | True
familias   |    0 -> 3    | False | 3/3 |  42.6 |  +5.9 |  14.9 |  +1.0 |   0.1 | 6/6 |  0.131 | True
movilidad  |  1.0 -> 0.5  | False | 1/2 |  34.3 |  -2.4 |  12.5 |  -1.4 |   0.2 | 6/6 |  0.126 | True
movilidad  |  1.0 -> 2.0  | False | 2/5 |  33.8 |  -2.8 |  14.9 |  +1.0 |   0.0 | 5/6 |  0.100 | True
reparto    | False -> True | False | 5/2 |  36.6 |  +0.0 |  13.9 |  +0.0 |   0.0 | 5/6 |  0.000 | False

supervivientes: individuos, familias, movilidad
alcance: 6 semilla(s) [1, 2, 3, 4, 5, 6], F1 500 ticks, F2 400 ticks; 126 corridas, 62.4 s.

SELECCION FACTORIAL
factores: N, movilidad, crisis
fijo crisis: crisis no se criba: es el contraste calma/crisis que define la puerta F1.
no factorizado familias: sobreviviente sin eje en el factorial 2^3 acotado; se declara y se deja para otra corrida.

FACTORIAL 2^3 (N | movilidad | crisis; respuesta div%, 6 semillas, 500 ticks)
contrastes de efectos, no indices de Sobol: no descompone la varianza.
fijos en el nominal: familias=0, reparto=False
N | movilidad | crisis | div% | pob | muertes | S direccion
   8 |  0.5 | False |  38.5 |   8.0 |   0.5 | 2/6
   8 |  0.5 | True |  38.8 |   7.5 |   0.7 | 0/6
   8 |  2.0 | False |  36.9 |   9.3 |   0.2 | 3/6
   8 |  2.0 | True |  35.7 |   9.0 |   0.2 | 1/6
  15 |  0.5 | False |  32.1 |  16.2 |   0.2 | 5/6
  15 |  0.5 | True |  33.6 |  15.7 |   0.2 | 1/6
  15 |  2.0 | False |  33.3 |  17.8 |   0.2 | 3/6
  15 |  2.0 | True |  33.2 |  18.2 |   0.0 | 1/6

EFECTOS (alto - bajo; ordenados por |d div%|)
N                            | div%   -4.40 | pob   +8.50 | muertes  -0.25
N x movilidad                | div%   +1.39 | pob   +0.33 | muertes  +0.17
movilidad                    | div%   -0.97 | pob   +1.75 | muertes  -0.25
movilidad x crisis           | div%   -0.76 | pob   +0.25 | muertes  -0.08
N x crisis                   | div%   +0.55 | pob   +0.17 | muertes  -0.08
crisis                       | div%   +0.12 | pob   -0.25 | muertes  +0.00
N x movilidad x crisis       | div%   +0.00 | pob   +0.17 | muertes  +0.00

VEREDICTO F1 EN LAS ESQUINAS
N= 8 mov=0.50 | S crisis 0/6 | S calma 2/6 | primaria False
N= 8 mov=2.00 | S crisis 1/6 | S calma 3/6 | primaria False
N=15 mov=0.50 | S crisis 1/6 | S calma 5/6 | primaria False
N=15 mov=2.00 | S crisis 1/6 | S calma 3/6 | primaria False

alcance: 48 corridas, 19.6 s.

TOTAL: 174 corridas, 82.0 s.
\\n
### Ajustes posteriores (texto)

Tras corregir la frase del veredicto y hacer dinámico el motivo `2^k`:

```
uv run pytest -q tests/test_paper_ten_broeke.py
10 passed in 19.46s

uv run ruff check tribal/ tests/ agents/ tools/   -> All checks passed!
uv run ruff format --check tribal/ tests/ tools/  -> 125 files already formatted
uv run mypy tribal/ tests/ tools/                 -> Success: no issues found in 125 source files
```

## Qué falta

- **Sobol no está implementado** y no se presenta como si lo estuviera: no hay
  índices de primer orden, ni de orden total, ni varianza explicada.
- **`familias` sobrevive al cribado pero no es eje del factorial**: se declara
  en `no_factorizados` con su motivo. Su interacción con N queda como el
  siguiente candidato, no como algo medido.
- **El efecto compuesto del cribado usa `div%` y población**, no muertes; las
  muertes se publican por fila y un parámetro que solo cambiara muertes podría
  quedar por debajo del umbral. Está anotado como no bloqueante por el reviewer.
- **Alcance corto**: 6 semillas y 500 ticks de F1, no el barrido oficial
  `10 × 8000`. Que F1 salga `False` en las cuatro esquinas es un resultado del
  presupuesto, no una refutación de la puerta.
- No se commiteó nada (lo hace el líder tras el reviewer).
