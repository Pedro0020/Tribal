# explorer · EMERGENCIA-MEDIDA

- **Fecha:** 2026-11-30
- **Veredicto:** ok

# explorer · EMERGENCIA-MEDIDA

- **Fecha:** 2026-11-30
- **Veredicto:** ok

## Respuesta

`kpi-emergencia.md` separa procedencia (el 50 %) de tres dimensiones y **no fija umbrales numéricos**: novedad estructural = graphlets normalizados 2-5, distancia al seed y a grafos nulos; retención = portadores en el pico, transmisiones, vida activa y usos por nodo; efecto conductual = resultado observable de portadores frente a no portadores bajo la misma escasez, con réplicas. El documento pide fijar cualquier umbral antes de correr y publicar distribuciones, no aprobado/suspendido (`kpi-emergencia.md:52-57,116-166`).

Hoy hay más código del que dice el documento: la novedad está implementada dos veces (`novedad.py` con archivo Jaccard y `graphlets.py` contra `arbol.ARBOL` y 20 nulos), la trayectoria está persistida y el efecto se publica como asociación. Pero la retención sigue sin indicador y el efecto carece de contrafactual. Los documentos `kpi-emergencia.md §5` y `arquitectura.md §8.1` están desfasados: afirman «no hay graphlets» y «efecto sin medida» cuando el código ya los tiene (`graphlets.py`, `efecto.py`).

Las **7 formas en 1200 ticks** son diversidad acumulada (tamaño del archivo de huellas distintas), no el valor de novedad: la distancia mínima es 0 en cuanto no cambia la huella y las 7 aparecen en los primeros ~50 ticks; la pendiente final es 0 (`README.md:1067-1068,1091-1095`; `history.md:2419,2509`).

No hay intento previo que mida las tres a la vez. `KPI-EMERGENCIA` cerró solo el documento; `PAPER-011/012/013/014` implementaron una pieza cada uno. `EMERGENCIA-MEDIDA` sigue `pending` y sus criterios están parcialmente pre-satisfechos (`featureslist.json:1719-1735`).

## Dónde está

**1. Las tres dimensiones**
- Definición y tabla: `vault/01_PROYECTO/kpi-emergencia.md:46-57`.
- Novedad: graphlets normalizados, distancia al seed y nulos: `:55`, `:116-132`.
- Retención: portadores, transmisiones, vida activa y usos: `:56`, `:134-147`.
- Efecto: portadores vs no portadores bajo la misma escasez, réplicas: `:57`, `:149-157`.
- Sin umbral universal; fijarlo antes y publicar distribución: `:159-166`.
- Investigación de origen: `investigacion-bibliografica-tribal.md:81-115,436`.

**2. Novedad estructural**
- Descriptor: una `rama:<etiqueta>` por clúster activo y una `arista:<rama_i>-><rama_j>` por prerrequisito entre clústeres distintos; aristas internas no cuentan: `tribal/culture/novedad.py:52-68`.
- Distancia Jaccard y archivo FIFO 200 deduplicado; novedad = distancia mínima; sin archivo = `None`: `novedad.py:71-110`.
- Publicación: `novedad.py:122-141`; se mide al final de cada tick y se persiste: `tribal/sim.py:588,1680-1695,705-712,861-866`.
- Graphlets: subgrafos conexos inducidos 2-5, normalizados por `C(N,k)`, firma con clúster y arista `=`/`x`: `tribal/culture/graphlets.py:2-35,51-74`; `estructura`: `:95-107`; nulo: `:243-274`; referencia inicial = catálogo completo `ARBOL`, no el seed: `:276-282`; informe: `:364-378`.
- Publicación solo en `report culture --json`: `tribal/cli.py:1327`; no está en `resumen()` ni en la base.
- Cifras: 33 nodos/35 aristas, distancias al nulo 0.082576/0.014819/0.003793/0.001109, LOO pares z=9.05, tríos 6.71, cuádruplas 3.01, quíntuplas -0.65 (`README.md:1107-1119`; golden en `tests/test_paper_przulj_2007.py:215-258`).
- «7 formas»: tamaño del archivo de descriptores distintos, no 7 clústeres ni 7 novedades (`harness/progress/explorer-RAMAS-E2E.md:19,22`).

**3. Retención**
- Qué guarda la serie: `Muestra(tick, novedad, complejidad, potencial_ecologico, estructuras)`: `trayectoria.py:73-81`; muestreo cada 10 ticks, tope 300: `:57-70`.
- `novedad` = distancia del último tick al archivo (no mínimo/medio del intervalo); `complejidad` = `len(huella)`; `potencial_ecologico` = clústeres con nodo activo con efecto cuyo portador vivo sabe la habilidad: `trayectoria.py:84-107,136-149`.
- Estancamiento = pendiente de formas acumuladas por 100 ticks; `None` sin dos ventanas: `:110-117,165-205`.
- Persistencia: `:207-240`; contadores en `sim.py:705-712`.
- **No hay medida de cuánto se mantiene un nodo/forma**: `estructuras` cuenta cuándo aparecen, no cuánto duran; `potencial_ecologico` es una foto por muestra, no longevidad.
- Lo que sí hay por nodo: `tick`, `estado`, `tick_apagado`, `motivo_apagado`, `imitado`, `imitadores`, `ultimo_imitador`, `imitaciones_tick` (`tribal/store/esquema.py:109-127`) y `popularidad` = usos (`repositorio.py:232-255,440-469`). La vida activa es calculable (`tick_apagado - tick`) pero no se publica.

**4. Efecto conductual**
- Asocia, por nodo activo con `beneficios.perfil_de`, `utilidad_media`, número de portadores y energía media de portadores al terminar: `tribal/culture/efecto.py:36-70`.
- Declara explícitamente que es asociación, sin contrafactual ni índice: `efecto.py:30-33`; test que fija las claves y prohíbe puntuación: `tests/test_paper_pugh_2016.py:192-202`.
- Solo entran nodos con perfil de efecto (catálogo y combinaciones); tradiciones quedan fuera (`efecto.py:41-50`).
- **Ablación existente no sirve para un nodo**: `ablacion.CANALES` corta 7 canales globales (`llm`, `ensenanza`, `imitacion`, `combinacion`, `interaccion`, `persona`, `relato`) y lo hace con flags de `SimConfig` (`tribal/culture/ablacion.py:50-92,286-364`, `:340`). No hay switch por nodo ni comparación portador/no portador; además `Lado` solo publica KPI y eventos, no efecto (`:99-122`).

**5. Medido hoy / no medido**
- Medido: `pct_fuera_seed` y `pct_emergentes` en `grafo.py:212-241`; `kpi.py:145-177,182`; `report kpi` (`tests/test_kpi.py:86-120,194-210`).
- El documento dice: novedad «No», retención «Parcial», efecto «No» (`kpi-emergencia.md:55-57`); y «no hay graphlets» (`:116-132`). La arquitectura repite el estado (`arquitectura.md:598-602`); `objetivo.md:82,90` exige las tres.
- Realidad del árbol: novedad por archivo y graphlets ya medidas; efecto medido solo como asociación; retención sin indicador. La contradicción documento/código es el hallazgo principal.

**6. Telemetría disponible**
- Persistido: `mundo.nodos_semilla` como lista de ids (`esquema.py:54`), nodos y aristas (`:109-135`), `telemetria` solo población/divergentes/nodos/aristas/energía/sed (`:157-167`), `contadores` JSON con archivo de novedad y serie de trayectoria (`sim.py:705-712`).
- Nodos apagados con motivo: `sin portadores` tras 120 ticks (`transmision.py:41-43,58-79`); `sin imitaciones` tras 1200 ticks (`tradiciones.py:48-50,142-160`).
- `Grafo.a_json` expone `tick`, `estado`, `tick_apagado`, `motivo_apagado` por nodo (`grafo.py:290-302`); `report culture` añade `activos`/`apagados` (`cli.py:1304-1306`).
- No persistido: graphlets (se recalcula), efecto (se recalcula), y **no hay serie de portadores por tick**; `transmision.portadores` solo da el presente (`transmision.py:50-55`).

**7. Tests existentes**
- `test_paper_lehman_stanley.py:89-168` fija: nodo redundante = novedad 0; clúster/arista nueva > 0; tope 200 y persistencia; `:186` claves exactas de `novedad`.
- `test_paper_dolson_2019.py:103-158` fija pendiente 0/positiva/None y tope; `:160-210` complejidad vs tamaño y acumulado; `:239-265` 12 muestras a 120 ticks y reanudar; `:273-287` 13 claves exactas de `trayectoria`.
- `test_paper_przulj_2007.py:100-173` fija conteos/firmas tipadas; `:175-196` nulo conserva grados; `:199-212` referencia `ARBOL` y claves; `:215-258` cifras doradas seed 42; `:267-276` 8 claves exactas de `graphlets`.
- `test_paper_pugh_2016.py:86-134` fija que útil no gana novedad y nueva no gana efecto; `:192-202` claves de `efecto` y ausencia de índice.
- `test_transmision.py:69-121,195` fija apagado sin portadores, supervivencia con enseñanza y determinismo; `test_tradiciones.py:99-132` fija apagado sin imitaciones y umbral de 5.
- `test_cli_run.py:12-97` fija el conjunto exacto de claves del `run --json`; **no incluye `graphlets`**.

**8. Riesgos para la puerta**
- `test_divergencia.py:455-470`: 5 semillas × 8000 ticks exige `(extinciones_calma, extinciones_crisis) == (1,1)` y crisis ≤ calma en ≥3/5. Cualquier cambio de dinámica o consumo de RNG lo mueve; una métrica de solo lectura que no sortee no debería tocarlo.
- `test_final.py:36-83`: 10 semillas × 1200 ticks, dos procesos, exige bytes idénticos y `pct_* > 0`. Añadir métricas al `resumen()` obliga a serialización determinista y multiplica el coste si se calculan graphlets (20 nulos) en `run`.
- Sets exactos que rompen al añadir claves: `test_cli_run.py:97` (top-level), `test_paper_lehman_stanley.py:186` (4 de novedad), `test_paper_dolson_2019.py:273-287` (13 de trayectoria), `test_paper_przulj_2007.py:267-276` (8 de graphlets), `test_paper_pugh_2016.py:193` (2 de efecto), `test_final.py:70` y `test_kpi.py:200` (4 hitos).
- `Grafo.a_json` ordena por `(rama,nivel,id)` (`grafo.py:277`): una etiqueta nueva o un nodo cambia el orden y cualquier comparación byte a byte.
- `test_paper_przulj_2007.py:226-258` fija las cifras publicadas del seed 42; tocar `Nodo.rama`, filtro de activos o aristas las rompe.
- El árbol de trabajo tiene DIFUSION sin commitear (`tribal/sim.py +38`): los números de línea de `sim.py` posteriores a ~1668 están desplazados respecto a HEAD.

**9. Intentos previos**
- `KPI-EMERGENCIA` (done): solo documento y docstrings; cierra diciendo que las tres siguen sin medirse (`implementer-KPI-EMERGENCIA.md:193`; `history.md:2145-2150`).
- `PAPER-011` (novedad/archivo), `PAPER-012` (efecto asociado), `PAPER-013` (trayectoria), `PAPER-014` (graphlets): cada uno mide una pieza, ninguno las tres.
- `veredicto-larooij-tornberg-2025.md:152-168` lista «métrica de retención/conductual» como pendiente.
- No existe `harness/progress/explorer-EMERGENCIA-MEDIDA.md` ni implementer/reviewer de esta feature.

## Riesgos y sorpresas

- **La premisa del ticket está desactualizada.** Los criterios piden graphlets contra el seed y efecto medido/no medible; graphlets ya existe pero compara contra `ARBOL`, no contra el seed persistido, que sigue siendo una lista de ids (`grafo.py:61-67`; `esquema.py:14-17`; `graphlets.py:276-282`; `veredicto-przulj-2007.md:62-66`).
- **Novedad y diversidad están mezcladas en la cifra publicada.** `distancia_min` es novedad; `archivo`/`estructuras`/«7 formas» son diversidad acumulada. El README y el histórico publican la segunda como si midiera la primera.
- **La retención no tiene serie de portadores.** `imitadores` es un conjunto de ids únicos y `imitaciones_tick` una lista de eventos; no hay `carrier_count` por tick, así que «portadores en el pico» no se puede reconstruir con lo persistido.
- **El efecto no es contrafactual y la ablación no baja a nodo.** `ablacion.py` solo apaga canales globales; comparar portadores y no portadores exige una corrida A/B con el nodo desactivado, que hoy no existe.
- **Añadir `graphlets` a `resumen()` es caro.** 20 nulos por tamaño, memoizados por proceso (`graphlets.py:64-74,381-408`); en `test_final` serían 20 corridas × 10 semillas.

## Sin verificar

- No ejecuté la suite ni una partida: las cifras (7 formas, 33 nodos, distancias) son leídas de README, vault e informes, no reproducidas por mí.
- No comprobé si `report culture --db` reutiliza la partida guardada o vuelve a simular; solo leí que sin `--db` crea una simulación nueva (`cli.py:1292-1294`).
- No verifiqué que no exista otra vía de ablación por nodo fuera de `ablacion.py`; solo revisé `CANALES` y `correr`.
- Los números de línea de `tribal/sim.py` son del árbol de trabajo con DIFUSION sin commitear; en HEAD pueden estar desplazados.
