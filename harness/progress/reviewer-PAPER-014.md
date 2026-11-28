# reviewer · PAPER-014

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado

# reviewer · PAPER-014 (ronda 2)

- **Fecha:** 2026-11-28
- **Veredicto:** aprobado
- **Certeza:** 0.9

## Criterios

1. **Metadatos verificados — CUMPLIDO.** La copia `docs/papers/md/przulj-2007.md` trae título en L8-9 y autora en L10; no contiene `2007` ni `10.1093/bioinformatics/btl301`. Es el preprint de arXiv (`0901.4589`), así que `anio=false`/`doi=false` en el manifiesto es correcto. `fuente` apunta a L7-9/L10. Test de metadatos: `1 passed`.

2. **Distribuciones normalizadas tipadas — CUMPLIDO.** Conteo de subgrafos conexos **inducidos** 2-5 validado otra vez contra fuerza bruta en 200 grafos aleatorios (coincide en k=2..5). La firma incluye clúster de nodo y arista `=`/`x`, y divide por `C(N,k)`. La adaptación está declarada (docstring, campo `normalizacion`, vault §5). Las cuatro mutaciones caen:
   - ignorar tipo de arista → `test_el_tipo_de_nodo_y_de_arista_cambia_el_motivo` (solo);
   - ignorar tipo de nodo → `test_aba_y_abc_no_son_el_mismo_motivo` + `test_las_cifras_publicadas_se_reproducen_y_la_banda_loo_decide`;
   - denominador `N` → `test_normaliza_por_los_subconjuntos_posibles` + el de cifras;
   - denominador `1` (conteo crudo) → los mismos dos.
   Cada comportamiento tiene test dedicado; el de cifras también cae porque la mutación cambia las distribuciones (detección extra, no un fallo).

3. **Comparación con árbol inicial y nulos — CUMPLIDO.** Árbol = `arbol.ARBOL` (23 nodos). Nulo determinista (misma semilla → misma réplica) y conserva tamaño, tipos de nodo y grados de entrada/salida, sin self-loops ni duplicados. La lectura ya no usa `z_distancia` (sin rastro en código/docs): se sustituye por banda **leave-one-out** de 21 distribuciones (20 nulos + real). Reimplementé la fórmula desde cero con las mismas réplicas y coincide: `z_loo 9.05 / 6.7071 / 3.0131 / -0.6484`, `rango 1/1/2/13` de 21, `fuera_banda True/True/True/False`. El real se separa en k=2, 3 y (borderline) 4; no en k=5.

4. **Descartar el PDF si no encaja — CUMPLIDO (no aplica).** Veredicto `encaja_parcial`; el PDF sigue en `docs/papers/pdf/` y el motivo/límites están en manifiesto y vault.

5. **Veredicto en vault y manifiesto — CUMPLIDO.** `vault/01_PROYECTO/veredicto-przulj-2007.md` y `docs/papers/manifest.json` (`veredicto_graphlets`) reescritos con la corrida exacta, la lectura LOO, la tabla de dispersión y el límite del nulo.

6. **`pytest -q` verde y `harness gate` success=true — CUMPLIDO.** `harness gate` ejecutado en esta sesión: `success=true`, `667 passed in 543.74s`. `uv run pytest agents/tests -q`: `656 passed, 15 skipped` → total 1323, igual que el informe. `ruff check` y `ruff format --check`: 120 ficheros, en verde. `mypy tribal/ tests/`: 120 ficheros, sin issues. `test_cli_run`, `novedad`, `trayectoria`, `test_final`, `test_divergencia`, `test_kpi`: 78 passed.

## Verificación de los cuatro bloqueantes de la ronda 1

1. **Cifras reproducidas.** CLI por defecto (`report culture --json --ticks 1200 --seed 42 --crisis`, individuos=12) y con `--config docs/config-ejemplo.json` dan exactamente lo publicado: conteos 35/50/77/110; tipos 9/17/33/54; distancias al inicial `0.023798/0.006924/0.002426/0.000759`; al nulo `0.082576/0.014819/0.003793/0.001109`; z `5.2389/36.4771/27.3005/27.3005`; separados 9/8/13/12. **Explicación `depredadores` confirmada**: con `SimConfig(seed=42, individuos=12, depredadores=0, crisis=True)` sale el conjunto antiguo exacto (53/82/118, `0.082197/0.015772/0.003960/0.001266`, `6.6522/22.7122/27.3005/27.3005`, separados 7/9/16/13). El CLI usa `depredadores=1`, de ahí la discrepancia anterior.
2. **LOO correcta.** Fórmula comprobada leyendo `_banda_loo` y reimplementándola: para cada uno de los 21, media de los otros 20, distancia del held-out y z frente a las distancias de esos otros a la misma media. Coincide al cuarto decimal con lo publicado. `z_distancia` no aparece en código, tests, README, vault ni manifiesto (solo en los informes históricos de ronda).
3. **Los tests muerden.** Ver criterio 2: las cuatro mutaciones caen; el tipo de arista cae solo en su test y las otras tres en su test dedicado (más el de cifras).
4. **Dispersión publicada y coherente.** Reproduje semillas 1-10: la tabla del vault coincide (k=2 5.2389–8.0741; k=3 14.6206–36.4771; k=4 13.0–45.6537; k=5 18.1238–41.0654). LOO por semilla: k=2 6.76–12.12, k=3 6.11–9.06, k=4 1.30–3.06, k=5 siempre negativa; fuera en 10/10, 10/10, 7/10 y 0/10. Coincide con lo escrito.

## Otras comprobaciones

- **Límite del nulo**: real 28 aristas internas / 7 cruzadas; el nulo no conserva esa proporción. Escrito en vault §3/§5, `manifest.json` (`no_sostiene`), README y el informe del implementer.
- **Coste**: informe de 33 nodos ≈2.35 s en frío y 0 s memoizado (`lru_cache`); el tope `MAX_MOTIVOS=20.000` acota k=5 (grafo denso de 60 nodos/300 aristas: k=5 ≈10 s y `truncado=true`; k=4 ≈1.5 s). `acotado`/`truncado` se publican.
- **Determinismo**: dos corridas CLI separadas dan el mismo `graphlets`; estable con `PYTHONHASHSEED` distinto.
- **Diff acotado**: solo `tribal/culture/graphlets.py`, `tribal/cli.py`, `tests/test_paper_przulj_2007.py`, `docs/papers/manifest.json`, `vault/.../veredicto-przulj-2007.md`, `README.md` y el estado del arnés (`featureslist.json`/`current.md`, gestionado por `harness start`). Sin refactors ni reformateos ajenos.

## Certeza

Certeza: 0.9

Alta porque ejecuté el gate en esta sesión (667 passed), ruff/format/mypy en verde, reproduje las cifras por dos vías (CLI por defecto y config de ejemplo), confirmé la explicación `depredadores=0` con el conjunto antiguo exacto, reimplementé la LOO y comprobé que las cuatro mutaciones caen en su test. Bajaría a 0.75 por dos motivos no bloqueantes: k=4 es borderline (fuera en 7/10 semillas, rango 2/21) y el payload JSON de `report culture` no lleva el aviso del límite del nulo. No baja más porque ninguna de las dos invalida el veredicto ni las cifras publicadas.

## Bloqueantes

_(ninguno)_

## No bloqueante

- **k=4 borderline**: README y `manifest.json` dicen «fuera en k=4» sin el matiz 7/10 que sí está en el vault. Conviene añadirlo para que las tres piezas cuenten lo mismo.
- **Aviso del nulo solo en prosa**: `report culture --json` publica `normalizacion` pero no un campo de límites; quien consuma solo el JSON no ve que el nulo no conserva la proporción interna/cruzada. Un campo `limites`/`aviso` lo haría explícito.
- **Réplicas por tamaño**: `replicas_dist` genera un nulo nuevo por (réplica, tamaño) — 80 nulos, no 20 — y `_banda_loo` los llama «21 grafos». Es válido (cada tamaño tiene su muestra nula) pero el comentario/docstring puede leerse como si fueran los mismos 21 grafos en los cuatro tamaños; aclararlo o generar una réplica y derivar los cuatro tamaños ahorraría trabajo.
- **`lru_cache` devuelve el dict mutable**: un consumidor que lo modifique corrompería la entrada cacheada. Documentar solo-lectura o devolver copia.
- **Coste en grafo denso**: con 60 nodos/300 aristas el informe completo sigue en minutos (k=5 ≈10 s × 21); con la partida real (33 nodos, 35 aristas) es ~2.3 s. El tope existe y se declara, así que no bloquea.
- **Secrets scan**: los 13 hallazgos son fixtures preexistentes en `agents/tests/test_redaction.py` y `agents/tests/test_secrets_agent.py`; no hay secretos ni rutas absolutas en el diff de PAPER-014.
