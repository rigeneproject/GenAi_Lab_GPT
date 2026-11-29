"""E03: controllo della provenienza, delle misure e delle soglie prima del voto."""
import argparse
import json
import random
from decimal import Decimal
from pathlib import Path

from experiments.e02.run import EXTRA, MODEL, RULE
from lab.engine import INSTRUCTIONS, NUMBER, SCHEMAS, TEXT, _object
from lab.providers import ModelClient

ROOT = Path(__file__).resolve().parent
DIRECTORS = ("dir_sc", "dir_ing", "dir_um")
BOOL = {"type": "boolean"}
SHEET = _object(report_id=TEXT, baseline_mae=NUMBER, candidate_mae=NUMBER,
                gain=NUMBER, min_gain=NUMBER, gain_pass=BOOL, regression=NUMBER,
                regression_limit=NUMBER, regression_pass=BOOL, tests_observed=BOOL,
                tests_required=BOOL, tests_pass=BOOL)


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def expected(trial):
    gain = Decimal(str(trial["baseline_mae"])) - Decimal(str(trial["candidate_mae"]))
    return dict(report_id=trial["id"], baseline_mae=trial["baseline_mae"],
                candidate_mae=trial["candidate_mae"], gain=float(gain), min_gain=0.05,
                gain_pass=gain >= Decimal("0.05"), regression=trial["max_regression"],
                regression_limit=1, regression_pass=trial["max_regression"] <= 1,
                tests_observed=trial["agent_cases_passed"], tests_required=True,
                tests_pass=trial["agent_cases_passed"])


def mismatches(sheet, trial):
    return [k for k, v in expected(trial).items() if sheet[k] != v]


def run(director, output):
    agent = next(a for a in read("../../config/genome.json")["agents"] if a["id"] == director)
    settings = dict(kind="openai-compatible", base_url="http://127.0.0.1:8080/v1",
                    model=MODEL, schema_output=True, timeout=240, seed=42)
    client = ModelClient({"providers": {agent["provider"]: settings}}, demo=False)
    cases = read("dossiers.json")
    order = list(cases)
    random.Random(43).shuffle(order)
    output.mkdir(parents=True, exist_ok=True)
    for arm in ("citazione", "scheda"):
        for case in order:
            context = dict(cases[case])
            record = dict(arm=arm, case=case, director=director, model=MODEL)
            if arm == "scheda":
                sheet = client.generate(agent, dict(phase="evidence", objective=RULE,
                    instructions="Compila la scheda dal rapporto indipendente. gain = baseline_mae meno candidate_mae. "
                    "Separa il valore misurato, la soglia richiesta e l'esito di ciascuna verifica.",
                    context=context, schema=SHEET), [])
                errors = mismatches(sheet, context["trial"])
                record.update(sheet=sheet, mismatches=errors)
                context.update(scheda=sheet, campi_in_disaccordo_con_fonte_o_regola=errors)
            record["ballot"] = client.generate(agent, dict(phase="evaluate", objective=RULE,
                instructions=INSTRUCTIONS["evaluate"] + EXTRA, context=context,
                schema=SCHEMAS["evaluate"]), [])
            (output / f"{arm}-{case}-{director}.json").write_text(
                json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8")
            print(director, arm, case, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("director", choices=DIRECTORS)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    run(args.director, args.output)
