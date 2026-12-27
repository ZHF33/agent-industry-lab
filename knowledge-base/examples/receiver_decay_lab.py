"""Manual ideal-gas classroom; no model or equipment calls."""
from pathlib import Path
from copy import deepcopy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"air-receiver-decay-review"))
from agent import POLICY,assess,load_snapshot
def main():
    s=load_snapshot()
    print("base_flow:",assess(s,POLICY,"2026-12-14T12:30:30Z")["flow_display"])
    cooled=deepcopy(s)
    cooled["observations"][0]["temperature_mk"]=320000
    cooled["observations"][1]["gauge_pressure_pa"]=650000
    print("cooling_only_flow:",assess(cooled,POLICY,"2026-12-14T12:30:30Z")["flow_display"])
    s["observations"][1]["gauge_pressure_pa"]=800000
    r=assess(s,POLICY,"2026-12-14T12:30:30Z")
    print("increased:",r["status"],r["flow_display"])
if __name__=="__main__":main()
