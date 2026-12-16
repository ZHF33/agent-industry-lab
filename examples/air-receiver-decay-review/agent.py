"""Two-endpoint ideal-gas receiver decay estimate; no equipment operations."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, localcontext, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

POLICY = {
    "source": "receiver-decay-policy-demo-01", "review_id": "AIR-DEMO-A",
    "issued_at": "2026-12-14T12:30:00Z", "max_age_seconds": 60,
    "receiver_id": "TANK-01", "gas": "dry_air", "receiver_volume_l": 1000,
    "pressure_unit": "Pa_gauge", "temperature_unit": "mK",
    "reference_pressure_pa": 100000, "reference_temperature_mk": 300000,
    "min_duration_s": 60, "max_duration_s": 1800, "flow_limit_reference_l_min": 80,
    "model": "fixed_volume_ideal_gas_two_endpoint",
}
RECEIVER_PATH = Path(__file__).with_name("receiver_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(RECEIVER_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})", value) is None:
        raise ValueError("ISO timestamp with offset and at most microsecond precision required")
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




def bounded_integer(value, minimum, maximum, field):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Invalid " + field)
    return value


def rational(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def display(value):
    with localcontext() as context:
        context.prec = 40
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        return format(decimal.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), "f")


def reference_volume(volume_l, absolute_pa, temperature_mk, reference_pa, reference_mk):
    """Ideal-gas amount represented as litres at one explicitly declared reference state."""
    return Fraction(volume_l * absolute_pa * reference_mk, reference_pa * temperature_mk)


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    cutoff = instant(as_of)
    maximum_age = positive_integer(policy["max_age_seconds"], 3600)
    if (cutoff - instant(snapshot["issued_at"])).total_seconds() > maximum_age:
        raise ValueError("Fresh receiver snapshot required")
    for field in ["receiver_id", "gas", "pressure_unit", "temperature_unit"]:
        if snapshot[field] != policy[field]:
            raise ValueError("Receiver, gas or unit mismatch")
    if policy["pressure_unit"] != "Pa_gauge" or policy["temperature_unit"] != "mK" or policy["model"] != "fixed_volume_ideal_gas_two_endpoint":
        raise ValueError("Unsupported model contract")
    for field in ["isolated", "no_intentional_draw", "volume_fixed", "temperature_representative"]:
        if snapshot[field] is not True:
            raise ValueError("Explicit isolated fixed-volume declarations required")
    volume = bounded_integer(snapshot["receiver_volume_l"], 1, 100000, "receiver volume")
    if volume != policy["receiver_volume_l"]:
        raise ValueError("Receiver volume differs from fixed policy")
    reference_pa = positive_integer(policy["reference_pressure_pa"], 200000)
    reference_mk = bounded_integer(policy["reference_temperature_mk"], 200000, 400000, "reference temperature")
    records = snapshot["observations"]
    if not isinstance(records, list) or len(records) != 2:
        raise ValueError("Exactly start/end observations required")
    by_phase = {}
    for row in records:
        if not isinstance(row, dict) or set(row) != {"phase", "observed_at", "gauge_pressure_pa", "ambient_pressure_pa", "temperature_mk"}:
            raise ValueError("Exact observation fields required")
        phase = row["phase"]
        if not isinstance(phase, str) or phase not in {"start", "end"} or phase in by_phase:
            raise ValueError("Distinct start/end phases required")
        gauge = bounded_integer(row["gauge_pressure_pa"], 0, 10**7, "gauge pressure")
        ambient = bounded_integer(row["ambient_pressure_pa"], 50000, 150000, "ambient pressure")
        temperature = bounded_integer(row["temperature_mk"], 200000, 400000, "gas temperature")
        by_phase[phase] = {
            "time": instant(row["observed_at"]), "absolute_pa": gauge + ambient,
            "reference_volume_l": reference_volume(volume, gauge + ambient, temperature, reference_pa, reference_mk),
        }
    start, end = by_phase["start"], by_phase["end"]
    if end["time"] > instant(snapshot["issued_at"]) or (cutoff - end["time"]).total_seconds() > maximum_age:
        raise ValueError("Fresh observed end before publication required")
    duration = end["time"] - start["time"]
    elapsed_us = (duration.days * 86400 + duration.seconds) * 10**6 + duration.microseconds
    minimum_s = positive_integer(policy["min_duration_s"], 1800)
    maximum_s = positive_integer(policy["max_duration_s"], 1800)
    if not minimum_s * 10**6 <= elapsed_us <= maximum_s * 10**6:
        raise ValueError("Observation duration outside bounded window")
    loss = start["reference_volume_l"] - end["reference_volume_l"]
    flow = loss * Fraction(60 * 10**6, elapsed_us) if loss >= 0 else None
    limit = positive_integer(policy["flow_limit_reference_l_min"], 10**6)
    screen = None if flow is None else ("within_demo_limit" if flow <= limit else "exceeds_demo_limit")
    return {
        "source": "receiver-decay-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "receiver_id": policy["receiver_id"],
        "status": "inventory_increased" if flow is None else "decay_estimate",
        "reference_state": {"absolute_pressure_pa": reference_pa, "temperature_mk": reference_mk},
        "absolute_pressure_pa": {"start": start["absolute_pa"], "end": end["absolute_pa"]},
        "reference_inventory_l": {phase: rational(by_phase[phase]["reference_volume_l"]) for phase in ["start", "end"]},
        "reference_loss_l": rational(loss), "elapsed_seconds": rational(Fraction(elapsed_us, 10**6)),
        "flow_reference_l_min": rational(flow) if flow is not None else None,
        "flow_display": display(flow) if flow is not None else None,
        "flow_limit_reference_l_min": limit, "screen": screen,
        "model": policy["model"], "leak_verified": False, "execution_actions_executed": False,
    }


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read fixed receiver volume, gauge/absolute pressure contract, ideal-gas model and explicit reference state",
    "lookup_receiver": "Read synthetic isolation declarations and two pressure/temperature/ambient observations",
    "compute_decay": "Correct endpoint gas inventories for absolute pressure and temperature; estimate reference-volume loss rate or flag inventory increase",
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
    if name == "lookup_receiver":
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
