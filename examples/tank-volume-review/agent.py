"""Bounded synthetic tank capacity-table interpolation; no equipment control."""
import json
import os
import re
import urllib.request
from fractions import Fraction
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"tank-policy-demo-01","tank_id":"TANK-DEMO-A",
        "issued_at":"2026-11-30T12:30:00Z","max_age_seconds":60,
        "height_unit":"mm","volume_unit":"L","table_ref":"tank-table-demo-v1"}
TANK_PATH=Path(__file__).with_name("tank_snapshot.json")
def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(TANK_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, tank_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["tank_id"] != tank_id or instant(evidence["issued_at"]) > cutoff:
            raise ValueError("Evidence is out of scope or newer than review time")


def positive_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Expected bounded positive integer")
    return value




def bounded_integer(value,lower,upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError("Bounded integer required")
    return value


def interpolate(points,height):
    """Inside-table exact rational interpolation; no endpoint clamping."""
    if not points[0]["height_mm"] <= height <= points[-1]["height_mm"]:
        raise ValueError("Height outside table")
    for left,right in zip(points,points[1:]):
        x0,x1=left["height_mm"],right["height_mm"]
        if x0 <= height <= x1:
            return Fraction(left["volume_l"])+Fraction(height-x0,x1-x0)*(right["volume_l"]-left["volume_l"])
    raise ValueError("No bracketing segment")


def fraction_record(value):
    return {"numerator":value.numerator,"denominator":value.denominator,"unit":"L"}


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["tank_id"],as_of)
    age=(instant(as_of)-instant(snapshot["issued_at"])).total_seconds()
    if age > positive_integer(policy["max_age_seconds"],3600) or snapshot["declared_complete"] is not True:
        raise ValueError("Fresh declared-complete tank evidence required")
    if policy["height_unit"]!="mm" or policy["volume_unit"]!="L":
        raise ValueError("Only declared mm and L supported")
    height=bounded_integer(snapshot["height_mm"],0,10000)
    error=bounded_integer(snapshot["height_error_mm"],0,100)
    table=snapshot["table"]
    if not isinstance(table,dict) or set(table)!={"source","points"} or table["source"]!=policy["table_ref"]:
        raise ValueError("Pinned capacity-table reference required")
    points=table["points"]
    if not isinstance(points,list) or not 2 <= len(points) <= 16:
        raise ValueError("Expected 2..16 capacity points")
    previous=None
    for point in points:
        if not isinstance(point,dict) or set(point)!={"height_mm","volume_l"}:
            raise ValueError("Exact capacity-point fields required")
        x=bounded_integer(point["height_mm"],0,10000)
        y=bounded_integer(point["volume_l"],0,1000000)
        if previous is not None and (x<=previous[0] or y<=previous[1]):
            raise ValueError("Height and volume must strictly increase in declared order")
        previous=(x,y)
    low,high=height-error,height+error
    report={"source":"tank-volume-result-demo-01","inputs":[snapshot["source"],policy["source"],table["source"]],
            "tank_id":policy["tank_id"],"height_mm":height,"height_interval_mm":[low,high],
            "nominal_volume":None,"volume_interval":None,"tank_actions_executed":False}
    if low<points[0]["height_mm"] or high>points[-1]["height_mm"]:
        return {**report,"status":"unknown_volume","unknown_reason":"height_interval_outside_table"}
    nominal=interpolate(points,height)
    lower,upper=interpolate(points,low),interpolate(points,high)
    segments=[{"left":dict(left),"right":dict(right)}
              for left,right in zip(points,points[1:])
              if left["height_mm"]<=high and right["height_mm"]>=low]
    return {**report,"status":"volume_estimate","unknown_reason":None,
            "nominal_volume":fraction_record(nominal),
            "volume_interval":{"lower":fraction_record(lower),"upper":fraction_record(upper)},
            "bracketing_segments":segments}

TOOL_DESCRIPTIONS={
    "lookup_policy":"Read pinned capacity-table version, units and freshness contract",
    "lookup_tank":"Read fixed synthetic tank height, absolute error bound and capacity table",
    "interpolate_volume":"Bracket height interval and interpolate volume exactly, or return unknown outside coverage",
}
def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"tank_id": {"type": "string"}},
                            "required": ["tank_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, tank_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"tank_id": tank_id}:
        raise ValueError("Invalid tool or tank argument")
    validate_scope(snapshot, POLICY, tank_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_tank":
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
