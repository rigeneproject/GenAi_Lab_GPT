"""Cicli serializzati, con promozione e rapporti persistenti per ogni esperimento."""

import json
import math
import os
import secrets
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .bench import MAX_TEST_TOLERANCE, aggregate, independent_cases, run_trial, validate_expression
from .evidence import evidence_sheet, fingerprint


PHASES = ("proposal", "review", "council", "implement", "debug", "test", "evaluate")
DEFAULT = "mean(values)"
TEXT = {"type": "string", "minLength": 1, "maxLength": 4000}
NUMBER = {"type": "number"}
CONFIDENCE = {"type": "number", "minimum": 0, "maximum": 100}


def _object(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


def _choice(*values):
    return {"type": "string", "enum": list(values)}


CASE = _object(values={"type": "array", "items": NUMBER, "minItems": 1, "maxItems": 64},
               expected=NUMBER, tolerance={"type": "number", "minimum": 0, "maximum": MAX_TEST_TOLERANCE})
SCHEMAS = {
    "proposal": _object(claim=TEXT, prediction=TEXT, limitation=TEXT, experiment=TEXT),
    "review": _object(target=TEXT, assessment=TEXT, objection=TEXT, check=TEXT),
    "council": _object(decision=_choice("advance", "revise"), rationale=TEXT,
                      success_criterion=TEXT, confidence=CONFIDENCE),
    "implement": _object(expression=TEXT, explanation=TEXT),
    "debug": _object(finding=TEXT, suggestion=TEXT),
    "test": _object(cases={"type": "array", "items": CASE, "minItems": 1, "maxItems": 32},
                    reason=TEXT),
    "evaluate": _object(decision=_choice("adopt", "retain"), rationale=TEXT, confidence=CONFIDENCE),
}

INSTRUCTIONS = {
    "proposal": "Formula un'ipotesi confutabile, una previsione e un esperimento. "
                "Esplicita i limiti e confronta i rapporti disponibili.",
    "review": "Leggi tutte le proposte. Esamina la proposta identificata da target. "
              "Riporta esattamente il suo id, una critica e una verifica ripetibile.",
    "council": "Confronta ipotesi e obiezioni e vota individualmente. Avanza solo un progetto "
               "con motivazione scientifica e criterio di successo verificabile.",
    "implement": "Scrivi la sola espressione numerica della funzione aggregate(values). "
                 "Usa mean(values), median(values) o una loro combinazione aritmetica. "
                 "Motiva il cambiamento minimo che verifica l'ipotesi approvata.",
    "debug": "Esamina l'espressione candidate, il comportamento sui casi limite e la "
             "coerenza con l'ipotesi. Proponi una correzione motivata se necessaria.",
    "test": "Progetta test funzionali indipendenti per il centro di valutazioni numeriche "
            "pulite o con un giudizio estremo, esplicitando valore atteso e tolleranza.",
    "evaluate": "Giudica l'adozione citando i dati effettivi in trial, inclusi MAE di "
                "baseline e candidato, esito dei casi indipendenti e limiti dell'esperimento. "
                "La promozione richiede eligible=true. Esprimi la confidenza in punti da 0 a 100.",
}


def _validate(value, spec, path="risposta"):
    typ = spec["type"]
    if typ == "object":
        if not isinstance(value, dict):
            raise ValueError(f"{path}: atteso oggetto")
        fields = spec.get("properties", {})
        if set(spec.get("required", ())) - value.keys():
            raise ValueError(f"{path}: campi richiesti mancanti")
        if spec.get("additionalProperties") is False and value.keys() - fields.keys():
            raise ValueError(f"{path}: campi inattesi")
        for key in fields.keys() & value.keys():
            _validate(value[key], fields[key], f"{path}.{key}")
    elif typ == "array":
        if not isinstance(value, list) or not spec.get("minItems", 0) <= len(value) <= spec.get("maxItems", 256):
            raise ValueError(f"{path}: lista o lunghezza non valida")
        for item in value:
            _validate(item, spec["items"], path + "[]")
    elif typ == "string":
        if not isinstance(value, str) or not spec.get("minLength", 0) <= len(value.strip()) <= spec.get("maxLength", 20000):
            raise ValueError(f"{path}: testo o lunghezza non valida")
    elif typ in ("number", "integer"):
        allowed = (int, float) if typ == "number" else (int,)
        if type(value) not in allowed or not math.isfinite(value):
            raise ValueError(f"{path}: numero non valido")
        if value < spec.get("minimum", -math.inf) or value > spec.get("maximum", math.inf):
            raise ValueError(f"{path}: numero fuori intervallo")
    elif typ == "boolean":
        if type(value) is not bool:
            raise ValueError(f"{path}: atteso booleano")
    else:
        raise ValueError(f"Tipo di schema sconosciuto: {typ}")
    if "enum" in spec and value not in spec["enum"]:
        raise ValueError(f"{path}: valore fuori dalle opzioni previste")


def _write(path, content):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _json(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def _locked(workspace):
    """Il blocco è associato al descrittore e viene rilasciato dal SO al crash."""
    workspace.mkdir(parents=True, exist_ok=True)
    with (workspace / ".lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("Un ciclo è già attivo in questa cartella.") from exc
        else:
            import fcntl
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("Un ciclo è già attivo in questa cartella.") from exc
        yield


def _cycles(workspace):
    root = workspace / "r"
    if not root.exists():
        return []
    return sorted((p for p in root.iterdir() if p.is_dir() and p.name.isascii() and p.name.isdigit()),
                  key=lambda p: int(p.name), reverse=True)


def read_state(workspace):
    """Il solo punto di commit è il riepilogo atomico di un ciclo completato."""
    for cycle in _cycles(Path(workspace)):
        summary = cycle / "s.json"
        if summary.is_file():
            data = _load(summary)
            if data["status"] == "completed":
                return data
    return {"active_expression": DEFAULT, "cycle": None}


def _record_markdown(record):
    lines = [f"# {record['phase']} · {record['agent']}", "",
             f"{record['discipline']} · {record['role']} · {record['group']}", "",
             f"Rapporto {record['id']} · {record['time']} · {record['provider']} / {record['model']}", ""]
    for key, value in record["content"].items():
        lines.extend([f"## {key}", "", value if isinstance(value, str) else _json(value), ""])
    return "\n".join(lines)


def _review_pairs(proposals, reviewers):
    """Copre ogni proposta con un pari e coinvolge ciascun revisore configurato."""
    assigned = {reviewer["id"]: 0 for reviewer in reviewers}
    pairs = []
    for record in proposals:
        eligible = [r for r in reviewers if r["id"] != record["agent"]]
        if not eligible:
            raise ValueError(f"La proposta di {record['agent']} richiede un revisore indipendente")
        reviewer = min(eligible, key=lambda r: assigned[r["id"]])
        pairs.append((reviewer, record["id"]))
        assigned[reviewer["id"]] += 1
    for reviewer in reviewers:
        if not assigned[reviewer["id"]]:
            record = next((p for p in proposals if p["agent"] != reviewer["id"]), None)
            if record is None:
                raise ValueError(f"Il revisore {reviewer['id']} necessita di una proposta altrui")
            pairs.append((reviewer, record["id"]))
    return pairs


def _vote(expression, votes):
    values = [int(vote) for vote in votes]
    score = aggregate(expression, values)
    if not 0 <= score <= 1:
        raise ValueError("Il metodo attivo ha prodotto un voto fuori da [0, 1]")
    return {"yes": sum(values), "total": len(values), "score": score,
            "approved": score > 0.5 and sum(values) * 2 > len(values)}


def _tally(expression, members, ballots, yes):
    votes = _vote(expression, [b["decision"] == yes for b in ballots])
    confidence = aggregate(expression, [b["confidence"] for b in ballots])
    if not 0 <= confidence <= 100:
        raise ValueError("La confidenza aggregata esce dall'intervallo [0, 100]")
    votes.update(confidence=confidence, ballots=[
        {"agent": a["id"], "decision": b["decision"], "confidence": b["confidence"]}
        for a, b in zip(members, ballots)
    ])
    return votes


def _check_voting_domain(candidate, sizes, observed_confidence):
    # Le primitive della DSL sono invarianti alle permutazioni: k sì rappresenta
    # tutte le disposizioni degli stessi voti per ogni dimensione del consiglio.
    for size in sizes:
        for yes in range(size + 1):
            panel = [1] * yes + [0] * (size - yes)
            vote = _vote(candidate, panel)
            if (vote["score"] > 0.5) != (yes * 2 > size):
                raise ValueError("Il candidato distorce la soglia di maggioranza")
            levels = [100 * v for v in panel]
            score = aggregate(candidate, levels)
            if not min(levels) <= score <= max(levels):
                raise ValueError("Sintesi della confidenza fuori dall'intervallo dei giudizi")
    score = aggregate(candidate, observed_confidence)
    if not min(observed_confidence) <= score <= max(observed_confidence):
        raise ValueError("Sintesi della confidenza osservata fuori intervallo")


def _read_memory(cycle):
    summary_path = cycle / "s.json"
    summary = _load(summary_path) if summary_path.is_file() else {"status": "interrupted", "cycle": cycle.name}
    return {"summary": summary, "reports": [_load(p) for p in sorted(cycle.glob("a*.json"))]}


def _role_map(agents):
    if len({a["id"] for a in agents}) != len(agents):
        raise ValueError("Ogni agente deve avere un identificatore distinto")
    parties = {p: [a for a in agents if p in a["phases"]] for p in PHASES}
    missing = [p for p, members in parties.items() if not members]
    if missing:
        raise ValueError("Fasi prive di agenti: " + ", ".join(missing))
    if min(len(parties["council"]), len(parties["evaluate"])) < 2:
        raise ValueError("Ogni consiglio richiede almeno due direttori")
    return parties


def planned_calls(parties):
    proposals = [{"agent": a["id"], "id": a["id"]} for a in parties["proposal"]]
    counts = Counter(a["id"] for a, _ in _review_pairs(proposals, parties["review"]))
    for phase in ("proposal", "council", "implement", "debug", "implement", "test", "evaluate"):
        counts.update(a["id"] for a in parties[phase])
    return dict(counts)


def run_cycle(config, client, workspace, objective, attachments, max_calls, *, recover=None):
    workspace = Path(workspace)
    with _locked(workspace):
        dirs = _cycles(workspace)
        parties = _role_map(config["agents"])
        plan = planned_calls(parties)
        if sum(plan.values()) > max_calls or max(plan.values()) > config.get("max_calls_per_agent", max_calls):
            raise ValueError(f"Preflight: servono {sum(plan.values())} chiamate, per agente {plan}; "
                             f"disponibili {max_calls}, quota individuale {config.get('max_calls_per_agent', max_calls)}")
        state = read_state(workspace)
        baseline = state["active_expression"] if state["cycle"] else config.get("initial_expression", DEFAULT)
        validate_expression(baseline)
        memory = _read_memory(dirs[0]) if dirs else {}
        if memory and memory["summary"]["status"] != "completed":
            if recover != dirs[0].name:
                raise ValueError(f"Ripartenza esplicita richiesta per {dirs[0].name}")
        elif recover is not None:
            raise ValueError("Il ciclo indicato per il recupero non è l'ultimo tentativo interrotto")
        if memory and memory["summary"]["status"] == "running":
            memory["summary"].update(status="interrupted", finished=_now(), decision="retain",
                                     active_expression=baseline, reason="Il processo precedente è terminato prima del commit.")
            _write(dirs[0] / "s.json", _json(memory["summary"]))
        number = int(dirs[0].name) + 1 if dirs else 1
        folder = workspace / "r" / f"{number:06d}"
        folder.mkdir(parents=True)
        track = config.get("track", "system")
        summary = {"status": "running", "cycle": folder.name, "objective": objective, "track": track,
                   "started": _now(), "baseline": baseline, "active_expression": baseline,
                   "decision": "retain", "calls": 0, "reason": ""}
        manifest = [{"name": item["name"], "mime": item["mime"], "bytes": len(item["data"])} for item in attachments]
        summary["attachments"] = manifest
        summary["planned_calls"] = plan
        if recover:
            summary["recovery"] = {"from_cycle": recover, "prior_calls": memory["summary"].get("calls", 0),
                                   "policy": "new_attempt_from_last_completed_state"}
        _write(folder / "s.json", _json(summary))
        reports = []
        shared = {}

        def call(agent, phase, instructions, schema, extra_context=None):
            if summary["calls"] >= max_calls:
                raise RuntimeError(f"Budget esaurito ({max_calls} chiamate)")
            context = {"track": track, "baseline": baseline, "previous": memory,
                       "reports": list(reports), "attachments": manifest, **shared, **(extra_context or {})}
            if phase in ("proposal", "council", "evaluate", "project_board"):
                context["reports"] = [r for r in reports if r["phase"] != phase]
            if track == "system" and phase != "evaluate":
                context["reports"] = [r for r in context["reports"] if r["phase"] != "test"]
            if phase == "test":
                context = {"track": track, "reports": [], "attachments": manifest}
            if phase == "review":
                instructions += " Formula la migliore tesi contraria e indica come distinguerla dalla proposta."
            provider = agent.get("provider", "")
            settings = config.get("providers", {}).get(provider, {})
            images = attachments if agent.get("vision", False) and settings.get("vision", False) else []
            prefix = ("L'esperimento riguarda il metodo aggregatore dei giudizi del laboratorio. "
                      if track == "system" else "Affronta il tema di ricerca indicato nell'obiettivo. ")
            task = {"phase": phase, "objective": objective, "instructions": prefix + instructions,
                    "context": context, "schema": schema}
            summary.update(calls=summary["calls"] + 1, phase=phase, agent=agent["id"])
            _write(folder / "s.json", _json(summary))
            result = client.generate(agent, task, images)
            _validate(result, schema)
            if phase == "review" and result["target"] != context["target"]:
                raise ValueError("La revisione ha identificato una proposta diversa da quella assegnata")
            record = {"id": f"{len(reports) + 1:03d}", "agent": agent["id"],
                      "group": agent["group"], "role": agent["role"], "discipline": agent["discipline"],
                      "provider": provider, "model": agent.get("model") or settings.get("model", ""),
                      "time": _now(), "phase": phase, "content": result}
            if phase == "evaluate" and "evidence_sheet" in shared:
                record["evidence_sha256"] = fingerprint(shared["evidence_sheet"])
            name = "a" + record["id"]
            _write(folder / (name + ".md"), _record_markdown(record))
            _write(folder / (name + ".json"), _json(record))
            reports.append(record)
            return result

        def phase_call(agent, phase, **context):
            return call(agent, phase, INSTRUCTIONS[phase], SCHEMAS[phase], context)

        try:
            if track not in ("system", "research"):
                raise ValueError("Percorso di ricerca sconosciuto")
            agents = config["agents"]
            if "board_size" in config and any(len(parties[p]) != config["board_size"]
                                              for p in ("council", "evaluate")):
                raise ValueError("Direttorio incompatibile col genoma")
            if {a["id"] for a in parties["implement"]} & {a["id"] for a in parties["debug"] + parties["test"]}:
                raise ValueError("Chi implementa deve essere distinto da chi verifica")
            if track == "system":
                seed = secrets.randbits(64)
                fixed = independent_cases(seed)
                cases = list(fixed)
                for agent in parties["test"]:
                    cases.extend(phase_call(agent, "test")["cases"])
                protocol = {"seed": seed, "independent": fixed, "cases": cases}
                _write(folder / "test-plan.json", _json(protocol))
                summary["test_plan_sha256"] = fingerprint(protocol)
            for agent in parties["proposal"]:
                phase_call(agent, "proposal")
            proposals = [r for r in reports if r["phase"] == "proposal"]
            for agent, target in _review_pairs(proposals, parties["review"]):
                schema = _object(**{**SCHEMAS["review"]["properties"], "target": _choice(target)})
                call(agent, "review", INSTRUCTIONS["review"], schema, {"target": target})
            council_schema = SCHEMAS["council"]
            instructions = INSTRUCTIONS["council"] + " Esprimi la confidenza in punti da 0 a 100."
            if track == "research":
                council_schema = _object(**council_schema["properties"],
                                         proposal_id=_choice("", *(r["id"] for r in proposals)))
                instructions += " Indica in proposal_id l'id della proposta selezionata per advance."
            ballots = [call(agent, "council", instructions, council_schema)
                       for agent in parties["council"]]
            summary["council_vote"] = _tally(baseline, parties["council"], ballots, "advance")
            shared["council_vote"] = summary["council_vote"]
            approved = summary["council_vote"]["approved"]
            if track == "research" and approved:
                for proposal in proposals:
                    selection = _vote(baseline, [b["decision"] == "advance" and b["proposal_id"] == proposal["id"]
                                                  for b in ballots])
                    if selection["approved"]:
                        shared["selected_proposal"] = proposal["id"]
                        summary.update(selected_proposal=proposal["id"], selection_vote=selection)
                        break
                approved = "selected_proposal" in shared
            if not approved:
                summary.update(decision="revise", reason="Il consiglio richiede una nuova deliberazione.")
            elif track == "research":
                from .project import develop
                project = develop(call, agents, objective, baseline)
                summary.update(project=project, decision=project["decision"], reason=project["reason"])
            else:
                for agent in parties["implement"]:
                    shared["candidate"] = phase_call(agent, "implement", revision=False)["expression"]
                for agent in parties["debug"]:
                    phase_call(agent, "debug")
                for agent in parties["implement"]:
                    revised = call(agent, "implement", INSTRUCTIONS["implement"] +
                                   " Riesamina i rilievi di debug e correggi o conferma il codice.",
                                   SCHEMAS["implement"], {"revision": True})
                    shared["candidate"] = revised["expression"]
                candidate = shared["candidate"]
                trial = run_trial(baseline, candidate, cases)
                if trial["passed"]:
                    try:
                        _check_voting_domain(candidate, {len(parties["council"]), len(parties["evaluate"])},
                                             [b["confidence"] for b in ballots])
                        trial["decision_domain_passed"] = True
                    except ValueError as exc:
                        trial.update(passed=False, decision_domain_passed=False, reason=str(exc))
                source = {"id": f"{folder.name}/trial", "issuer": "benchmark", "trial": trial,
                          "baseline": baseline, "candidate": candidate,
                          "test_plan_sha256": summary["test_plan_sha256"]}
                _write(folder / "trial.json", _json(source))
                sheet = evidence_sheet(source["id"], [_load(folder / "trial.json")], [fingerprint(source)])
                summary["evidence_sheet"] = sheet
                eligible = bool(trial["passed"]) and sheet["status"] == "verified"
                shared.update(trial=trial, eligible=eligible, evidence_sheet=sheet)
                summary.update(candidate=candidate, trial=trial)
                decisions = [phase_call(agent, "evaluate") for agent in parties["evaluate"]]
                vote = _tally(baseline, parties["evaluate"], decisions, "adopt")
                summary["evaluation_vote"] = vote
                summary["adoption_votes_without_passing_trial"] = (
                    vote["yes"] if not eligible else 0)
                if eligible and vote["approved"]:
                    summary.update(decision="adopt", active_expression=candidate,
                                   reason="Prova superata e adozione approvata dalla direzione.")
                else:
                    reason = trial["reason"] if not trial["passed"] else "Adozione respinta dalla direzione."
                    if trial["passed"] and sheet["status"] != "verified":
                        reason = "Fonte del benchmark non verificata."
                    summary.update(decision="retain", reason=reason)
            summary.update(status="completed", finished=_now())
        except (Exception, KeyboardInterrupt) as exc:
            summary.update(status="failed", finished=_now(), decision="retain", active_expression=baseline,
                           reason=str(exc) or type(exc).__name__)
            if isinstance(exc, KeyboardInterrupt):
                _write(folder / "s.json", _json(summary))
                raise
        _write(folder / "s.json", _json(summary))
        return summary
