# explorer · CONFORMIDAD

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# Explorer — CONFORMIDAD

## Respuesta

La conformidad por frecuencia ya existe y **no tiene parámetro de fuerza**: es un criterio determinista (mayoría de `ultimo_parche` entre vecinos a ≤8 tiles, desempate por energía) que no consume azar. La telemetría actual mide **volumen de copias y fiabilidad**, no fuerza: `copias`, `utiles`, `tras_migracion`, `experiencia_demostradores`, `fiabilidad`, y las tasas `tasa_tras_migracion` / `tasa_fuera_migracion` (copias por tick). No hay `SimConfig` para la conformidad; el único "knob" es la constante `RADIO_IMITACION_VECINO = 8.0`. `report culture` **no** publica social ni conformidad; la vía de publicación es el `resumen()` de `run --headless --json`. La migración solo ocurre con `crisis=True` + `crisis_espacial=True` (o `migracion=False` para apagarla); no hay flag CLI de migración. El control "misma semilla sin migrar" existe (`migracion=False` o `crisis_espacial=False`), pero **no es un contrafactual apareado**: al no ejecutarse `mundo.azar.shuffle` en `_reubicar`, el flujo RNG diverge desde la primera migración.

## Dónde está

**1. `_referente_mayoritario`**
- `tribal/agents/instinto.py:330-375` — definición. Filtra vecinos con `ultimo_recurso is not None` y `distancia <= RADIO_IMITACION_VECINO` (líneas 346-352); si hay memorias "fiables" (`_memoria_vigente` + `_parche_con_comida`, 358-362) restringe a ellas; agrupa por `ultimo_parche` (365-367), toma el grupo de mayor tamaño (368); empate entre grupos → unión y `max` por `(energia, -distancia, -id)` (371-375).
- `tribal/agents/instinto.py:249-260` — condición literal de uso:
  ```python
  if _memoria_vigente(mundo, individuo) and individuo.ultimo_recurso is not None:
      return individuo.ultimo_recurso, False
  referente = _referente_mayoritario(mundo, individuo)
  if referente is not None and referente.ultimo_recurso is not None:
      destino = referente.ultimo_recurso
      if recursos.distancia(individuo.x, individuo.y, destino[0], destino[1]) > TOLERANCIA_PASEO:
          _copiar_memoria(individuo, referente, mundo)
          return destino, False
  ```
- Fuerza: **constante**, no config. `RADIO_IMITACION_VECINO = 8.0` (`instinto.py:74`), `TOLERANCIA_PASEO = 0.5` (`:82`); no hay probabilidad ni umbral de conformidad. `_copiar_memoria` en `:286-303` (incrementa `copias_sociales`, `copias_utiles`, `experiencia_demostradores`).
- Sorpresa: `instinto.py:370` asigna `vecinos = min(...)` y `:374` la sobrescribe siempre que hay empate; la primera asignación no se usa en ese caso.

**2. Telemetría**
- `tribal/culture/social.py:29` — `VENTANA_TRAS_MIGRACION = 300`.
- `social.py:32-39` — clase `RegistroSocial`: `copias`, `utiles`, `tras_migracion`, `experiencia_demostradores`.
- `social.py:41-54` — `anotar()`: suma deltas; `tras_migracion` acumula **copias** (no ticks).
- `social.py:56-58` — `fiabilidad()` = `utiles / copias` (0.0 sin copias a nivel de clase; el JSON publica `None`).
- `social.py:60-79` — `a_json()`: `copias`, `utiles`, `fiabilidad`, `tras_migracion`, `experiencia_media_demostrador`.
- `sim.py:2408-2417` — `resumen()["social"]`: lo anterior + `ticks_tras_migracion`, `tasa_fuera_migracion`, `tasa_tras_migracion` (copias/ticks de cada régimen).
- `sim.py:2429-2453` — `resumen()["conformidad"]`: `copia_social{eventos,utiles,obsoletas}`, `experimentacion_individual{intentos,exploraciones,descubrimientos,total}`, `cambio_ambiental{temporal,espacial,ticks_temporal,ticks_espacial,migraciones}`, `obsoletas_no_superan_experimentacion` (bool o `None`).
- `tribal/core/modelos.py:107-114` — `experiencia_local`, `copias_sociales`, `copias_utiles`, `experiencia_demostradores` por individuo.
- `tribal/sim.py:1698-1722` — `_absorber_social()`: convierte deltas individuales en contadores globales y asigna el régimen del tick.
- `report culture`: `tribal/cli.py:1273-1333` arma `grafo`, `activos/apagados`, `novedad`, `efecto`, `trayectoria`, `graphlets`; **no incluye** `social` ni `conformidad`. Solo `--seed`, `--ticks`, `--config`, `--crisis` (`cli.py:268-291`).
- Publicación real: `run --headless --json` (claves fijadas en `tests/test_cli_run.py:12-97`).

**3. Migración**
- Disparo: `tribal/sim.py:392-424`. Solo si `config.migracion and _en_crisis_espacial()` (línea 404). `_en_crisis_espacial` = `crisis` activa y `crisis_espacial` (`sim.py:1694-1696`, `_en_crisis` `:1684-1688`).
- `tribal/core/recursos.py:139-179` — `migrar()`: solo parches no-AGUA con `abundancia < umbral`; espera interpolada por abundancia; `tick - tick_migracion >= espera`.
- `tribal/sim.py:1739-1747` — `_cooldowns_migracion()`: `(ticks_migracion//5, ticks_migracion)`.
- `tribal/core/recursos.py:299-326` — `_reubicar()`: `mundo.azar.shuffle(candidatas)` (línea 326); el sitio depende de la semilla.
- "Tras migración": `sim.py:419-424` — `tick - _ultima_migracion_tick <= 300`; cada tick de la ventana incrementa `_ticks_tras_migracion` y todas las copias de esos ticks se suman a `social.tras_migracion`.
- Forzar de forma determinista: `SimConfig(seed=42, crisis=True, crisis_temporal=False, crisis_espacial=True, ticks_migracion=600, umbral_agotamiento=<alto>)`. No hay flag `--migracion`; `--crisis` sí (`cli.py:142`), y `migracion` se puede pasar por `--config` (`docs/config-ejemplo.json:16`). Llamar `recursos.migrar(sim.mundo, cooldown=0)` a mano funciona pero **no** actualiza `_ultima_migracion_tick`, así que esas copias no se cuentan como "tras migración".

**4. PAPER-003 / PAPER-007**
- `harness/progress/history.md:2217-2248` (PAPER-003, cerrada 2026-11-21) y `:2323-2349` (PAPER-007, cerrada 2026-11-23).
- `vault/01_PROYECTO/veredicto-deffner-2020.md:85-104`: semilla 42, 12 individuos, 1200 ticks, `ticks_migracion=600`. Tabla: calma 0 migr/0 copias; temporal 0/0; espacial 3/4/fiabilidad 0.750; ambas 6/135/0.104. Divergentes 3/19, 3/17, 5/20, 5/18.
- `vault/01_PROYECTO/veredicto-morgan-2022.md:60-87`: temporal 1200 ticks semilla 42 → 0 copias, 16 experimentos, 5 descubrimientos; escenario controlado → 4 copias obsoletas vs 1 exploración.

**5. Tests**
- `tests/test_conformidad_morgan.py`: `46` metadatos; `150` mayoría vs vecino energético; `172` sin denominador → `None`; `186` set exacto de `resumen()["conformidad"]`; `228` empate por energía y determinista; `278` obsoletas > experimentación bajo cambio temporal.
- `tests/test_crisis_espacial_temporal.py`: `49` metadatos; `136` temporal no mueve parche; `152` espacial mueve sin recortar; `167` resumen de cada crisis; `206` fiabilidad `None` sin copias; `276` fiabilidad mide acierto; `292` experiencia local; `326` resumen publica fiabilidad/experiencia; `349` **tras migrar sube** (temporal 0 copias, espacial >0 y `tasa_tras > tasa_fuera`, semilla 42/1200); `384` no impone signo de divergentes.
- `tests/test_ambiente.py`: `125,157,183,196,212` migración de parches; `260` calma vs crisis; `300` parche fuera del horizonte conformista; `329` partida en crisis migra; `342` cooldown; `355` escasez acelera; `396` determinismo por semilla; `473` resumen; `599` dos procesos/semillas.
- `tests/test_social.py:70-214`: necesidad social y prestigio, **no** conformidad por frecuencia.

**6. Control sin migrar**
- `tribal/config.py:95` — `migracion: bool = True`; validado en `:229-232`.
- Único consumidor: `sim.py:404`. Apaga la llamada a `recursos.migrar` en todos los regímenes; **no** limpia `crisis_espacial` (el resumen seguirá diciendo `espacial=True`) ni toca capacidad/regeneración.
- Alternativa usada hoy como control: `crisis_espacial=False` (`tests/test_crisis_espacial_temporal.py:351-362`), que elimina el eje espacial entero.
- Aviso: sin migración no se ejecuta el `shuffle` de `recursos.py:326`, así que el flujo de `mundo.azar` difiere del brazo que migra. Tampoco puede ser idéntico porque el consumo y la regeneración siguen caminos distintos tras la primera migración.

**7. "Fuerza de la conformidad"**
- **No existe.** Solo hay conteos (`copias`, `utiles`) y tasas por tick (`tasa_tras_migracion`, `tasa_fuera_migracion`) más `fiabilidad`. `tasa_imitacion = imitaciones/descubrimientos` (`sim.py:2259,2325`) y `transmision.imitaciones_con_eleccion/por_prestigio` (`tribal/culture/transmision.py:161-192,238-249`) son transmisión de técnicas, no conformidad de memoria.
- Datos ya disponibles para construirla: en `_referente_mayoritario` se calculan tamaños de grupo y margen sobre el segundo, pero **se descartan** (solo se devuelve el referente); por individuo quedan `ultimo_parche`, `copias_sociales`, `copias_utiles`, `experiencia_demostradores` (`modelos.py:103-114`). Haría falta un contador nuevo en el punto de copia (p. ej. copia estrictamente mayoritaria / margen / grupo modal) y separarlo por régimen (dentro/fuera de la ventana de 300 ticks).

**8. Riesgo para invariantes**
- `tests/test_cli_run.py:97` — `set(datos) == CLAVES`: una clave nueva de primer nivel en `resumen()` rompe el test.
- `tests/test_conformidad_morgan.py:202-208` — set exacto de `resumen()["conformidad"]` y dict exacto de `copia_social`: cualquier clave nueva ahí rompe.
- `tests/test_crisis_espacial_temporal.py:349-378` — fija temporal 0 copias, espacial >0 y `tasa_tras > tasa_fuera` (semilla 42, 1200 ticks).
- `tests/test_ambiente.py:485-486,613-614` — fija `migraciones > 0` con semillas 1 y 2 y `ticks_migracion=600`.
- `tests/test_divergencia.py:456-470` — barrido semillas 1-5, 8000 ticks: `(extinciones_calma, extinciones_crisis) == (1, 1)` y población crisis ≤ calma en ≥3/5. Cualquier cambio de conducta o de flujo RNG lo mueve.
- `tests/test_final.py:36-83` — semillas 1-10, 1200 ticks: compara dos corridas idénticas byte a byte + KPI. No compara contra cifras doradas, así que una tirada nueva no lo rompe por sí sola; sí lo rompe una métrica construida sobre orden de `set`/`dict` no determinista.
- Tiradas de azar en el camino: `_referente_mayoritario` y `_buscar_comida` **no consumen** `mundo.azar`; solo `_punto_errante` (`instinto.py:508,526,541-542`) y `_reubicar` (`recursos.py:326`). Un parámetro probabilístico insertado en la copia (p. ej. `azar.random() < fuerza`) desplaza el único flujo RNG y cambia todas las cifras publicadas y el barrido; un parámetro determinista (umbral/radio) no desplaza tiradas, pero sí cambia qué copias ocurren.

## Riesgos y sorpresas

- Publicar en `resumen()["conformidad"]` o en el nivel superior rompe tests que fijan el esquema exacto (`test_cli_run.py:97`, `test_conformidad_morgan.py:202`). Añadir la métrica en una clave anidada nueva tampoco libra del `set` exacto si va dentro de `conformidad` o `copia_social`.
- `report culture` no es la vía: no imprime `social` ni `conformidad`; la publicación antes/después tiene que salir de `run --json` (o de `resumen()` en test).
- `social.tras_migracion` cuenta copias, `_ticks_tras_migracion` cuenta ticks; la tasa es copias/tick y ya existe. Confundirlos cambia el denominador.
- El control `migracion=False` no es el mismo mundo: el flujo RNG diverge y el resumen miente sobre `cambio_ambiental.espacial` (sigue `True`).
- Una migración forzada a mano no marca la ventana; solo `step()` fija `_ultima_migracion_tick` (`sim.py:418`).
- La "fuerza" hoy no es medible: el margen de mayoría se calcula y se tira. Cualquier métrica de fuerza exige tocar `_referente_mayoritario`/`_copiar_memoria`, justo el punto que `test_la_copia_sigue_a_la_mayoria...` vigila.

## Sin verificar

- No ejecuté la suite ni generé corridas nuevas; las cifras citadas son las publicadas en history/vault, no reproducidas por mí.
- No comprobé si el README publica cifras de `social` que habría que actualizar; solo leí el vault y `history.md`.
- No verifiqué si `mundo.azar` se consume en otras rutas del tick (p. ej. depredador, reproducción); solo revisé `instinto.py` y `recursos.py`.
- No comprobé el comportamiento exacto de `report kpi` respecto a claves de conformidad.
- No verifiqué si `crisis=True` con `crisis_temporal=False` produce alguna otra diferencia además de la migración; `_en_crisis_temporal` solo se usa en regeneración y en el resumen, pero no hice una corrida comparada.
