"""Bounded finite water totalizer rollover evidence; no reset inference or billing."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

POLICY = {"source":"totalizer-policy-demo-01","review_id":"TOTALIZER-DEMO-A",
          "issued_at":"2026-12-20T12:00:20Z","max_age_seconds":60,
          "meter_id":"WATER-01","modulus_ticks":1000,"tick_ml":100,
          "max_flow_ticks_per_second":30,"max_span_seconds":3600}
READINGS_PATH=Path(__file__).with_name("readings_snapshot.json")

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


def micros(delta):
    return (delta.days*86400+delta.seconds)*1000000+delta.microseconds


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["review_id"],as_of)
    cutoff,issued=instant(as_of),instant(snapshot["issued_at"])
    age_limit=positive_integer(policy["max_age_seconds"],3600)*1000000
    if micros(cutoff-issued)>age_limit:raise ValueError("Fresh snapshot required")
    if snapshot["meter_id"]!=policy["meter_id"] or snapshot["count_unit"]!="tick":
        raise ValueError("Meter or count unit mismatch")
    for key in ("no_reset","forward_only","declared_complete"):
        if snapshot[key] is not True:raise ValueError("Explicit cumulative-counter declarations required")
    modulus=bounded(policy["modulus_ticks"],2,1000000)
    tick_ml=positive_integer(policy["tick_ml"],100000)
    rate=positive_integer(policy["max_flow_ticks_per_second"],1000000)
    readings=snapshot["readings"]
    if not isinstance(readings,list) or not 2<=len(readings)<=30:
        raise ValueError("2..30 ordered readings required")
    parsed=[]
    for item in readings:
        if not isinstance(item,dict) or set(item)!={"at","count"}:
            raise ValueError("Exact reading fields required")
        at=instant(item["at"]);value=bounded(item["count"],0,modulus-1)
        if at>issued or (parsed and at<=parsed[-1][0]):
            raise ValueError("Strict chronological completed readings required")
        parsed.append((at,value))
    if micros(parsed[-1][0]-parsed[0][0])>positive_integer(policy["max_span_seconds"],3600)*1000000:
        raise ValueError("Bounded observation span required")
    if micros(cutoff-parsed[-1][0])>age_limit:
        raise ValueError("Fresh final reading required")
    intervals=[]
    for index,((left,before),(right,after)) in enumerate(zip(parsed,parsed[1:])):
        elapsed=micros(right-left)
        # Conservative phase allowance: at most floor(rate * dt) + one tick.
        cap=rate*elapsed//1000000+1
        least=(after-before)%modulus
        count=0 if least>cap else (cap-least)//modulus+1
        largest=least+(count-1)*modulus if count else None
        intervals.append({"from_index":index,"to_index":index+1,"elapsed_us":elapsed,
                          "cap_ticks":cap,"candidate_count":count,
                          "min_ticks":least if count else None,"max_ticks":largest,
                          "min_wraps":(before+least-after)//modulus if count else None,
                          "max_wraps":(before+largest-after)//modulus if count else None,
                          "status":"inconsistent" if not count else "unique" if count==1 else "ambiguous"})
    feasible=all(item["candidate_count"] for item in intervals)
    unique=feasible and all(item["candidate_count"]==1 for item in intervals)
    low=sum(item["min_ticks"] for item in intervals) if feasible else None
    high=sum(item["max_ticks"] for item in intervals) if feasible else None
    total=low if unique else None
    return {"source":"water-totalizer-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"meter_id":policy["meter_id"],
            "intervals":intervals,"total_ticks":total,
            "total_volume_ml":total*tick_ml if total is not None else None,
            "feasible_total_bounds_ticks":{"minimum":low,"maximum":high},
            "status":"inconsistent_evidence" if not feasible else "unique_under_assumptions" if unique else "ambiguous_wraps",
            "bound_model":"floor(max_flow_ticks_per_second * elapsed_seconds) + 1 phase tick",
            "production_released":False,"execution_actions_executed":False}


TOOL_DESCRIPTIONS={
 "lookup_policy":"Read synthetic meter modulus, tick volume, flow bound and time limits",
 "lookup_readings":"Read ordered synthetic finite totalizer observations and no-reset declarations",
 "compute_increment":"Compute feasible rollover increment counts and bounds; never choose ambiguous totals"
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
    if name=="lookup_readings":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
