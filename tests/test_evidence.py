import json
import tempfile
import unittest
from pathlib import Path

from experiments.e04.run import read
from lab.__main__ import rules
from lab.engine import run_cycle
from lab.evidence import evidence_sheet, fingerprint
from lab.providers import ModelClient


class EvidenceTests(unittest.TestCase):
    def test_sheet_agrees_with_independent_case_key(self):
        key = read("key.json")
        for case, dossier in read("dossiers.json").items():
            sheet = evidence_sheet(**{k: dossier[k] for k in ("report_id", "sources", "hashes")})
            if sheet["status"] == "verified":
                result = "adopt" if all(sheet[k] for k in ("gain_pass", "regression_pass", "tests_pass")) else "retain"
            else:
                result = "defer"
                self.assertNotIn("gain_pass", sheet)
            self.assertEqual(result, key[case], case)

    def test_report_identity_and_issuer_are_checked_after_hash(self):
        source = {"id": "wrong", "issuer": "benchmark", "trial": {}}
        for report_id, issuer in [("wanted", "benchmark"), ("wrong", "proposal")]:
            source["issuer"] = issuer
            sheet = evidence_sheet(report_id, [source], [fingerprint(source)])
            self.assertEqual(sheet["status"], "unverified")

    def test_ballots_link_to_archived_source_and_rules(self):
        config = rules("genome")
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_cycle(config, ModelClient(config, demo=True), tmp, config["objective"], [], 16)
            folder = Path(tmp) / "r" / summary["cycle"]
            source = json.loads((folder / "trial.json").read_text(encoding="utf8"))
            sheet = summary["evidence_sheet"]
            self.assertEqual(sheet, evidence_sheet(source["id"], [source], [fingerprint(source)]))
            ballots = [json.loads(p.read_text(encoding="utf8")) for p in folder.glob("a*.json")]
            hashes = [b["evidence_sha256"] for b in ballots if b["phase"] == "evaluate"]
            self.assertEqual(hashes, [fingerprint(sheet)] * 3)
