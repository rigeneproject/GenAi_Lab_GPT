"""Conteggi appaiati e copertura del quorum dopo validazione delle schede."""
import argparse
import json
from collections import Counter
from pathlib import Path

from .run import DIRECTORS, expected, mismatches, read


def score(rows):
    key, cases = read("key.json"), read("dossiers.json")
    votes = {(r["case"], r["arm"], r["director"]): r for r in rows}
    if len(votes) != len(rows) or len(rows) != 6 * len(key):
        raise ValueError("Voti duplicati o mancanti")
    details, errors = [], Counter()
    for case, truth in key.items():
        trial = cases[case]["trial"]
        ref = expected(trial)
        target = "adopt" if all(ref[k] for k in ("gain_pass","regression_pass","tests_pass")) else "retain"
        if truth != target:
            raise ValueError("La chiave è incompatibile con la fonte")
        result = dict(case=case, target=truth)
        for arm in ("citazione", "scheda"):
            ballots = [votes[case, arm, d] for d in DIRECTORS]
            choices = [r["ballot"]["decision"] for r in ballots]
            result[arm] = "adopt" if choices.count("adopt") >= 2 else "retain"
            if arm == "scheda":
                accepted = []
                for row, choice in zip(ballots, choices):
                    issues = mismatches(row["sheet"], trial)
                    if issues != row["mismatches"]:
                        raise ValueError("Traccia di validazione incoerente")
                    errors.update(issues)
                    if not issues and choice == target:
                        accepted.append(choice)
                result["valid_sheets"] = sum(not r["mismatches"] for r in ballots)
                result["admitted_votes"] = len(accepted)
                result["verified"] = target if len(accepted) >= 2 else "defer"
        details.append(result)
    return dict(cases=details, correct={arm:sum(r[arm] == r["target"] for r in details)
                for arm in ("citazione","scheda","verified")}, errors=dict(errors))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path",type=Path)
    path = p.parse_args().path
    rows = ([json.loads(l) for l in path.read_text(encoding="utf8").splitlines()] if path.is_file()
            else [json.loads(f.read_text(encoding="utf8")) for f in path.rglob("*.json")])
    print(json.dumps(score(rows),indent=2))
