# reviewer · PAPER-004

- **Fecha:** 2026-11-21
- **Veredicto:** aprobado

## Criterios

### 1. Metadatos verificados antes de citar — cumplido

Leí la copia (`docs/papers/md/garg-2021.md`) y el PDF, no una ficha externa:

- L5: `https://doi.org/10.1101/2021.04.29.442031` (DOI del preprint).
- L9: `this version posted October 6, 2021`.
- L20-21: `HUNTER-GATHERER FORAGING NETWORKS PROMOTE` / `INFORMATION TRANSMISSION`.
- L23-27: Ketika Garg, Cecilia Padilla-Iglesias, Nicolás Restrepo Ochoa y V. Bleu Knight.

El PDF es el preprint: `/Title` = «Hunter-gatherer foraging networks promote
information transmission», `/CreationDate` = `D:20211005165426Z` (5 oct 2021,
la víspera del posteo), el DOI del preprint aparece 18 veces en los bytes y
`10.1098` y `211324` aparecen **0 veces** tanto en el PDF como en el markdown.
El manifiesto deja `metadata_verificados.doi = false` y registra
`doi_copia = 10.1101/2021.04.29.442031`, que es lo correcto: el DOI publicado
(`10.1098/rsos.211324`) no está en la copia y no se da por verificado.

Evidencia: `uv run pytest -q tests/test_red_garg.py` → 5 passed.

### 2. Densidad de interacciones y efecto de movilidad/heterogeneidad — cumplido

`resumen()["red"]` publica, en mi propia ejecución (seed 42, 12 individuos,
1200 ticks, calma):

```
nodos=19 poblacion_media=15.02 aristas=81 pares_posibles=171
aristas_por_individuo=4.2632 densidad=0.1839 densidad_global=0.4737
contactos=28297 heterogeneidad=0.1969
```

- Las aristas salen de las posiciones reales de cada tick: `_medir_red()`
  recorre `self.mundo.individuos` al final del tick y cuenta parejas a
  `DISTANCIA_SOCIAL`.
- `densidad` (media por tick de aristas/parejas posibles) y `densidad_global`
  (aristas distintas / parejas posibles entre todos los registrados) no son lo
  mismo: 0.1839 frente a 0.4737 en calma.
- La movilidad y la heterogeneidad se miden, no se escriben: los regímenes se
  distinguen solo por `SimConfig` (`migracion`, `crisis_espacial`,
  `crisis_temporal`).

**Mutaciones ejecutadas una a una** (fichero restaurado byte a byte después;
`restaurado: True`):

| Mutación | Test que debe caer | Resultado |
|---|---|---|
| `_densidad_suma += 0.0` (densidad fija) | `test_la_densidad_cambia_con_las_posiciones_a_igual_poblacion` | cae (1 failed, 0.42 s) |
| `densidad: ... else None` → `else 0.0` | `test_el_resumen_publica_la_red_con_denominador` | cae (1 failed, 2.00 s) |
| `densidad_global` = densidad media por tick | `test_el_resumen_publica_la_red_con_denominador` | cae (1 failed, 1.94 s) |
| arista siempre contada (`if True`) | `test_la_densidad_cambia_con_las_posiciones_a_igual_poblacion` | cae (1 failed, 0.42 s) |
| migración ignora `self.config.migracion` | `test_movilidad_y_heterogeneidad_dejan_huella_en_la_red` | cae (1 failed, 4.99 s) |
| `_heterogeneidad_parches` → `0.0` | `test_movilidad_y_heterogeneidad_dejan_huella_en_la_red` | cae (1 failed, 4.75 s) |

### 3. `None` sin denominador — cumplido

Con menos de dos vivos, `densidad` es `None`. La mutación «None → 0.0» hace
caer el test, así que la guardia está cubierta (precedente de PAPER-003).

### 4. Tabla de 4 regímenes — cumplido, reproducida exacta

Repetí los cuatro regímenes con seed 42, 12 individuos, 1200 ticks:

| Régimen | Población final | Migraciones | Aristas | Densidad | Densidad global | Heterogeneidad |
|---|---|---|---|---|---|---|
| Calma | 19 | 0 | 81 | 0.1839 | 0.4737 | 0.1969 |
| Espacial con movilidad | 20 | 3 | 61 | 0.1006 | 0.2641 | 0.1375 |
| Espacial sin movilidad | 19 | 0 | 48 | 0.0990 | 0.2286 | 0.1629 |
| Temporal, parches fijos | 17 | 0 | 43 | 0.0826 | 0.3162 | 0.5182 |

Coincide con la tabla del informe del implementer y con
`vault/01_PROYECTO/veredicto-garg-2021.md` §5.

### 5. Metadatos y escalas del modelo de referencia — cumplido

Comprobé las líneas citadas en la copia: L308 (50.000 parcelas), L413-415
(familia nuclear monógama, unidad indivisible), L437-438 (50/100/200 unidades
familiares), L440 (~500 individuos), L442 (200 ≈ poblaciones étnicas o
metapoblaciones), L479 (50 familias = 200-250 individuos), L482 (50
simulaciones), L486 (primeros 100 ticks) y L1292-1293 (4-5 individuos por
familia). Están todas y dicen lo que el manifiesto afirma.

La razón de no copiarlas está escrita en dos sitios:
`docs/papers/manifest.json` (`escalas_modelo_referencia.no_se_copian`) y
`vault/01_PROYECTO/veredicto-garg-2021.md` §4 (unidad familiar ≠ individuo,
50.000 parcelas ≠ rejilla 60x34, y no se impone el umbral de movilidad
intermedia).

### 6. Veredicto / descartados — cumplido

El paper es `encaja_parcial` (se adopta la medida de red, no el modelo), así
que **no** procede moverlo a `descartados/`: `status = "descargado"` y no hay
`garg-2021` en `docs/papers/descartados/`. El motivo y el alcance están en
`veredicto_red` del manifiesto y en el veredicto del vault.

### 7. Compatibilidad — cumplido

- `tests/test_cli_run.py` mantiene el set exacto (`assert set(datos) == CLAVES`)
  y añade `"red"` explícitamente; el test pasa.
- Persistencia: todas las claves nuevas se leen con `datos.get(...)` en
  `_aplicar_contadores`, así que una partida vieja arranca con la red a cero.
- Determinismo y reanudación cubiertos por
  `test_la_red_es_determinista_y_sobrevive_a_reanudar` (pasa).

### 8. Nada aprobado antes se movió — cumplido

`uv run pytest -q tests/test_red_garg.py tests/test_cli_run.py
tests/test_divergencia.py` → 35 passed. Los invariantes de `test_divergencia`
siguen verdes.

### 9. Puerta y calidad — cumplido

```
$ uv run python -m agents --json run harness gate
success=true, ready=true, errors=0, warnings=0
check pytest: 593 passed in 420.62s (0:07:00)
exit=0

$ uv run pytest -q --no-header
1186 passed, 15 skipped in 482.41s (0:08:02)

$ uv run ruff check tribal tests
All checks passed!

$ uv run ruff format --check tribal tests
107 files already formatted

$ uv run mypy tribal/sim.py tests/test_red_garg.py tests/test_cli_run.py
Success: no issues found in 3 source files
```

## Bloqueantes

Ninguno.

## No bloqueante

- `docs/papers/manifest.json` conserva `doi_link` apuntando a la versión
  publicada (`10.1098/rsos.211324`) mientras `metadata_verificados.doi` es
  `false`. Es coherente con el diseño (el enlace es el que se usó al descargar)
  y está explicado en `fuente`, pero un lector rápido puede leerlo como
  contradicción; convendría renombrarlo a `doi_link_publicado` en una limpieza
  futura.
- `red.nodos` cuenta todos los individuos registrados (incluidos los muertos),
  no la población final: en espacial con movilidad son 22 nodos frente a 20
  vivos. La tabla del vault usa «Población final» y el texto aclara los 22
  nodos; no hay error, pero el nombre `nodos` invita a confundirlos.
- `secrets scan` sale con código 1 por fixtures de test preexistentes en
  `agents/tests/test_secrets_agent.py`; esta feature no añade secretos.
- `review_package` señala funciones largas preexistentes (`sim.py:step`,
  `sim.py:__init__`, `cli.py:build_parser`), no introducidas por este cambio.
- `test_divergencia` usa 1200 ticks y tarda; no es un problema de esta feature,
  solo una nota de coste de la suite.
