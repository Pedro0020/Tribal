# explorer · SOCIAL-2

- **Fecha:** 2026-11-29
- **Veredicto:** ok

# explorer — SOCIAL-2

- **Fecha:** 2026-11-29
- **Veredicto:** ok

## Respuesta

1. **social-wip** es 1 commit sobre `1ac7904`, **28 commits por detrás de main**. Toca 17 ficheros (+1135/−91): prestigio-como-saliencia (`candidato_prestigioso`, `SimConfig.prestigio`, registro `Aprendizaje`, linaje prestigioso/común contra la mediana), portadores explícitos por nodo y pérdida inmediata al morir el último (`Grafo.perder`, estado `perdido`, motivo `ultimo portador`), telemetría (`prestigio`, `conocimiento` por bandas, `pct_fuera_arbol_estable`) y 13 tests en `tests/test_social.py` más tests de imitación movidos. **No añade necesidad social en ningún sitio**: `Necesidades` sigue con 3 campos. **No es fusionable tal cual**: conflictos en README, `cli.py`, `config.py`, `core/acciones.py`, `culture/grafo.py`, `sim.py`, `tests/test_cli_run.py`, `tests/test_config.py`. Y deja `test_divergencia` en rojo (extinciones 2/1).
2. Descartada en `history.md:2045` (2026-11-21): «derivar el prestigio de la saliencia no discrimina (imitaciones_con_eleccion 0/70: casi nunca hay dos practicantes visibles)» y el enganche movía la invariante de crisis (0/1 → 2/1). Detalle en `implementer-SOCIAL.md`: 70 consultas, 68 con **un solo** practicante visible y 2 con dos donde el más saliente era el observado → 0 elecciones; 14 copias por imitación frente a 187 por enseñanza (F2, 5 semillas×3000); diferencial de linaje +0,138 de media pero el control idéntico.
3. `Necesidades` (`modelos.py:46-51`): `energia`, `sed`, `salud`; dentro de `Individuo` (`modelos.py:68`, necesidades en :72, habilidades :85, saliencia :114). Homeostasis en `agents/necesidades.py:35-58` (sed 0,16/tick, energía 0,15, daño 0,6, umbrales 60/45/10/20 en :24-27). Se sacian con `beber` (`acciones.py:140-148`, 70 puntos) y `comer` (:151-175, 40/60). Conducta: `instinto._elegir_base` (`instinto.py:99-167`) en orden depredador→beber→comer→moverse→descansar→enseñar→cuidar→compartir→practicar→deambular; el tramo ocioso lo abre `_urgente` (:371).
4. Saliencia: pesos en `agents/saliencia.py:23-35`, decaimiento :37, techo :40, `subir`:45, `decaer`:52. Se acumula como área bajo la curva en `sim.py:360-364` y :562-565 (reset :777). La usan: orden de la cola LLM (`sim.py:915`), elección del narrador (`sim.py:1978-2007`, `_peso_narrativo`:2005-2007), el prompt (`llm/persona.py:34`) y la medición F2 (`gate_f2.py:424-431`). **En HEAD no hay uso como prestigio**: solo comentarios en `instinto.py:74,204,286` que dicen lo contrario (manda la mayoría).
5. Enseñanza: `acciones.ensenar` (`acciones.py:293-317`), candidato :272, exige lenguaje y proximidad. Imitación actual: `_imitar` (:506-543) y **solo se dispara al comer** (:178); copia a quien come dentro de `RADIO_IMITACION=2.0` (:57) con `PROB_IMITACION=0.4`×inteligencia×cercanía (:89) — **no hay lista de practicantes visibles**. Ojo: el contador `imitaciones` mide otra cosa (conformista que usa un nodo ajeno, `sim._practicar`:1904+). `imitaciones_con_eleccion` **no existe en HEAD**; en la rama cuenta copias donde el modelo elegido ≠ el practicante observado, y por eso exige ≥2 practicantes de la misma habilidad a la vista.
6. Apagado: `Grafo.apagar` (`culture/grafo.py:193-206`) marca `estado="apagado"`, `tick_apagado`, `motivo_apagado`; lo dispara `transmision.sostener` (`transmision.py:58-76`) tras `TICKS_SIN_PORTADOR=120` ticks con `portadores()==0`, llamado cada tick en `sim.py:463`. Muerte en `_enterrar` (`sim.py:1485-1506`, salud≤0 o edad≥longevidad); hoy no hay pérdida inmediata.
7. Invariante que puede romperse: `tests/test_divergencia.py:455-470`, `test_la_crisis_no_es_el_regimen_favorable` — crisis ≤ calma en ≥3/5 y, literal, `(extinciones_calma, extinciones_crisis) == (1, 1)`. Además :186-200 exige combinaciones y `pct_fuera_seed > 0`. Cualquier tirada extra de `Mundo.azar` (la imitación añade una por copia) desplaza la corrida entera.
8. Densidad: `config.py:22-23` limita `individuos` a **8-15** (:61), mapa 60×34 (`modelos.py:24-25`), `movilidad`:105, `familias`:106; F2 corre con N=12 (`gate_f2.py:159,305,342`). Sí hay barrido previo: `tribal/sensibilidad.py` + `report sensibilidad` barre N=8/12/15/25/50 × movilidad × familias (PAPER-009, `history.md:2380`; F1 solo pasa a N=12), y `gate_f1` admite hasta 100 (`gate_f1.py:56`). Pero **mide F1/F2/población, no practicantes visibles**: no hay medición previa de cuántos N hacen falta para dos a la vista.
9. `prestigio`: **no hay estado ni campo** en HEAD; solo 3 comentarios en `instinto.py`. `social`: `culture/social.py` es **telemetría** (`RegistroSocial`, su docstring dice «No decide nada»:18); `copias_sociales`/`copias_utiles` (`modelos.py:105-108`) son contadores. `necesidad social`: no existe.

## Dónde está

`tribal/core/modelos.py:46,68`, `tribal/agents/necesidades.py:35`, `tribal/agents/instinto.py:99,371`,
`tribal/agents/saliencia.py:23,45,52`, `tribal/sim.py:463,915,1485,1904,1978`,
`tribal/core/acciones.py:57,89,140,178,293,506`, `tribal/culture/grafo.py:193`,
`tribal/culture/transmision.py:41,50,58`, `tribal/config.py:22,61,105`,
`tribal/gate_f2.py:424`, `tribal/sensibilidad.py`, `tribal/gate_f1.py:56`,
`tests/test_divergencia.py:455`, `harness/progress/history.md:2045,2380`.

## Riesgos y sorpresas

- La rama está desfasada: main movió `sim.py` +726 líneas desde la base; conflicto garantizado en los 8 ficheros listados.
- `Grafo.contar` pasa de 2 a 3 claves: rompe las igualdades de dict en `tests/test_arbol.py` (la rama ya las tocó).
- `Estado` pasa a `Literal["activo","apagado","perdido"]`: CLI, informes y `nodos_por_estado` asumen dos estados.
- `pct_fuera_seed`/`pct_fuera_arbol` dividen por activos: perder un nodo sube el KPI sin emergencia nueva (la rama añade `pct_fuera_arbol_estable` para eso, no para el seed).
- El barrido PAPER-009 dice que F1 solo pasa a N=12: subir densidad para el criterio de SOCIAL puede tumbar la puerta F1.

## Sin verificar

- Qué N/radio exacto produce «dos practicantes visibles»: nadie lo ha medido.
- Que el resto de tests de la rama pasen; solo tengo el informe del implementer (1 fallo, `test_divergencia`).
- Las líneas citadas de la rama (las doy de HEAD); el diff de la rama no lo ejecuté.
- Que `medir_puerta` acepte N>15 por config (valida 8-15) sin pasar por `sensibilidad`.
