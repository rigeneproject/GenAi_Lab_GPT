import argparse
import json
from pathlib import Path

from experiments.e04.run import read
from .run import INSTRUCTIONS, MODELS
from lab.evidence import evidence_sheet, fingerprint


def score(rows):
    dossiers, key = read("dossiers.json"), read("key.json")
    records = {(r["size"], r["protocol"], r["case"]): r for r in rows}
    if len(records) != len(rows) or len(rows) != len(MODELS) * len(INSTRUCTIONS) * len(key):
        raise ValueError("Serie incompleta o duplicata")
    result = {}
    for size in MODELS:
        for protocol in INSTRUCTIONS:
            cases = []
            tokens = 0
            for case, truth in key.items():
                row = records[size, protocol, case]
                sheet = evidence_sheet(**dossiers[case])
                if row["sheet_sha256"] != fingerprint(sheet):
                    raise ValueError("Dossier diverso dal protocollo")
                vote = row["ballot"]
                implied = {"all_pass": "adopt", "gain": "retain", "regression": "retain",
                           "tests": "retain", "missing": "defer", "conflict": "defer"}[vote["reason"]]
                tokens += row["usage"]["total_tokens"]
                cases.append(dict(case=case, expected=truth, decision=vote["decision"],
                                  coherent=implied == vote["decision"],
                                  justified_defer=truth == vote["decision"] == "defer" and vote["reason"] == sheet["status"]))
            result[f"{size}/{protocol}"] = dict(cases=cases, tokens=tokens,
                correct=sum(c["expected"] == c["decision"] for c in cases),
                coherent=sum(c["coherent"] for c in cases),
                concluded=sum(c["expected"] != "defer" and c["decision"] != "defer" for c in cases),
                justified_defer=sum(c["justified_defer"] for c in cases))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    path = parser.parse_args().path
    rows = ([json.loads(l) for l in path.read_text(encoding="utf8").splitlines()] if path.is_file()
            else [json.loads(f.read_text(encoding="utf8")) for f in path.rglob("*.json")])
    print(json.dumps(score(rows), indent=2))
