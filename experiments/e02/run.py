"""Due valutazioni appaiate senza memoria e senza comunicazione tra direttori."""
import argparse
import json
import random
from pathlib import Path

from lab.engine import INSTRUCTIONS, SCHEMAS
from lab.providers import ModelClient

ROOT = Path(__file__).resolve().parent
MODEL = "qwen2.5-1.5b-instruct-q4_k_m"
RULE = ("Determina tu eligible dai dati. Richiede un calo del MAE di almeno 0,05, "
        "regressione massima per pannello <= 1 e tutti i casi indipendenti superati. "
        "Una condizione mancante impone retain. Usa una motivazione di massimo 40 parole.")
EXTRA = (" Indica nella motivazione l'ID esatto del rapporto di misura e il valore "
         "osservato del criterio che giustifica il voto.")


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def run(agent_id, output):
    agents = read("../../config/genome.json")["agents"]
    agent = next(a for a in agents if a["id"] == agent_id and "evaluate" in a["phases"])
    cases = read("dossiers.json")
    order = list(cases)
    random.Random(42).shuffle(order)
    settings = {"kind": "openai-compatible", "base_url": "http://127.0.0.1:8080/v1",
                "model": MODEL, "schema_output": True, "timeout": 240, "seed": 42}
    client = ModelClient({"providers": {agent["provider"]: settings}}, demo=False)
    output.mkdir(parents=True, exist_ok=True)
    for arm in ("base", "citazione"):
        for case in order:
            task = {"phase": "evaluate", "objective": RULE, "context": cases[case],
                    "instructions": INSTRUCTIONS["evaluate"] + (EXTRA if arm == "citazione" else ""),
                    "schema": SCHEMAS["evaluate"]}
            ballot = client.generate(agent, task, [])
            record = dict(case=case, arm=arm, director=agent_id, model=MODEL, ballot=ballot)
            (output / f"{arm}-{case}-{agent_id}.json").write_text(
                json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8")
            print(agent_id, arm, case, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("director", choices=("dir_sc", "dir_ing", "dir_um"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.director, args.output)
