"""Finite reference-to-reading least-squares review; never writes calibration."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY={"source":"linear-fit-policy-demo-01","review_id":"FIT-DEMO-A",
        "issued_at":"2026-12-16T12:30:00Z","max_age_seconds":60,
        "sensor_id":"S-01","unit":"um","max_abs_residual_um":1}
POINTS_PATH=Path(__file__).with_name("points_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(POINTS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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

def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["review_id"],as_of)
    if (instant(as_of)-instant(snapshot["issued_at"])).total_seconds()>positive_integer(policy["max_age_seconds"],3600):
        raise ValueError("Fresh points required")
    if snapshot["sensor_id"]!=policy["sensor_id"] or snapshot["unit"]!="um" or policy["unit"]!="um":
        raise ValueError("Sensor or unit mismatch")
    if snapshot["declared_complete"] is not True or snapshot["same_setup"] is not True:
        raise ValueError("Complete same-setup declaration required")
    points=snapshot["points"]
    if not isinstance(points,list) or not 3<=len(points)<=12:raise ValueError("Expected 3..12 points")
    seen=set()
    for row in points:
        if not isinstance(row,dict) or set(row)!={"reference_um","reading_um"}:raise ValueError("Exact point fields required")
        for field in row:
            if type(row[field]) is not int or not 0<=row[field]<=10**6:raise ValueError("Bounded integer point required")
        if row["reference_um"] in seen:raise ValueError("Distinct reference levels required")
        seen.add(row["reference_um"])
    points=sorted(points,key=lambda row:row["reference_um"])
    n=len(points);sx=sum(r["reference_um"] for r in points);sy=sum(r["reading_um"] for r in points)
    sxx=sum(r["reference_um"]**2 for r in points)
    sxy=sum(r["reference_um"]*r["reading_um"] for r in points)
    denominator=n*sxx-sx*sx
    if denominator<=0:raise ValueError("Unidentifiable reference spread")
    slope=Fraction(n*sxy-sx*sy,denominator);intercept=(Fraction(sy)-slope*sx)/n
    residuals=[Fraction(r["reading_um"])-slope*r["reference_um"]-intercept for r in points]
    maximum=max(abs(r) for r in residuals);sse=sum((r*r for r in residuals),Fraction(0))
    limit=positive_integer(policy["max_abs_residual_um"],1000)
    return {"source":"linear-fit-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"sensor_id":policy["sensor_id"],"status":"fit_candidate",
            "direction":"reading_um = slope * reference_um + intercept_um",
            "slope":ratio(slope),"intercept_um":ratio(intercept),
            "sum_squared_residual_um2":ratio(sse),"max_abs_residual_um":ratio(maximum),
            "point_residuals":[{"reference_um":row["reference_um"],"residual_um":ratio(r)}
                               for row,r in zip(points,residuals)],
            "screen":"within_demo_limit" if maximum<=limit else "exceeds_demo_limit",
            "extrapolation_allowed":False,"calibration_written":False,"execution_actions_executed":False}

TOOL_DESCRIPTIONS={
 "lookup_policy":"Read sensor, units and synthetic residual screen policy",
 "lookup_points":"Read finite synthetic reference and sensor-reading pairs",
 "fit_linear":"Fit reading against reference using exact ordinary least squares; return residuals, no coefficient writeback"}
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
    if name == "lookup_points":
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
