"""Manual finite-window classroom; no signal acquisition or model calls."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"vibration-window-review"))
from agent import POLICY, assess, load_snapshot

def main():
    snapshot=load_snapshot()
    result=assess(snapshot,POLICY,"2026-12-13T12:30:30Z")
    print(f'count: {result["sample_count"]} DC: {result["dc_velocity_mm_s"]} total_RMS: {result["total_rms_mm_s"]} AC_RMS: {result["ac_rms_mm_s"]}')
    print("screen:",result["screen"])
    shifted=deepcopy(snapshot)
    for row in shifted["samples"]:row["velocity_um_s"]+=1000
    other=assess(shifted,POLICY,"2026-12-13T12:30:30Z")
    print(f'shifted_total_RMS: {other["total_rms_mm_s"]} shifted_AC_RMS: {other["ac_rms_mm_s"]}')
    constant=deepcopy(snapshot)
    for row in constant["samples"]:row["velocity_um_s"]=1000
    flat=assess(constant,POLICY,"2026-12-13T12:30:30Z")
    print(f'constant_total_RMS: {flat["total_rms_mm_s"]} constant_AC_RMS: {flat["ac_rms_mm_s"]} fault_diagnosed: {flat["fault_diagnosed"]}')

if __name__=="__main__":
    main()
