"""Synthetic two-wire DC constant-current feeder report, no cable selection/control."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

POLICY = {"source":"dc-feeder-policy-demo-01","review_id":"FEEDER-DEMO-A",
          "issued_at":"2026-12-19T12:00:00Z","max_age_seconds":60,
          "feeder_id":"FEEDER-01","material_id":"MAT-DEMO",
          "resistivity_pohm_m":17500,"reference_temperature_mc":20000,
          "min_load_mv":20000}
FEEDER_PATH=Path(__file__).with_name("feeder_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(FEEDER_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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
        raise ValueError("Fresh feeder snapshot required")
    for key in ("feeder_id","material_id"):
        if snapshot[key]!=policy[key]:raise ValueError("Feeder/material scope mismatch")
    if snapshot["mode"]!="dc_constant_current":
        raise ValueError("DC constant-current model required")
    for key in ("two_equal_conductors","constant_temperature","declared_complete"):
        if snapshot[key] is not True:raise ValueError("Explicit model declarations required")
    units={"length_unit":"mm","area_unit":"um2","current_unit":"mA","voltage_unit":"mV"}
    if any(snapshot[key]!=unit for key,unit in units.items()):raise ValueError("Unsupported units")
    temp=bounded(snapshot["temperature_mc"],-100000,200000)
    if temp!=policy["reference_temperature_mc"]:raise ValueError("Reference temperature required")
    length=bounded(snapshot["one_way_length_mm"],1,100000)
    area=bounded(snapshot["conductor_area_um2"],100000,100000000)
    current=bounded(snapshot["current_ma"],0,200000)
    supply=bounded(snapshot["supply_mv"],1,60000)
    rho=positive_integer(policy["resistivity_pohm_m"],1000000)
    minimum=bounded(policy["min_load_mv"],0,60000)
    resistance=Fraction(2*rho*length*1000,area) # microohms, two equal paths
    drop=Fraction(current)*resistance/1000000 # millivolts
    load=Fraction(supply)-drop
    loss=Fraction(current*current)*resistance/1000000000 # milliwatts
    return {"source":"dc-feeder-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "review_id":policy["review_id"],"feeder_id":policy["feeder_id"],
            "loop_resistance_uohm":ratio(resistance),"drop_mv":ratio(drop),
            "predicted_load_mv":ratio(load),"line_loss_mw":ratio(loss),
            "min_load_mv":minimum,
            "status":"infeasible_assumed_current" if load<0 else "model_estimate",
            "screen":"within_demo_voltage" if load>=minimum else "below_demo_voltage",
            "model":"two_equal_wires_fixed_temperature_constant_current",
            "production_released":False,"execution_actions_executed":False}


TOOL_DESCRIPTIONS={
 "lookup_policy":"Read synthetic resistivity, fixed temperature and load-voltage margin",
 "lookup_feeder":"Read synthetic two-wire feeder length, area, DC current and source voltage",
 "compute_drop":"Compute exact DC loop resistance, voltage drop, predicted load voltage and line loss"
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
    if name=="lookup_feeder":return [snapshot]
    return [assess(snapshot,POLICY,as_of)]


def chat(messages):
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"), "messages": messages,
               "tools": tools(), "stream": False, "think": True,
               "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2500}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]
