"""Manual function boundaries: validate, calculate, render, coordinate."""
from copy import deepcopy
import re

def validate_request(raw):
    if not isinstance(raw,dict) or set(raw)!={"job_id","quantity","minutes_per_unit","capacity_minutes"}:
        raise ValueError("fields")
    if not isinstance(raw["job_id"],str) or re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}",raw["job_id"]) is None:
        raise ValueError("job_id")
    for field,low,high in [("quantity",0,20),("minutes_per_unit",1,1000),("capacity_minutes",0,20000)]:
        if type(raw[field]) is not int or not low<=raw[field]<=high:
            raise ValueError(field)
    return {field:raw[field] for field in ["job_id","quantity","minutes_per_unit","capacity_minutes"]}

def calculate_capacity(case):
    """Internal pure arithmetic; expects validate_request output."""
    required=case["quantity"]*case["minutes_per_unit"]
    remaining=case["capacity_minutes"]-required
    return {"job_id":case["job_id"],"required_minutes":required,
            "remaining_minutes":remaining,"deficit_minutes":max(-remaining,0),"fits":remaining>=0}

def render_report(result):
    return f'{result["job_id"]} | required={result["required_minutes"]}min | deficit={result["deficit_minutes"]}min | fits={result["fits"]}'

def review(raw):
    case=validate_request(raw)
    result=calculate_capacity(case)
    return {"calculation":result,"text":render_report(result)}

def main():
    raw={"job_id":"JOB-A","quantity":4,"minutes_per_unit":3,"capacity_minutes":10}
    before=deepcopy(raw)
    first=review(raw)
    print("report:",first["text"])
    print("repeat_equal:",review(raw)==first)
    print("source_preserved:",raw==before)
    boundary={"job_id":"JOB-B","quantity":3,"minutes_per_unit":3,"capacity_minutes":9}
    print("boundary:",review(boundary)["text"])
    bad=dict(raw);bad["quantity"]=True
    try:review(bad)
    except ValueError as error:print("invalid: rejected",error)

if __name__=="__main__":
    main()
