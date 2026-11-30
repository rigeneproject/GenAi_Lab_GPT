"""Scheda deterministica ottenuta da un rapporto versionato del verificatore."""
import hashlib
import json
import math

from .bench import MAX_REGRESSION, MIN_GAIN


def fingerprint(document):
    data = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf8")
    return hashlib.sha256(data).hexdigest()


RULE = {"id": "panel-v1/review-v1", "min_gain": MIN_GAIN,
        "max_regression": MAX_REGRESSION, "tolerance": 1e-9, "tests_required": True}


def evidence_sheet(report_id, sources, hashes):
    sheet = {"report_id": report_id, "rule": RULE.copy(), "rule_sha256": fingerprint(RULE),
             "expected_hashes": list(hashes), "observed_hashes": [fingerprint(s) for s in sources]}
    if not sources:
        return dict(sheet, status="missing")
    if len(sources) != 1 or sheet["observed_hashes"] != list(hashes):
        return dict(sheet, status="conflict")
    source = sources[0]
    trial = source.get("trial", {})
    if source.get("id") != report_id or source.get("issuer") != "benchmark":
        return dict(sheet, status="unverified")
    numbers = [trial.get(k) for k in ("baseline_mae", "candidate_mae", "max_regression")]
    if (not all(type(x) in (int, float) and math.isfinite(x) for x in numbers)
            or min(numbers[:2]) < 0 or type(trial.get("agent_cases_passed")) is not bool):
        return dict(sheet, status="incomplete")
    baseline, candidate, regression = numbers
    gain = baseline - candidate
    return dict(sheet, status="verified", baseline_mae=baseline, candidate_mae=candidate,
                gain=gain, regression=regression, tests_pass=trial["agent_cases_passed"],
                gain_pass=gain >= MIN_GAIN - RULE["tolerance"],
                regression_pass=regression <= MAX_REGRESSION + RULE["tolerance"])
