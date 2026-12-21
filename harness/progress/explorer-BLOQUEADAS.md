# explorer · BLOQUEADAS

- **Fecha:** 2026-12-21
- **Veredicto:** ok

# explorer · BLOQUEADAS

- **Fecha:** 2026-12-21
- **Veredicto:** ok

## Respuesta

Las 6 están `blocked` **con motivo** en `harness/featureslist.json`. Ninguna es desbloqueable ahora por un implementer con criterios claros: todas esperan una decisión (de usuario o de diseño) ya tomada en contra, o son historial de una puerta que ya cerró otra feature. `history.md:3187` lo dice explícitamente: «Los 5 blocked son decisiones previas con motivo, no trabajo pendiente»; `history.md:3495` confirma que ART-ANIMACION quedó bloqueada a propósito en el cierre final.

### F1-004 — Puerta F1 a F2: emergencia no trivial sin LLM
- **Criterios literales** (`featureslist.json:228-233`): e2e con semilla fija, sin LLM, crea ≥1 nodo con origen ≠ árbol (interacción por imitación) tras N ticks; comparativo crisis/calma difiere en proporción de intentos divergentes y nodos nuevos; `report culture --json` muestra nodo nivel 1 o 2; `pytest -q` en verde y gate `success=true`.
- **Bloqueo**: decisión del líder a petición del usuario (`lider-F1-004.md:9-15`, `blocked_reason` :240). Los cuatro canales (penalización al comer, sed extra, ventaja reproductiva, plasticidad numérica) eran fitness por decreto; además sequía favorable por `UMBRAL_REPRODUCCION_CRISIS=30`/`ENERGIA_CRIA=80`. `reviewer-F1-004.md:126-150` encontró que el efecto real era ruido gaussiano a toda cría en crisis (`sim.py:284`), sin test, con la imitación contada como innovación. Árbol revertido a F1-003.
- **Falta**: la decisión de diseño ya está tomada (la divergencia solo decide conducta) y la puerta ya la cerró F1-006 (`done`).
- **Desbloqueable**: no. Los 4 criterios ya pasaban con `670 passed`; lo que falla es el mecanismo, y arreglarlo es repetir EMER-001 → F1-005 → F1-006. No hay toques mínimos nuevos.

### EMER-001 — Selección real: la divergencia solo decide conducta
- **Criterios literales** (`featureslist.json:568-577`): sin ningún canal que premie el rasgo; crisis baja capacidad de carga y bonus igual para quien conoce; umbral de cría en crisis ≥ calma y cría sin energía neta; test nacimientos/1000 ticks donde crisis no es el régimen favorable; test de mecanismo (descubridor rinde mejor, divergente sin descubrir rinde igual que conformista); barrido 10×8000 publicado entero, sube ≥8/10, no baja, crisis no más poblada en ≥6/10; pytest + gate.
- **Bloqueo**: criterio del barrido no alcanzado (`implementer-EMER-001.md:28,31-49`): div% sube 2/10, empata 7, baja 1; crisis no más poblada 5/10. Con un solo cruce alcanzable (`raedera`) la ventaja es evento único, la habilidad se transmite a conformistas y `heredar` promedia divergencia hacia 0.5.
- **Falta**: más combinaciones alcanzables o selección sin editar el genoma → decisión de diseño. El código correcto ya quedó en el árbol como base de CONNECT-001, DIVERGENCIA-002 y FIX-ENERGIA.
- **Desbloqueable**: no. Exige el ≥8/10 de `div%`, que el mecanismo no da (2/10 aquí, 4/10 en F1-005). El usuario ya cambió la medida a `S_fecundidad` y eso es F1-006 (`done`). No tocar código.

### REFINE-001 — Refinamiento del sistema según la hoja de ruta
- **Criterios literales** (`featureslist.json:655-660`): hoja de ruta en `vault/01_PROYECTO/refinamiento-hoja-de-ruta.md`; cada eje como feature propia con test de consecuencia observable, no decorado; utilidad situacional y prestigio (ejes 1 y 2) antes que el resto; no empezar hasta cerrar EMER-001, F2 y F3.
- **Bloqueo**: `blocked_reason` :663 — «absorbida por features concretas (UTIL-001, AMB-001, F2-004, SOCIAL, MEDIR-LLM, RAMAS-EMERGENTES); su criterio esperaba EMER-001, bloqueado para siempre». F2 y F3 sí cerraron; EMER-001 nunca.
- **Falta**: ninguna infraestructura ni credencial. Falta una decisión administrativa del usuario (descartar/revivir), porque el criterio 4 exige un prerequisite que nunca se cerrará.
- **Desbloqueable**: no por implementer. El trabajo ya está hecho pieza a pieza; abrirla sólo para marcarla `done` sería maquillar el criterio 4. Sin ficheros que tocar.

### F1-005 — Puerta F1 a F2 con selección por conducta
- **Criterios literales** (`featureslist.json:712-720`): test de mecanismo; divergente sin descubrir rinde como conformista; barrido 1..10 completo (8000 ticks, calma/crisis) con div%, media/sigma, nacidos, nodos, población y extinciones; proporción sube ≥8/10 y no baja en ninguna; crisis no favorable (población crisis ≤ calma en ≥6/10 y no más extinciones); ningún canal premia el rasgo (test lee constantes); arquitectura.md y README documentan mecanismo y barrido; pytest + gate.
- **Bloqueo**: `blocked_reason` :731 — el usuario corrigió la medida primaria a `S_fecundidad` en la descendencia (el `% de vivos` es binomial y ruidoso con 12 fundadores); con la corrección da 7/10 y 7/10, pero el texto de F1-005 sigue exigiendo `div% ≥8/10`. Sustituida por F1-006. `implementer-F1-005.md:43-49`: SENAL `True`, `div%` sube 4/10 → `PASA False`; con N=50 S se refuerza pero `crisis ≤ calma` cae a 4/10.
- **Falta**: la decisión del usuario ya tomada (cambio de medida), no código. El trabajo (memoria condicional a la migración, métrica S, valoración, `DISTANCIA_MINIMA_MIGRACION=11`) está en el árbol.
- **Desbloqueable**: no. Cumplir el criterio literal exigiría revertir la decisión del usuario; no hay código que escribir. Verificación ya hecha en `implementer-F1-005.md` y cerrada en F1-006.

### HARNESS-MODELOS — Reparto de modelos por subagente en opencode.json
- **Criterios literales** (`featureslist.json:785-790`): `opencode.json` declara `model` por subagente (lider, orquestador, explorer, implementer, doc en `opencode/deepseek-v4.1-flash-free`; reviewer en `opencode-go/deepseek-v4-pro`); modelo global en flash-free; `opencode models` lista ambos IDs y arranca sin error; cambio commiteado para sobrevivir a `git checkout`.
- **Bloqueo**: `blocked_reason` :795 — «Descartada por el usuario: no se edita opencode.json para repartir modelos por subagente. El reparto de modelos se gestiona fuera del backlog». `history.md:3198` la lista entre los 5 blocked con motivo. No hay informe de implementer/reviewer propio.
- **Falta**: revertir un veto explícito del usuario. No es dependencia, credencial ni infraestructura; `opencode.json` ni se ha tocado.
- **Desbloqueable**: no. Ni siquiera con criterios claros: el criterio 4 exige commit (acción destructiva, más confirmación). No tocar.

### ART-ANIMACION — Frames de animación para caminar, comer y enseñar
- **Criterios literales** (`featureslist.json:2044-2049`): el kit sólo tiene 1 frame por dirección; o se generan los frames necesarios o se declara no disponible con motivo; no simular animación con interpolación inventada; si se generan, el render los usa y hay test de que cambia el frame con el tick; suite y gate verdes.
- **Bloqueo**: `blocked_reason` :2053 — 8 rotaciones idle, sin frames de caminar/comer/enseñar; generar arte real exige decisión estética, e interpolar está prohibido por el criterio 3. `explorer-AUDITORIA.md:11` y `docs/art/README.md:158` confirman que no hay animación; `history.md:3508` deja constancia en el cierre final.
- **Falta**: arte nuevo (varios frames por dirección) + decisión estética del usuario. La rama «declarar no disponible con motivo» ya está ejercida en el `blocked_reason` y en `history.md`.
- **Desbloqueable**: no por implementer. Tocar `render.py` para interpolar sería exactamente lo que el criterio 3 prohíbe; generar frames es trabajo de arte, no de código. Sin toques mínimos ni verificación nueva.

## Dónde está

- `harness/featureslist.json:225-241` (F1-004) · `:565-586` (EMER-001) · `:652-664` (REFINE-001) · `:709-732` (F1-005) · `:782-796` (HARNESS-MODELOS) · `:2041-2054` (ART-ANIMACION)
- `harness/progress/lider-F1-004.md:9-25` · `reviewer-F1-004.md:126-162` · `implementer-EMER-001.md:28-49,77-81` · `implementer-F1-005.md:43-49,85-89` · `explorer-AUDITORIA.md:11`
- `harness/progress/history.md:3187,3198,3495,3508` (el cierre declara los bloqueos como decisiones, no trabajo pendiente)
- Sustituta cerrada de las tres puertas: `harness/featureslist.json:798-821` (F1-006, `done`) y `history.md:864-908`.

## Riesgos y sorpresas

- Cuatro de estas features (F1-004, EMER-001, F1-005, REFINE-001) tienen el código de su trabajo ya integrado en features `done`; «desbloquearlas» significaría reabrir decisiones, no implementar.
- Las 6 son `blocked`, no `discarded` (salvo REFINE-001, que está `blocked` pero con motivo de absorción): el arnés distingue ambos estados desde HARNESS-REMOVE; cambiar uno por otro es decisión del usuario vía `harness discard/revive`.
- F1-005 y EMER-001 parecen «casi hechas» (`pytest` y gate en verde en sus informes): el fallo es del criterio de medida (`div%` vs `S_fecundidad`), no de la puerta técnica.
- ART-ANIMACION está fuera del alcance del cierre final a propósito: no es deuda de código ni se maquilló con un 0.0.
- No existe ningún informe `*-REFINE-001.md`, `*-HARNESS-MODELOS.md` ni `*-ART-ANIMACION.md`: sus motivos viven sólo en `blocked_reason` y `history.md`.

## Sin verificar

- No releí `vault/01_PROYECTO/refinamiento-hoja-de-ruta.md`: doy por buena la referencia del `blocked_reason` de REFINE-001.
- No comprobé si los IDs `deepseek-v4.1-flash-free` / `deepseek-v4-pro` existen hoy en `opencode models`: HARNESS-MODELOS está vetada por decisión, no por disponibilidad.
- No inspeccioné el contenido actual de `docs/art/` ni el JSON del kit: la conclusión sobre los frames sale de `explorer-AUDITORIA.md` y del `blocked_reason`, no de una lectura directa de los PNG.
- No ejecuté tests ni gate: diagnóstico en solo lectura sobre `featureslist.json`, `history.md` y los informes de progreso.
