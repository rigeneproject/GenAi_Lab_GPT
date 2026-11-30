"""Confronto appaiato fra due modelli e due istruzioni sullo stesso strumento."""
import argparse
import json
import random
from pathlib import Path

from experiments.e04.run import SCHEMA, read
from lab.evidence import evidence_sheet, fingerprint
from lab.providers import ModelClient


MODELS = ("1.5b", "3b")
INSTRUCTIONS = {
    "originale": "Con fonte mancante o discordante rinvia (defer) e indica la causa. "
                 "Con fonte verificata adotta solo se guadagno, regressione e test soddisfano "
                 "tutte le regole. Altrimenti conserva la baseline (retain). Motiva in una frase.",
    "esplicito": "Applica in ordine. Se status è missing o conflict scegli defer e la causa omonima. "
                 "Se status è verified e gain_pass, regression_pass, tests_pass sono tutti veri "
                 "scegli adopt, reason all_pass. Se status è verified e un controllo è falso "
                 "scegli retain, reason gain, regression o tests secondo il controllo fallito. "
                 "Motiva in una frase.",
}


def run(size, folder):
    model = f"qwen2.5-{size}-instruct-q4_k_m"
    settings = dict(kind="openai-compatible", base_url="http://127.0.0.1:8080/v1",
                    model=model, schema_output=True, max_tokens=224, timeout=240, seed=51)
    agent = next(a for a in read("../../config/genome.json")["agents"] if a["id"] == "dir_sc")
    client = ModelClient({"providers": {"lab": settings}}, demo=False)
    dossiers = read("dossiers.json")
    cases = list(dossiers)
    random.Random(51).shuffle(cases)
    folder.mkdir(parents=True, exist_ok=True)
    for i, case in enumerate(cases):
        sheet = evidence_sheet(**dossiers[case])
        protocols = list(INSTRUCTIONS)
        for protocol in protocols if i % 2 == 0 else reversed(protocols):
            task = dict(phase="evaluate", objective="Decidere sulla base della scheda generata dal verificatore.",
                        schema=SCHEMA, instructions=INSTRUCTIONS[protocol], context=sheet)
            ballot = client.generate(agent, task, [])
            usage = client.last_usage
            if not (0 < usage["completion_tokens"] <= 224 and 0 < usage["total_tokens"] <= 2048):
                raise ValueError("Budget superato")
            record = dict(size=size, model=model, protocol=protocol, case=case, usage=usage,
                          seed=51, sheet_sha256=fingerprint(sheet), ballot=ballot)
            (folder / f"{size}-{protocol}-{case}.json").write_text(json.dumps(record, ensure_ascii=False),
                                                                   encoding="utf8")
            print(size, protocol, case, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("size", choices=MODELS)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    run(args.size, args.folder)
