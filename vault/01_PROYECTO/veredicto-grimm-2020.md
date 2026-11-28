# Grimm et al. (2020): el ODD como descripción reproducible

> Documento de veredicto. Nace de `PAPER-016` y del apartado 6 de
> `investigacion-bibliografica-tribal.md`: el protocolo ODD no mide el modelo,
> lo describe para que otro pueda reconstruirlo. Este paper es la segunda
> actualización del protocolo y la copia que se cita está en el repositorio.
> El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`. La descripción resultante, elemento por
> elemento, está en [`odd-tribal.md`](odd-tribal.md).

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/grimm-2020.md`, la conversión de la
copia descargada —no en una ficha externa—:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *The ODD Protocol for Describing Agent-Based and Other Simulation Models: A Second Update to Improve Clarity, Replication, and Structural Realism* | L1-4 |
| Autores | Volker Grimm, Steven F. Railsback, Christian E. Vincenot, Uta Berger, Cara Gallagher, Donald L. DeAngelis, Bruce Edmonds, Jiaqi Ge, Jarl Giske, Jürgen Groeneveld, Alice S. A. Johnston, Alexander Milles, Jacob Nabe-Nielsen, J. Gareth Polhill, Viktoriia Radchuk, Marie-Sophie Rohwäder, Richard A. Stillman, Jan C. Thiele y Daniel Ayllón | L5-10 |
| Año y revista | *Journal of Artificial Societies and Social Simulation* 23(2) 7, 2020; recibido 08-11-2019, aceptado 16-02-2020, publicado 31-03-2020 | L41-48 |
| DOI | `10.18564/jasss.4259` | L42, L66 |

PDF: `docs/papers/pdf/grimm-2020.pdf` (797 733 bytes, descargado de
`http://jasss.soc.surrey.ac.uk/23/2/7/7.pdf`). Se cita con esos cuatro campos;
no se ha usado ninguna cifra del paper que no esté también en la copia.

## 2. Veredicto: encaja como documentación, no como validación

El paper define ODD como un **protocolo de descripción** con siete elementos
—propósito y patrones; entidades, variables y escalas; visión de procesos y
planificación; conceptos de diseño; inicialización; entradas; submodelos— y
añade en esta segunda actualización la razón de diseño, la narrativa del modelo
y la evaluación de su idoneidad. Su propia tesis es que un ODD completo permite
**reimplementar** el modelo sin acceso al código (L50-71), no que demuestre que
el modelo sea correcto.

Para Tribal eso encaja en un uso concreto: escribir de una vez lo que el motor
ya hace —paso continuo, hilo asíncrono del LLM, caducidad de respuestas, reglas
de transmisión y criterio SQL— con referencia a fichero y función, para que la
descripción sea reproducible. Lo que **no** hace es sustituir a la validación:
la puerta sigue siendo `pytest` más la consulta SQL de `objetivo.md` §3.2, y la
emergencia cultural sigue exigiendo las tres dimensiones de `kpi-emergencia.md`
(novedad estructural, retención y efecto conductual).

## 3. Cómo encaja en el repositorio

| Elemento ODD 2020 | Dónde queda en Tribal |
|---|---|
| 1. Purpose and patterns | `odd-tribal.md` §1: qué se quiere describir y qué patrones sirven de criterio |
| 2. Entities, state variables and scales | `odd-tribal.md` §2: `Mundo`, `Individuo`, `Parche`, `Nodo`, `Diario`, `ColaLLM`; rejilla 60×34, tick entero |
| 3. Process overview and scheduling | `odd-tribal.md` §3: `Simulacion.step`, `ui/app.py::bucle`, hilo `tribal-llm`, ventana de 180 ticks |
| 4. Design concepts | `odd-tribal.md` §4: los 11 conceptos, incluidos los que no aplican |
| 5. Initialization | `odd-tribal.md` §5: `sim.crear`, `mundo.crear`, seed de 6 nodos |
| 6. Input data | `odd-tribal.md` §6: configuración, semilla y respuestas del LLM |
| 7. Submodels | `odd-tribal.md` §7: necesidades, acciones, instinto, recursos, depredador, cultura y LLM |
| Observation / analyses | `odd-tribal.md` §8: `resumen()`, telemetría, `report kpi` y la consulta SQL |

El ODD no descubre mecanismos nuevos: ordena y verifica los que ya están. Si la
redacción revela una discrepancia entre documentación previa y código, se
escribe la verdad del código y se anota en `odd-tribal.md` §10; arreglarla es
otra feature.

## 4. Lo que el paper no sostiene en Tribal

- **No se copian modelos ni parámetros del paper.** Grimm et al. no proponen un
  ABM de cultura: proponen un formato de descripción. No hay ningún valor
  numérico que trasladar al motor.
- **Un ODD completo no es una validación.** Que `odd-tribal.md` describa el
  paso continuo o la cola asíncrona no demuestra que Tribal funcione; eso lo
  demuestran los tests y el gate.
- **El ODD no convierte la procedencia en emergencia.** Las dos cifras de
  `objetivo.md` §3.2 siguen midiendo de dónde viene un nodo, no si la cultura
  emergió.
- **La copia no es Grimm (2006).** El paper de 2006 no está en el repositorio;
  esta segunda actualización cubre el protocolo y se cita por lo que dice su
  propia copia.

## 5. Evidencia de cierre

- `docs/papers/md/grimm-2020.md` L1-10, L41-48 y L66: título, autores, año y
  DOI verificados en la copia.
- `vault/01_PROYECTO/odd-tribal.md`: descripción elemento por elemento, con
  referencia a fichero/función y a los números medidos (ventana de 180 ticks,
  semilla 42, 12 individuos, rejilla 60×34, seed de 6 nodos).
- `docs/papers/manifest.json`: `metadata_verificados` y `veredicto_odd` del
  paper `grimm-2020`.
- `uv run pytest -q` y `uv run python -m agents --json run harness gate`: la
  puerta del arnés, no este documento, es la que decide que la feature está
  hecha.
