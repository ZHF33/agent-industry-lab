"""Bounded synthetic coolant-flow integration; no equipment or inventory changes."""
import json
import os
import urllib.request
from fractions import Fraction
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"flow-policy-demo-01","line_id":"COOLANT-DEMO-A",
        "issued_at":"2026-12-01T12:00:00Z","max_age_seconds":60,
        "window_from":"2026-12-01T12:00:00Z","window_through":"2026-12-01T12:04:00Z",
        "max_gap_seconds":120,"flow_unit":"mL/min","between_samples":"linear"}
FLOW_PATH=Path(__file__).with_name("flow_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(FLOW_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, line_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["line_id"] != line_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def bounded_integer(value,lower,upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError("Bounded integer required")
    return value



def second_instant(value):
    parsed=instant(value)
    if parsed.microsecond:
        raise ValueError("Whole-second timestamps required")
    return parsed


def amount(value):
    return {"numerator":value.numerator,"denominator":value.denominator,"unit":"mL"}


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["line_id"],as_of)
    cutoff=second_instant(as_of)
    issued=second_instant(snapshot["issued_at"])
    start,finish=second_instant(policy["window_from"]),second_instant(policy["window_through"])
    window=int((finish-start).total_seconds())
    if not 1 <= window <= 3600:
        raise ValueError("Window must span 1..3600 seconds")
    if policy["flow_unit"]!="mL/min" or policy["between_samples"]!="linear":
        raise ValueError("Only declared mL/min and linear-between-samples model supported")
    gap_limit=positive_integer(policy["max_gap_seconds"],600)
    if snapshot["declared_complete"] is not True:
        raise ValueError("Complete declaration required")
    rows=snapshot["readings"]
    if not isinstance(rows,list) or not 2 <= len(rows) <= 32:
        raise ValueError("Expected 2..32 readings")
    parsed=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"at","flow_ml_min"}:
            raise ValueError("Exact reading fields required")
        at=second_instant(row["at"])
        flow=bounded_integer(row["flow_ml_min"],0,6000)
        if not start <= at <= finish or (parsed and at<=parsed[-1][0]):
            raise ValueError("Strictly chronological in-window readings required")
        parsed.append((at,flow,row["at"]))
    if parsed[0][0]!=start or parsed[-1][0]!=finish:
        raise ValueError("Both window boundaries need observed readings")
    if finish>issued or (cutoff-finish).total_seconds()>positive_integer(policy["max_age_seconds"],3600):
        raise ValueError("Readings must precede snapshot issuance and be fresh at review")
    segments,gaps=[],[]
    total=Fraction(0); covered=0
    for left,right in zip(parsed,parsed[1:]):
        seconds=int((right[0]-left[0]).total_seconds())
        edge={"from":left[2],"through":right[2],"seconds":seconds,
              "left_flow_ml_min":left[1],"right_flow_ml_min":right[1]}
        if seconds>gap_limit:
            gaps.append({**edge,"reason":"sampling_gap_exceeded"})
            continue
        volume=Fraction((left[1]+right[1])*seconds,120)
        total+=volume; covered+=seconds
        segments.append({**edge,"estimated_volume":amount(volume)})
    return {"source":"coolant-flow-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "line_id":policy["line_id"],"status":"window_estimate" if not gaps else "partial_estimate",
            "window_seconds":window,"covered_seconds":covered,"unknown_seconds":window-covered,
            "estimated_total":amount(total) if not gaps else None,
            "covered_segment_estimate":amount(total),"segments":segments,"gaps":gaps,
            "equipment_actions_executed":False}

TOOL_DESCRIPTIONS={
    "lookup_policy":"Read fixed window, flow units, linear model and maximum gap/freshness",
    "lookup_flow":"Read synthetic chronological flow readings at both window boundaries",
    "integrate_flow":"Integrate eligible adjacent samples with actual durations; report long gaps and withhold full-window total",
}
def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"line_id": {"type": "string"}},
                            "required": ["line_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, line_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"line_id": line_id}:
        raise ValueError("Invalid tool or line argument")
    validate_scope(snapshot, POLICY, line_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_flow":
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
