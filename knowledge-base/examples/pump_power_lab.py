"""Manual exact pressure-power experiment; synthetic values only."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "pump-pressure-power-review"))
from agent import POLICY, assess, load_snapshot

def show(value):
    return f'{value["numerator"]}/{value["denominator"]}'

def main():
    snapshot=load_snapshot()
    report=assess(snapshot,POLICY,"2026-12-08T12:30:30Z")
    print("delta_pa:",report["delta_pressure_pa"])
    for key in ["flow_m3_s","pressure_power_w","estimated_wire_to_pressure_ratio","unattributed_power_difference_w"]:
        print(key+":",show(report[key]))
    invalid=deepcopy(snapshot)
    invalid["electric_input_w"]=499
    try:
        assess(invalid,POLICY,"2026-12-08T12:30:30Z")
    except ValueError:
        print("output_above_input: rejected")
    else:
        raise AssertionError("Expected inconsistent power evidence to be rejected")

if __name__=="__main__":
    main()
