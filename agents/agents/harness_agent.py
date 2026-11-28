"""
agents.agents.harness_agent — Dueño mecánico del arnés.

El arnés (ver AGENTS.md) tiene dos capas: los agentes markdown de
`.opencode/agents/` razonan (qué feature toca, cómo implementarla) y este
agente ejecuta. Todo lo que es determinista —leer el backlog, cambiar un
estado, escribir el histórico, ejecutar la puerta— vive aquí, en Python, y no
en un prompt: un LLM editando JSON a mano se equivoca, `json.dump` no.

La regla del arnés deja de ser una instrucción y pasa a ser código:
`finish()` REHÚSA cerrar una feature si `./init.sh` no pasa en verde. No hay
forma de saltársela pidiéndoselo amablemente al modelo.
"""

from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Any

from agents.core.base_agent import AgentResult, BaseAgent
from agents.core.registry import register_agent
from agents.rubric import UMBRAL_CERTEZA
from agents.tools.process_tool import run_command

VALID_STATUS = ("pending", "in_progress", "done", "blocked", "discarded")
REQUIRED_FIELDS = ("id", "title", "description", "acceptance_criteria", "status")


def _bash() -> str:
    """Localiza un bash utilizable, prefiriendo Git Bash en Windows.

    En Windows, `bash` suele resolverse al de WSL, que sin distro instalada
    falla con `execvpe(/bin/bash) failed`. Si Git Bash existe, se usa ese.
    """
    if os.name == "nt":
        bases = (
            os.environ.get("PROGRAMFILES", r"C:\Program Files"),
            os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
            os.environ.get("LOCALAPPDATA", ""),
        )
        relatives = ("Git/bin/bash.exe", "Git/usr/bin/bash.exe", "Programs/Git/bin/bash.exe")
        for base in bases:
            if not base:
                continue
            for rel in relatives:
                candidate = Path(base) / rel
                if candidate.exists():
                    return str(candidate)
    return "bash"


#: Rechazos seguidos del reviewer antes de bloquear la feature y escalar.
#: Tres es suficiente para corregir un despiste; a partir de ahí el problema
#: casi nunca es el código, sino el criterio o cómo está planteada la feature.
MAX_REVIEW_ROUNDS = 3

_RECHAZOS = ("rechazado", "rechaza", "rejected", "fail", "ko")


def _es_rechazo(verdict: str) -> bool:
    return verdict.strip().lower() in _RECHAZOS


#: La línea que el reviewer deja en su informe y que GATE-4 lee. Se acepta coma
#: decimal porque el informe lo escribe un humano, no el programa.
_CERTEZA_RE = re.compile(r"Certeza\s*:\s*([01](?:[.,]\d+)?)", re.IGNORECASE)

#: `- **Veredicto:** rechazado`, la cabecera que escribe `record`. GATE-3: un
#: rechazo no se cierra aunque el informe traiga una certeza alta.
_VEREDICTO_RE = re.compile(r"Veredicto\s*:?\*{0,2}\s*([^\s*]+)", re.IGNORECASE)


CURRENT_TEMPLATE = """# Tarea actual

**Feature:** {fid}
**Estado:** {status}
**Iniciada:** {started}
**Responsable:** {owner}

## Objetivo

{description}

## Criterios de aceptación

{criteria}

## Bitácora

{log}

## Bloqueos

{blockers}
"""

IDLE_CURRENT = """# Tarea actual

> Estado vivo de la ejecución en curso. Es la memoria **fuera** de la ventana de
> contexto: cualquier agente que arranque de cero lee este fichero y sabe dónde
> está el trabajo sin releer el proyecto entero.

**Feature:** _(ninguna)_
**Estado:** idle
**Iniciada:** —
**Responsable:** —

## Objetivo

_(sin trabajo en curso)_

## Criterios de aceptación

_(copiar aquí los `acceptance_criteria` de la feature al empezar)_

## Bitácora

_(una línea por paso: qué se hizo, qué fichero se tocó, qué verificó)_

## Bloqueos

_(qué impide avanzar y qué se necesita para desbloquearlo — vacío si nada)_
"""


@register_agent
class HarnessAgent(BaseAgent):
    name = "harness"
    description = (
        "Dueño del arnés: lee y actualiza harness/featureslist.json y harness/progress/, y "
        "ejecuta la puerta init.sh. No cierra una feature si la puerta no pasa."
    )
    # Ojo: "feature"/"features" NO van aquí — son del agente `data`
    # (feature engineering). Un keyword, un dueño.
    capabilities = [
        "arnes",
        "arnés",
        "harness",
        "backlog",
        "tarea pendiente",
        "siguiente tarea",
        "progreso",
        "progress",
        "criterios de aceptacion",
        "criterios de aceptación",
        "puerta",
        "gate",
    ]

    def actions(self) -> dict:
        return {
            "status": self.status,
            "next": self.next,
            "start": self.start,
            "finish": self.finish,
            "block": self.block,
            "discard": self.discard,
            "revive": self.revive,
            "remove": self.remove,
            "record": self.record,
            "gate": self.gate,
            "add": self.add,
            "edit": self.edit,
        }

    # -- rutas ---------------------------------------------------------------
    #: Todo el estado del arnés vive bajo `harness/`. Antes estaba repartido
    #: por la raíz (`featureslist.json`, `progress/`, `memory.md`) y lo primero
    #: que veía alguien al abrir el proyecto era el andamiaje de la IA, no su
    #: proyecto de datos. Es un directorio visible y no oculto a propósito: el
    #: backlog es justo lo que quieres que un humano abra.
    HARNESS_DIR = "harness"

    @property
    def _harness_dir(self) -> Path:
        return self.ctx.root / self.HARNESS_DIR

    @property
    def _backlog_file(self) -> Path:
        return self._harness_dir / "featureslist.json"

    @property
    def _progress_dir(self) -> Path:
        return self._harness_dir / "progress"

    @property
    def _current_file(self) -> Path:
        return self._progress_dir / "current.md"

    @property
    def _history_file(self) -> Path:
        return self._progress_dir / "history.md"

    # -- backlog -------------------------------------------------------------
    def _load(self) -> tuple[dict | None, str]:
        """Devuelve (documento, error). Si error != "", el documento es None."""
        if not self._backlog_file.exists():
            return None, f"No existe {self._backlog_file.name}. El arnés está incompleto."
        try:
            doc = json.loads(self._backlog_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return None, f"harness/featureslist.json no es JSON válido: {exc}"
        if not isinstance(doc, dict) or not isinstance(doc.get("features"), list):
            return (
                None,
                "harness/featureslist.json debe ser un objeto con la clave 'features' (lista).",
            )
        return doc, ""

    def _save(self, doc: dict) -> None:
        self._backlog_file.write_text(
            json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    @staticmethod
    def _find(doc: dict, feature_id: str) -> dict | None:
        for feat in doc["features"]:
            if isinstance(feat, dict) and feat.get("id") == feature_id:
                return feat
        return None

    @staticmethod
    def _eligible(doc: dict) -> list[dict]:
        """Pendientes cuyas dependencias están todas en done, en orden de backlog."""
        done = {f["id"] for f in doc["features"] if f.get("status") == "done"}
        return [
            f
            for f in doc["features"]
            if f.get("status") == "pending" and all(dep in done for dep in f.get("depends_on", []))
        ]

    def _fail(self, action: str, message: str, **kw: Any) -> AgentResult:
        return AgentResult(success=False, agent=self.name, action=action, message=message, **kw)

    @staticmethod
    def _cycle(doc: dict, feature_id: str, deps: list[str]) -> list[str] | None:
        """El ciclo que aparecería si `feature_id` pasara a depender de `deps`.

        Se recorre el grafo completo, no solo las dependencias nuevas: un
        cambio en una arista puede cerrar un bucle que pasaba por cualquier
        otra feature. Devuelve los ids del ciclo (A → B → A) o None.
        """
        graph = {
            f["id"]: list(deps if f["id"] == feature_id else f.get("depends_on", []))
            for f in doc["features"]
            if isinstance(f, dict) and f.get("id")
        }
        state: dict[str, int] = {}  # 1 = en la pila, 2 = cerrado

        def visit(node: str, path: list[str]) -> list[str] | None:
            state[node] = 1
            for dep in graph.get(node, []):
                if state.get(dep) == 1:
                    # Solo el bucle, no el camino que lleva hasta él: el
                    # mensaje es para una persona, y `F2 → SAVE → SAVE` no
                    # explica nada que `SAVE → SAVE` no diga mejor.
                    camino = path + [node]
                    return camino[camino.index(dep) :] + [dep]
                if state.get(dep) is None:
                    found = visit(dep, path + [node])
                    if found:
                        return found
            state[node] = 2
            return None

        for node in graph:
            if state.get(node) is None:
                found = visit(node, [])
                if found:
                    return found
        return None

    # -- acciones ------------------------------------------------------------
    def status(self) -> AgentResult:
        """Estado del backlog y de la tarea en curso."""
        doc, error = self._load()
        if doc is None:
            return self._fail("status", error)

        features = doc["features"]
        counts = {status: 0 for status in VALID_STATUS}
        for feat in features:
            counts[feat.get("status", "pending")] = counts.get(feat.get("status", "pending"), 0) + 1

        running = [f["id"] for f in features if f.get("status") == "in_progress"]
        warnings = []
        if len(running) > 1:
            warnings.append(
                f"{len(running)} features in_progress a la vez ({', '.join(running)}). "
                f"El arnés espera una: cierra o bloquea las demás."
            )

        eligible = self._eligible(doc)
        return AgentResult(
            success=True,
            agent=self.name,
            action="status",
            message=(
                f"{len(features)} features · {counts['pending']} pending · "
                f"{counts['in_progress']} in_progress · {counts['done']} done · "
                f"{counts['blocked']} blocked · {counts['discarded']} discarded"
            ),
            data={
                "counts": counts,
                "in_progress": running,
                "discarded": [f["id"] for f in features if f.get("status") == "discarded"],
                "eligible": [f["id"] for f in eligible],
                "features": [
                    {"id": f.get("id"), "title": f.get("title"), "status": f.get("status")}
                    for f in features
                ],
            },
            warnings=warnings,
        )

    def next(self) -> AgentResult:
        """La feature que toca: la in_progress si la hay, si no la primera elegible."""
        doc, error = self._load()
        if doc is None:
            return self._fail("next", error)

        running = [f for f in doc["features"] if f.get("status") == "in_progress"]
        if running:
            feat = running[0]
            return AgentResult(
                success=True,
                agent=self.name,
                action="next",
                message=f"Retoma {feat['id']} — {feat['title']} (ya estaba in_progress).",
                data=feat,
            )

        eligible = self._eligible(doc)
        if not eligible:
            blocked = [f["id"] for f in doc["features"] if f.get("status") == "blocked"]
            pending = [f["id"] for f in doc["features"] if f.get("status") == "pending"]
            if pending:
                return self._fail(
                    "next",
                    "Hay features pendientes pero ninguna tiene sus dependencias en done. "
                    "Revisa depends_on o desbloquea lo que falte.",
                    data={"pending": pending, "blocked": blocked},
                )
            return AgentResult(
                success=True,
                agent=self.name,
                action="next",
                message="Sin trabajo pendiente: el backlog está cerrado.",
                data={"blocked": blocked},
            )

        feat = eligible[0]
        return AgentResult(
            success=True,
            agent=self.name,
            action="next",
            message=f"Siguiente: {feat['id']} — {feat['title']}",
            data={**feat, "antecedentes": self._antecedentes(feat)},
        )

    def _antecedentes(self, feat: dict) -> list[dict]:
        """
        Qué se hizo antes que se parezca a esta feature, según `harness/progress/`.

        `harness/progress/history.md` crece con cada feature cerrada y nadie lo relee
        entero. Buscar en él por la descripción de lo que toca ahora es la
        forma barata de que el líder pueda pasarle al subagente la ruta del
        precedente en vez de nada. Se devuelven rutas y líneas, no el texto
        completo: heredar contexto es justo lo que el arnés evita.

        Si el proyecto no tiene RAG, no hay antecedentes y ya está: es
        información de más, nunca un requisito.
        """
        try:
            from agents.tools.rag_tool import RagTool

            if not RagTool.available():
                return []
            consulta = f"{feat.get('title', '')} {feat.get('description', '')}".strip()
            if not consulta:
                return []
            hits = RagTool.search(
                self.ctx.root, consulta, top_k=3, source="harness/progress/", max_per_source=1
            )
        except Exception:  # noqa: BLE001 — una pista de más no puede tumbar `next`
            return []
        return [
            {"source": h["source"], "line": h["line"], "extracto": h["text"][:200]}
            for h in hits
            if "error" not in h
        ]

    def start(self, *, id: str = "", owner: str = "implementer") -> AgentResult:
        """Abre una feature: status in_progress y harness/progress/current.md rellenado."""
        if not id:
            return self._fail(
                "start",
                "Falta el id de la feature.",
                needs=["¿Qué feature abro? Usa el id de featureslist.json (ej. DATA-001)."],
            )

        doc, error = self._load()
        if doc is None:
            return self._fail("start", error)

        feat = self._find(doc, id)
        if feat is None:
            return self._fail("start", f"No existe la feature '{id}' en el backlog.")
        if feat.get("status") == "discarded":
            return self._fail(
                "start",
                f"'{id}' está descartada: no se abre lo que no se va a hacer. "
                f"Revívela antes con `harness revive --id {id}`.",
                data={
                    "id": id,
                    "status": "discarded",
                    "discarded_reason": feat.get("discarded_reason"),
                },
            )

        running = [f["id"] for f in doc["features"] if f.get("status") == "in_progress"]
        if running and running != [id]:
            return self._fail(
                "start",
                f"Ya hay trabajo abierto: {', '.join(running)}. Ciérralo o bloquéalo antes de abrir '{id}'.",
                data={"in_progress": running},
            )

        done = {f["id"] for f in doc["features"] if f.get("status") == "done"}
        missing_deps = [dep for dep in feat.get("depends_on", []) if dep not in done]
        if missing_deps:
            return self._fail(
                "start",
                f"'{id}' depende de {', '.join(missing_deps)}, que no están en done.",
                data={"missing_deps": missing_deps},
            )

        feat["status"] = "in_progress"
        feat["started"] = date.today().isoformat()
        # Abrir una feature reinicia el contador de rondas: si venía bloqueada
        # por agotar el bucle, se reabre con las tres rondas enteras — el
        # humano ya intervino, no tiene sentido heredar el castigo anterior.
        feat["review_rounds"] = 0
        feat.pop("blocked_reason", None)
        self._save(doc)

        self._progress_dir.mkdir(parents=True, exist_ok=True)
        criteria = "\n".join(f"- [ ] {c}" for c in feat.get("acceptance_criteria", []))
        self._current_file.write_text(
            CURRENT_TEMPLATE.format(
                fid=feat["id"],
                status="in_progress",
                started=feat["started"],
                owner=owner,
                description=feat.get("description", ""),
                criteria=criteria or "_(sin criterios definidos)_",
                log="_(pendiente)_",
                blockers="_(ninguno)_",
            ),
            encoding="utf-8",
        )

        return AgentResult(
            success=True,
            agent=self.name,
            action="start",
            message=f"{id} abierta (in_progress) y volcada en harness/progress/current.md.",
            data={"id": id, "criteria": feat.get("acceptance_criteria", [])},
        )

    def gate(self, *, quick: bool = False) -> AgentResult:
        """Ejecuta ./init.sh y devuelve el veredicto estructurado."""
        script = self.ctx.root / "init.sh"
        if not script.exists():
            return self._fail("gate", "No existe init.sh: el arnés no tiene puerta.")

        args = [_bash(), str(script), "--json"]
        if quick:
            args.append("--quick")
        proc = run_command(args, cwd=self.ctx.root, timeout=900)

        try:
            report = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return self._fail(
                "gate",
                f"init.sh no devolvió JSON (exit {proc.returncode}).",
                data={"stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]},
            )

        failed = [c for c in report.get("checks", []) if c.get("status") == "fail"]
        return AgentResult(
            success=bool(report.get("ready")),
            agent=self.name,
            action="gate",
            message=(
                "ENTORNO LISTO — se puede trabajar."
                if report.get("ready")
                else f"ENTORNO BLOQUEADO — {len(failed)} check(s) fallando."
            ),
            data=report,
            warnings=[f"{c['check']}: {c['detail']}" for c in failed],
        )

    def finish(
        self,
        *,
        id: str = "",
        evidence: str = "",
        changes: str = "",
        decisions: str = "",
        pending: str = "",
    ) -> AgentResult:
        """
        Cierra una feature. REHÚSA si ./init.sh no pasa en verde: es la regla
        del arnés, y aquí es código, no una instrucción que se pueda ignorar.
        También rehúsa sin evidencia y sin la certeza del reviewer (GATE-3 y
        GATE-4 de `agents/rubric.py`).
        """
        if not id:
            return self._fail(
                "finish",
                "Falta el id de la feature.",
                needs=["¿Qué feature cierro? Usa su id de featureslist.json."],
            )

        doc, error = self._load()
        if doc is None:
            return self._fail("finish", error)

        feat = self._find(doc, id)
        if feat is None:
            return self._fail("finish", f"No existe la feature '{id}' en el backlog.")
        if feat.get("status") == "done":
            return self._fail("finish", f"'{id}' ya está en done.")
        if feat.get("status") == "discarded":
            return self._fail(
                "finish",
                f"'{id}' está descartada: no se cierra lo que no se va a hacer. "
                f"Revívela antes con `harness revive --id {id}`.",
                data={"id": id, "status": "discarded"},
            )

        gate = self.gate()
        if not gate.success:
            return self._fail(
                "finish",
                f"NO se cierra '{id}': la puerta no pasa. {gate.message}",
                data=gate.data,
                warnings=gate.warnings,
            )

        if not evidence:
            return self._fail(
                "finish",
                f"'{id}' no se cierra sin evidencia.",
                needs=[
                    "Pega la salida real del comando que demuestra cada criterio "
                    "(pytest, make check, ./init.sh). Una afirmación no es evidencia."
                ],
            )

        # GATE-3 y GATE-4 (agents/rubric.py): sin informe del reviewer no hay
        # «aprobado» que valga, un rechazo no se cierra aunque la certeza sea
        # alta, y una certeza por debajo del umbral es una revisión que iba a
        # fallar. Se comprueba DESPUÉS de la puerta y de la evidencia para que
        # el rechazo llegue con el motivo que de verdad frena.
        certeza, veredicto, motivo = self._informe_reviewer(id)
        if certeza is None:
            return self._fail(
                "finish",
                f"NO se cierra '{id}': {motivo} (GATE-3/GATE-4).",
                data={"id": id, "umbral": UMBRAL_CERTEZA},
                needs=[
                    "El reviewer deja su informe con `harness record --agent reviewer` y "
                    f"declara su certeza en una línea `Certeza: X` (0-1). GATE-4 exige "
                    f"≥ {UMBRAL_CERTEZA}: sin esa línea no hay cierre.",
                ],
            )
        if _es_rechazo(veredicto):
            return self._fail(
                "finish",
                f"NO se cierra '{id}': el reviewer lo cerró con veredicto "
                f"'{veredicto}' (GATE-3).",
                data={"id": id, "veredicto": veredicto, "certeza": certeza},
                needs=[
                    "Un informe de rechazo no se cierra: devuelve el feedback al "
                    "implementer y pide una revisión nueva. La certeza alta no anula "
                    "el rechazo.",
                ],
            )
        if certeza < UMBRAL_CERTEZA:
            return self._fail(
                "finish",
                f"NO se cierra '{id}': el reviewer declara certeza {certeza} "
                f"< {UMBRAL_CERTEZA} (GATE-4).",
                data={"id": id, "certeza": certeza, "umbral": UMBRAL_CERTEZA},
                needs=[
                    "Certeza por debajo del umbral significa que el reviewer duda: "
                    "cierra el hueco que le hace dudar o pide otra ronda de revisión. "
                    "El umbral no se baja desde aquí.",
                ],
            )

        feat["status"] = "done"
        feat["closed"] = date.today().isoformat()
        self._save(doc)

        gate_line = gate.data.get("checks", []) if isinstance(gate.data, dict) else []
        pytest_line = next(
            (c["detail"] for c in gate_line if c.get("check") == "pytest"), "init.sh en verde"
        )

        entry = (
            f"\n## {id} — {feat.get('title', '')}\n\n"
            f"- **Cerrada:** {feat['closed']}\n"
            f"- **Verificación:** ./init.sh en verde · {pytest_line}\n"
            f"- **Certeza del reviewer:** {certeza}\n"
            f"- **Cambios:** {changes or '_(no indicados)_'}\n"
            f"- **Decisiones:** {decisions or '_(ninguna reseñable)_'}\n"
            f"- **Pendiente:** {pending or '_(nada)_'}\n\n"
            f"<details><summary>Evidencia</summary>\n\n```\n{evidence.strip()}\n```\n\n</details>\n"
        )
        self._progress_dir.mkdir(parents=True, exist_ok=True)
        with self._history_file.open("a", encoding="utf-8") as fh:
            fh.write(entry)

        self._current_file.write_text(IDLE_CURRENT, encoding="utf-8")

        return AgentResult(
            success=True,
            agent=self.name,
            action="finish",
            message=f"{id} cerrada. Histórico actualizado y current.md en idle.",
            data={"id": id, "closed": feat["closed"], "certeza": certeza},
        )

    def _informe_reviewer(self, feat_id: str) -> tuple[float | None, str, str]:
        """Certeza y veredicto que el reviewer dejó en su informe, o el motivo.

        GATE-3/GATE-4 no adivinan: un informe mudo no es «confianza plena». Si
        existe el informe pero no la línea `Certeza: X`, se trata como ausente —
        si no, la regla se esquivaría escribiendo cualquier cosa. El veredicto
        se lee de la cabecera que escribe `record`; si no hay ninguno, no hay
        rechazo que bloquear.
        """
        path = self._progress_dir / f"reviewer-{feat_id}.md"
        if not path.exists():
            return None, "", f"no hay informe del reviewer (harness/progress/{path.name})"
        texto = path.read_text(encoding="utf-8")
        veredicto_match = _VEREDICTO_RE.search(texto)
        veredicto = veredicto_match.group(1) if veredicto_match else ""
        certeza_match = _CERTEZA_RE.search(texto)
        if certeza_match is None:
            return None, veredicto, (
                f"el informe del reviewer (harness/progress/{path.name}) no declara "
                f"la certeza en una línea `Certeza: X` (0-1)"
            )
        return float(certeza_match.group(1).replace(",", ".")), veredicto, ""

    def block(self, *, id: str = "", reason: str = "") -> AgentResult:
        """Marca una feature como bloqueada, con el motivo."""
        if not id or not reason:
            missing = []
            if not id:
                missing.append("¿Qué feature bloqueo? (id de featureslist.json)")
            if not reason:
                missing.append("¿Por qué se bloquea? Sin motivo no sirve de nada.")
            return self._fail("block", "Faltan datos para bloquear.", needs=missing)

        doc, error = self._load()
        if doc is None:
            return self._fail("block", error)

        feat = self._find(doc, id)
        if feat is None:
            return self._fail("block", f"No existe la feature '{id}' en el backlog.")
        if feat.get("status") == "discarded":
            return self._fail(
                "block",
                f"'{id}' está descartada: no se bloquea lo que no se va a hacer. "
                f"Revívela antes con `harness revive --id {id}`.",
                data={"id": id, "status": "discarded"},
            )

        feat["status"] = "blocked"
        feat["blocked_reason"] = reason
        self._save(doc)
        return AgentResult(
            success=True,
            agent=self.name,
            action="block",
            message=f"{id} bloqueada: {reason}",
            data={"id": id, "reason": reason},
        )

    def discard(self, *, id: str = "", reason: str = "") -> AgentResult:
        """
        Abandona una feature sin borrarla: estado `discarded`, motivo y fecha.

        Es la diferencia entre «todavía no se puede» (`blocked`, que es una
        alarma) y «ya no se quiere» (`discarded`, que es una decisión). El
        rastro queda en el backlog y en `history.md`; lo que no se hace es
        fingir que la feature nunca existió.
        """
        missing = []
        if not id:
            missing.append("¿Qué feature descarto? (id de featureslist.json)")
        if not reason:
            missing.append("¿Por qué se descarta? Sin motivo, el descarte no deja rastro.")
        if missing:
            return self._fail("discard", "Faltan datos para descartar.", needs=missing)

        doc, error = self._load()
        if doc is None:
            return self._fail("discard", error)

        feat = self._find(doc, id)
        if feat is None:
            return self._fail("discard", f"No existe la feature '{id}' en el backlog.")

        status = feat.get("status")
        if status == "discarded":
            return self._fail("discard", f"'{id}' ya está descartada.")
        if status in ("done", "in_progress"):
            return self._fail(
                "discard",
                f"'{id}' está {status}: lo cerrado es histórico y lo abierto se cierra o se "
                f"bloquea antes. Descarta solo features pending o blocked.",
                data={"id": id, "status": status},
            )

        hoy = date.today().isoformat()
        dependientes = [
            f["id"]
            for f in doc["features"]
            if isinstance(f, dict) and f.get("id") != id and id in f.get("depends_on", [])
        ]
        feat["status"] = "discarded"
        feat["discarded_reason"] = reason
        feat["discarded_on"] = hoy
        # Un motivo solo: si venía bloqueada, el descarte lo sustituye. Dos
        # razones contradictorias en el mismo JSON no explican nada.
        feat.pop("blocked_reason", None)
        self._save(doc)

        entry = f"- **Descartada:** {id} — {feat.get('title', '')} · {hoy} · motivo: {reason}\n"
        self._progress_dir.mkdir(parents=True, exist_ok=True)
        with self._history_file.open("a", encoding="utf-8") as fh:
            fh.write(entry)

        warnings = (
            [
                f"De '{id}' depende {', '.join(dependientes)}: mientras siga descartada "
                f"no volverán a ser elegibles. Revívela si las necesitas."
            ]
            if dependientes
            else []
        )
        return AgentResult(
            success=True,
            agent=self.name,
            action="discard",
            message=f"{id} descartada: {reason}",
            warnings=warnings,
            data={
                "id": id,
                "reason": reason,
                "discarded_on": hoy,
                "dependents": dependientes,
            },
        )

    def revive(self, *, id: str = "") -> AgentResult:
        """Devuelve una feature `discarded` a `pending`, borrando el rastro del descarte."""
        if not id:
            return self._fail(
                "revive",
                "Falta el id de la feature.",
                needs=["¿Qué feature revivo? Usa su id de featureslist.json."],
            )

        doc, error = self._load()
        if doc is None:
            return self._fail("revive", error)

        feat = self._find(doc, id)
        if feat is None:
            return self._fail("revive", f"No existe la feature '{id}' en el backlog.")
        if feat.get("status") != "discarded":
            return self._fail(
                "revive",
                f"'{id}' está {feat.get('status')}: solo se revive una feature descartada.",
                data={"id": id, "status": feat.get("status")},
            )

        feat["status"] = "pending"
        for campo in ("discarded_reason", "discarded_on", "blocked_reason", "started"):
            feat.pop(campo, None)
        feat["review_rounds"] = 0
        self._save(doc)

        return AgentResult(
            success=True,
            agent=self.name,
            action="revive",
            message=f"{id} revivida: vuelve a pending.",
            data={"id": id, "status": "pending"},
        )

    def remove(self, *, id: str = "", dry_run: bool = False) -> AgentResult:
        """
        Borra del backlog una feature `pending` creada por error.

        Es la única operación que destruye una entrada, así que el contrato la
        marca como destructiva (la puerta pide `--yes`) y aquí se limita a lo
        que no deja un hueco: solo `pending`, y nunca si otra feature la lista
        en `depends_on`. Los informes de `harness/progress/<agente>-<ID>.md` se
        conservan: son memoria de lo que se investigó, no parte del backlog.
        """
        if not id:
            return self._fail(
                "remove",
                "Falta el id de la feature.",
                needs=["¿Qué feature borro? Usa su id de featureslist.json."],
            )

        doc, error = self._load()
        if doc is None:
            return self._fail("remove", error)

        feat = self._find(doc, id)
        if feat is None:
            return self._fail("remove", f"No existe la feature '{id}' en el backlog.")

        status = feat.get("status")
        if status != "pending":
            return self._fail(
                "remove",
                f"'{id}' está {status}: solo se borran features pending. "
                f"Una bloqueada o descartada se conserva con su motivo; una cerrada es histórico.",
                data={"id": id, "status": status},
            )

        dependents = [
            f["id"]
            for f in doc["features"]
            if isinstance(f, dict) and f.get("id") != id and id in f.get("depends_on", [])
        ]
        if dependents:
            return self._fail(
                "remove",
                f"No se borra '{id}': depende de ella {', '.join(dependents)}. "
                f"Reapunta esas dependencias con `harness edit` antes de borrar.",
                data={"id": id, "dependents": dependents},
            )

        if dry_run:
            return AgentResult(
                success=True,
                agent=self.name,
                action="remove",
                message=(
                    f"[dry-run] '{id}' se borraría del backlog "
                    f"({len(doc['features']) - 1} features quedarían). No se ha escrito nada."
                ),
                data={"id": id, "title": feat.get("title", ""), "dry_run": True},
            )

        doc["features"] = [
            f for f in doc["features"] if not (isinstance(f, dict) and f.get("id") == id)
        ]
        self._save(doc)

        reports = sorted(p.name for p in self._progress_dir.glob(f"*-{id}.md"))
        return AgentResult(
            success=True,
            agent=self.name,
            action="remove",
            message=(
                f"'{id}' borrada del backlog."
                + (f" Se conservan sus informes: {', '.join(reports)}." if reports else "")
            ),
            data={"id": id, "title": feat.get("title", ""), "reports_kept": reports},
        )

    def record(
        self,
        *,
        agent: str = "",
        id: str = "",
        content: str = "",
        content_file: str = "",
        verdict: str = "ok",
    ) -> AgentResult:
        """Guarda el informe de un subagente en harness/progress/<agente>-<ID>.md.

        `--content` vale para informes cortos, pero desde PowerShell/CMD las
        comillas dobles y el no-ASCII se truncan por el camino: `--content-file
        <ruta>` lee el informe entero de un fichero UTF-8. Si llegan los dos,
        manda el fichero.
        """
        if content_file:
            try:
                content = Path(content_file).read_text(encoding="utf-8")
            except OSError as exc:
                return self._fail(
                    "record",
                    f"No puedo leer '{content_file}': {exc}",
                    needs=[f"Revisa la ruta de --content-file: '{content_file}'."],
                )

        if not agent or not id or not content:
            missing = []
            if not agent:
                missing.append("¿Qué subagente escribe? (explorer, implementer, reviewer)")
            if not id:
                missing.append("¿Sobre qué feature? (id de featureslist.json)")
            if not content:
                missing.append("¿Qué contenido? El informe no puede ir vacío.")
            return self._fail("record", "Faltan datos para guardar el informe.", needs=missing)

        self._progress_dir.mkdir(parents=True, exist_ok=True)
        path = self._progress_dir / f"{agent}-{id}.md"
        header = (
            f"# {agent} · {id}\n\n"
            f"- **Fecha:** {date.today().isoformat()}\n"
            f"- **Veredicto:** {verdict}\n\n"
        )
        path.write_text(header + content.strip() + "\n", encoding="utf-8")

        # El bucle implementer <-> reviewer es un patrón evaluador-optimizador,
        # y esos bucles necesitan tope: sin él, un reviewer exigente y un
        # implementer que no acierta queman contexto para siempre y nadie se
        # entera de cuántas vueltas llevan. Al agotarse, la feature se bloquea
        # sola y se escala al humano — en código, no confiando en que el líder
        # lleve la cuenta.
        rounds = None
        if agent == "reviewer" and _es_rechazo(verdict):
            doc, error = self._load()
            if doc is None:
                return self._fail("record", error)
            feat = self._find(doc, id)
            if feat is not None:
                rounds = int(feat.get("review_rounds", 0)) + 1
                feat["review_rounds"] = rounds
                if rounds >= MAX_REVIEW_ROUNDS:
                    feat["status"] = "blocked"
                    feat["blocked_reason"] = (
                        f"El reviewer rechazó {rounds} veces seguidas: el bucle se agotó."
                    )
                self._save(doc)

                if rounds >= MAX_REVIEW_ROUNDS:
                    return self._fail(
                        "record",
                        f"Informe guardado, pero '{id}' se bloquea: {rounds} rechazos seguidos.",
                        data={
                            "path": str(path.relative_to(self.ctx.root)),
                            "verdict": verdict,
                            "review_rounds": rounds,
                        },
                        needs=[
                            f"El reviewer ha rechazado '{id}' {rounds} veces. Repetir la misma "
                            f"iteración no lo va a arreglar: lee harness/progress/reviewer-{id}.md y "
                            f"decide si el criterio es correcto, si la feature está mal "
                            f"planteada o si hace falta partirla en varias."
                        ],
                    )

        return AgentResult(
            success=True,
            agent=self.name,
            action="record",
            message=(
                f"Informe guardado en harness/progress/{path.name}"
                + (f" · ronda de revisión {rounds}/{MAX_REVIEW_ROUNDS}" if rounds else "")
            ),
            warnings=(
                [f"Van {rounds} rechazos de {MAX_REVIEW_ROUNDS}: a la siguiente se bloquea."]
                if rounds and rounds == MAX_REVIEW_ROUNDS - 1
                else []
            ),
            data={
                "path": str(path.relative_to(self.ctx.root)),
                "verdict": verdict,
                "review_rounds": rounds,
            },
        )

    def add(
        self,
        *,
        id: str = "",
        title: str = "",
        description: str = "",
        criteria: str = "",
        depends_on: str = "",
    ) -> AgentResult:
        """Añade una feature al backlog. `criteria` y `depends_on` van separados por `;`."""
        missing = []
        if not id:
            missing.append("¿Qué id le pongo? (ej. API-002)")
        if not title:
            missing.append("¿Cuál es el título de la feature?")
        if not criteria:
            missing.append("¿Cuáles son los criterios de aceptación? Sepáralos con ';'.")
        if missing:
            return self._fail("add", "Faltan datos para añadir la feature.", needs=missing)

        doc, error = self._load()
        if doc is None:
            return self._fail("add", error)
        if self._find(doc, id) is not None:
            return self._fail("add", f"Ya existe una feature con id '{id}'.")

        feature = {
            "id": id,
            "title": title,
            "description": description or title,
            "acceptance_criteria": [c.strip() for c in criteria.split(";") if c.strip()],
            "status": "pending",
            "depends_on": [d.strip() for d in depends_on.split(";") if d.strip()],
        }
        unknown = [d for d in feature["depends_on"] if self._find(doc, d) is None]
        if unknown:
            return self._fail(
                "add", f"depends_on apunta a features que no existen: {', '.join(unknown)}."
            )

        doc["features"].append(feature)
        self._save(doc)
        return AgentResult(
            success=True,
            agent=self.name,
            action="add",
            message=f"{id} añadida al backlog ({len(feature['acceptance_criteria'])} criterios).",
            data=feature,
        )

    def edit(
        self,
        *,
        id: str = "",
        title: str = "",
        description: str = "",
        criteria: str = "",
        depends_on: str | None = None,
        **campos: Any,
    ) -> AgentResult:
        """Corrige título, descripción, criterios o dependencias de una feature pending.

        El criterio de una feature **se puede corregir**: un backlog que se
        atasca porque una dependencia ya la cerró otra feature, o porque el
        criterio estaba mal escrito, tiene que poder arreglarse sin editar el
        JSON a mano. Pero el cambio no se esconde — queda en `data` como
        campo → antes/después, y el líder lo pega en el informe de la feature.

        Solo features `pending`: lo que está abierto o cerrado se toca con
        `start`, `block` y `finish`, no aquí. `--depends_on ""` limpia las
        dependencias; una dependencia inexistente o un ciclo se rechazan para
        que el grafo no quede inconsistente.

        Cuidado con los flags sin valor: el CLI los entrega como `True`, no
        como texto. En PowerShell el shell descarta el argumento vacío, así
        que `--depends_on ""` llega como `depends_on=True` — se interpreta
        como «limpiar», la única lectura posible de ese flag. Los demás
        (`--title true`, `--description true`, `--criteria true`) se rechazan:
        un flag olvidado no es un texto, y escribir `"title": true` en el
        backlog lo corrompe en silencio.
        """
        if not id:
            return self._fail(
                "edit",
                "Falta el id de la feature.",
                needs=["¿Qué feature corrijo? Usa su id de featureslist.json."],
            )
        if campos:
            return self._fail(
                "edit",
                f"'edit' no cambia {', '.join(sorted(campos))}: solo title, description, "
                "acceptance_criteria y depends_on. status y blocked_reason son de start/block/finish.",
                data={"rejected": sorted(campos)},
            )

        # `--depends_on ""` en PowerShell llega como True (el shell se come el
        # argumento vacío). Ahí la intención es inequívoca —limpiar—, así que
        # se acepta. Para los campos de texto no hay interpretación posible.
        if depends_on is True:
            depends_on = ""

        no_textuales = [
            nombre
            for nombre, valor in (
                ("title", title),
                ("description", description),
                ("criteria", criteria),
                ("depends_on", depends_on),
            )
            if valor is not None and not isinstance(valor, str)
        ]
        if no_textuales:
            return self._fail(
                "edit",
                f"Valor no textual en {', '.join(no_textuales)}: un flag sin valor llega como "
                f"True y eso no es un texto. No se escribe nada.",
                data={"rejected": no_textuales},
                needs=[
                    'Pásale el texto a cada campo: --title "...", --description "...", '
                    '--criteria "a;b".',
                    'Para limpiar dependencias en PowerShell usa --depends_on "" (llega como '
                    'flag sin valor y `edit` lo interpreta como vacío) o, en bash, --depends_on "".',
                ],
            )

        if not (title or description or criteria or depends_on is not None):
            return self._fail(
                "edit",
                "Nada que editar.",
                needs=[
                    "¿Qué cambio? --title, --description, --criteria 'a;b' o "
                    "--depends_on 'A;B' ('' las limpia)."
                ],
            )

        doc, error = self._load()
        if doc is None:
            return self._fail("edit", error)

        feat = self._find(doc, id)
        if feat is None:
            return self._fail("edit", f"No existe la feature '{id}' en el backlog.")
        status = feat.get("status")
        if status != "pending":
            return self._fail(
                "edit",
                f"'{id}' está {status}: solo se editan features pending. "
                f"Ciérrala, bloquéala o reábrela antes de cambiar sus criterios.",
                data={"id": id, "status": status},
            )

        changes: dict[str, dict[str, Any]] = {}

        def _set(field: str, value: Any) -> None:
            before = feat.get(field)
            if before != value:
                changes[field] = {"before": before, "after": value}
                feat[field] = value

        if title:
            _set("title", title)
        if description:
            _set("description", description)
        if criteria:
            nuevos = [c.strip() for c in criteria.split(";") if c.strip()]
            if not nuevos:
                return self._fail(
                    "edit",
                    "Los criterios no pueden quedar vacíos: una feature sin criterios pasa la "
                    "puerta por vacuidad.",
                    needs=['Escribe al menos uno: --criteria "lo que demuestra que está hecha".'],
                )
            _set("acceptance_criteria", nuevos)
        if depends_on is not None:
            deps = [d.strip() for d in depends_on.split(";") if d.strip()]
            unknown = [d for d in deps if self._find(doc, d) is None]
            if unknown:
                return self._fail(
                    "edit",
                    f"depends_on apunta a features que no existen: {', '.join(unknown)}.",
                )
            cycle = self._cycle(doc, id, deps)
            if cycle:
                return self._fail(
                    "edit", f"'{id}' con depends_on {deps} crea un ciclo: {' → '.join(cycle)}."
                )
            _set("depends_on", deps)

        if not changes:
            return AgentResult(
                success=True,
                agent=self.name,
                action="edit",
                message=f"'{id}' sin cambios: los valores ya eran esos.",
                data={"id": id, "changes": {}},
            )

        self._save(doc)
        return AgentResult(
            success=True,
            agent=self.name,
            action="edit",
            message=f"'{id}' corregida ({', '.join(changes)}). El diff va en data para el informe.",
            data={"id": id, "changes": changes},
        )
