"""Read-only classroom lab on the published synthetic tank table."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"tank-volume-review"))
from agent import POLICY, assess, load_snapshot

NOW="2026-11-30T12:30:30Z"

def value(record):
    return f'{record["numerator"]}/{record["denominator"]} L'

def main():
    snapshot=load_snapshot()
    report=assess(snapshot,POLICY,NOW)
    print("nominal:",value(report["nominal_volume"]))
    print("interval:",value(report["volume_interval"]["lower"]),"..",value(report["volume_interval"]["upper"]))
    snapshot["height_mm"]=100
    report=assess(snapshot,POLICY,NOW)
    print("at_knot:",value(report["volume_interval"]["lower"]),"..",value(report["volume_interval"]["upper"]))
    snapshot["height_mm"]=300
    report=assess(snapshot,POLICY,NOW)
    print("outside:",report["status"],report["nominal_volume"])

if __name__=="__main__":
    main()
