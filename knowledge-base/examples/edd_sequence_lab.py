from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"single-machine-due-review"))
from agent import POLICY,assess,load_snapshot

def main():
    r=assess(load_snapshot(),POLICY,"2026-12-22T12:00:30Z")
    print("order:",",".join(x["job_id"] for x in r["timeline"]))
    print("completion_s:",[x["completion_offset_s"] for x in r["timeline"]])
    print("lateness_s:",[x["lateness_s"] for x in r["timeline"]])
    print("maximum:",r["max_lateness_s"],"all_due_met:",r["all_due_met"])
if __name__=="__main__":main()
