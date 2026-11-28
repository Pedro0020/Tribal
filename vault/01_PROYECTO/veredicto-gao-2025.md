# Gao et al. (2025): el LLM es un selector acotado, no un sustituto humano

> Documento de veredicto. Nace de `PAPER-020` y del apartado 7 de
> `investigacion-bibliografica-tribal.md`: el paper mide modelos como sustitutos
> de participantes humanos y encuentra que no reproducen su conducta. La
> conclusión que Tribal adopta no es «el modelo no sirve» sino una regla de
> encuadre: **no presentar al 3B como un homínido simulado ni como un sustituto
> de una persona, sino como un selector heurístico acotado entre candidatas,
> con estado y esquema**, y validar sus elecciones por separado de su narración.
> El estado de la copia y el veredicto también viven en
> `docs/papers/manifest.json`.

## 1. Metadatos verificados en la copia

Los campos se leyeron en `docs/papers/md/gao-2025.md`, la conversión de la copia
descargada:

| Campo | Valor en la copia | Dónde |
|---|---|---|
| Título | *Take Caution in Using LLMs as Human Surrogates: Scylla Ex Machina* | L43-44 |
| Autores | Yuan Gao, Gordon Burtch, Dokyun Lee y Sina Fazelpour | L46-73 |
| Año | 2025 (preprint del 24 de enero; «This Version: Jan 23th, 2025») | L75 y L103 |
| DOI | **no aparece en la copia** | — |

PDF: `docs/papers/pdf/gao-2025.pdf` (preprint de `arXiv:2410.19599`, 1175308
bytes). El DOI `10.1073/pnas.2501660122` y el volumen de PNAS constan en la
ficha Crossref del editor (publicado el 2025-06-13), **no en la copia**: por eso
`manifest.json` marca `doi: false` y guarda el DOI publicado aparte
(`doi_publicado`). El título de PNAS es más corto que el del preprint; se cita
el de la copia.

## 2. Veredicto: encaja

El paper no discute simulaciones de agentes ni evolución cultural. Discute algo
más básico para este proyecto: **qué se puede afirmar cuando un LLM produce una
respuesta que parece humana**. Su experimento es el juego 11-20 con 1.000
sesiones por modelo; las distribuciones de los ocho LLM difieren de las humanas,
no mejoran con el tamaño del modelo, y las técnicas que intentan inducir
conducta humana (few-shot, RAG, fine-tuning) solo se acercan, sin replicar. Los
autores añaden dos hallazgos que importan a Tribal:

- la **racionalidad declarada** por el modelo no coincide con su conducta;
- la respuesta cambia con el **encuadre** del prompt y con el idioma, sin que
  cambien las instrucciones del juego.

De ahí sale la regla que se adopta: el texto del modelo no acredita que haya
«decidido como» nadie, y presentarlo como homínido simulado sería exactamente la
afirmación que el paper desmonta. Lo que sí se sostiene es el contrato que Tribal
ya implementa: el motor filtra 2–4 candidatas viables, el modelo elige una y el
motor valida la elección.

Como el paper **encaja**, el PDF se queda en `docs/papers/pdf/` y no se mueve a
`descartados/`.

## 3. Cómo encaja en Tribal

| Pieza | Dónde vive |
|---|---|
| Rol de decisión como selector acotado | `tribal/llm/esquema.py::SISTEMA` lo dice y niega la simulación humana |
| Candidatas y esquema cerrado | `tribal/llm/candidatas.py`, `esquema_para()` |
| Validación de la elección, aparte del texto | `tribal/llm/decision.py` (`corregida`, `motivo`) |
| Contador de elección | `llm eval`: `aciertos`, `acierto`, `corregidas`, `sin_decision` |
| Contador de narración | `llm eval`: `narracion {corridas, ok, fallos}`; partida: `Simulacion.relatos_llm` |
| Prueba de la separación | `tests/test_paper_gao_2025.py` |

Los prompts de texto (cronista, diálogo, relato, era, propuesta) siguen pidiendo
estilo y registro, pero ya no empiezan con «Eres un homínido»: **redactan** el
texto de una escena, no la viven. El motor valida cada canal por su lado: la
narración no toca `origen`, `autor` ni `tick`, y un relato rechazado no borra
nada del grafo.

## 4. Cómo se demuestra la separación elección / narración

`tests/test_paper_gao_2025.py` fija las tres direcciones:

1. **La narración no altera la elección.** Se corre `evaluar` con el backend
   competente y otra vez con el mismo backend pero un cronista que responde
   «la tribu debió huir y no beber». `acierto`, `aciertos`, `corregidas` y
   `sin_decision` salen idénticos (20/20, 0 correcciones); solo cambia el texto.
   El test comprueba además que cada corrida emite **una** petición de elección
   (con `enum` de candidatas) y **una** de narración (solo campo `texto`).
2. **Una narración rota no convierte una elección válida en fallo.** Con el
   cronista devolviendo texto vacío, `narracion` baja a 0/20 y `acierto` sigue
   en 1.0: los canales no se contaminan.
3. **Una elección inválida no se arregla con el texto.** Ante
   `{"accion": "volar", "razon": "el narrador dice que beba", "dialogo": "bebe"}`,
   el motor corrige por reglas a la primera candidata válida, marca
   `corregida=True` y descarta el texto de la respuesta: `razon` empieza por
   «corrección del motor» y `dialogo`/`objetivo` quedan vacíos.

## 5. Lo que no se sostiene

- **No se mide la calidad del selector.** En `llm eval` el `acierto` está
  saturado: el instinto sin LLM ya acierta 20/20 porque la batería es trivial y
  el backend competente también saca 20/20. Ese número prueba el contrato y el
  filtrado, no que el 3B elija bien. La calidad del modelo real **no tiene
  métrica publicada** y se deja declarada como no medida.
- **No se traslada su experimento.** Tribal no usa GPT-4, Llama 3 ni Centaur, no
  compara distribuciones contra humanos y no convierte el juego 11-20 en test.
  Se adopta el encuadre, no la evidencia.
- **No se afirma que el modelo «entienda».** El prompt pide una elección entre
  candidatas; la `razon` es texto libre y el motor no la usa para decidir.
  Atribuirle intención o experiencia sería justo lo que el paper no sostiene.
- **El prompt de texto conserva el roleplay estilístico.** El cronista escribe
  «como» una tribu paleolítica porque el producto es una ficción, no porque el
  modelo sea uno de sus miembros. Esa distinción está escrita en los prompts y
  en `README.md`.

Por eso el veredicto es **encaja**: aporta la regla de encuadre y la separación
de canales que el proyecto ya necesitaba, sin convertirse en una validación del
modelo.
