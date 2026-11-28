"""PAPER-020: Gao et al. (2025) — el LLM como selector acotado, no un humano.

El paper mide modelos como sustitutos de participantes humanos en un juego
económico y encuentra que no reproducen sus distribuciones ni su sensibilidad
al diseño. Su conclusión operativa para Tribal es de encuadre: el modelo no es
un homínido simulado ni un sustituto de una persona, sino un selector
heurístico acotado entre candidatas, con estado y esquema.

Estos tests fijan:

- los metadatos se citan solo si están en la copia (el DOI de PNAS no está);
- el veredicto vive en `vault/` y en el manifiesto, y el PDF sigue en `pdf/`;
- los prompts y los informes presentan un selector, no un humano simulado;
- la elección y la narración se cuentan por separado: la narración no altera
  la elección, una narración rota no convierte una elección válida en fallo y
  una elección inválida no se arregla con el texto.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tribal.llm import esquema
from tribal.llm.candidatas import candidatas
from tribal.llm.cliente import ClienteLLM, Transporte
from tribal.llm.decision import decidir_con_candidatas
from tribal.llm.eval import backend_competente, escenarios, evaluar

RAIZ = Path(__file__).resolve().parents[1]
MD = RAIZ / "docs/papers/md/gao-2025.md"
MANIFIESTO = RAIZ / "docs/papers/manifest.json"
VEREDICTO = RAIZ / "vault/01_PROYECTO/veredicto-gao-2025.md"


def _entrada_manifiesto() -> dict[str, Any]:
    manifiesto = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    entrada: dict[str, Any] = next(item for item in manifiesto if item["id"] == "gao-2025")
    return entrada


def _sobre(contenido: dict[str, Any]) -> tuple[int, bytes]:
    cuerpo = {"message": {"role": "assistant", "content": json.dumps(contenido)}}
    return 200, json.dumps(cuerpo).encode("utf-8")


def _doble(
    narracion: Callable[[], tuple[int, bytes]],
) -> tuple[Transporte, list[dict[str, Any]]]:
    """Decisiones con el backend competente; la narración responde lo que se pida."""
    competente = backend_competente()
    vistos: list[dict[str, Any]] = []

    def transporte(
        metodo: str,
        url: str,
        cuerpo: dict[str, Any] | None,
        timeout: float,
    ) -> tuple[int, bytes]:
        vistos.append(cuerpo or {})
        propiedades = (cuerpo or {}).get("format", {}).get("properties", {})
        if "accion" not in propiedades:
            return narracion()
        return competente(metodo, url, cuerpo, timeout)

    return transporte, vistos


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores y año se leen en la copia; el DOI, no."""
    lineas = MD.read_text(encoding="utf-8").splitlines()

    assert "Take Caution in Using LLMs as Human Surrogates:" in lineas[42]  # L43
    assert "Yuan Gao" in lineas[45]  # L46
    assert "Gordon Burtch" in lineas[52]  # L53
    assert "Dokyun Lee" in lineas[59]  # L60
    assert "Sina Fazelpour" in lineas[67]  # L68
    assert "This Version: Jan 23th, 2025" in lineas[74]  # L75
    assert "A preprint - January 24, 2025" in lineas[103]

    # La copia es el preprint de arXiv: no imprime el DOI de PNAS.
    texto = "\n".join(lineas)
    assert "10.1073/pnas.2501660122" not in texto
    assert "PNAS" not in texto

    entrada = _entrada_manifiesto()
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is False
    assert verificados["doi_copia"] is None
    assert verificados["doi_publicado"] == "10.1073/pnas.2501660122"
    assert "L43-44" in verificados["fuente"]
    assert "L46-73" in verificados["fuente"]
    assert "L75" in verificados["fuente"]
    assert entrada["status"] == "descargado"
    assert (RAIZ / entrada["path"]).is_file()


def test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault() -> None:
    """Criterio 5: encaja, con motivo, con lo que sí hace y lo que no sostiene."""
    entrada = _entrada_manifiesto()
    veredicto = entrada["veredicto_encuadre"]
    assert veredicto["veredicto"] == "encaja"
    assert veredicto["motivo"].strip()
    assert veredicto["como_encaja"].strip()
    assert veredicto["no_sostiene"].strip()

    texto = VEREDICTO.read_text(encoding="utf-8")
    assert "encaja" in texto
    assert "selector heurístico acotado" in texto
    assert "docs/papers/manifest.json" in texto


def test_si_encaja_el_pdf_sigue_en_pdf_y_no_en_descartados() -> None:
    """Criterio 4: solo se mueve a `descartados/` un paper que no encaja."""
    entrada = _entrada_manifiesto()
    assert "descartados" not in entrada["path"]
    assert (RAIZ / "docs/papers/pdf/gao-2025.pdf").is_file()
    assert not (RAIZ / "docs/papers/descartados/gao-2025.pdf").exists()


def test_los_prompts_presentan_un_selector_acotado() -> None:
    """Criterio 2 (código): ningún rol finge ser un homínido que decide."""
    assert "selector heurístico acotado" in esquema.SISTEMA
    assert "candidatas" in esquema.SISTEMA
    assert "no simulas" in esquema.SISTEMA

    prompts = (
        esquema.SISTEMA,
        esquema.SISTEMA_NARRACION,
        esquema.SISTEMA_DIALOGO,
        esquema.SISTEMA_RELATO,
        esquema.SISTEMA_ERA,
        esquema.SISTEMA_PROPUESTA,
    )
    for prompt in prompts:
        assert "Eres un homínido" not in prompt
        assert "Eres el cronista" not in prompt
        assert "decide como" not in prompt


def test_los_informes_presentan_el_modelo_como_selector() -> None:
    """Criterio 2 (informes): README y vault, no solo el código."""
    readme = " ".join((RAIZ / "README.md").read_text(encoding="utf-8").split())
    assert "selector heurístico acotado" in readme
    assert "no un sustituto de una persona" in readme
    # El acierto saturado se declara: no se usa como calidad del selector.
    assert "no distingue calidad" in readme


def test_llm_eval_publica_eleccion_y_narracion_por_separado() -> None:
    """Criterio 3: dos canales, dos contadores; la narración no entra en acierto."""
    informe = evaluar(ClienteLLM(transporte=backend_competente()))

    assert informe["acierto"] == 1.0
    assert set(informe["narracion"]) == {"corridas", "ok", "fallos"}
    assert informe["narracion"] == {"corridas": 20, "ok": 20, "fallos": 0}


def test_la_narracion_no_altera_la_eleccion() -> None:
    """Criterio 3: decir otra acción en la frase no cambia la elección medida."""
    base = evaluar(ClienteLLM(transporte=backend_competente()), replicas=2)

    transporte, vistos = _doble(lambda: _sobre({"texto": "la tribu debió huir y no beber"}))
    otro = evaluar(ClienteLLM(transporte=transporte), replicas=2)

    assert otro["acierto"] == base["acierto"] == 1.0
    assert otro["aciertos"] == base["aciertos"]
    assert otro["corregidas"] == base["corregidas"] == 0
    assert otro["sin_decision"] == base["sin_decision"] == 0
    assert otro["narracion"] == {"corridas": 40, "ok": 40, "fallos": 0}

    # Cada corrida hace una petición de elección y otra de narración; solo la
    # de elección lleva el enum de candidatas.
    elecciones = [c for c in vistos if "accion" in c["format"]["properties"]]
    narraciones = [c for c in vistos if "accion" not in c["format"]["properties"]]
    assert len(elecciones) == len(narraciones) == 40
    assert all("texto" in c["format"]["properties"] for c in narraciones)


def test_el_cronista_narra_la_accion_elegida_no_la_esperada() -> None:
    """El hito del cronista nombra `elegida`; con una elección errónea no miente."""
    for caso in escenarios():
        nombres = [accion.nombre for accion in candidatas(caso.individuo, caso.mundo)]
        otras = [n for n in nombres if n != caso.esperada and n not in ("beber", "comer", "huir")]
        if otras:
            break
    else:
        raise AssertionError("ningún escenario ofrece una candidata válida distinta")
    elegida = otras[0]
    vistos: list[dict[str, Any]] = []

    def transporte(
        _metodo: str,
        _url: str,
        cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        vistos.append(cuerpo or {})
        propiedades = (cuerpo or {}).get("format", {}).get("properties", {})
        if "accion" not in propiedades:
            return _sobre({"texto": "una frase"})
        return _sobre({"accion": elegida, "objetivo": "", "razon": "elegida", "dialogo": ""})

    informe = evaluar(ClienteLLM(transporte=transporte), [caso])

    assert informe["acierto"] == 0.0
    assert informe["detalle"][0]["esperada"] == caso.esperada
    assert informe["detalle"][0]["elegida"] == elegida
    hitos = [
        cuerpo["messages"][-1]["content"]
        for cuerpo in vistos
        if "accion" not in cuerpo["format"]["properties"]
    ]
    assert len(hitos) == 1
    assert f"eligió {elegida} en {caso.nombre}" in hitos[0]
    assert f"eligió {caso.esperada}" not in hitos[0]


def test_una_narracion_rota_no_convierte_una_eleccion_valida_en_fallo() -> None:
    """Criterio 3: el fallo del cronista se cuenta en su canal, no en el acierto."""
    transporte, _ = _doble(lambda: _sobre({"texto": ""}))
    informe = evaluar(ClienteLLM(transporte=transporte))

    assert informe["acierto"] == 1.0
    assert informe["narracion"] == {"corridas": 20, "ok": 0, "fallos": 20}


def test_una_eleccion_invalida_no_se_arregla_con_la_narracion() -> None:
    """Criterio 3: el texto de la respuesta no repara ni redirige la elección."""
    respuesta = {
        "accion": "volar",
        "objetivo": "",
        "razon": "el narrador dice que beba",
        "dialogo": "bebe de la charca",
    }

    def transporte(
        _metodo: str,
        _url: str,
        _cuerpo: dict[str, Any] | None,
        _timeout: float,
    ) -> tuple[int, bytes]:
        return _sobre(respuesta)

    eleccion = decidir_con_candidatas(ClienteLLM(transporte=transporte), {}, ["comer", "descansar"])

    assert eleccion.corregida is True
    assert eleccion.decision is not None
    assert eleccion.decision.accion == "comer"
    assert eleccion.decision.razon.startswith("corrección del motor")
    assert eleccion.decision.dialogo == ""
    assert eleccion.decision.objetivo == ""
