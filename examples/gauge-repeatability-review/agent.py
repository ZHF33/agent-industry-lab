"""Same-condition repeated readings; no calibration or part disposition."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, localcontext, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

POLICY = {
    "source": "repeatability-policy-demo-01", "review_id": "REPEAT-DEMO-A",
    "issued_at": "2026-12-10T12:30:00Z", "max_age_seconds": 60,
    "conditions": {"gauge_id": "G-01", "part_id": "P-01",
                   "operator_id": "OP-01", "procedure_id": "PROC-01"},
    "unit": "um", "resolution_um": 1, "max_session_seconds": 120,
    "sample_sd_limit_um": 2,
}
READINGS_PATH = Path(__file__).with_name("readings_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(READINGS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, review_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["review_id"] != review_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def identifier(value):
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}", value) is None:
        raise ValueError("Bounded ASCII reading identifier required")
    return value


def statistics(values):
    """Exact integer-centered moments, then presentation-only rounded square root."""
    n = len(values)
    center = values[0]
    offsets = [value - center for value in values]
    total, squares = sum(offsets), sum(value * value for value in offsets)
    mean = Fraction(center * n + total, n)
    variance = Fraction(n * squares - total * total, n * (n - 1))
    return mean, variance


def display(value, square_root=False):
    with localcontext() as context:
        context.prec = 40
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        if square_root:
            decimal = decimal.sqrt()
        return format(decimal.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), "f")


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = (instant(as_of) - instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"], 3600):
        raise ValueError("Fresh reading snapshot required")
    for field in ["declared_complete", "same_conditions", "no_adjustment", "environment_stable"]:
        if snapshot[field] is not True:
            raise ValueError("Explicit same-condition declarations required")
    if snapshot["unit"] != "um" or policy["unit"] != "um" or snapshot["resolution_um"] != 1 or type(snapshot["resolution_um"]) is not int or policy["resolution_um"] != 1:
        raise ValueError("Integer micrometre resolution required")
    start, end = instant(snapshot["session_start"]), instant(snapshot["session_end"])
    if not 0 <= (end - start).total_seconds() <= positive_integer(policy["max_session_seconds"], 600) or end > instant(snapshot["issued_at"]):
        raise ValueError("Bounded session must finish before snapshot issuance")
    rows = snapshot["readings"]
    if not isinstance(rows, list) or not 5 <= len(rows) <= 30:
        raise ValueError("Expected 5..30 readings")
    expected_fields = {"reading_id", "observed_at", "value_um"} | set(policy["conditions"])
    seen, values = set(), []
    for row in rows:
        if not isinstance(row, dict) or set(row) != expected_fields:
            raise ValueError("Exact reading fields required")
        key = identifier(row["reading_id"])
        if key in seen:
            raise ValueError("Duplicate reading identifier")
        seen.add(key)
        if any(row[field] != expected for field, expected in policy["conditions"].items()):
            raise ValueError("Mixed measurement conditions")
        if not start <= instant(row["observed_at"]) <= end:
            raise ValueError("Reading outside session window")
        values.append(positive_integer(row["value_um"], 10**9))
    mean, variance = statistics(values)
    limit = positive_integer(policy["sample_sd_limit_um"], 1000)
    # Compare exact variance with squared limit, never the rounded standard deviation.
    screen = "within_demo_limit" if variance <= limit * limit else "exceeds_demo_limit"
    return {
        "source": "repeatability-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "status": "repeatability_screen",
        "conditions": policy["conditions"], "sample_count": len(values),
        "reading_ids": sorted(seen), "unit": "um", "resolution_um": 1,
        "mean_um": display(mean), "range_um": max(values) - min(values),
        "sample_variance_um2": {"numerator": variance.numerator, "denominator": variance.denominator},
        "sample_sd_um": display(variance, square_root=True),
        "sample_sd_limit_um": limit, "screen": screen,
        "zero_observed_spread": variance == 0,
        "bias_assessed": False, "part_conformity_assessed": False,
        "execution_actions_executed": False,
    }


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read fixed measurement conditions, completeness contract and demo spread limit",
    "lookup_readings": "Read synthetic repeated measurements of one part by one gauge/operator/procedure",
    "compute_repeatability": "Compute exact sample variance, mean, range and rounded sample SD; screen spread only",
}

def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"review_id": {"type": "string"}},
                            "required": ["review_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, review_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"review_id": review_id}:
        raise ValueError("Invalid tool or review argument")
    validate_scope(snapshot, POLICY, review_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_readings":
        return [snapshot]
    return [assess(snapshot, POLICY, as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
