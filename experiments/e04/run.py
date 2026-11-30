"""Repliche appaiate, identica scheda e identico budget per ogni ruolo."""
import argparse
import json
import random
import time
from pathlib import Path

from experiments.e02.run import MODEL
from lab.engine import TEXT, _choice, _object
from lab.evidence import evidence_sheet, fingerprint
from lab.providers import ModelClient

ROOT = Path(__file__).resolve().parent
ROLES = ("dir_sc", "dir_ing", "dir_um")
SCHEMA = _object(decision=_choice("adopt", "retain", "defer"),
                 reason=_choice("all_pass", "gain", "regression", "tests", "missing", "conflict"),
                 rationale=TEXT)


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def run(slot, folder):
    agents = {a["id"]: a for a in read("../../config/genome.json")["agents"]}
    seed = 51 + ROLES.index(slot)
    settings = dict(kind="openai-compatible", base_url="http://127.0.0.1:8080/v1",
                    model=MODEL, schema_output=True, max_tokens=224, timeout=240, seed=seed)
    client = ModelClient({"providers": {"lab": settings}}, demo=False)
    cases = read("dossiers.json")
    order = list(cases)
    random.Random(seed).shuffle(order)
    folder.mkdir(parents=True, exist_ok=True)
    for index, case in enumerate(order):
        dossier = cases[case]
        sheet = evidence_sheet(dossier["report_id"], dossier["sources"], dossier["hashes"])
        arms = ("single", "board") if index % 2 == 0 else ("board", "single")
        for arm in arms:
            agent = agents["dir_sc" if arm == "single" else slot]
            task = {"phase": "evaluate", "context": sheet, "schema": SCHEMA,
                    "objective": "Decidere sulla base della scheda generata dal verificatore.",
                    "instructions": "Con fonte mancante o discordante rinvia (defer) e indica la causa. "
                    "Con fonte verificata adotta solo se guadagno, regressione e test soddisfano "
                    "tutte le regole. Altrimenti conserva la baseline (retain). Motiva in una frase."}
            start = time.monotonic()
            ballot = client.generate(agent, task, [])
            usage = client.last_usage
            if not (0 < usage["completion_tokens"] <= 224 and 0 < usage["total_tokens"] <= 2048):
                raise ValueError("Contabilità token fuori budget")
            record = dict(case=case, arm=arm, slot=slot, reviewer=agent["id"], seed=seed,
                          model=MODEL, sheet=sheet, sheet_sha256=fingerprint(sheet), ballot=ballot,
                          usage=usage, seconds=round(time.monotonic()-start, 3))
            (folder / f"{case}-{arm}-{slot}.json").write_text(
                json.dumps(record, ensure_ascii=False), encoding="utf8")
            print(case, arm, slot, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("slot", choices=ROLES)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    run(args.slot, args.folder)
