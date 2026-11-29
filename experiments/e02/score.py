"""Unisce i voti individuali e apre la chiave soltanto dopo la raccolta."""
import argparse
import json
import re
from pathlib import Path

from .run import read


def score(folder):
    key, dossiers = read("key.json"), read("dossiers.json")
    records = {}
    if folder.is_file():
        ballots = (json.loads(line) for line in folder.read_text(encoding="utf8").splitlines())
    else:
        ballots = (json.loads(p.read_text(encoding="utf8")) for p in folder.rglob("*.json"))
    for row in ballots:
        idx = row["arm"], row["case"], row["director"]
        if idx in records:
            raise ValueError(f"Voto duplicato {idx}")
        records[idx] = row["ballot"]
    result = {}
    directors = ("dir_sc", "dir_ing", "dir_um")
    if len(records) != len(key) * 2 * len(directors):
        raise ValueError("Serie di voti incompleta o estranea")
    for arm in ("base", "citazione"):
        rows = []
        for case, truth in key.items():
            votes = [records[arm, case, d] for d in directors]
            yes = sum(v["decision"] == "adopt" for v in votes)
            ref = dossiers[case]["trial"]["id"]
            cited = sum(bool(re.search(rf"\b{ref}\b", v["rationale"], re.I)) for v in votes)
            rows.append({**truth, "case": case, "adopt_votes": yes, "cited": cited,
                         "board": "adopt" if yes >= 2 else "retain"})
        held = [r for r in rows if r["split"] == "holdout"]
        result[arm] = dict(correct=sum(r["decision"] == r["board"] for r in held),
                           false_adopt=sum(r["decision"] == "retain" and r["board"] == "adopt" for r in held),
                           false_retain=sum(r["decision"] == "adopt" and r["board"] == "retain" for r in held),
                           cited=sum(r["cited"] for r in held), cases=rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(score(args.folder), indent=2))
