"""Finite common-window positive Pearson lag candidates; no clock/control changes."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone, timedelta
from fractions import Fraction
from pathlib import Path

POLICY={"source":"sensor-lag-policy-demo-01","review_id":"LAG-DEMO-A",
        "issued_at":"2026-12-26T12:00:12Z","max_age_seconds":60,
        "sensor_pair_id":"PAIR-01","observation_start":"2026-12-26T12:00:00Z",
        "period_ms":1000,"max_lag_steps":2,"min_r_squared_permille":900}
SIGNALS_PATH=Path(__file__).with_name("signals_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(SIGNALS_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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
    def us(delta):return (delta.days*86400+delta.seconds)*1000000+delta.microseconds
    limit=positive_integer(policy["max_age_seconds"],3600)*1000000
    if us(cutoff-issued)>limit:raise ValueError("Fresh signal snapshot required")
    if snapshot["sensor_pair_id"]!=policy["sensor_pair_id"] or snapshot["value_unit"]!="raw_count":
        raise ValueError("Sensor pair or raw-count unit mismatch")
    origin=instant(policy["observation_start"])
    period=positive_integer(policy["period_ms"],10000)
    if instant(snapshot["observation_start"])!=origin or bounded(snapshot["period_ms"],1,10000)!=period:
        raise ValueError("Grid origin/cadence mismatch")
    for key in ("uniform_grid","same_quantity","same_response_direction","no_clipping_declared","declared_complete"):
        if snapshot[key] is not True:raise ValueError("Explicit paired-signal declarations required")
    a,b=snapshot["a"],snapshot["b"]
    if not isinstance(a,list) or not isinstance(b,list) or not 8<=len(a)<=30 or len(a)!=len(b):
        raise ValueError("Equal 8..30 sample arrays required")
    for value in a+b:bounded(value,-100000,100000)
    size=len(a)
    last=origin+timedelta(milliseconds=(size-1)*period)
    if last>issued or us(cutoff-last)>limit:raise ValueError("Completed fresh observation required")
    radius=bounded(policy["max_lag_steps"],0,3)
    if size-2*radius<4:raise ValueError("At least four common pairs required")
    floor=Fraction(bounded(policy["min_r_squared_permille"],0,1000),1000)
    indices=range(radius,size-radius)
    x=[a[i] for i in indices]
    count=len(x);sx=sum(x)
    vx=count*sum(v*v for v in x)-sx*sx
    candidates=[];eligible=[]
    for lag in range(-radius,radius+1):
        y=[b[i+lag] for i in indices];sy=sum(y)
        vy=count*sum(v*v for v in y)-sy*sy
        cov=count*sum(left*right for left,right in zip(x,y))-sx*sy
        score=Fraction(cov*cov,vx*vy) if vx>0 and vy>0 else None
        item={"lag_steps":lag,"pairs":count,"centered_cross":cov,
              "centered_square_a":vx,"centered_square_b":vy,
              "correlation_sign":1 if cov>0 else -1 if cov<0 else 0,
              "r_squared":ratio(score) if score is not None else None,
              "eligible":score is not None and cov>0}
        candidates.append(item)
        if item["eligible"]:eligible.append((lag,score))
    best=max((score for _,score in eligible),default=None)
    winners=[lag for lag,score in eligible if score==best]
    strong=best is not None and best>=floor
    selected=winners[0] if strong and len(winners)==1 else None
    status=("no_scored_candidates" if not any(x["r_squared"] is not None for x in candidates) else
            "no_positive_match" if best is None else "weak_match" if not strong else
            "ambiguous_lags" if len(winners)>1 else "unique_within_search")
    return {"source":"sensor-lag-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"sensor_pair_id":policy["sensor_pair_id"],
            "common_a_indices":{"start":radius,"end_exclusive":size-radius},"pair_count":count,
            "lag_definition":"pair A[i] with B[i+lag]; positive lag means later B sample",
            "candidates":candidates,"best_lags_steps":winners,
            "best_r_squared":ratio(best) if best is not None else None,
            "demo_floor_r_squared":ratio(floor),"score_meets_demo_floor":strong,
            "selected_lag_steps":selected,"selected_lag_ms":selected*period if selected is not None else None,
            "best_at_search_boundary":any(abs(lag)==radius for lag in winners),
            "selected_pair_evidence":[{"a_index":i,"b_index":i+selected,"a":a[i],"b":b[i+selected]} for i in indices] if selected is not None else [],
            "status":status,"causal_claim":False,"clock_updated":False,"execution_actions_executed":False}


TOOL_DESCRIPTIONS={
 "lookup_policy":"Read fixed sensor pair, cadence, bounded lag search and synthetic r-squared floor",
 "lookup_signals":"Read signed synthetic signal arrays and grid/same-direction declarations",
 "compute_lags":"Score common-window lag candidates with sign-aware exact Pearson squares; preserve ties/weak evidence"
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
    if name=="lookup_signals":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
