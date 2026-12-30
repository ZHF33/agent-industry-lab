"""Exact wet/dry moisture bases and dry-solids-conserving mass balance."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source": "moisture-basis-policy-demo-01", "review_id": "MOIST-DEMO-A",
          "issued_at": "2026-12-30T12:00:00Z", "max_age_seconds": 60,
          "lot_id": "LOT-01", "target_wet_permille": 100}
LOT_PATH = Path(__file__).with_name("lot_snapshot.json")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(LOT_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})", value) is None:
        raise ValueError("Explicit ISO offset and at most microsecond precision required")
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def bounded(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Strict bounded integer required")
    return value


def validate_scope(snapshot, policy, review_id, as_of):
    cutoff = instant(as_of)
    if review_id != "MOIST-DEMO-A" or policy["lot_id"] != "LOT-01" or snapshot["lot_id"] != policy["lot_id"]:
        raise ValueError("Unsupported review or lot")
    max_age = bounded(policy["max_age_seconds"], 1, 3600)
    for evidence in (snapshot, policy):
        if evidence["review_id"] != review_id:
            raise ValueError("Evidence review mismatch")
        delta = cutoff - instant(evidence["issued_at"])
        age_us = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
        if not 0 <= age_us <= max_age * 1000000:
            raise ValueError("Fresh evidence at or before review required")


def ratio(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def interval(low, high):
    return {"minimum": ratio(low), "maximum": ratio(high)}


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    if snapshot["mass_unit"] != "g" or snapshot["basis"] != "wet":
        raise ValueError("Mass in g and explicit wet basis required")
    for key in ("homogeneous", "dry_solids_conserved", "declared_complete"):
        if snapshot[key] is not True:
            raise ValueError("Explicit model declarations required")
    mass = bounded(snapshot["total_mass_g"], 1, 1000000)
    center = bounded(snapshot["wet_basis_permille"], 0, 999)
    error = bounded(snapshot["absolute_error_permille"], 0, 100)
    if not 0 <= center - error <= center + error < 1000:
        raise ValueError("Wet-basis interval must lie in [0, 1000) permille")
    target = Fraction(bounded(policy["target_wet_permille"], 0, 999), 1000)
    low, nominal, high = (Fraction(v, 1000) for v in (center-error, center, center+error))

    def point(w):
        dry = mass * (1-w)
        return {"dry_solids_g": dry, "initial_water_g": mass*w,
                "dry_basis_ratio": w/(1-w), "final_total_g": dry/(1-target),
                "final_water_g": dry*target/(1-target),
                "signed_removal_projection_g": mass*(w-target)/(1-target)}

    left, mid, right = point(low), point(nominal), point(high)
    # All endpoints derive from the same w; do not propagate dry mass and water independently.
    decreasing = {"dry_solids_g", "final_total_g", "final_water_g"}
    bounds = {key: interval(right[key], left[key]) if key in decreasing
              else interval(left[key], right[key]) for key in mid}
    relation = ("drying_or_at_target" if low >= target else
                "target_requires_addition" if high < target else "mixed_target_relation")
    return {"source": "moisture-basis-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
            "review_id": policy["review_id"], "lot_id": snapshot["lot_id"],
            "original_inputs": {"lot": dict(snapshot), "policy": dict(policy), "as_of": as_of},
            "wet_basis_ratio": interval(low, high), "target_wet_ratio": ratio(target),
            "nominal": {key: ratio(value) for key, value in mid.items()},
            **bounds, "target_relation": relation,
            "drying_removal_interval_g": bounds["signed_removal_projection_g"] if low >= target else None,
            "heater_updated": False, "lot_released": False, "actions_executed": False}


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read lot identity, freshness and synthetic target wet-basis fraction",
    "lookup_lot": "Read homogeneous lot mass, explicit wet basis and absolute moisture bounds",
    "compute_drying": "Compute exact dry-basis ratio and correlated mass balance; no heater or release action"}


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
    if name == "lookup_lot":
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
