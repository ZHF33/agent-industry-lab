"""Nominal two-lot solids mass-fraction review; no mixing or reservation."""
import json
import os
import re
import urllib.request
from fractions import Fraction
from datetime import datetime, timezone
from pathlib import Path

POLICY={"source":"blend-policy-demo-01","blend_id":"BLEND-DEMO-A",
        "issued_at":"2026-12-02T12:30:00Z","max_age_seconds":60,
        "mass_unit":"g","fraction_basis":"mass_basis_points","component_id":"DEMO-SOLIDS",
        "demand_mass_g":8000,"target_fraction_bp":3500,"mass_step_g":1}
BLEND_PATH=Path(__file__).with_name("blend_snapshot.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_snapshot():
    return json.loads(BLEND_PATH.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp text required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Explicit offset required")
    return parsed.astimezone(timezone.utc)


def validate_scope(snapshot, policy, blend_id, as_of):
    cutoff = instant(as_of)
    for evidence in (snapshot, policy):
        if evidence["blend_id"] != blend_id or instant(evidence["issued_at"]) > cutoff:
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
        raise ValueError("Bounded ASCII lot identifier required")
    return value


def mass_record(value):
    return {"numerator":value.numerator,"denominator":value.denominator,"unit":"g"}


def assess(snapshot,policy,as_of):
    validate_scope(snapshot,policy,policy["blend_id"],as_of)
    age=(instant(as_of)-instant(snapshot["issued_at"])).total_seconds()
    if age>positive_integer(policy["max_age_seconds"],3600) or snapshot["declared_complete"] is not True:
        raise ValueError("Fresh declared-complete inventory required")
    if policy["mass_unit"]!="g" or policy["fraction_basis"]!="mass_basis_points":
        raise ValueError("Only g and mass-fraction basis points supported")
    demand=positive_integer(policy["demand_mass_g"],1000000)
    target=bounded_integer(policy["target_fraction_bp"],0,10000)
    step=positive_integer(policy["mass_step_g"],1000)
    lots=snapshot["lots"]
    if not isinstance(lots,list) or len(lots)!=2:
        raise ValueError("Exactly two lots required")
    ids=set()
    for lot in lots:
        if not isinstance(lot,dict) or set(lot)!={"lot_id","component_id","fraction_bp","available_mass_g","approved"}:
            raise ValueError("Exact lot fields required")
        key=identifier(lot["lot_id"])
        if key in ids or lot["component_id"]!=policy["component_id"] or lot["approved"] is not True:
            raise ValueError("Distinct approved lots for the same component required")
        ids.add(key)
        bounded_integer(lot["fraction_bp"],0,10000)
        if lot["available_mass_g"] is not None:
            bounded_integer(lot["available_mass_g"],0,1000000)
    low,high=sorted(lots,key=lambda lot:lot["fraction_bp"])
    c0,c1=low["fraction_bp"],high["fraction_bp"]
    if c0==c1:
        raise ValueError("Distinct nominal fractions required; equal-fraction allocation unsupported")
    result={"source":"blend-result-demo-01","inputs":[snapshot["source"],policy["source"]],
            "blend_id":policy["blend_id"],"demand_mass_g":demand,"target_fraction_bp":target,
            "requirements":None,"blockers":[],"inventory_actions_executed":False}
    if not c0<=target<=c1:
        return {**result,"status":"blocked","blockers":[{"kind":"target_outside_range","range_bp":[c0,c1]}]}
    high_mass=Fraction(demand*(target-c0),c1-c0)
    low_mass=Fraction(demand)-high_mass
    needs=[(low,low_mass),(high,high_mass)]
    requirements=[]; blockers=[]
    for lot,required in needs:
        available=lot["available_mass_g"]
        requirements.append({"lot_id":lot["lot_id"],"fraction_bp":lot["fraction_bp"],
                             "required_mass":mass_record(required),"available_mass_g":available})
        if (required/step).denominator!=1:
            blockers.append({"kind":"mass_step_not_representable","lot_id":lot["lot_id"],"mass_step_g":step})
        if required>0 and available is None:
            blockers.append({"kind":"inventory_unknown","lot_id":lot["lot_id"]})
        elif available is not None and required>available:
            blockers.append({"kind":"insufficient_inventory","lot_id":lot["lot_id"],
                             "shortage_mass":mass_record(required-available)})
    check_mass=low_mass+high_mass
    check_fraction=(low_mass*c0+high_mass*c1)/demand
    return {**result,"status":"blocked" if blockers else "nominal_candidate",
            "requirements":requirements,"blockers":blockers,
            "check_mass":mass_record(check_mass),
            "check_fraction_bp":{"numerator":check_fraction.numerator,"denominator":check_fraction.denominator}}

TOOL_DESCRIPTIONS={
    "lookup_policy":"Read fixed target mass, solids mass fraction, weighing step and freshness",
    "lookup_lots":"Read exactly two approved synthetic lot fractions and available stock",
    "solve_blend":"Solve nominal two-lot mass balance and report target range, stock or weighing-step blockers",
}
def tools():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": {"type": "object", "properties": {"blend_id": {"type": "string"}},
                            "required": ["blend_id"], "additionalProperties": False}}}
            for name, description in TOOL_DESCRIPTIONS.items()]


def execute(name, arguments, blend_id, as_of, snapshot):
    if name not in TOOL_DESCRIPTIONS or arguments != {"blend_id": blend_id}:
        raise ValueError("Invalid tool or blend argument")
    validate_scope(snapshot, POLICY, blend_id, as_of)
    if name == "lookup_policy":
        return [POLICY]
    if name == "lookup_lots":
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
