"""Manual read-only classroom lab: irregular flow and a missing long segment."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"coolant-flow-review"))
from agent import POLICY, assess, load_snapshot

NOW="2026-12-01T12:04:30Z"

def display(record):
    return "unknown" if record is None else f'{record["numerator"]}/{record["denominator"]} mL'

def main():
    snapshot=load_snapshot()
    report=assess(snapshot,POLICY,NOW)
    print("full:",display(report["estimated_total"]))
    print("coverage:",report["covered_seconds"],report["unknown_seconds"])
    snapshot["readings"].pop(2)
    report=assess(snapshot,POLICY,NOW)
    print("with_gap:",display(report["estimated_total"]))
    print("partial:",display(report["covered_segment_estimate"]))
    print("coverage:",report["covered_seconds"],report["unknown_seconds"])
    snapshot=load_snapshot()
    for row in snapshot["readings"]:
        row["flow_ml_min"]=0
    print("observed_zero:",display(assess(snapshot,POLICY,NOW)["estimated_total"]))

if __name__=="__main__":
    main()
