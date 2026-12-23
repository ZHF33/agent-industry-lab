"""Bounded induction motor synchronous speed/slip evidence; no fault/control action."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY={"source":"slip-policy-demo-01","review_id":"SLIP-DEMO-A",
        "issued_at":"2026-12-23T12:00:00Z","max_age_seconds":60,
        "motor_id":"MOTOR-01","poles":4,
        "demo_slip_min_permille":10,"demo_slip_max_permille":40}
OPERATION_PATH=Path(__file__).with_name("operation_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(OPERATION_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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
    age=instant(as_of)-instant(snapshot["issued_at"])
    age_us=(age.days*86400+age.seconds)*1000000+age.microseconds
    if age_us>positive_integer(policy["max_age_seconds"],3600)*1000000:
        raise ValueError("Fresh operation snapshot required")
    if snapshot["motor_id"]!=policy["motor_id"] or snapshot["model"]!="induction_rotating_field":
        raise ValueError("Motor/model mismatch")
    if snapshot["frequency_unit"]!="mHz" or snapshot["speed_unit"]!="millirpm":
        raise ValueError("Explicit millihertz and millirpm required")
    for key in ("rotor_shaft_not_gearbox","field_direction_positive","contemporaneous","absolute_bounds_declared","declared_complete"):
        if snapshot[key] is not True:raise ValueError("Explicit operation declarations required")
    poles=bounded(policy["poles"],2,24)
    if poles%2:raise ValueError("Even number of poles required, not pole pairs")
    frequency=bounded(snapshot["frequency_millihz"],10000,100000)
    fe=bounded(snapshot["frequency_error_millihz"],0,1000)
    if frequency-fe<10000 or frequency+fe>100000:
        raise ValueError("Frequency bounds outside demo coverage")
    speed=bounded(snapshot["speed_millirpm"],-6000000,6000000)
    se=bounded(snapshot["speed_error_millirpm"],0,100000)
    fmin,fmax=frequency-fe,frequency+fe
    nmin,nmax=speed-se,speed+se
    nsmin,nsmax=Fraction(120*fmin,poles),Fraction(120*fmax,poles)
    corners=[1-Fraction(n)/ns for n in (nmin,nmax) for ns in (nsmin,nsmax)]
    low,high=min(corners),max(corners)
    nominal=1-Fraction(speed)/Fraction(120*frequency,poles)
    band_min=Fraction(bounded(policy["demo_slip_min_permille"],0,1000),1000)
    band_max=Fraction(bounded(policy["demo_slip_max_permille"],0,1000),1000)
    if band_min>band_max:raise ValueError("Ordered demo band required")
    screen=("within_demo_band" if low>=band_min and high<=band_max else
            "below_demo_band" if high<band_min else
            "above_demo_band" if low>band_max else "straddles_demo_band")
    region=("reverse_relative_to_field" if nmax<0 else
            "above_synchronous_speed" if nmin>nsmax else
            "nonnegative_at_or_below_sync" if nmin>=0 and nmax<=nsmin else
            "boundary_or_mixed_region")
    return {"source":"induction-slip-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"motor_id":policy["motor_id"],"poles":poles,
            "synchronous_speed_millirpm":{"minimum":ratio(nsmin),"maximum":ratio(nsmax)},
            "slip_interval":{"minimum":ratio(low),"maximum":ratio(high)},
            "nominal_slip":ratio(nominal),"demo_band":{"minimum":ratio(band_min),"maximum":ratio(band_max)},
            "speed_region":region,"screen":screen,
            "fault_diagnosed":False,"production_released":False,"execution_actions_executed":False}


TOOL_DESCRIPTIONS={
 "lookup_policy":"Read fixed motor ID, pole count and synthetic slip comparison band",
 "lookup_operation":"Read signed rotor shaft speed, supply fundamental frequency and declared absolute bounds",
 "compute_slip":"Compute exact synchronous-speed and signed-slip intervals across bounded independent inputs"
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
    if name=="lookup_operation":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
