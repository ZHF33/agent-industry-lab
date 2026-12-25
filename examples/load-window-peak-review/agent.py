"""Rolling mean peak on a complete piecewise-constant synthetic power trace."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone, timedelta
from fractions import Fraction
from pathlib import Path

POLICY={"source":"load-window-policy-demo-01","review_id":"PEAK-DEMO-A",
        "issued_at":"2026-12-25T12:00:00Z","max_age_seconds":60,
        "asset_id":"LINE-01","observation_start":"2026-12-25T11:30:00Z",
        "observation_seconds":1800,"window_seconds":900,"demo_limit_w":3500}
LOAD_PATH=Path(__file__).with_name("load_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(LOAD_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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




def bounded(value,minimum,maximum):
    if type(value) is not int or not minimum<=value<=maximum:
        raise ValueError("Strict bounded integer required")
    return value


def ratio(value):
    return {"numerator":value.numerator,"denominator":value.denominator}


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["review_id"],as_of)
    cutoff,issued=instant(as_of),instant(snapshot["issued_at"])
    limit=positive_integer(policy["max_age_seconds"],3600)*1000000
    def us(delta):
        return (delta.days*86400+delta.seconds)*1000000+delta.microseconds
    if us(cutoff-issued)>limit:raise ValueError("Fresh load snapshot required")
    total=positive_integer(policy["observation_seconds"],86400)
    window=positive_integer(policy["window_seconds"],total)
    origin=instant(policy["observation_start"])
    end=origin+timedelta(seconds=total)
    if end>issued or us(cutoff-end)>limit:
        raise ValueError("Completed fresh observation required")
    if snapshot["asset_id"]!=policy["asset_id"] or instant(snapshot["observation_start"])!=origin:
        raise ValueError("Asset or observation origin mismatch")
    if snapshot["power_unit"]!="W" or snapshot["time_unit"]!="s":
        raise ValueError("Explicit W and seconds required")
    for key in ("piecewise_constant_watts","full_observation","declared_complete"):
        if snapshot[key] is not True:raise ValueError("Explicit constant-segment complete coverage required")
    segments=snapshot["segments"]
    if not isinstance(segments,list) or not 1<=len(segments)<=20:
        raise ValueError("1..20 complete load segments required")
    previous=0
    for segment in segments:
        if not isinstance(segment,dict) or set(segment)!={"start_s","end_s","watts"}:
            raise ValueError("Exact segment fields required")
        left=bounded(segment["start_s"],0,total-1)
        right=bounded(segment["end_s"],left+1,total)
        bounded(segment["watts"],0,1000000)
        if left!=previous:raise ValueError("Ordered gap-free, nonoverlapping coverage required")
        previous=right
    if previous!=total:raise ValueError("Observation must be completely covered")
    boundaries={0,total}
    boundaries.update(segment["end_s"] for segment in segments)
    starts={0,total-window}
    for point in boundaries:
        starts.update(x for x in (point,point-window) if 0<=x<=total-window)
    def evidence(start):
        pieces=[]
        for index,segment in enumerate(segments):
            duration=max(0,min(segment["end_s"],start+window)-max(segment["start_s"],start))
            if duration:
                pieces.append({"segment_index":index,"overlap_s":duration,
                               "watts":segment["watts"],"energy_j":duration*segment["watts"]})
        return pieces
    evaluated=[{"start_s":start,"energy_j":sum(x["energy_j"] for x in evidence(start))} for start in sorted(starts)]
    winner=min(evaluated,key=lambda item:(-item["energy_j"],item["start_s"]))
    average=Fraction(winner["energy_j"],window)
    demo=bounded(policy["demo_limit_w"],0,1000000)
    return {"source":"load-window-peak-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"asset_id":policy["asset_id"],
            "observation_start":origin.isoformat(),"window_seconds":window,
            "earliest_peak_window":{"start_s":winner["start_s"],"end_s":winner["start_s"]+window,
                                    "energy_j":winner["energy_j"],"average_w":ratio(average)},
            "maximum_segment_power_w":max(x["watts"] for x in segments),
            "candidate_evaluations":evaluated,"peak_contributions":evidence(winner["start_s"]),
            "complete_tie_enumeration_guaranteed":False,"demo_limit_w":demo,
            "screen":"within_demo_limit" if average<=demo else "above_demo_limit",
            "billing_demand_verified":False,"production_released":False,"execution_actions_executed":False}


TOOL_DESCRIPTIONS={
 "lookup_policy":"Read observation origin, rolling window length and synthetic comparison limit",
 "lookup_load":"Read complete piecewise-constant synthetic power segments with explicit W/seconds units",
 "compute_peak":"Find earliest global maximum rolling mean under the declared trace model and return overlap evidence"
}

def tools():
    return [{"type":"function","function":{"name":name,"description":description,
             "parameters":{"type":"object","properties":{"review_id":{"type":"string"}},
                           "required":["review_id"],"additionalProperties":False}}}
            for name,description in TOOL_DESCRIPTIONS.items()]

def execute(name,arguments,review_id,as_of,snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments!={"review_id":review_id}:
        raise ValueError("Invalid tool or review argument")
    validate_scope(snapshot,POLICY,review_id,as_of)
    if name=="lookup_policy":return [POLICY]
    if name=="lookup_load":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
