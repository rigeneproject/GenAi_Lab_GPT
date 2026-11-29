import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lab.__main__ import rules
from lab.engine import run_cycle
from lab.providers import ModelClient


class PilotTests(unittest.TestCase):
    def test_unanimous_adoption_of_unchanged_mean_is_blocked(self):
        config = rules("genome")

        class OverconfidentBoard(ModelClient):
            def generate(self, agent, task, attachments):
                response = super().generate(agent, task, attachments)
                if task["phase"] == "implement":
                    response["expression"] = "mean(values)"
                if task["phase"] == "test":
                    response["cases"] = [{"values": [1, 2, 3], "expected": 2, "tolerance": 0}]
                if task["phase"] == "evaluate":
                    response["decision"] = "adopt"
                return response

        with tempfile.TemporaryDirectory() as directory:
            result = run_cycle(config, OverconfidentBoard(config, demo=True), directory,
                               config["objective"], [], max_calls=16)
        self.assertEqual(result["trial"]["gain"], 0)
        self.assertEqual(result["adoption_votes_without_passing_trial"], 3)
        self.assertEqual(result["decision"], "retain")

    def test_exhaustion_preserves_baseline_and_reports(self):
        config = rules("genome")
        with tempfile.TemporaryDirectory() as directory:
            result = run_cycle(config, ModelClient(config, demo=True), directory,
                               config["objective"], [], max_calls=2)
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["active_expression"], "mean(values)")
            self.assertEqual(result["calls"], 2)
            folder = Path(directory) / "r" / result["cycle"]
            self.assertEqual(len(list(folder.glob("a*.json"))), 2)

    def test_blind_first_round_and_sealed_ballots(self):
        config = rules("genome")
        seen = []

        class Observer(ModelClient):
            def generate(self, agent, task, attachments):
                if task["phase"] in ("proposal", "council", "evaluate"):
                    seen.append((task["phase"], [r["phase"] for r in task["context"]["reports"]]))
                return super().generate(agent, task, attachments)

        with tempfile.TemporaryDirectory() as directory:
            result = run_cycle(config, Observer(config, demo=True), directory,
                               config["objective"], [], max_calls=16)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(seen), 9)
        for phase, visible in seen:
            self.assertNotIn(phase, visible)

    def test_adoption_quiescence_and_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            cmd = [sys.executable, "-m", "lab", "--workspace", directory]
            subprocess.run(cmd, check=True, capture_output=True)
            folders = sorted((Path(directory) / "demo" / "r").iterdir())
            self.assertEqual(len(folders), 2)
            first, last = [json.loads((p / "s.json").read_text(encoding="utf8")) for p in folders]
            self.assertEqual((first["decision"], last["decision"]), ("adopt", "retain"))
            self.assertEqual(first["active_expression"], last["baseline"])
            for folder in folders:
                self.assertEqual(len(list(folder.glob("a*.md"))), 16)
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(folders, sorted(folders[0].parent.iterdir()))
