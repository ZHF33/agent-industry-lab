"""Manual exact two-stage schedule lesson; synthetic jobs only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"two-stage-flowshop-review"))
from agent import POLICY,assess,load_snapshot,simulate

def main():
    snapshot=load_snapshot()
    original,_=simulate(snapshot["jobs"])
    report=assess(snapshot,POLICY,"2026-12-09T12:30:30Z")
    print("original_makespan_s:",original)
    print("order:",",".join(report["job_order"]))
    print("makespan_s:",report["makespan_s"])
    print("lower_bound_s:",report["lower_bound_s"])
    print("orders:",report["enumerated_orders"])
    for row in report["timeline"]:
        a,b=row["stage_a"],row["stage_b"]
        print(f'{row["job_id"]}: A {a["start_s"]}-{a["end_s"]}; B {b["start_s"]}-{b["end_s"]}')

if __name__=="__main__":
    main()
