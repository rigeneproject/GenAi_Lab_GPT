import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class PilotTests(unittest.TestCase):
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
