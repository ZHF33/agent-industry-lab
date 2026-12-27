"""Manual module/import classroom; reuses Day052 pure functions."""
import importlib
import day052_function_split_lab as capacity
from day052_function_split_lab import review as review_capacity

def main():
    normal={"job_id":"JOB-A","quantity":4,"minutes_per_unit":3,"capacity_minutes":10}
    boundary={"job_id":"JOB-B","quantity":3,"minutes_per_unit":3,"capacity_minutes":9}
    bad=dict(normal);bad["quantity"]=True
    print("normal:",capacity.review(normal)["text"])
    print("boundary:",review_capacity(boundary)["text"])
    try:
        review_capacity(bad)
    except ValueError as error:
        print("invalid: rejected",error)
    again=importlib.import_module("day052_function_split_lab")
    print("same_module_object:",again is capacity)
    print("function_alias_same:",review_capacity is capacity.review)
    print("provider_name:",capacity.__name__)

if __name__=="__main__":
    main()
