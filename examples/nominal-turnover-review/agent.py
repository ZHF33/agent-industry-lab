"""Exact nominal liquid turnover interval screening; no physical action."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source": "nominal-turnover-policy-demo-01", "review_id": "TURNOVER-DEMO-A",
          "vessel_id": "VESSEL-01", "issued_at": "2027-01-02T12:00:00Z",
          "max_age_seconds": 60, "nominal_time_budget_minutes": 12}
INVENTORY_PATH = Path(__file__).with_name("inventory_snapshot.json")
UNITS = {"volume": "L", "flow": "L/min", "time": "min"}
DECLARATIONS = ("constant_inventory", "steady_throughflow", "same_control_volume", "single_liquid_phase", "volumetric_basis_consistent")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(INVENTORY_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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
    if review_id != "TURNOVER-DEMO-A" or policy["vessel_id"] != "VESSEL-01" or snapshot["vessel_id"] != policy["vessel_id"]:
        raise ValueError("Unsupported review or vessel")
    if snapshot["source"] != "inventory-snapshot-demo-01" or policy["source"] != "nominal-turnover-policy-demo-01":
        raise ValueError("Unsupported evidence source")
    max_age = bounded(policy["max_age_seconds"], 60, 60)
    bounded(policy["nominal_time_budget_minutes"], 12, 12)
    for evidence in (snapshot, policy):
        if evidence["review_id"] != review_id:
            raise ValueError("Evidence review mismatch")
        delta = cutoff - instant(evidence["issued_at"])
        age_us = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
        if not 0 <= age_us <= max_age * 1000000:
            raise ValueError("Fresh evidence at or before review required")


def compute_turnover(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    if snapshot["source"] != "inventory-snapshot-demo-01" or policy["source"] != "nominal-turnover-policy-demo-01":
        raise ValueError("Unsupported evidence source")
    if snapshot["units"] != UNITS:
        raise ValueError("Explicit supported unit dictionary required")
    if any(snapshot[key] is not True for key in DECLARATIONS):
        raise ValueError("Explicit true turnover declarations required")
    volume = bounded(snapshot["volume_l"], 1, 1000000)
    volume_error = bounded(snapshot["volume_absolute_error_l"], 0, 10000)
    flow = bounded(snapshot["flow_l_min"], 1, 100000)
    flow_error = bounded(snapshot["flow_absolute_error_l_min"], 0, 1000)
    vlo, vhi = volume - volume_error, volume + volume_error
    qlo, qhi = flow - flow_error, flow + flow_error
    if vlo <= 0 or vhi > 1000000 or qlo <= 0 or qhi > 100000:
        raise ValueError("Whole V/Q input intervals must be positive and within their upper bounds")
    lower, nominal, upper = Fraction(vlo, qhi), Fraction(volume, flow), Fraction(vhi, qlo)
    def interval(values):
        return dict(zip(("minimum", "nominal", "maximum"), (str(Fraction(value)) for value in values)))
    budget = policy["nominal_time_budget_minutes"]
    status = "within_budget" if upper <= budget else "exceeds_budget" if lower > budget else "crosses_budget"
    return {"source": "nominal-turnover-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
            "review_id": policy["review_id"], "vessel_id": snapshot["vessel_id"],
            "raw_inputs": {"inventory": dict(snapshot), "policy": dict(policy), "as_of": as_of},
            "units": dict(UNITS), "volume_l": interval((vlo, volume, vhi)),
            "flow_l_min": interval((qlo, flow, qhi)),
            "nominal_turnover_minutes": interval((lower, nominal, upper)),
            "nominal_time_budget_minutes": budget, "time_budget_status": status,
            "warnings": ["Nominal turnover V/Q assumes constant inventory, steady throughflow, one control volume, a single liquid phase and consistent volumetric basis.",
                         "Absolute errors are combined bounds, not statistical independence or confidence intervals; the conservative envelope does not promise all endpoints are jointly achievable.",
                         "Not actual minimum/maximum or individual-molecule residence time, cleaning/disinfection advice, reaction completion or safe release; 12 min is synthetic screening only."],
            "actions_executed": False, "vessel_controlled": False, "flow_updated": False}


TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read review identity, synthetic nominal turnover budget and freshness policy",
    "lookup_inventory": "Read liquid inventory and steady volumetric flow intervals with declarations",
    "compute_turnover": "Return [report] for exact nominal V/Q envelope Vlow/Qhigh..Vhigh/Qlow; unpack element zero; no control"}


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
    if name == "lookup_inventory":
        return [snapshot]
    return [compute_turnover(snapshot, POLICY, as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
