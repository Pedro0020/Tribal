# explorer · ABLACION-001

- **Fecha:** 2026-11-29
- **Veredicto:** ok

# explorer — ABLACION-001

- **Fecha:** 2026-11-29
- **Veredicto:** ok
- **Alcance:** solo lectura (una excepción, ver «Riesgos»: `report kpi` sobre `tribu.db`).

## Respuesta

Las 11 afirmaciones viven en `vault/01_PROYECTO/afirmaciones-llm-cultura.json`
(estructura: `paper`, `fecha`, `regla`, y `afirmaciones[]` con 12 campos fijos).
8 declaran `afirma_cultura: true` (A1,A2,A3,A6,A7,A8,A10,A11) y 3 no
(A4,A5,A9). Solo 3 tienen ablación — A6 y A11 con `--llm off` en `gate-f2`, A7
con una mutación del narrador — y ninguna corre el modelo real ni mide conducta.
No existe un módulo/CLI de ablación genérico: la única palanca real es `--llm
off|stub|http`; el resto de canales son campos de `SimConfig` (sin flag CLI) o
constantes de módulo (enseñanza/imitación) que exigen tocar código. `tribu.db`
es local (`*.db` en `.gitignore`), contiene la partida de cierre `--llm http`
(seed 1, 3000 ticks, crisis) y su KPI se lee con `report kpi`; sirve como base
del control `--llm off` solo si se regenera a igual semilla/configuración. La
métrica conductual existe a medias en `tribal/culture/efecto.py` (asociación
medida, sin contrafactual) y ninguna afirmación la usa. No hay test que exija
que el KPI cambie al quitar un canal; al contrario,
`test_validacion_llm_larooij.py` *congela* el estado 3/8 y «ninguna conductual».

## Las 11, con estado

| ID | Afirmación (abreviada) | Cultura | Ablación | Conductual |
|---|---|---|---|---|
| A1 | Modelo real no aportó nodos: 27 activos {ar:23,co:4,int:0,llm:0} | sí | no (solo `--llm off` en puerta) | no |
| A2 | La brecha es del modelo, no del KPI | sí | no | no |
| A3 | Mito/rito con texto del modelo que persiste | sí | no (falta apagar `relato`) | no (sí realismo) |
| A4 | Genomas distintos deciden como personas distintas | no | no (falta quitar `persona`) | no |
| A5 | Stub decide 9.6 %, modelo real 0.0 % | no | no (compara backends) | sí |
| A6 | Puerta F2→F3 pasa con `llm_ok` | sí | **sí**: `--llm off` → `success=false`, seeds 1-5 (trivial, backend `script`) | no |
| A7 | Narración concentrada en top-3 ≥ 50 % | sí | **sí como mutación**: narrador aleatorio → 0.167 | no |
| A8 | Nodo `origen=llm` cuenta como emergente | sí | no (no hay KPI sin `llm`) | no |
| A9 | `llm eval --backend http` mide calidad | no | no (falta apagar candidatas/esquema) | sí |
| A10 | El LLM hace legible la emergencia; no la fabrica | sí | no con esta afirmación | no |
| A11 | `script`: 5×3000 → 19 `llm`, 50.0-55.8 %, True | sí | **sí**: `--llm off` → 30.3 % vs 50.0 % | no |

## Dónde está

- Inventario: `vault/01_PROYECTO/afirmaciones-llm-cultura.json`
  (`afirmaciones` líneas 5-159; A1:7, A2:21, A3:35, A4:49, A5:63, A6:77,
  A7:91, A8:105, A9:119, A10:133, A11:147).
- Regla («sin ablación no hay afirmación»): mismo fichero, línea 4.
- Tabla publicada con veredictos «no sostenida»:
  `vault/01_PROYECTO/veredicto-larooij-tornberg-2025.md:87-99`; pendientes
  1-6 en :143-165.
- A6/A11 evidencia: `harness/progress/implementer-PAPER-005.md` (comandos
  `report gate-f2 --llm off|script`), `README.md:1591-1631`,
  `README.md:241-247`, `history.md:1284`.
- A7 evidencia: `README.md:1610-1613`, `history.md` (F2-006, «mutación:
  narrador aleatorio -> 0.167»), `harness/progress/reviewer-F2-006.md:66-67`.
- Canales:
  - `llm`: `tribal/cli.py:164-168` (`run --llm off|stub|http`),
    `tribal/cli.py:579` (`report gate-f2 --llm off|stub|http|script`),
    `tribal/cli.py:1069-1075` (cola = None si `off`),
    `tribal/gate_f2.py:391-402` (`_crear_cola`).
  - `relato`: `tribal/sim.py:1347` (`if self.cola is None` → no hay relato);
    no hay flag propio.
  - `persona`: `tribal/llm/persona.py` (sin flag de ablación).
  - `reparto`: `tribal/config.py:87` (default `False`); sin flag CLI.
  - `necesidad_social`: `tribal/config.py:111` (default `False`).
  - `migracion`: `tribal/config.py:95`; `crisis`: `tribal/cli.py:139`.
  - `enseñanza/imitación`: constantes `PROB_ENSENANZA = 0.5` y
    `PROB_IMITACION = 0.4` en `tribal/core/acciones.py:88-89` (no configurables).
  - `combinación`: `PROB_INTENTO_DIVERGENTE = 0.15`,
    `PROB_COMPLETAR_COMBINACION = 0.5` en `tribal/sim.py:125-126`; solo en
    crisis (`_intentar_combinacion`, `tribal/sim.py:1787-1815`).
  - `interacción/tradiciones`: `tribal/culture/tradiciones.py:42-50`
    (`TICKS_SIN_IMITACION = 1200`); nace de imitación, no del LLM.
- `report kpi`: `tribal/cli.py:459-473`; cálculo `tribal/culture/kpi.py`.
- Métrica conductual: `tribal/culture/efecto.py:1-33` (docstring: asociación,
  sin contrafactual); expuesta como `efecto` en `report culture`
  (`tribal/cli.py:1235-1238`). Marco: `vault/01_PROYECTO/kpi-emergencia.md:46-57`.
- Tests: `tests/test_f2_http.py:244-247` (corre `gate-f2` con `llm="off"`,
  solo comprueba que hay KPI y no cola); `tests/test_validacion_llm_larooij.py:107-140`
  (fija 11/8/3/8 y `metrica_conductual` empieza por «no»);
  `tests/test_paper_winterhalder.py:195-207` (patrón de test de ablación:
  `reparto=False` → 0 eventos).

## Riesgos y sorpresas

1. **`report kpi --db tribu.db` no es de solo lectura en la práctica.** Tras
   ejecutarlo, `tribu.db` pasó de 73 728 a 77 824 bytes, `LastWriteTime`
   2026-11-29 07:52 y aparecieron `tribu.db-wal`/`-shm` (journal WAL). Los
   números no cambiaron (77.8 %, 14.8 %, `False`), pero el artefacto se tocó:
   conviene regenerarlo antes de publicar cifras.
2. **`test_validacion_llm_larooij.py:135` afirma exactamente
   `["A6","A7","A11"]` y `:140` exige `metrica_conductual.startswith("no")`
   para las 8 de cultura.** Cualquier ablación nueva pone la suite en rojo y
   hay que actualizar el test a propósito (el propio comentario :129-132 lo pide).
3. **`tribu.db` mezcla estados.** 32 nodos, 27 activos (23 arbol, 4 combinación,
   0 interacción); 4 nodos `interaccion` están `apagado` con motivo
   `sin imitaciones` (ticks 1877-2275) y 1 `combinacion` `apagado` por
   `sin portadores`. Eso es traza conductual ya persistida (`nodos.tick_apagado`,
   `motivo_apagado`, `imitado`, `imitadores`) que ninguna afirmación usa.
4. **A1 es correcto solo si se lee «activos».** El recuento bruto es
   {arbol:23, combinacion:5, interaccion:4}; el KPI divide entre 27 activos.
5. **No hay forma de ablacionar `relato` sin tocar código**: depende de
   `self.cola`, así que `--llm off` apaga también propuestas, era, diálogo y
   acciones. Igual con `persona`, enseñanza e imitación (constantes).
6. **`docs/config-ejemplo.json` no lista `reparto`, `necesidad_social`,
   `movilidad` ni `familias`**, aunque `SimConfig.desde_json` los acepta
   (solo rechaza claves desconocidas).

## Sin verificar

- No ejecuté ninguna ablación nueva ni `--llm http` (no hay Ollama levantado
  ni lo comprobé); las cifras 30.3 %/50.0 % y §7.1 son las publicadas, no
  remedidas.
- No comprobé si `tribu.db` es byte-reproducible desde su configuración
  guardada; solo leí `mundo.config` (seed 1, 3000 ticks, crisis, 12 individuos,
  depredadores 1) y asumí `reparto=false`, `necesidad_social=false` por defecto
  al no estar en el JSON.
- No medí cuánto tarda `report kpi` ni la suite completa.
- No verifiqué que A5 sea 9.6 % o 9.5 % (el README y el JSON discrepan en el
  decimal); no es central para ABLACION-001.
