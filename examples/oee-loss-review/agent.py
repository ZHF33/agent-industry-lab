"""Single-machine, single-product OEE evidence and exact loss-time decomposition."""
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta
from fractions import Fraction
from pathlib import Path

POLICY = {
    "source": "oee-policy-demo-01", "review_id": "OEE-DEMO-A",
    "issued_at": "2026-12-06T12:30:00Z", "max_age_seconds": 60,
    "machine_id": "MC-DEMO-A", "product_id": "PRODUCT-DEMO-A",
    "period_start": "2026-12-06T11:30:00Z", "period_end": "2026-12-06T12:30:00Z",
    "ideal_cycle_ms": 5000, "time_unit": "ms",
}
PERIOD_PATH = Path(__file__).with_name("period_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(PERIOD_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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




def bounded_integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Bounded strict integer required")
    return value


def ratio_record(value):
    if value is None:
        return None
    return {"numerator": value.numerator, "denominator": value.denominator}


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = (instant(as_of) - instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"], 3600):
        raise ValueError("Fresh period snapshot required")
    for key in ["declared_complete", "first_pass_counts", "stop_total_nonoverlapping"]:
        if snapshot[key] is not True:
            raise ValueError("Explicit complete, first-pass and nonoverlapping declarations required")
    for key in ["machine_id", "product_id", "period_start", "period_end", "time_unit"]:
        if snapshot[key] != policy[key]:
            raise ValueError("Machine/product/period/unit scope mismatch")
    if policy["time_unit"] != "ms":
        raise ValueError("Millisecond time contract required")
    delta = instant(policy["period_end"]) - instant(policy["period_start"])
    tick = timedelta(milliseconds=1)
    if delta <= timedelta(0) or delta % tick or instant(policy["period_end"]) > instant(snapshot["issued_at"]):
        raise ValueError("Completed whole-millisecond period required")
    calendar_ms = delta // tick
    planned = bounded_integer(snapshot["planned_production_ms"], 1, min(calendar_ms, 86400000))
    stopped = bounded_integer(snapshot["stop_ms"], 0, planned)
    total = bounded_integer(snapshot["total_count"], 0, 1000000)
    good = bounded_integer(snapshot["good_count"], 0, total)
    cycle = positive_integer(policy["ideal_cycle_ms"], 3600000)
    run = planned - stopped
    net, productive = cycle * total, cycle * good
    if net > run:
        raise ValueError("Ideal total production exceeds run time; review basis, do not clip performance")
    availability = Fraction(run, planned)
    performance = Fraction(net, run) if run else None
    quality = Fraction(good, total) if total else None
    direct = Fraction(productive, planned)
    product = availability * performance * quality if performance is not None and quality is not None else None
    losses = {"availability_ms": stopped, "performance_ms": run - net,
              "quality_ms": net - productive}
    if sum(losses.values()) + productive != planned or (product is not None and product != direct):
        raise RuntimeError("OEE decomposition invariant failed")
    return {
        "source": "oee-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "status": "calculated" if total else "no_output",
        "ratios": {"availability": ratio_record(availability), "performance": ratio_record(performance),
                   "quality": ratio_record(quality), "oee_direct": ratio_record(direct),
                   "factor_product": ratio_record(product)},
        "factor_product_matches_direct": None if product is None else product == direct,
        "times_ms": {"planned": planned, "run": run, "net_ideal": net,
                     "fully_productive": productive, "losses": losses},
        "basis": "single_machine_single_product_first_pass",
        "execution_actions_executed": False,
    }

TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read fixed machine/product/period and ideal cycle-time basis",
    "lookup_period": "Read synthetic planned time, nonoverlapping stop total and first-pass counts",
    "calculate_oee": "Compute exact OEE factors/direct ratio and nonoverlapping equivalent time losses; preserve undefined factors",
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
    if name == "lookup_period":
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
