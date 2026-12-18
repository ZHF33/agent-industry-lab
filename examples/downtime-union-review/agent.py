"""Half-open downtime event union; synthetic evidence and report review only."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source":"downtime-policy-demo-01","review_id":"DOWNTIME-DEMO-A",
          "issued_at":"2026-12-18T12:10:00Z","max_age_seconds":60,
          "asset_id":"MACHINE-01","max_window_seconds":86400,
          "demo_stop_budget_us":300000000}
EVENTS_PATH = Path(__file__).with_name("events_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(EVENTS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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




def micros(delta):
    # Integer timedelta fields avoid float rounding near adjacent endpoints.
    return (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds


def assess(snapshot, policy, as_of):
    validate_scope(snapshot, policy, policy["review_id"], as_of)
    issued = instant(snapshot["issued_at"])
    if micros(instant(as_of) - issued) > positive_integer(policy["max_age_seconds"], 3600) * 1000000:
        raise ValueError("Fresh event snapshot required")
    if snapshot["asset_id"] != policy["asset_id"] or snapshot["interval_semantics"] != "[start,end)":
        raise ValueError("Asset or interval semantics mismatch")
    if snapshot["declared_complete"] is not True:
        raise ValueError("Explicit complete event coverage declaration required")
    start, end = instant(snapshot["window_start"]), instant(snapshot["window_end"])
    window = micros(end-start)
    if not 1 <= window <= positive_integer(policy["max_window_seconds"],86400)*1000000 or end > issued:
        raise ValueError("Completed bounded observation window required")
    events = snapshot["events"]
    if not isinstance(events,list) or len(events)>30:
        raise ValueError("At most 30 completed intervals required")
    seen, clipped, evidence = set(), [], []
    for event in events:
        if not isinstance(event,dict) or set(event)!={"event_id","start","end"}:
            raise ValueError("Exact event fields required")
        key=event["event_id"]
        if not isinstance(key,str) or not re.fullmatch(r"EV-[0-9]{1,3}",key) or key in seen:
            raise ValueError("Unique bounded event ID required")
        seen.add(key)
        left,right=instant(event["start"]),instant(event["end"])
        if not 1 <= micros(right-left) <= 7*86400*1000000 or right>issued:
            raise ValueError("Completed positive interval within seven days required")
        lo,hi=max(left,start),min(right,end)
        overlap=max(0,micros(hi-lo))
        evidence.append({"event_id":key,"clipped_us":overlap})
        if overlap:
            clipped.append((micros(lo-start),micros(hi-start),key))
    clipped.sort()
    merged=[]
    for lo,hi,key in clipped:
        if merged and lo <= merged[-1]["end_offset_us"]:
            merged[-1]["end_offset_us"]=max(hi,merged[-1]["end_offset_us"])
            merged[-1]["event_ids"].append(key)
        else:
            merged.append({"start_offset_us":lo,"end_offset_us":hi,"event_ids":[key]})
    total=sum(item["end_offset_us"]-item["start_offset_us"] for item in merged)
    raw=sum(item["clipped_us"] for item in evidence)
    fraction=Fraction(window-total,window)
    budget=policy["demo_stop_budget_us"]
    if type(budget) is not int or not 0 <= budget <= 86400*1000000:
        raise ValueError("Bounded integer budget required")
    return {"source":"downtime-union-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"asset_id":policy["asset_id"],
            "window_us":window,"raw_clipped_us":raw,"union_stop_us":total,
            "repeated_us":raw-total,"non_stop_us":window-total,
            "non_stop_fraction":{"numerator":fraction.numerator,"denominator":fraction.denominator},
            "merged":merged,"clipped_evidence":evidence,"demo_stop_budget_us":budget,
            "screen":"within_demo_budget" if total<=budget else "above_demo_budget",
            "interval_semantics":"[start,end)","production_released":False,
            "execution_actions_executed":False}


TOOL_DESCRIPTIONS = {
    "lookup_policy":"Read synthetic asset, observation-window and downtime-budget rules",
    "lookup_events":"Read declared-complete synthetic completed downtime intervals",
    "compute_union":"Clip to observation window, merge intervals and compute exact union duration"
}

def tools():
    return [{"type":"function","function":{"name":name,"description":description,
             "parameters":{"type":"object","properties":{"review_id":{"type":"string"}},
                           "required":["review_id"],"additionalProperties":False}}}
            for name,description in TOOL_DESCRIPTIONS.items()]


def execute(name,arguments,review_id,as_of,snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"review_id":review_id}:
        raise ValueError("Invalid tool or review argument")
    validate_scope(snapshot,POLICY,review_id,as_of)
    if name=="lookup_policy":return [POLICY]
    if name=="lookup_events":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
