"""Ingresso del pilota locale e del job cloud."""
import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

from .engine import _locked, read_state, run_cycle
from .media import load_attachments
from .providers import ModelClient

CONFIG = Path(__file__).resolve().parents[1] / "config"


def rules(name):
    return json.loads((CONFIG / (name + ".json")).read_text(encoding="utf-8"))


class Meter:
    def __init__(self, client, limit):
        self.client = client
        self.limit = limit
        self.counts = Counter()

    def generate(self, agent, task, images):
        key = agent["id"]
        if self.counts[key] >= self.limit:
            raise RuntimeError(f"Quota individuale raggiunta per {key}")
        self.counts[key] += 1
        return self.client.generate(agent, task, images)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--workspace", type=Path, default=Path("work"))
    parser.add_argument("--image", action="append", default=[])
    parser.add_argument("--recover", metavar="CICLO",
                        help="Avvia un nuovo tentativo dopo il ciclo fallito/interrotto indicato")
    parser.add_argument("--research", metavar="DOMANDA",
                        help="Sviluppa e rivede un protocollo per una domanda specifica")
    parser.add_argument("--models", type=Path, default=os.getenv("LAB_MODELS_FILE"),
                        help="Configurazione provider e assegnazioni per agente")
    args = parser.parse_args()
    genome = rules("genome")
    evolution = rules("evolution")
    epigenome = rules("epigenome")
    if set(epigenome) - {"initial_expression"}:
        parser.error("Chiave epigenetica estranea ai parametri regolabili")
    config = {**genome, **epigenome}
    if args.live and not args.models and (not os.getenv("LAB_MODEL") or not os.getenv("LAB_API_KEY")):
        parser.error("Il servizio richiede LAB_MODEL e LAB_API_KEY")
    mode = "live" if args.live else "demo"
    config["providers"] = {"lab": {"kind": "openai-compatible",
        "base_url": os.getenv("LAB_BASE_URL", "https://api.openai.com/v1"),
        "model": os.getenv("LAB_MODEL") if args.live else "fixture-v1",
        "api_key_env": "LAB_API_KEY", "vision": True}}
    if args.live and args.models:
        mapping = json.loads(args.models.read_text(encoding="utf-8"))
        config["providers"] = mapping["providers"]
        for agent in config["agents"]:
            provider = mapping["assignments"][agent["id"]]
            if provider not in config["providers"]:
                parser.error(f"Provider sconosciuto per {agent['id']}")
            agent["provider"] = provider
    images = load_attachments(args.image)
    client = ModelClient(config, demo=not args.live)
    root = args.workspace / mode
    if args.research is not None:
        question = args.research.strip()
        if not 1 <= len(question) <= 2000:
            parser.error("La domanda deve contenere da 1 a 2000 caratteri")
        config["track"] = "research"
        root = root / "projects" / hashlib.sha256(question.encode()).hexdigest()[:16]
    # Il lock esterno protegge il controllo del limite anche tra due processi.
    with _locked(root / "control"):
        recover = args.recover
        cap = genome["calls_per_cycle"] * genome["stop_percent"] // 100
        while True:
            history = sorted((root / "r").glob("[0-9]*"))
            summaries = [json.loads((p / "s.json").read_text(encoding="utf-8"))
                         if (p / "s.json").exists() else {} for p in history]
            if recover and (not history or recover != history[-1].name
                            or summaries[-1].get("status") == "completed"):
                parser.error("--recover deve identificare l'ultimo ciclo fallito o interrotto")
            if history:
                last = summaries[-1]
                if last.get("status") != "completed" and not recover:
                    print(f"Interruzione registrata. Ispezionare {history[-1]} e ripartire con --recover {history[-1].name}.")
                    return 1
                if not recover:
                    revising = args.research is not None and last["decision"] == "revise"
                    if last["decision"] == "ready" or (last["decision"] in evolution["quiescent_decisions"] and not revising):
                        break
            if sum(s.get("status") == "completed" for s in summaries) >= genome["max_cycles"]:
                break
            remaining = cap * genome["max_cycles"] - sum(s.get("calls", 0) for s in summaries)
            objective = evolution["after_adopt"] if read_state(root)["cycle"] else genome["objective"]
            if args.research is not None:
                objective = question
            meter = Meter(client, genome["max_calls_per_agent"])
            try:
                result = run_cycle(config, meter, root, objective, images, min(cap, remaining), recover=recover)
            except ValueError as exc:
                print(exc)
                return 1
            recover = None
            print(mode, result["cycle"], result["status"], result["decision"], result["reason"], flush=True)
            if result["status"] != "completed":
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
