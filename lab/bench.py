"""Confronto ripetibile di aggregatori per giudizi numerici.

Il benchmark panel-v1 misura l'errore assoluto rispetto a un punteggio latente
noto su una scala da 0 a 100. Per ogni punteggio usa quattro pannelli di giudizi:
uno simmetrico, uno asimmetrico a media esatta e due con un estremo sostituito.
Tutti i pannelli hanno lo stesso peso. La promozione richiede un guadagno di
almeno 0,05 punti di MAE e al massimo 1 punto di regressione su ciascun pannello.
Occorre superare anche tutti i casi funzionali separati proposti dal tester.
Il risultato riguarda questi pannelli sintetici e la tolleranza scelta. Il loro
riuso nel ciclo consente confronti ripetibili e può favorire sovradattamento.

La DSL accetta numeri finiti, +, -, *, /, segni unari e chiamate a un
aggregatore con il solo argomento values. trimmed_mean rimuove il valore
minimo e massimo quando ci sono almeno tre giudizi.
"""

import ast
import operator
import random
import statistics


BENCHMARK = "panel-v1"
MIN_GAIN = 0.05
MAX_REGRESSION = 1.0
MAX_VALUES = 128
MAX_CASES = 64
MAX_TEST_TOLERANCE = 1.0
INPUT_LIMIT = 1_000_000
CALCULATION_LIMIT = 1_000_000_000


def _trimmed_mean(values):
    ordered = sorted(values)
    return statistics.fmean(ordered[1:-1] if len(ordered) > 2 else ordered)


_AGGREGATORS = {
    "mean": statistics.fmean,
    "median": statistics.median,
    "trimmed_mean": _trimmed_mean,
    "min": min,
    "max": max,
}
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _number(value, limit, label):
    if type(value) not in (int, float) or not -limit <= value <= limit:
        raise ValueError(f"{label} richiede un numero finito compreso tra {-limit} e {limit}")
    return float(value)


def _values(raw):
    if not isinstance(raw, (tuple, list)) or not 1 <= len(raw) <= MAX_VALUES:
        raise ValueError(f"Il pannello richiede da 1 a {MAX_VALUES} giudizi")
    return tuple(_number(value, INPUT_LIMIT, "Il giudizio") for value in raw)


def _validate(node, depth):
    if depth > 12:
        raise ValueError("Espressione troppo profonda")
    if isinstance(node, ast.Constant):
        _number(node.value, INPUT_LIMIT, "La costante")
    elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        _validate(node.left, depth + 1)
        _validate(node.right, depth + 1)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        _validate(node.operand, depth + 1)
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if (node.func.id not in _AGGREGATORS or node.keywords or len(node.args) != 1
                or not isinstance(node.args[0], ast.Name) or node.args[0].id != "values"):
            raise ValueError("Chiamata estranea al linguaggio degli aggregatori")
    else:
        raise ValueError("Costrutto estraneo al linguaggio degli aggregatori")


def _parse(expression):
    if not isinstance(expression, str) or not 1 <= len(expression) <= 240:
        raise ValueError("L'espressione deve contenere da 1 a 240 caratteri")
    source = expression.strip()
    if not source.isascii() or not source.isprintable() or "#" in source:
        raise ValueError("L'espressione deve occupare una riga di testo ASCII")
    try:
        root = ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("Sintassi dell'espressione non valida") from exc
    if sum(1 for _ in ast.walk(root)) > 64:
        raise ValueError("Espressione troppo complessa")
    _validate(root, 1)
    return root


def validate_expression(expression: str) -> None:
    """Solleva ValueError se la sintassi o la complessità superano la DSL."""
    _parse(expression)


def _evaluate(node, values):
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Call):
        return float(_AGGREGATORS[node.func.id](values))
    if isinstance(node, ast.UnaryOp):
        return _UNARY[type(node.op)](_evaluate(node.operand, values))
    left = _evaluate(node.left, values)
    right = _evaluate(node.right, values)
    try:
        result = _BINARY[type(node.op)](left, right)
    except ZeroDivisionError as exc:
        raise ValueError("Divisione per zero nel candidato") from exc
    return _number(result, CALCULATION_LIMIT, "Il risultato intermedio")


def aggregate(expression: str, values: list[float]) -> float:
    """Interpreta la DSL su un pannello di giudizi finiti."""
    return _evaluate(_parse(expression), _values(values))


def _reference_panels():
    for target in (20, 35, 50, 65, 80):
        yield "simmetrico", target, [target + d for d in (-4, -2, 2, 4)]
        yield "asimmetrico", target, [target + d for d in (-6, -2, 1, 3, 4)]
        yield "estremo_basso", target, [0, target - 2, target, target + 2, target + 4]
        yield "estremo_alto", target, [target - 4, target - 2, target, target + 2, 100]


def independent_cases(seed):
    """Centri noti per costruzione; nuove istanze congelate prima delle proposte."""
    rng = random.Random(seed)
    cases = []
    for offsets in ((-3, -1, 1, 3), (-1, 0, 0, 1, 24), (-24, -1, 0, 0, 1)):
        centre = rng.randint(25, 75)
        values = [centre + offset for offset in offsets]
        rng.shuffle(values)
        cases.append(dict(values=values, expected=centre, tolerance=0.001))
    return cases


def _functional_case(candidate, case):
    if not isinstance(case, dict) or not {"values", "expected", "tolerance"} <= case.keys():
        raise ValueError("Ogni caso richiede values, expected e tolerance")
    values = _values(case["values"])
    expected = _number(case["expected"], INPUT_LIMIT, "Il valore atteso")
    tolerance = _number(case["tolerance"], MAX_TEST_TOLERANCE, "La tolleranza")
    if tolerance < 0:
        raise ValueError("La tolleranza deve essere positiva o nulla")
    actual = _evaluate(candidate, values)
    return {"expected": expected, "tolerance": tolerance, "actual": actual,
            "passed": abs(actual - expected) <= tolerance}


def run_trial(baseline: str, candidate: str, cases: list[dict]) -> dict:
    """Valuta entrambe le espressioni. Errori o evidenza incompleta fermano la promozione."""
    result = {"benchmark": BENCHMARK, "passed": False, "reason": "",
              "baseline_mae": None, "candidate_mae": None, "agent_cases_passed": False,
              "min_gain": MIN_GAIN, "max_regression_allowed": MAX_REGRESSION,
              "panels": [], "agent_cases": []}
    try:
        baseline_root = _parse(baseline)
        candidate_root = _parse(candidate)
        for group, target, values in _reference_panels():
            base_error = abs(_evaluate(baseline_root, values) - target)
            next_error = abs(_evaluate(candidate_root, values) - target)
            result["panels"].append({"group": group, "expected": target, "values": values,
                                     "baseline_error": base_error, "candidate_error": next_error})
        panels = result["panels"]
        result["baseline_mae"] = statistics.fmean(p["baseline_error"] for p in panels)
        result["candidate_mae"] = statistics.fmean(p["candidate_error"] for p in panels)
        gain = result["baseline_mae"] - result["candidate_mae"]
        regression = max(p["candidate_error"] - p["baseline_error"] for p in panels)
        result.update(gain=gain, max_regression=regression)
        if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
            raise ValueError(f"Sono necessari da 1 a {MAX_CASES} casi funzionali")
        for case in cases:
            result["agent_cases"].append(_functional_case(candidate_root, case))
    except ValueError as exc:
        result["reason"] = str(exc)
        return result

    result["agent_cases_passed"] = all(case["passed"] for case in result["agent_cases"])
    if not result["agent_cases_passed"]:
        result["reason"] = "Il candidato non supera tutti i casi funzionali del tester."
    elif regression > MAX_REGRESSION + 1e-9:
        result["reason"] = "La regressione su almeno un pannello supera la soglia."
    elif gain < MIN_GAIN - 1e-9:
        result["reason"] = "Il guadagno medio misurato è inferiore alla soglia."
    else:
        result.update(passed=True, reason="Guadagno medio, limite di regressione e casi funzionali verificati.")
    return result
