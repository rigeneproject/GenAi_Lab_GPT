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
    parser.add_argument("--research", metavar="DOMANDA",
                        help="Sviluppa e rivede un protocollo per una domanda specifica")
    parser.add_argument("--models", type=Path, default=os.getenv("LAB_MODELS_FILE"),
                        help="Configurazione provider e assegnazioni per agente")
    args = parser.parse_args()
    genome = rules("genome")
    evolution = rules("evolution")
    config = {**genome, **rules("epigenome")}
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
        while True:
            history = sorted((root / "r").glob("[0-9]*"))
            if history:
                path = history[-1] / "s.json"
                last = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
                if last.get("status") != "completed":
                    print("Interruzione registrata: verificare il ciclo prima di un nuovo esperimento.")
                    return 1
                if last["decision"] in evolution["quiescent_decisions"]:
                    break
                if last["decision"] == "ready":
                    break
            if len(history) >= genome["max_cycles"]:
                break
            objective = evolution["after_adopt"] if read_state(root)["cycle"] else genome["objective"]
            if args.research is not None:
                objective = question
            meter = Meter(client, genome["max_calls_per_agent"])
            result = run_cycle(config, meter, root, objective, images,
                               genome["calls_per_cycle"] * genome["stop_percent"] // 100)
            print(mode, result["cycle"], result["status"], result["decision"], result["reason"], flush=True)
            if result["status"] != "completed":
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
