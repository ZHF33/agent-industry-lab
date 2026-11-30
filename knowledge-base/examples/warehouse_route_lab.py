"""Read-only route classroom lab; no model or movement commands."""
import copy
import sys
from pathlib import Path

CASE=Path(__file__).resolve().parents[2]/"examples"/"warehouse-route-review"
sys.path.insert(0,str(CASE))
from agent import POLICY,assess,load_snapshot

def main():
    result=assess(load_snapshot(),POLICY,"2026-11-27T12:30:30Z")
    print("path:", " -> ".join(result["path"]))
    print("distance_m:",result["distance_m"])
    snapshot=load_snapshot()
    snapshot["edges"][1]["open"]=True
    print("shortcut_open:",assess(snapshot,POLICY,"2026-11-27T12:30:30Z")["distance_m"])
    policy=copy.deepcopy(POLICY)
    policy["start"],policy["goal"]="EXIT","ENTRY"
    result=assess(load_snapshot(),policy,"2026-11-27T12:30:30Z")
    print("reverse:",result["status"],result["distance_m"])

if __name__=="__main__":
    main()
