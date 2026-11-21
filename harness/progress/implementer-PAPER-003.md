# implementer · PAPER-003

- **Fecha:** 2026-11-21
- **Veredicto:** ok

## Qué cambié (ronda 2, tras rechazo del reviewer)

Correcciones del rechazo:

- `tribal/culture/social.py` — `RegistroSocial.a_json` publica `None` para `fiabilidad` y `experiencia_media_demostrador` cuando `copias == 0` (sin denominador no hay dato; `0.0` parecía una medición de cero aciertos). Con copias > 0 sigue devolviendo el cociente redondeado.
- `tribal/sim.py` — `tasa_tras_migracion` sale `None` cuando `ticks_tras_migracion == 0`; `tasa_fuera_migracion` también sale `None` cuando no hay ticks fuera de la ventana. Mismos números donde hay denominador.
- `tests/test_crisis_espacial_temporal.py` — nuevo `test_sin_copias_la_fiabilidad_no_se_publica_como_cero` para calma y crisis temporal: `fiabilidad is None`, `experiencia_media_demostrador is None`, `tasa_tras_migracion is None`.
- `tests/test_crisis_espacial_temporal.py` — el test de metadatos ahora comprueba las líneas exactas: título en L32-34, autores en L36 y DOI en L9, además de los substrings normalizados y de que la fuente del manifiesto cita esas líneas.
- `vault/01_PROYECTO/veredicto-deffner-2020.md` — referencias corregidas (título L32-34, autores L36, DOI L9, cita L5-8/L11-12); explica que `null` = sin eventos y que `—` en la tabla es `None`; «visitas» pasa a «ticks con el parche a la vista o usado».
- `docs/papers/manifest.json` — `metadata_verificados.fuente` corregida a L32-34 / L36 / L9 / L5-8; `como_encaja` documenta los `null`.
- `README.md` — documenta que `null` (no `0.0`) es «sin denominador» para fiabilidad, experiencia media y tasa tras migración; alinea la definición de experiencia local a ticks.
- `tribal/core/modelos.py`, `tribal/agents/instinto.py`, `tribal/culture/social.py` — docstrings alineados con la semántica real: ticks con el parche a la vista o usado, no visitas distintas.

Trabajo de la ronda 1 (sin cambios de mecanismo):

- `tribal/config.py` — `crisis_temporal` y `crisis_espacial` (bool, default `true`) y su validación.
- `tribal/sim.py` — `step()` separa los dos regímenes; contadores `_ticks_crisis_temporal`, `_ticks_crisis_espacial`, `_ultima_migracion_tick`, `_ticks_tras_migracion`; `_absorber_social()`; `resumen()["crisis"]` y `resumen()["social"]`; persistencia con `.get`.
- `tribal/culture/social.py` (nuevo) — `RegistroSocial` con copias, útiles, fiabilidad, copias tras migración y experiencia de demostradores.
- `tribal/agents/instinto.py` — `_recordar` acumula `experiencia_local`; `_copiar_memoria` anota copia, utilidad y experiencia del demostrador; helper `_parche_con_comida`.
- `tribal/core/modelos.py` — `experiencia_local`, `copias_sociales`, `copias_utiles`, `experiencia_demostradores`.
- `tribal/store/esquema.py` y `tribal/store/repositorio.py` — columnas nuevas en DDL, `_COLUMNAS_SAVE`, INSERT y lectura.
- `tests/test_config.py` y `tests/test_cli_run.py` — claves nuevas.
- `docs/config-ejemplo.json` — los dos ejes.

## Criterios de aceptación

1. **Verificar metadatos antes de citar.** Cumplido. `test_los_metadatos_de_la_copia_coinciden_con_la_cita` comprueba título, autores, año y DOI en el Markdown y, además, que cada uno está en la línea citada (L32-34, L36, L9) y que `metadata_verificados.fuente` del manifiesto menciona esas líneas.
2. **Separar crisis espacial de temporal.** Cumplido. `test_la_crisis_temporal_recorta_el_sitio_y_no_mueve_el_parche` y `test_la_crisis_espacial_mueve_el_parche_sin_recortar_el_sitio`; `test_el_resumen_publica_cada_crisis_con_su_propia_medida` verifica `resumen()["crisis"]`.
3. **Experiencia local y fiabilidad medida, sin imponer la dirección de la divergencia.** Cumplido. `test_la_fiabilidad_social_mide_si_la_copia_era_cierta`, `test_la_experiencia_local_crece_al_volver_al_mismo_parche_y_se_reinicia_al_cambiar`, `test_sin_copias_la_fiabilidad_no_se_publica_como_cero` y `test_los_dos_regimenes_no_imponen_que_suba_la_proporcion_de_divergentes`.
4. **Si no encaja, descartar.** No aplica: encaja y la copia es la correcta.
5. **Veredicto en `vault/` y manifiesto.** Cumplido: `vault/01_PROYECTO/veredicto-deffner-2020.md` y `veredicto_crisis.veredicto == "encaja"`.
6. **pytest en verde y gate.** `pytest -q`: 1181 passed, 15 skipped. `harness gate` no se ejecutó por la instrucción de no usar `make`/`./init.sh`; el reviewer ya lo ejecutó en verde (`success: true`) en esta ronda.

## Evidencia

Tabla reproducida tras el cambio (seed 42, 12 individuos, 1200 ticks, `ticks_migracion=600`); `None` donde no hay denominador:

```
calma    | migr 0 | copias 0   | utiles 0  | fiab None  | exp None  | div 3/19 | S +0.0158 | tras None | fuera 0.0
temporal | migr 0 | copias 0   | utiles 0  | fiab None  | exp None  | div 3/17 | S +0.0003 | tras None | fuera 0.0
espacial | migr 3 | copias 4   | utiles 3  | fiab 0.75  | exp 208.0 | div 5/20 | S +0.0142 | tras 0.0164 | fuera 0.0
ambas    | migr 6 | copias 135 | utiles 14 | fiab 0.104 | exp 37.23 | div 5/18 | S +0.0213 | tras 0.1406 | fuera 0.0
```

```
$ uv run pytest -q
........................................................................ [ 42%]
........................................................................ [ 48%]
........................................................................ [ 54%]
........................................................................ [ 60%]
........................................................................ [ 66%]
........................................................................ [ 72%]
........................................................................ [ 78%]
........................................................................ [ 84%]
.....................................s.ssssssssssss..s.................. [ 90%]
........................................................................ [ 96%]
...........................................                              [100%]
1181 passed, 15 skipped in 452.42s (0:07:32)
```

```
$ uv run ruff check tribal tests
All checks passed!
```

```
$ uv run ruff format --check tribal tests
106 files already formatted
```

```
$ uv run mypy tribal/ tests/
Success: no issues found in 106 source files
```

## Qué falta

- `harness gate` (`./init.sh`): no ejecutado por la instrucción explícita de no usar `make` ni `./init.sh`; la verificación equivalente (`pytest -q`, `ruff check`, `ruff format --check`, `mypy`) está en verde y el reviewer ya lo pasó en esta ronda.
- Nada commiteado ni cerrado: versión, CHANGELOG y commit los hace `git commit_feature` al cerrar.
