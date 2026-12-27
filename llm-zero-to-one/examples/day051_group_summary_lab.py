"""Bounded receipt aggregation; synthetic records, no business data writes."""
from copy import deepcopy
from fractions import Fraction
import re

def identifier(value):
    if not isinstance(value,str) or re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}",value) is None:
        raise ValueError("identifier")
    return value

def summarize(records, min_group_total=0):
    if not isinstance(records,list) or len(records)>100:
        raise ValueError("records_count")
    if type(min_group_total) is not int or not 0<=min_group_total<=10**8:
        raise ValueError("min_group_total")
    groups, seen = {}, set()
    included_count = excluded_count = total_qty = 0
    for row in records:
        if not isinstance(row,dict) or set(row)!={"tenant_id","part_id","event_id","status","unit","quantity"}:
            raise ValueError("fields")
        tenant, part, event = [identifier(row[field]) for field in ["tenant_id","part_id","event_id"]]
        identity=(tenant,event)
        if identity in seen:
            raise ValueError("duplicate_event_id")
        seen.add(identity)
        if row["status"] not in ["posted","draft"] or row["unit"]!="piece":
            raise ValueError("status_or_unit")
        quantity=row["quantity"]
        if type(quantity) is not int or not 0<=quantity<=10**6:
            raise ValueError("quantity")
        # Validate every record before deciding whether to include it.
        if row["status"]!="posted":
            excluded_count+=1
            continue
        key=(tenant,part)
        if key not in groups:
            groups[key]={"tenant_id":tenant,"part_id":part,"count":0,"total_qty":0,
                         "min_qty":quantity,"max_qty":quantity}
        group=groups[key]
        group["count"]+=1
        group["total_qty"]+=quantity
        group["min_qty"]=min(group["min_qty"],quantity)
        group["max_qty"]=max(group["max_qty"],quantity)
        included_count+=1
        total_qty+=quantity
    ordered=[]
    for key in sorted(groups):
        group=dict(groups[key])
        mean=Fraction(group["total_qty"],group["count"])
        group["mean_qty"]={"numerator":mean.numerator,"denominator":mean.denominator}
        ordered.append(group)
    if sum(x["count"] for x in ordered)!=included_count or sum(x["total_qty"] for x in ordered)!=total_qty:
        raise RuntimeError("group_conservation")
    return {"all_groups":ordered,"selected_groups":[x for x in ordered if x["total_qty"]>=min_group_total],
            "input_count":len(records),"included_count":included_count,
            "excluded_count":excluded_count,"total_qty":total_qty}

RECORDS=[
    {"tenant_id":"DEMO-A","part_id":"SP-01","event_id":"E-01","status":"posted","unit":"piece","quantity":4},
    {"tenant_id":"DEMO-A","part_id":"SP-01","event_id":"E-02","status":"posted","unit":"piece","quantity":6},
    {"tenant_id":"DEMO-A","part_id":"SP-01","event_id":"E-03","status":"draft","unit":"piece","quantity":100},
    {"tenant_id":"DEMO-A","part_id":"SP-02","event_id":"E-04","status":"posted","unit":"piece","quantity":3},
    {"tenant_id":"DEMO-B","part_id":"SP-01","event_id":"E-05","status":"posted","unit":"piece","quantity":7},
]

def main():
    before=deepcopy(RECORDS)
    result=summarize(RECORDS,min_group_total=5)
    for row in result["all_groups"]:
        mean=row["mean_qty"]
        print(f'{row["tenant_id"]}/{row["part_id"]}: count {row["count"]} sum {row["total_qty"]} mean {mean["numerator"]}/{mean["denominator"]}')
    print(f'included: {result["included_count"]} excluded: {result["excluded_count"]} total: {result["total_qty"]}')
    print("selected_total:",sum(row["total_qty"] for row in result["selected_groups"]))
    print("order_independent:",summarize(list(reversed(RECORDS)),5)==result)
    print("source_preserved:",RECORDS==before)
    print("empty_groups:",len(summarize([])["all_groups"]))
    try:
        summarize(RECORDS+[dict(RECORDS[0])])
    except ValueError as error:
        print("duplicate: rejected",error)

if __name__=="__main__":
    main()
