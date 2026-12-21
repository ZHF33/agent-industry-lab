"""Finite integer count feasibility from declared weight intervals; no stock write."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"weigh-policy-demo-01","review_id":"WEIGH-DEMO-A",
        "issued_at":"2026-12-21T12:00:00Z","max_age_seconds":60,
        "sku":"PART-01","scale_id":"SCALE-01",
        "piece_min_mg":990,"piece_max_mg":1010}
WEIGHING_PATH=Path(__file__).with_name("weighing_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(WEIGHING_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["review_id"],as_of)
    age=instant(as_of)-instant(snapshot["issued_at"])
    age_us=(age.days*86400+age.seconds)*1000000+age.microseconds
    if age_us>positive_integer(policy["max_age_seconds"],3600)*1000000:
        raise ValueError("Fresh weighing snapshot required")
    for key in ("sku","scale_id"):
        if snapshot[key]!=policy[key]:raise ValueError("SKU/scale mismatch")
    if snapshot["mass_unit"]!="mg" or snapshot["bound_model"]!="independent_closed_bounds":
        raise ValueError("Declared independent closed mg bounds required")
    for key in ("single_sku","tare_matches_container","declared_complete"):
        if snapshot[key] is not True:raise ValueError("Explicit weighing declarations required")
    gross=bounded(snapshot["gross_mg"],0,100000000)
    tare=bounded(snapshot["tare_mg"],0,100000000)
    ge=bounded(snapshot["gross_error_mg"],0,min(gross,100000))
    te=bounded(snapshot["tare_error_mg"],0,min(tare,100000))
    umin=bounded(policy["piece_min_mg"],1,1000000)
    umax=bounded(policy["piece_max_mg"],umin,1000000)
    raw_low=(gross-ge)-(tare+te)
    raw_high=(gross+ge)-(tare-te)
    effective=None if raw_high<0 else {"minimum":max(0,raw_low),"maximum":raw_high}
    low=high=None
    if effective is not None:
        low=(effective["minimum"]+umax-1)//umax
        high=effective["maximum"]//umin
    count=0 if low is None or low>high else high-low+1
    selected=low if count==1 else None
    return {"source":"weight-count-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"sku":policy["sku"],
            "raw_net_mass_mg":{"minimum":raw_low,"maximum":raw_high},
            "effective_net_mass_mg":effective,
            "integer_constraints":{"lower":low,"upper":high},
            "count_bounds":{"minimum":low if count else None,"maximum":high if count else None},
            "candidate_count":count,"selected_count":selected,
            "status":"negative_net_range" if effective is None else "no_feasible_count" if count==0 else "unique_under_assumptions" if count==1 else "multiple_feasible_counts",
            "production_released":False,"inventory_updated":False,"execution_actions_executed":False}


TOOL_DESCRIPTIONS={
 "lookup_policy":"Read fixed SKU, scale and declared single-piece mass bounds",
 "lookup_weighing":"Read synthetic gross/tare readings, absolute bounds and single-SKU declarations",
 "compute_count":"Derive net-mass interval and all feasible nonnegative integer counts without rounding"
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
    if name=="lookup_weighing":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
