"""Pressure-power consistency for one declared steady pump operating point."""
import json
import os
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {
    "source": "pump-policy-demo-01", "review_id": "PUMP-DEMO-A",
    "issued_at": "2026-12-08T12:30:00Z", "max_age_seconds": 60,
    "pump_id": "PUMP-01", "operating_point_id": "OP-DEMO-01",
    "units": {"pressure": "kPa", "flow": "L/min", "electric_power": "W"},
    "pressure_basis": "gauge_same_reference",
    "input_power_basis": "measured_real_electrical_whole_unit",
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
        raise ValueError("Fresh operating-point snapshot required")
    observed = instant(snapshot["observed_at"])
    if observed > instant(snapshot["issued_at"]) or (instant(as_of) - observed).total_seconds() > policy["max_age_seconds"]:
        raise ValueError("Fresh observation no later than snapshot issuance required")
    for name in ["declared_complete", "steady", "incompressible", "equal_port_elevation",
                 "equal_port_velocity", "synchronized_readings", "electric_boundary_whole_unit"]:
        if snapshot[name] is not True:
            raise ValueError("Explicit pressure-power model declarations required")
    for name in ["pump_id", "operating_point_id", "units", "pressure_basis", "input_power_basis"]:
        if snapshot[name] != policy[name]:
            raise ValueError("Pump/point/unit/measurement-boundary mismatch")
    inlet = bounded_integer(snapshot["inlet_pressure_kpa"], 0, 10000)
    outlet = bounded_integer(snapshot["outlet_pressure_kpa"], 0, 10000)
    flow = positive_integer(snapshot["flow_l_min"], 10000)
    electric = positive_integer(snapshot["electric_input_w"], 10000000)
    if outlet <= inlet:
        raise ValueError("Positive pressure rise required for supported pumping mode")
    delta_pa = (outlet - inlet) * 1000
    flow_m3_s = Fraction(flow, 60000)
    pressure_power = delta_pa * flow_m3_s
    if pressure_power > electric:
        raise ValueError("Pressure power exceeds electrical input under declared model; review evidence")
    efficiency = pressure_power / electric
    loss = electric - pressure_power
    if pressure_power + loss != electric:
        raise RuntimeError("Power balance invariant failed")
    return {
        "source": "pump-result-demo-01", "inputs": [snapshot["source"], policy["source"]],
        "review_id": policy["review_id"], "pump_id": policy["pump_id"],
        "operating_point_id": policy["operating_point_id"], "status": "model_consistent",
        "delta_pressure_pa": delta_pa, "flow_m3_s": ratio_record(flow_m3_s),
        "pressure_power_w": ratio_record(pressure_power), "electric_input_w": electric,
        "estimated_wire_to_pressure_ratio": ratio_record(efficiency),
        "unattributed_power_difference_w": ratio_record(loss),
        "basis": "steady_incompressible_equal_port_velocity_and_elevation",
        "shaft_efficiency_measured": False, "execution_actions_executed": False,
    }

TOOL_DESCRIPTIONS = {
    "lookup_policy": "Read supported steady incompressible pressure-power assumptions and electrical boundary",
    "lookup_readings": "Read synthetic synchronized inlet/outlet gauge pressures, flow and measured real electrical input",
    "calculate_pressure_power": "Convert units exactly, compute pressure power and wire-to-pressure ratio, reject inconsistent balance",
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
