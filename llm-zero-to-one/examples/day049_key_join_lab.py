"""Manual bounded many-to-one key association. No database or external data."""
import re

def identifier(value):
    if not isinstance(value,str) or re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}",value) is None:
        raise ValueError("identifier")
    return value

def associate(jobs,parts):
    if not isinstance(jobs,list) or not 1<=len(jobs)<=20 or not isinstance(parts,list) or len(parts)>20:
        raise ValueError("rows")
    index={}
    for part in parts:
        if not isinstance(part,dict) or set(part)!={"tenant_id","part_id","label"}:
            raise ValueError("part_fields")
        key=identifier(part["tenant_id"]),identifier(part["part_id"])
        if not isinstance(part["label"],str) or not 1<=len(part["label"])<=80:
            raise ValueError("label")
        if key in index:
            raise ValueError("duplicate_right_key")
        index[key]=part["label"]
    result,seen=[],set()
    for job in jobs:
        if not isinstance(job,dict) or set(job)!={"tenant_id","job_id","part_id","quantity"}:
            raise ValueError("job_fields")
        tenant,job_id,part_id=map(identifier,[job["tenant_id"],job["job_id"],job["part_id"]])
        if (tenant,job_id) in seen:
            raise ValueError("duplicate_left_key")
        seen.add((tenant,job_id))
        if type(job["quantity"]) is not int or not 1<=job["quantity"]<=1000:
            raise ValueError("quantity")
        label=index.get((tenant,part_id))
        result.append({"tenant_id":tenant,"job_id":job_id,"part_id":part_id,"quantity":job["quantity"],
                       "label":label,"status":"matched" if label is not None else "missing_reference"})
    return result

def main():
    jobs=[
        {"tenant_id":"DEMO-A","job_id":"J01","part_id":"P01","quantity":2},
        {"tenant_id":"DEMO-A","job_id":"J02","part_id":"P02","quantity":3},
        {"tenant_id":"DEMO-B","job_id":"J03","part_id":"P01","quantity":1},
    ]
    parts=[
        {"tenant_id":"DEMO-B","part_id":"P01","label":"Seal"},
        {"tenant_id":"DEMO-A","part_id":"P03","label":"Washer"},
        {"tenant_id":"DEMO-A","part_id":"P01","label":"Sleeve"},
    ]
    result=associate(jobs,parts)
    print("rows:",len(result),"matched:",sum(row["status"]=="matched" for row in result))
    for row in result:
        label=row["label"] if row["label"] is not None else "<missing>"
        print(f'{row["job_id"]}: {row["status"]} {label}')
    print("right_order_independent:",associate(jobs,list(reversed(parts)))==result)
    for label,right,left in [("duplicate_right",parts+[dict(parts[-1])],jobs),
                             ("invalid_quantity",parts,[dict(jobs[0],quantity=True)])]:
        try:
            associate(left,right)
        except ValueError as error:
            print(label+": rejected",error)
        else:
            raise AssertionError("Expected rejection: "+label)

if __name__=="__main__":
    main()
