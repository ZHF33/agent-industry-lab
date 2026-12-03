"""Bounded synthetic cycle-time relative screening; no diagnosis or deletion."""
import json
import os
import re
import urllib.request
from fractions import Fraction
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"cycle-policy-demo-01","run_id":"RUN-DEMO-A",
        "issued_at":"2026-12-03T12:30:00Z","max_age_seconds":60,
        "machine_id":"MACHINE-DEMO-A","product_id":"PART-DEMO-A",
        "duration_unit":"ms","method":"unscaled_median_mad_v1","mad_multiple":6}
CYCLE_PATH=Path(__file__).with_name("cycle_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(CYCLE_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, run_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["run_id"] != run_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def bounded_integer(value,lower,upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError("Bounded integer required")
    return value



def identifier(value):
    if not isinstance(value,str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}",value) is None:
        raise ValueError("Bounded ASCII cycle identifier required")
    return value



def median_fraction(values):
    ordered=sorted(Fraction(value) for value in values)
    n=len(ordered)
    if not n:
        raise ValueError("Nonempty median input required")
    return ordered[n//2] if n%2 else (ordered[n//2-1]+ordered[n//2])/2


def rational(value):
    return {"numerator":value.numerator,"denominator":value.denominator}


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["run_id"],as_of)
    cutoff=instant(as_of)
    issued=instant(snapshot["issued_at"])
    start,finish=instant(snapshot["window_from"]),instant(snapshot["window_through"])
    if not 0<(finish-start).total_seconds()<=3600 or finish>issued:
        raise ValueError("Bounded observation window must precede snapshot issuance")
    if (cutoff-finish).total_seconds()>positive_integer(policy["max_age_seconds"],3600):
        raise ValueError("Fresh observation window required")
    if snapshot["declared_complete"] is not True:
        raise ValueError("Complete declaration required")
    if snapshot["machine_id"]!=policy["machine_id"] or snapshot["product_id"]!=policy["product_id"]:
        raise ValueError("Same machine and product required")
    if policy["duration_unit"]!="ms" or policy["method"]!="unscaled_median_mad_v1":
        raise ValueError("Unsupported unit or screening method")
    multiple=positive_integer(policy["mad_multiple"],20)
    rows=snapshot["cycles"]
    if not isinstance(rows,list) or not 5<=len(rows)<=31:
        raise ValueError("Expected 5..31 cycle observations")
    ids=set(); values=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"cycle_id","duration_ms"}:
            raise ValueError("Exact cycle fields required")
        key=identifier(row["cycle_id"])
        if key in ids:
            raise ValueError("Duplicate cycle identifier")
        ids.add(key)
        values.append(bounded_integer(row["duration_ms"],1,600000))
    center=median_fraction(values)
    deviations=[abs(Fraction(value)-center) for value in values]
    mad=median_fraction(deviations)
    trace=[]; flagged=[]
    for row,deviation in zip(rows,deviations):
        ratio=deviation/mad if mad else None
        candidate=ratio>multiple if ratio is not None else None
        if candidate:
            flagged.append(row["cycle_id"])
        trace.append({**row,"deviation_ms":rational(deviation),
                      "unscaled_mad_ratio":rational(ratio) if ratio is not None else None,
                      "review_candidate":candidate})
    return {"source":"cycle-screen-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "run_id":policy["run_id"],"sample_count":len(rows),
            "median_ms":rational(center),"mad_ms":rational(mad),"mad_multiple":multiple,
            "status":"relative_screen" if mad else "zero_mad_requires_review",
            "flagged_cycle_ids":flagged if mad else None,"trace":trace,
            "data_actions_executed":False}

TOOL_DESCRIPTIONS={
    "lookup_policy":"Read machine/product scope, unscaled MAD heuristic, strict threshold and freshness",
    "lookup_cycles":"Read fixed synthetic cycle durations from one declared machine/product window",
    "screen_cycles":"Compute exact median/MAD and per-record deviations; mark relative review candidates or stop on zero MAD",
}
def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"run_id": {"type": "string"}},
                            "required": ["run_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, run_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"run_id": run_id}:
        raise ValueError("Invalid tool or run argument")
    validate_scope(snapshot, POLICY, run_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_cycles":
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
