"""Exact affine range evidence for one synthetic 4-20mA pressure channel."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source": "current-loop-policy-demo-01", "review_id": "LOOP-DEMO-A",
          "issued_at": "2026-12-28T12:00:00Z", "max_age_seconds": 60,
          "channel_id": "AI-01", "current_low_uA": 4000, "current_high_uA": 20000,
          "pressure_low_kpa_g": 0, "pressure_high_kpa_g": 1000,
          "demo_min_kpa_g": 300, "demo_max_kpa_g": 700}
READING_PATH = Path(__file__).with_name("reading_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(READING_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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




def bounded(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Strict bounded integer required")
    return value


def ratio(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def interval(low, high):
    return {"minimum": ratio(low), "maximum": ratio(high)}


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    age = instant(as_of) - instant(snapshot["issued_at"])
    age_us = (age.days * 86400 + age.seconds) * 1000000 + age.microseconds
    if age_us > bounded(policy["max_age_seconds"], 1, 3600) * 1000000:
        raise ValueError("Fresh current snapshot required")
    if (snapshot["channel_id"] != policy["channel_id"]
            or snapshot["current_unit"] != "uA" or snapshot["pressure_reference"] != "gauge"):
        raise ValueError("Channel, current unit or pressure reference mismatch")
    for key in ("declared_linear", "scaling_confirmed", "unclipped_reading", "declared_complete"):
        if snapshot[key] is not True:
            raise ValueError("Explicit linear-scaling declarations required")
    center = bounded(snapshot["current_uA"], -5000, 30000)
    error = bounded(snapshot["absolute_error_uA"], 0, 2000)
    i_low = bounded(policy["current_low_uA"], 0, 30000)
    i_high = bounded(policy["current_high_uA"], 0, 30000)
    p_low = bounded(policy["pressure_low_kpa_g"], -100000, 100000)
    p_high = bounded(policy["pressure_high_kpa_g"], -100000, 100000)
    if i_low >= i_high or p_low >= p_high:
        raise ValueError("Increasing nonzero current and pressure spans required")
    low, high = center - error, center + error
    slope = Fraction(p_high - p_low, i_high - i_low)
    def project(value):
        return p_low + (value - i_low) * slope
    projected_low, projected_high = project(low), project(high)
    covered = i_low <= low and high <= i_high
    position = ("below_nominal_range" if high < i_low else
                "above_nominal_range" if low > i_high else
                "within_nominal_range" if covered else "crosses_nominal_boundary")
    band_low = bounded(policy["demo_min_kpa_g"], -100000, 100000)
    band_high = bounded(policy["demo_max_kpa_g"], -100000, 100000)
    if not p_low <= band_low <= band_high <= p_high:
        raise ValueError("Ordered demo band must lie in declared pressure range")
    status = ("outside_mapping_scope" if not covered else
              "below_demo_band" if projected_high < band_low else
              "above_demo_band" if projected_low > band_high else
              "within_demo_band" if band_low <= projected_low and projected_high <= band_high else
              "overlaps_demo_boundary")
    return {"source": "current-loop-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
            "review_id": policy["review_id"], "channel_id": policy["channel_id"],
            "current_interval_uA": {"minimum": low, "maximum": high},
            "mapping_current_interval_uA": {"minimum": i_low, "maximum": i_high},
            "current_position": position, "entire_current_interval_covered": covered,
            "slope_kpa_per_uA": ratio(slope),
            "affine_projection_kpa_g": interval(projected_low, projected_high),
            "projection_label": "unclamped mathematical projection, not supported pressure outside mapping scope",
            "pressure_interval_kpa_g": interval(projected_low, projected_high) if covered else None,
            "demo_band_kpa_g": {"minimum": band_low, "maximum": band_high},
            "status": status, "statistical_confidence_claim": False,
            "fault_diagnosed": False, "plc_updated": False, "execution_actions_executed": False}


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read channel, live zero/span, pressure reference, freshness and demo band",
    "lookup_reading": "Read synthetic microamp center, absolute error bound and mapping declarations",
    "compute_range": "Project an exact affine interval, preserve out-of-scope evidence and never clamp"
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
    if name == "lookup_reading":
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
