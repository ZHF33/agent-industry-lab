"""Manual two-product capacity classroom; no model or resource reservations."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"two-product-mix-review"))
from agent import POLICY, assess, load_snapshot

def main():
    snapshot=load_snapshot()
    result=assess(snapshot,POLICY,"2026-12-12T12:30:30Z")
    chosen=result["selected"]
    print(f'examined: {result["examined_combinations"]} feasible: {result["feasible_combinations"]}')
    print(f'SKU-A: {chosen["quantities"]["SKU-A"]} SKU-B: {chosen["quantities"]["SKU-B"]} contribution: {chosen["contribution_points"]}')
    print(f'machine: {chosen["resource_usage"]["machine_minutes"]} material: {chosen["resource_usage"]["material_units"]}')
    conflict=deepcopy(snapshot)
    for row in conflict["products"]:row["min_qty"]=2
    conflict["capacities"]["machine_minutes"]=9
    blocked=assess(conflict,POLICY,"2026-12-12T12:30:30Z")
    print(f'conflict: {blocked["status"]} selected: {blocked["selected"]}')
    print("minimum_machine_deficit:",blocked["minimum_mix"]["resource_deficit"]["machine_minutes"])

if __name__=="__main__":
    main()
