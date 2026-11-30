import argparse
import json
from collections import Counter
from pathlib import Path

from lab.evidence import evidence_sheet, fingerprint
from .run import ROLES, read


def score(rows):
    cases, key = read("dossiers.json"), read("key.json")
    index = {(r["case"], r["slot"], r["arm"]): r for r in rows}
    if len(index) != len(rows) or len(rows) != len(key)*6:
        raise ValueError("Raccolta incompleta o duplicata")
    result = {}
    for arm in ("single", "board"):
        details = []
        prompt_tokens = completion_tokens = 0
        seconds = 0
        for case, target in key.items():
            dossier = cases[case]
            sheet = evidence_sheet(dossier["report_id"], dossier["sources"], dossier["hashes"])
            votes = []
            reasons = []
            for i, slot in enumerate(ROLES):
                r = index[case, slot, arm]
                if (r["sheet"] != sheet or r["sheet_sha256"] != fingerprint(sheet)
                        or r["reviewer"] != ("dir_sc" if arm == "single" else slot)
                        or r["seed"] != 51+i):
                    raise ValueError("Scheda o assegnazione difforme")
                votes.append(r["ballot"]["decision"])
                reasons.append(r["ballot"]["reason"])
                prompt_tokens += r["usage"]["prompt_tokens"]
                completion_tokens += r["usage"]["completion_tokens"]
                seconds += r["seconds"]
            winner, n = Counter(votes).most_common(1)[0]
            verdict = winner if n >= 2 else "defer"
            justified = sum(v == "defer" and reason == sheet["status"] for v,reason in zip(votes,reasons))
            details.append(dict(case=case, target=target, decision=verdict, votes=votes,
                                justified_deferral=(justified>=2) if target=="defer" else None))
        result[arm] = dict(correct=sum(d["target"]==d["decision"] for d in details),
            valid_concluded=sum(d["target"]!="defer" and d["decision"]!="defer" for d in details),
            false_adopt=sum(d["decision"]=="adopt" and d["target"]!="adopt" for d in details),
            false_retain=sum(d["decision"]=="retain" and d["target"]=="adopt" for d in details),
            justified_deferrals=sum(d["justified_deferral"] is True for d in details),
            prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
            seconds_summed=round(seconds,2), cases=details)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    path = p.parse_args().path
    rows = ([json.loads(l) for l in path.read_text(encoding="utf8").splitlines()] if path.is_file()
            else [json.loads(f.read_text(encoding="utf8")) for f in path.rglob("*.json")])
    print(json.dumps(score(rows), indent=2))
