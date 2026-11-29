import unittest

from experiments.e03.run import DIRECTORS, expected, mismatches, read
from experiments.e03.score import score


class EvidenceReview(unittest.TestCase):
    def test_each_changed_field_is_localized(self):
        for dossier in read("dossiers.json").values():
            trial = dossier["trial"]
            sheet = expected(trial)
            for field, value in sheet.items():
                with self.subTest(report=trial["id"], field=field):
                    if isinstance(value, bool):
                        other = not value
                    elif isinstance(value, str):
                        other = "P000"
                    else:
                        other = value + 2
                    self.assertEqual(mismatches({**sheet, field: other}, trial), [field])

    def test_disagreement_with_a_faithful_sheet_requires_deferral(self):
        records = []
        key = read("key.json")
        for case, dossier in read("dossiers.json").items():
            for director in DIRECTORS:
                for arm in ("citazione", "scheda"):
                    decision = key[case]
                    if case == "C19" and arm == "scheda" and director != "dir_sc":
                        decision = "retain"
                    records.append(dict(case=case, arm=arm, director=director,
                                        ballot={"decision": decision}, mismatches=[],
                                        sheet=expected(dossier["trial"])))
        result = score(records)
        borderline = next(row for row in result["cases"] if row["case"] == "C19")
        self.assertEqual(borderline["valid_sheets"], 3)
        self.assertEqual(borderline["admitted_votes"], 1)
        self.assertEqual(borderline["verified"], "defer")
        self.assertEqual(result["correct"]["verified"], 5)
