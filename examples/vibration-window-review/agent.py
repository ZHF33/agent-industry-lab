"""Finite single-axis velocity-window review; no equipment diagnosis or control."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone, timedelta
from decimal import Decimal, localcontext, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

POLICY = {
    "source": "vibration-policy-demo-01", "review_id": "VIB-DEMO-A",
    "issued_at": "2026-12-13T12:30:00Z", "max_age_seconds": 60,
    "machine_id": "MC-01", "sensor_id": "VEL-01", "axis": "X", "window_id": "WIN-01",
    "unit": "um/s", "cadence_us": 10000, "full_scale_um_s": 20000,
    "ac_rms_limit_um_s": 2000,
}
WINDOW_PATH = Path(__file__).with_name("window_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(WINDOW_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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




def signed_velocity(value, full_scale):
    if type(value) is not int or not -full_scale < value < full_scale:
        raise ValueError("Integer velocity strictly within sensor rails required")
    return value


def rational(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def window_statistics(values):
    """Finite-record mean squares use n, not an n-1 population-variance estimate."""
    count = len(values)
    mean = Fraction(sum(values), count)
    total_ms = Fraction(sum(value * value for value in values), count)
    ac_ms = total_ms - mean * mean
    return mean, total_ms, ac_ms


def display_mm_s(value, square_root=False):
    with localcontext() as context:
        context.prec = 40
        number = Decimal(value.numerator) / Decimal(value.denominator)
        if square_root:
            number = number.sqrt()
        number /= 1000
        return format(number.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), "f")


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    cutoff = instant(as_of)
    age = (cutoff - instant(snapshot["issued_at"])).total_seconds()
    maximum_age = positive_integer(policy["max_age_seconds"], 3600)
    if age > maximum_age:
        raise ValueError("Fresh window snapshot required")
    for field in ["machine_id", "sensor_id", "axis", "window_id"]:
        if snapshot[field] != policy[field]:
            raise ValueError("Machine, sensor, axis or window scope mismatch")
    if snapshot["unit"] != "um/s" or policy["unit"] != "um/s":
        raise ValueError("Velocity unit um/s required")
    if snapshot["declared_complete"] is not True or snapshot["clipping_detected"] is not False:
        raise ValueError("Complete unclipped window declaration required")
    cadence = positive_integer(policy["cadence_us"], 10**6)
    if type(snapshot["cadence_us"]) is not int or snapshot["cadence_us"] != cadence:
        raise ValueError("Cadence mismatch")
    scale = positive_integer(policy["full_scale_um_s"], 10**6)
    limit = positive_integer(policy["ac_rms_limit_um_s"], scale)
    rows = snapshot["samples"]
    if not isinstance(rows, list) or not 4 <= len(rows) <= 64:
        raise ValueError("Expected 4..64 samples")
    by_sequence = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"sequence", "observed_at", "velocity_um_s"}:
            raise ValueError("Exact sample fields required")
        sequence = row["sequence"]
        if type(sequence) is not int or not 0 <= sequence < len(rows) or sequence in by_sequence:
            raise ValueError("Unique contiguous sequence 0..n-1 required")
        signed_velocity(row["velocity_um_s"], scale)
        by_sequence[sequence] = row
    start, end = instant(snapshot["window_start"]), instant(snapshot["window_end"])
    if end > instant(snapshot["issued_at"]) or (cutoff - end).total_seconds() > maximum_age:
        raise ValueError("Fresh observed window ending before publication required")
    values = []
    for sequence in range(len(rows)):
        row = by_sequence[sequence]
        if instant(row["observed_at"]) != start + timedelta(microseconds=sequence * cadence):
            raise ValueError("Exact uniform sample cadence required")
        values.append(row["velocity_um_s"])
    if end != start + timedelta(microseconds=(len(rows) - 1) * cadence):
        raise ValueError("Window end must match final sample")
    mean, total_ms, ac_ms = window_statistics(values)
    screen = "within_demo_limit" if ac_ms <= limit * limit else "exceeds_demo_limit"
    return {
        "source": "vibration-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "machine_id": policy["machine_id"],
        "sensor_id": policy["sensor_id"], "axis": policy["axis"], "window_id": policy["window_id"],
        "status": "window_rms_screen", "sample_count": len(values), "cadence_us": cadence,
        "mean_velocity_um_s": rational(mean), "dc_velocity_mm_s": display_mm_s(mean),
        "total_mean_square_um2_s2": rational(total_ms), "ac_mean_square_um2_s2": rational(ac_ms),
        "total_rms_mm_s": display_mm_s(total_ms, square_root=True),
        "ac_rms_mm_s": display_mm_s(ac_ms, square_root=True),
        "peak_abs_mm_s": display_mm_s(Fraction(max(abs(value) for value in values))),
        "ac_rms_limit_mm_s": display_mm_s(Fraction(limit)), "screen": screen,
        "zero_ac_observed": ac_ms == 0, "fault_diagnosed": False,
        "execution_actions_executed": False,
    }


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read one-axis velocity scope, cadence/rails, freshness and synthetic AC RMS limit",
    "lookup_window": "Read signed synthetic velocity samples, sequence/time and completeness/clipping declarations",
    "compute_window_rms": "Check finite window and compute exact total/centered mean squares and displayed RMS; screen only",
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
    if name == "lookup_window":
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
