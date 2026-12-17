"""Constant-alpha free rod growth and fixed-frame gap review; no release/control."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY={"source":"thermal-policy-demo-01","review_id":"GROWTH-DEMO-A",
        "issued_at":"2026-12-17T12:30:00Z","max_age_seconds":60,
        "assembly_id":"ASSY-01","material_id":"MAT-DEMO",
        "alpha_ppm_per_k":12,"min_gap_um":200,
        "temperature_min_mc":0,"temperature_max_mc":100000}
ASSEMBLY_PATH=Path(__file__).with_name("assembly_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(ASSEMBLY_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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




def ratio(value):
    return {"numerator":value.numerator,"denominator":value.denominator}

def bounded(value,minimum,maximum):
    if type(value) is not int or not minimum<=value<=maximum:raise ValueError("Bounded integer required")
    return value

def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["review_id"],as_of)
    if (instant(as_of)-instant(snapshot["issued_at"])).total_seconds()>positive_integer(policy["max_age_seconds"],3600):
        raise ValueError("Fresh assembly snapshot required")
    for field in ["assembly_id","material_id"]:
        if snapshot[field]!=policy[field]:raise ValueError("Assembly/material scope mismatch")
    if snapshot["length_unit"]!="mm" or snapshot["gap_unit"]!="um" or snapshot["temperature_unit"]!="mC":
        raise ValueError("Unsupported unit")
    for field in ["frame_fixed","one_end_anchored","uniform_temperature","declared_complete"]:
        if snapshot[field] is not True:raise ValueError("Explicit free-growth model declarations required")
    length=bounded(snapshot["reference_length_mm"],1,100000)
    gap=bounded(snapshot["reference_gap_um"],0,10000)
    initial=bounded(snapshot["reference_temperature_mc"],policy["temperature_min_mc"],policy["temperature_max_mc"])
    target=bounded(snapshot["target_temperature_mc"],policy["temperature_min_mc"],policy["temperature_max_mc"])
    alpha=positive_integer(policy["alpha_ppm_per_k"],100)
    growth=Fraction(length*alpha*(target-initial),10**6)
    remaining=Fraction(gap)-growth
    minimum=bounded(policy["min_gap_um"],0,10000)
    return {"source":"thermal-growth-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"assembly_id":policy["assembly_id"],
            "delta_temperature_mc":target-initial,"growth_um":ratio(growth),"remaining_gap_um":ratio(remaining),
            "min_gap_um":minimum,"screen":"within_demo_margin" if remaining>=minimum else "below_demo_margin",
            "status":"interference_in_model" if remaining<0 else "gap_estimate",
            "model":"constant_alpha_free_rod_fixed_frame","production_released":False,
            "execution_actions_executed":False}

TOOL_DESCRIPTIONS={
 "lookup_policy":"Read fixed material coefficient, model temperature range and synthetic gap margin",
 "lookup_assembly":"Read synthetic rod length, reference gap, temperatures and fixed-frame declarations",
 "compute_growth":"Compute exact free thermal growth and remaining gap under declared model; no release"}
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
    if name == "lookup_assembly":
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
