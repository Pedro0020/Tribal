"""PAPER-025: Baltes et al. (2026) — paquete de reproducción por experimento.

Baltes et al. (2026) no proponen una métrica: proponen un contrato de reporte
para estudios con LLM. Sus guías 2, 3 y 4 piden declarar versión y configuración
del modelo, documentar el prompt y publicar las trazas y las respuestas. Tribal
ya era determinista con `--llm stub`; estos tests fijan que cada corrida deje ese
contrato en disco y que se pueda repetir **sin volver a consultar al LLM**.

Estos tests fijan:

- los metadatos se citan solo si están en la copia;
- el tape guarda por decisión modelo, motor, hash, prompt, candidatas, esquema,
  traza, respuesta cruda y respuesta validada;
- reproducir consume el tape entero y no toca el transporte LLM;
- un prompt distinto, un tape cortado o un resumen cambiado fallan con su error
  tipado **desde `reproducir`**, no desde el transporte ni como divergencia;
- la versión del motor se compara y se publica como advertencia;
- el veredicto vive en `vault/` y en el manifiesto, y el PDF no se descarta.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tribal import __version__
from tribal.cli import main
from tribal.llm import replay

RAIZ = Path(__file__).resolve().parents[1]
MD = RAIZ / "docs/papers/md/baltes-2026.md"
MANIFIESTO = RAIZ / "docs/papers/manifest.json"
VEREDICTO = RAIZ / "vault/01_PROYECTO/veredicto-baltes-2026.md"
PDF = RAIZ / "docs/papers/pdf/baltes-2026.pdf"
DESCARTADO = RAIZ / "docs/papers/descartados/baltes-2026.pdf"

SEMILLA = 42
#: 300 ticks bastan para que haya decisiones y la corrida siga siendo corta.
TICKS = 300


def _entrada_manifiesto() -> dict[str, Any]:
    entradas = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    entrada: dict[str, Any] = next(item for item in entradas if item["id"] == "baltes-2026")
    return entrada


@pytest.fixture(scope="module")
def paquete(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    """Una corrida grabada una sola vez para todos los tests de reproducción."""
    destino = tmp_path_factory.mktemp("replay") / "baltes-2026-demo"
    meta = replay.grabar_partida(destino, ticks=TICKS, seed=SEMILLA)
    return destino, meta


def test_los_metadatos_de_la_copia_coinciden_con_la_cita() -> None:
    """Criterio 1: título, autores, año y DOI se leen en la copia."""
    texto = MD.read_text(encoding="utf-8").replace("\xa0", " ")

    assert "Guidelines for empirical studies in software engineering" in texto
    assert "involving large language models" in texto
    assert "10.1007/s10664-026-10922-3" in texto
    for autor in (
        "Sebastian Baltes",
        "Florian Angermeir",
        "Chetan Arora",
        "Marvin Muñoz Barón",
        "Christoph Treude",
        "Stefan Wagner",
    ):
        assert autor in texto
    assert "© The Author(s) 2026" in texto
    assert "Accepted: 29 June 2026" in texto
    # El volumen impreso es 2027; el año de la copia es 2026.
    assert "(2027) 32:64" in texto

    entrada = _entrada_manifiesto()
    verificados = entrada["metadata_verificados"]
    assert verificados["titulo"] is True
    assert verificados["autores"] is True
    assert verificados["anio"] is True
    assert verificados["doi"] is True
    assert entrada["doi"] == "10.1007/s10664-026-10922-3"
    assert entrada["arxiv"] is None
    assert entrada["status"] == "descargado"
    assert "baltes-2026.pdf" in entrada["path"]
    assert "L6-7" in verificados["fuente"]
    assert verificados["anio_copia"].startswith("2026")


def test_el_veredicto_queda_en_el_manifiesto_y_en_el_vault() -> None:
    """Criterio 5: encaje como contrato de reporte, con lo que sí y lo que no."""
    entrada = _entrada_manifiesto()
    veredicto = entrada["veredicto_paquete_reproduccion"]
    assert veredicto["veredicto"] == "encaja"
    for clave in ("motivo", "como_encaja", "no_sostiene"):
        assert veredicto[clave].strip(), clave
    assert "tape.jsonl" in veredicto["como_encaja"]
    assert "419.385" in veredicto["como_encaja"]

    texto = VEREDICTO.read_text(encoding="utf-8")
    for palabra in ("encaja", "docs/papers/manifest.json", "tape.jsonl", "hash_prompt"):
        assert palabra in texto
    assert "modelo, motor, hash, prompt" in texto
    assert "TapeDesalineada" in texto
    assert "419.385" in texto

    # Criterio 4: como encaja, el PDF no se mueve a `descartados/`.
    assert "descartados" not in entrada["path"]
    assert PDF.is_file()
    assert not DESCARTADO.exists()


def test_el_tape_guarda_por_decision_todo_el_contrato(
    paquete: tuple[Path, dict[str, Any]],
) -> None:
    """Criterio 2: modelo, hash, prompt, candidatas, esquema, traza y respuestas."""
    destino, _ = paquete
    tape = replay.Tape.cargar(destino)

    decisiones = [entrada for entrada in tape.entradas if entrada["canal"] == "decision"]
    assert decisiones

    for entrada in decisiones:
        assert entrada["modelo"] == "tribal-llm"
        assert entrada["motor"] == __version__
        assert len(entrada["hash_prompt"]) == 64
        assert entrada["hash_prompt"] == replay.hash_prompt(entrada["prompt"])
        assert 2 <= len(entrada["candidatas"]) <= 4
        assert all(isinstance(candidata, str) for candidata in entrada["candidatas"])
        assert entrada["esquema"]["properties"]["accion"]["enum"] == entrada["candidatas"]
        assert isinstance(entrada["traza"]["tick"], int)
        assert isinstance(entrada["traza"]["individuo"], int)
        assert entrada["traza"]["http"] == 200
        assert entrada["estado"]["tick"] == entrada["traza"]["tick"]
        assert entrada["estado"]["individuo"] == entrada["traza"]["individuo"]
        assert entrada["respuesta_cruda"].startswith("{")
        assert entrada["respuesta_validada"]["accion"] in entrada["candidatas"]

    ordenes = [entrada["n"] for entrada in decisiones]
    assert ordenes == sorted(ordenes)

    # El tape no es solo de decisiones: también guarda la traza de los demás canales.
    canales = {entrada["canal"] for entrada in tape.entradas}
    assert {"decision", "era", "narracion"} <= canales


def test_el_paquete_tiene_meta_y_readme_y_publica_el_tamano(
    paquete: tuple[Path, dict[str, Any]],
) -> None:
    """Criterio 2: el paquete es un directorio, no una nota suelta."""
    destino, meta = paquete

    assert (destino / "tape.jsonl").is_file()
    assert (destino / "meta.json").is_file()
    assert (destino / "README.md").is_file()
    assert (destino / "tape.jsonl").read_text(encoding="utf-8").count("\n") == meta["entradas"]

    assert meta["motor"] == __version__
    assert meta["modelo"] == "tribal-llm"
    assert meta["backend"] == "stub"
    assert meta["seed"] == SEMILLA
    assert meta["ticks"] == TICKS
    assert meta["config"]["seed"] == SEMILLA
    assert meta["config"]["individuos"] == 12
    assert meta["decisiones"] > 0
    assert meta["entradas"] >= meta["decisiones"]
    assert meta["truncado"] is False
    assert meta["tamano_tape_bytes"] > 0
    assert meta["bytes_por_100_decisiones"] == round(
        meta["tamano_tape_bytes"] * 100 / meta["decisiones"]
    )
    # El prompt exacto cuesta, pero el tape no puede crecer sin control.
    assert meta["bytes_por_100_decisiones"] < 800_000
    assert len(meta["hash_resumen"]) == 64

    readme = (destino / "README.md").read_text(encoding="utf-8")
    assert "reproducir" in readme
    assert "tape.jsonl" in readme
    assert str(meta["decisiones"]) in readme


def test_la_partida_se_reproduce_sin_volver_a_consultar_al_llm(
    paquete: tuple[Path, dict[str, Any]],
) -> None:
    """Criterio 3: el transporte LLM está cableado y no recibe ni una llamada."""
    destino, meta = paquete
    llamadas: list[str] = []

    def transporte_llm(
        metodo: str,
        url: str,
        cuerpo: dict[str, Any] | None,
        timeout: float,
    ) -> tuple[int, bytes]:
        llamadas.append(url)
        return 200, b"{}"

    simulacion, informe = replay.reproducir(destino, transporte_llm=transporte_llm)

    assert llamadas == []
    assert informe["coincide"] is True
    assert informe["consumidas"] == informe["entradas"] == meta["entradas"]
    assert informe["decisiones"] == meta["decisiones"]
    assert informe["hash_resumen"] == meta["hash_resumen"]
    assert replay.hash_resumen(simulacion.resumen()) == meta["hash_resumen"]
    assert informe["bytes_por_100_decisiones"] == meta["bytes_por_100_decisiones"]


def test_el_transporte_del_tape_rechaza_un_prompt_distinto(
    paquete: tuple[Path, dict[str, Any]],
) -> None:
    """Criterio 3 (unidad): el hash del prompt detecta que el motor pide otra cosa."""
    destino, _ = paquete
    tape = replay.Tape.cargar(destino)
    primera = tape.entradas[0]
    transporte = tape.transporte()

    cuerpo: dict[str, Any] = {"model": primera["modelo"], "messages": primera["prompt"]}
    estado, bruto = transporte("POST", "http://ollama/api/chat", cuerpo, 1.0)
    assert (estado, bruto) == (200, primera["respuesta_cruda"].encode("utf-8"))

    cuerpo["messages"] = json.loads(json.dumps(cuerpo["messages"]))
    cuerpo["messages"][-1]["content"] += " (otro prompt)"
    with pytest.raises(replay.TapeDesalineada, match="otro prompt"):
        transporte("POST", "http://ollama/api/chat", cuerpo, 1.0)


def test_sin_tape_no_se_rellena_consultando_al_llm() -> None:
    """Criterio 3: el fallback de la reproducción lanza, no abre una conexión."""
    with pytest.raises(replay.TapeAgotada, match="no vuelve a consultar"):
        replay.transporte_que_lanza()("POST", "http://ollama/api/chat", {"messages": []}, 1.0)


def _copiar_paquete(origen: Path, tmp_path: Path, nombre: str) -> Path:
    copia = tmp_path / nombre
    shutil.copytree(origen, copia)
    return copia


def test_un_hash_alterado_se_relanza_como_tape_desalineada(
    paquete: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    """Criterio 3 (integración): el error tipado llega desde `reproducir`.

    `ClienteLLM` convierte en `degradado` lo que lanza el transporte, así que sin
    el canal lateral esto saldría como `ReproduccionDivergente` genérica.
    """
    origen, _ = paquete
    copia = _copiar_paquete(origen, tmp_path, "hash-alterado")
    ruta = copia / "tape.jsonl"
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    entrada = json.loads(lineas[0])
    entrada["hash_prompt"] = "0" * 64
    lineas[0] = json.dumps(entrada, ensure_ascii=False, sort_keys=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")

    with pytest.raises(replay.TapeDesalineada, match="otro prompt"):
        replay.reproducir(copia)


def test_un_tape_cortado_se_relanza_como_tape_agotada(
    paquete: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    """Criterio 3 (integración): sin la última línea, el error es `TapeAgotada`."""
    origen, _ = paquete
    copia = _copiar_paquete(origen, tmp_path, "cortado")
    ruta = copia / "tape.jsonl"
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    ruta.write_text("\n".join(lineas[:-1]) + "\n", encoding="utf-8", newline="\n")

    with pytest.raises(replay.TapeAgotada, match="no vuelve a consultar"):
        replay.reproducir(copia)


def test_sobran_entradas_se_reporta_como_divergencia(
    paquete: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    """Criterio 3: un tape más largo que la partida no se acepta en silencio."""
    origen, _ = paquete
    copia = _copiar_paquete(origen, tmp_path, "sobrante")
    ruta = copia / "tape.jsonl"
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    lineas.append(lineas[-1])
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")

    with pytest.raises(replay.ReproduccionDivergente, match="sobran"):
        replay.reproducir(copia)


def test_la_version_del_motor_se_compara_y_avisa(
    paquete: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    """Criterio 3: una versión distinta se publica, no se da por buena."""
    origen, _ = paquete
    copia = _copiar_paquete(origen, tmp_path, "version-vieja")
    ruta_meta = copia / "meta.json"
    meta = json.loads(ruta_meta.read_text(encoding="utf-8"))
    meta["motor"] = "0.0.0-viejo"
    ruta_meta.write_text(json.dumps(meta), encoding="utf-8", newline="\n")

    _, informe = replay.reproducir(copia)

    assert informe["coincide"] is True
    assert informe["motor"] == __version__
    assert informe["motor_original"] == "0.0.0-viejo"
    assert informe["advertencias"]
    assert "0.0.0-viejo" in informe["advertencias"][0]


def test_un_tape_truncado_no_se_presenta_como_reproduccion(tmp_path: Path) -> None:
    """Criterio 2: el techo del tape se declara y no se disfraza de corrida entera."""
    destino = tmp_path / "truncado"
    meta = replay.grabar_partida(destino, ticks=TICKS, seed=SEMILLA, maximo_decisiones=2)

    assert meta["truncado"] is True
    assert meta["decisiones"] == 2
    tape = replay.Tape.cargar(destino)
    assert len(tape.entradas) == meta["entradas"]
    with pytest.raises(replay.TapeIncompleta, match="trunc"):
        replay.reproducir(destino)


def test_un_resumen_manipulado_no_se_publica_como_reproduccion(
    paquete: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    """Criterio 3: se compara el resultado, no solo que el replay termine."""
    origen, _ = paquete
    destino = tmp_path / "divergente"
    shutil.copytree(origen, destino)
    ruta_meta = destino / "meta.json"
    meta = json.loads(ruta_meta.read_text(encoding="utf-8"))
    meta["hash_resumen"] = "0" * 64
    ruta_meta.write_text(json.dumps(meta), encoding="utf-8")

    with pytest.raises(replay.ReproduccionDivergente, match="resumen cambió"):
        replay.reproducir(destino)


def test_el_cli_graba_y_reproduce_extremo_a_extremo(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Criterio 3: el paquete se usa con dos comandos, sin tocar Python."""
    destino = tmp_path / "cli"

    assert (
        main(
            [
                "replay",
                "grabar",
                "--dir",
                str(destino),
                "--ticks",
                str(TICKS),
                "--seed",
                str(SEMILLA),
                "--json",
            ]
        )
        == 0
    )
    meta = json.loads(capsys.readouterr().out)
    assert meta["truncado"] is False

    assert main(["replay", "reproducir", "--dir", str(destino), "--json"]) == 0
    informe = json.loads(capsys.readouterr().out)
    assert informe["coincide"] is True
    assert informe["hash_resumen"] == meta["hash_resumen"]
    assert informe["consumidas"] == meta["entradas"]

    assert main(["replay", "reproducir", "--dir", str(tmp_path / "no-existe")]) == 2
