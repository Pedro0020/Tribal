# implementer · PAPER-014

- **Fecha:** 2026-11-28
- **Veredicto:** ok

## Qué cambié

- `tribal/culture/graphlets.py`: corregida la lectura del nulo. Se elimina el `z_distancia` sesgado por convexidad y se añade la banda **leave-one-out** (`z_loo`, `rango_loo`, `fuera_banda`) sobre los 21 grafos (20 nulos + real). El informe se memoiza por estructura (`lru_cache`) y el tope baja de 100.000 a `MAX_MOTIVOS = 20.000`.
- `tests/test_paper_przulj_2007.py`: añadidos tests de normalización exacta (camino de 4 nodos, k=3 → 0.5; camino de 6, k=3 → 0.2), de tipos `ABA` vs `ABC`, y de reproducción de las cifras publicadas + banda LOO.
- `docs/papers/manifest.json`: cifras corregidas, lectura LOO, rango por semilla y límite de proporción interna/cruzada del nulo.
- `vault/01_PROYECTO/veredicto-przulj-2007.md`: sección de números reescrita con la corrida exacta, tabla de z máxima por semilla y lectura LOO.
- `README.md`: párrafo actualizado con cifras corregidas, LOO, rango entre semillas, límite del nulo y coste.

## Por qué diferían las cifras anteriores

Las cifras del informe anterior (`0.082197/0.015772/0.003960/0.001266`, `6.6522/22.7122/...`, `53/82/118`) salieron de un sondeo con `SimConfig(seed=42, individuos=12, depredadores=0)`, no del CLI. `report culture --ticks 1200 --seed 42 --crisis` usa la config por defecto (`depredadores=1`), que produce otro conjunto de nodos/aristas con el mismo tamaño (33 nodos, 35 aristas) y, por tanto, otros conteos y distancias. Las cifras correctas del CLI son las que fija ahora `test_las_cifras_publicadas_se_reproducen_y_la_banda_loo_decide`.

## Criterios de aceptación

1. **Metadatos verificados en la copia.** `uv run pytest tests/test_paper_przulj_2007.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita -q` → `1 passed`. Título L7-9 y autora L10; año y DOI no están en el preprint y el manifiesto los deja en `false`.
2. **Distribuciones normalizadas de motivos de 2-5 nodos con tipos.** `uv run pytest tests/test_paper_przulj_2007.py::test_normaliza_por_los_subconjuntos_posibles tests/test_paper_przulj_2007.py::test_aba_y_abc_no_son_el_mismo_motivo tests/test_paper_przulj_2007.py::test_el_tipo_de_nodo_y_de_arista_cambia_el_motivo -q` → `3 passed`. El denominador exacto `C(N,k)` tumba las mutaciones `N` y `1`; `ABA` vs `ABC` tumba ignorar el tipo de nodo; la arista interna vs cruzada tumba ignorar el tipo de arista.
3. **Comparación con árbol inicial y nulos de tamaño/grados conservados.** `uv run pytest tests/test_paper_przulj_2007.py::test_el_nulo_conserva_tamano_tipos_y_grados tests/test_paper_przulj_2007.py::test_el_nulo_no_reproduce_la_estructura_real tests/test_paper_przulj_2007.py::test_compara_con_el_arbol_inicial_y_publica_el_nulo tests/test_paper_przulj_2007.py::test_las_cifras_publicadas_se_reproducen_y_la_banda_loo_decide -q` → `4 passed`. Cifras del CLI (`--ticks 1200 --seed 42 --crisis`): conteos 35/50/77/110; distancias al nulo `0.082576/0.014819/0.003793/0.001109`; z máxima `5.2389/36.4771/27.3005/27.3005`; LOO `9.05/6.7071/3.0131/-0.6484`; fuera en k=2,3,4 y dentro en k=5.
4. **Si no encaja: PDF a `descartados/` + motivo.** No se movió: veredicto `encaja_parcial`, con motivo y límites en el manifiesto y el vault.
5. **Veredicto en `vault/` y manifiesto.** `uv run pytest tests/test_paper_przulj_2007.py::test_los_metadatos_de_la_copia_coinciden_con_la_cita -q` comprueba ambos.
6. **`pytest -q` verde y `harness gate` success=true.** Ver evidencia.

## Evidencia

```
$ uv run pytest -q
........................................................................ [  5%]
........................................................................ [ 10%]
........................................................................ [ 16%]
........................................................................ [ 21%]
........................................................................ [ 26%]
........................................................................ [ 32%]
........................................................................ [ 37%]
........................................................................ [ 43%]
........................................................................ [ 48%]
........................................................................ [ 53%]
........................................................................ [ 59%]
........................................................................ [ 64%]
........................................................................ [ 70%]
........................................................................ [ 75%]
........................................................................ [ 80%]
........................................................................ [ 86%]
.............................s.ssssssssssss..s.......................... [ 91%]
........................................................................ [ 96%]
.........................................                                [100%]
1323 passed, 15 skipped in 584.40s (0:09:44)
```

```
$ uv run ruff check tribal/ tests/ agents/ tools/
All checks passed!

$ uv run ruff format --check tribal/ tests/
120 files already formatted

$ uv run mypy tribal/ tests/
Success: no issues found in 120 source files
```

```
$ uv run python -m agents --json run harness gate
{
  "success": true,
  "agent": "harness",
  "action": "gate",
  "message": "ENTORNO LISTO — se puede trabajar.",
  "data": {
    "ready": true,
    "errors": 0,
    "warnings": 0,
    "checks": [
      {"status": "ok", "check": "python", "detail": "./.venv/Scripts/python.exe 3.12"},
      {"status": "ok", "check": "uv", "detail": "uv 0.10.7 (08ab1a344 2026-02-27)"},
      {"status": "ok", "check": "venv", "detail": ".venv presente"},
      {"status": "ok", "check": "AGENTS.md", "detail": "presente"},
      {"status": "ok", "check": "featureslist.json", "detail": "presente"},
      {"status": "ok", "check": "current.md", "detail": "presente"},
      {"status": "ok", "check": "history.md", "detail": "presente"},
      {"status": "ok", "check": "subagentes", "detail": "lider, implementer, reviewer, explorer"},
      {"status": "ok", "check": "featureslist", "detail": "92 features · 18 pending · 1 in_progress · 60 done · 5 blocked · 8 discarded"},
      {"status": "ok", "check": "siguiente tarea", "detail": "PAPER-014 — Przulj (2007) - graphlet degree distribution [in_progress]"},
      {"status": "ok", "check": "paquete", "detail": "tribal/ presente (project.yml)"},
      {"status": "ok", "check": "pyproject", "detail": "presente"},
      {"status": "ok", "check": "tests", "detail": "60 ficheros de test"},
      {"status": "ok", "check": "pytest", "detail": "667 passed in 504.20s (0:08:24)"}
    ]
  },
  "warnings": [],
  "needs": []
}
```

```
$ uv run python -m tribal report culture --json --ticks 1200 --seed 42 --crisis
{
  "conteos": {"2": 35, "3": 50, "4": 77, "5": 110},
  "distancia_inicial": {"2": 0.023798, "3": 0.006924, "4": 0.002426, "5": 0.000759},
  "distancia_nulo": {"2": 0.082576, "3": 0.014819, "4": 0.003793, "5": 0.001109},
  "z": {"2": 5.2389, "3": 36.4771, "4": 27.3005, "5": 27.3005},
  "z_loo": {"2": 9.05, "3": 6.7071, "4": 3.0131, "5": -0.6484},
  "rango_loo": {"2": 1, "3": 1, "4": 2, "5": 13},
  "fuera_banda": {"2": true, "3": true, "4": true, "5": false},
  "motivos_separados": {"2": 9, "3": 8, "4": 13, "5": 12}
}
```

## Qué falta

- El nulo **no conserva** la proporción de aristas internas/cruzadas: real 28/7 en la corrida 42/1200; parte de la separación tipada viene de ahí y se declara como límite. Conservarla exigiría swaps que respeten el tipo de arista y recalcular todas las cifras.
- El veredicto sigue siendo **encaja parcial**: no se implementan las 73 órbitas de automorfismo ni la medida de acuerdo entre redes; la firma tipada y `C(N,k)` son una adaptación nuestra.
- El `z` máximo por motivo no es estable entre semillas (k=4 va de 13.0 a 45.65 con semillas 1-10); la decisión se toma con la banda LOO. La LOO de k=4 es borderline (fuera en 7 de 10 semillas y rango 2/21 en la 42).
- `graphlets` se calcula en `report culture`, no en `resumen()` de cada tick; el cálculo está memoizado por estructura. Coste medido: ~1.8 s la primera llamada de 33 nodos, ~0 s después.
