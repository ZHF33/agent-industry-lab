"""Read-only nominal blend classroom lab; no actual mixing or reservations."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"two-lot-blend-review"))
from agent import POLICY, assess, load_snapshot

NOW="2026-12-02T12:30:30Z"

def main():
    snapshot=load_snapshot()
    report=assess(snapshot,POLICY,NOW)
    print("base:",report["status"])
    for row in report["requirements"]:
        mass=row["required_mass"]
        print(row["lot_id"]+":",str(mass["numerator"])+"/"+str(mass["denominator"]),"g")
    snapshot["lots"][0]["available_mass_g"]=4999
    print("less_stock:",assess(snapshot,POLICY,NOW)["blockers"][0]["kind"])
    policy=dict(POLICY); policy["demand_mass_g"]=1
    report=assess(load_snapshot(),policy,NOW)
    print("small_batch:",report["status"],len(report["blockers"]))
    policy=dict(POLICY); policy["target_fraction_bp"]=6001
    print("outside:",assess(load_snapshot(),policy,NOW)["blockers"][0]["kind"])

if __name__=="__main__":
    main()
