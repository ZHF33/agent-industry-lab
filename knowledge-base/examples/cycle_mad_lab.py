"""Manual relative cycle-time screening lab. No model, deletion or control."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"cycle-time-outlier-review"))
from agent import POLICY, assess, load_snapshot

NOW="2026-12-03T12:30:30Z"
def text(value):
    return str(value["numerator"])+"/"+str(value["denominator"])

def main():
    report=assess(load_snapshot(),POLICY,NOW)
    print("median_ms:",text(report["median_ms"]))
    print("mad_ms:",text(report["mad_ms"]))
    print("candidates:",",".join(report["flagged_cycle_ids"]))
    snapshot=load_snapshot()
    for row in snapshot["cycles"]:
        row["duration_ms"]=1000
    snapshot["cycles"][-1]["duration_ms"]=2000
    report=assess(snapshot,POLICY,NOW)
    print("zero_mad:",report["status"],report["flagged_cycle_ids"])
    print("unscored:",all(row["review_candidate"] is None for row in report["trace"]))

if __name__=="__main__":
    main()
