"""Manual wait-cycle classroom lab. Standard library and local pure tools."""
import sys
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"resource-deadlock-review"))
from agent import POLICY, assess, load_snapshot

NOW="2026-11-29T12:30:30Z"

def main():
    snapshot=load_snapshot()
    report=assess(snapshot,POLICY,NOW)
    print("base:",report["status"]," -> ".join(report["cycle_witness"]))
    print("resources:",",".join(edge["resource_id"] for edge in report["witness_edges"]))
    print("blocked:",",".join(report["blocked_tasks"]))
    chain=deepcopy(snapshot)
    chain["waits"]=chain["waits"][1:]
    report=assess(chain,POLICY,NOW)
    print("remove A wait:",report["status"],report["cycle_witness"])
    unknown=deepcopy(snapshot)
    unknown["atomic_snapshot"]=False
    try:
        assess(unknown,POLICY,NOW)
    except ValueError:
        print("inconsistent capture: rejected")

if __name__=="__main__":
    main()
