"""Exact ideal centrifugal-pump speed affinity projection; no physical action."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source": "pump-affinity-policy-demo-01", "review_id": "AFFINITY-DEMO-A",
          "pump_id": "PUMP-01", "issued_at": "2027-01-01T12:00:00Z",
          "max_age_seconds": 60, "shaft_power_budget_w": 1500}
PUMP_PATH = Path(__file__).with_name("pump_snapshot.json")
UNITS = {"speed": "rpm", "flow": "L/min", "head": "m", "shaft_power": "W"}
DECLARATIONS = ("same_pump", "same_impeller", "same_fluid", "homologous_points_declared", "constant_efficiency_assumed")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(PUMP_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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
    if review_id != "AFFINITY-DEMO-A" or policy["pump_id"] != "PUMP-01" or snapshot["pump_id"] != policy["pump_id"]:
        raise ValueError("Unsupported review or pump")
    max_age = bounded(policy["max_age_seconds"], 60, 60)
    bounded(policy["shaft_power_budget_w"], 1500, 1500)
    for evidence in (snapshot, policy):
        if evidence["review_id"] != review_id:
            raise ValueError("Evidence review mismatch")
        delta = cutoff - instant(evidence["issued_at"])
        age_us = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
        if not 0 <= age_us <= max_age * 1000000:
            raise ValueError("Fresh evidence at or before review required")


def project_affinity(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    if snapshot["units"] != UNITS:
        raise ValueError("Explicit supported unit dictionary required")
    if any(snapshot[key] is not True for key in DECLARATIONS) or snapshot["reference_values_exact"] is not True:
        raise ValueError("Explicit true ideal-model declarations required")
    reference = bounded(snapshot["reference_speed_rpm"], 1, 100000)
    target = bounded(snapshot["target_speed_rpm"], 1, 100000)
    error = bounded(snapshot["target_speed_absolute_error_rpm"], 0, 1000)
    if target - error <= 0 or target + error > 100000:
        raise ValueError("Whole target speed interval must be positive and <=100000 rpm")
    flow = bounded(snapshot["reference_flow_l_min"], 1, 100000)
    head = bounded(snapshot["reference_head_m"], 1, 10000)
    power = bounded(snapshot["reference_shaft_power_w"], 1, 10000000)
    ratios = [Fraction(value, reference) for value in (target - error, target, target + error)]
    def interval(base, exponent):
        return dict(zip(("minimum", "nominal", "maximum"), (str(base * ratio ** exponent) for ratio in ratios)))
    lower, upper = power * ratios[0] ** 3, power * ratios[2] ** 3
    budget = policy["shaft_power_budget_w"]
    status = "within_budget" if upper <= budget else "exceeds_budget" if lower > budget else "crosses_budget"
    return {"source": "pump-affinity-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
            "review_id": policy["review_id"], "pump_id": snapshot["pump_id"],
            "raw_inputs": {"pump": dict(snapshot), "policy": dict(policy), "as_of": as_of},
            "units": dict(UNITS), "reference_values_exact": True,
            "ratio": interval(1, 1), "flow_l_min": interval(flow, 1),
            "head_m": interval(head, 2), "shaft_power_w": interval(power, 3),
            "shaft_power_budget_w": budget, "power_budget_status": status,
            "warnings": ["Ideal same-pump, same-impeller, same-fluid homologous points with constant efficiency only; reference values are nominally exact for this simplified model, not error-free measurements.",
                         "Not an actual system-curve operating intersection, electrical power prediction or safe pump selection guarantee; budget is synthetic screening only.",
                         "Real losses, viscosity, cavitation, efficiency changes and operating limits require separate engineering review."],
            "actions_executed": False, "pump_controlled": False, "speed_updated": False}


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read review identity, synthetic shaft-power budget and freshness policy",
    "lookup_pump": "Read declared reference pump, target speed interval and ideal assumptions",
    "project_affinity": "Return a one-element list containing exact rational ideal Q*r, H*r^2 and shaft P*r^3 report; unpack element zero; no control"}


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
        return [dict(POLICY)]
    if name == "lookup_pump":
        return [snapshot]
    return [project_affinity(snapshot, POLICY, as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
