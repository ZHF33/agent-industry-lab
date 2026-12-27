from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"load-window-peak-review"))
from agent import POLICY,assess,load_snapshot

def main():
    r=assess(load_snapshot(),POLICY,"2026-12-25T12:00:30Z")
    peak=r["earliest_peak_window"]
    print("window:",peak["start_s"],peak["end_s"])
    print("energy_j:",peak["energy_j"])
    print("average_w:",peak["average_w"])
    print("segment_peak_w:",r["maximum_segment_power_w"])
if __name__=="__main__":main()
