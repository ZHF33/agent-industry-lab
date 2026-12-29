"""Signed ideal dual-chamber cylinder force with outward rational pi bounds."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source": "cylinder-force-policy-demo-01", "review_id": "CYL-DEMO-A",
          "issued_at": "2026-12-29T12:00:00Z", "max_age_seconds": 60,
          "cylinder_id": "CYL-01", "demo_load_N": 400}
CYLINDER_PATH = Path(__file__).with_name("cylinder_snapshot.json")
PI_LOW = Fraction(314159, 100000)
PI_HIGH = Fraction(314160, 100000)

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(CYLINDER_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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





def bounded(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Strict bounded integer required")
    return value


def ratio(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def interval(low, high):
    return {"minimum": ratio(low), "maximum": ratio(high)}


def pressure_bounds(snapshot, prefix):
    center = bounded(snapshot[prefix + "_kpa_g"], 0, 2000)
    error = bounded(snapshot[prefix + "_error_kpa"], 0, 100)
    if center - error < 0:
        raise ValueError("This model requires nonnegative gauge-pressure intervals")
    return center - error, center + error


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    delta = instant(as_of) - instant(snapshot["issued_at"])
    age_us = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
    if age_us > bounded(policy["max_age_seconds"], 1, 3600) * 1000000:
        raise ValueError("Fresh simultaneous chamber snapshot required")
    if snapshot["cylinder_id"] != policy["cylinder_id"]:
        raise ValueError("Cylinder mismatch")
    if snapshot["pressure_unit"] != "kPa_g" or snapshot["diameter_unit"] != "mm":
        raise ValueError("Gauge pressure in kPa and diameter in mm required")
    for key in ("double_acting_single_rod", "simultaneous_pressures",
                "dimensions_confirmed", "declared_complete"):
        if snapshot[key] is not True:
            raise ValueError("Explicit cylinder-model declarations required")
    bore = bounded(snapshot["bore_mm"], 1, 500)
    rod = bounded(snapshot["rod_mm"], 1, 499)
    if rod >= bore:
        raise ValueError("Rod diameter must be smaller than bore")
    cap_low, cap_high = pressure_bounds(snapshot, "cap")
    back_low, back_high = pressure_bounds(snapshot, "rod_side")
    # Areas are represented as coefficients multiplying pi in square millimetres.
    cap_area = Fraction(bore * bore, 4)
    annular_area = Fraction(bore * bore - rod * rod, 4)
    low = (cap_low * cap_area - back_high * annular_area) / 1000
    high = (cap_high * cap_area - back_low * annular_area) / 1000
    nominal = (snapshot["cap_kpa_g"] * cap_area
               - snapshot["rod_side_kpa_g"] * annular_area) / 1000
    products = [coefficient * pi for coefficient in (low, high) for pi in (PI_LOW, PI_HIGH)]
    force_low, force_high = min(products), max(products)
    required = bounded(policy["demo_load_N"], 0, 100000)
    comparison = ("ideal_lower_meets_demo_load" if force_low >= required else
                  "ideal_upper_below_demo_load" if force_high < required else "overlaps_demo_load")
    sign = ("extension_positive" if force_low > 0 else "retraction_negative" if force_high < 0 else
            "zero_only" if low == high == 0 else "includes_zero")
    return {"source": "cylinder-force-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
            "review_id": policy["review_id"], "cylinder_id": policy["cylinder_id"],
            "cap_area_coefficient_pi_mm2": ratio(cap_area),
            "annular_area_coefficient_pi_mm2": ratio(annular_area),
            "cap_pressure_interval_kpa_g": {"minimum": cap_low, "maximum": cap_high},
            "rod_pressure_interval_kpa_g": {"minimum": back_low, "maximum": back_high},
            "force_coefficient_pi_N": interval(low, high),
            "nominal_force_coefficient_pi_N": ratio(nominal),
            "pi_enclosure": interval(PI_LOW, PI_HIGH),
            "ideal_force_enclosure_N": interval(force_low, force_high),
            "force_sign": sign, "demo_load_N": required, "comparison": comparison,
            "force_definition": "positive extension; cap pressure times full area minus rod pressure times annular area",
            "safety_clearance": False, "valve_updated": False, "execution_actions_executed": False}


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read cylinder identity, freshness and synthetic demonstration load",
    "lookup_cylinder": "Read bore/rod diameters and simultaneous chamber pressure bounds",
    "compute_force": "Compute signed ideal force interval, opposing back-pressure and outward pi enclosure"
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
    if name == "lookup_cylinder":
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
