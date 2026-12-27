from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"thermal-growth-review"))
from agent import POLICY,assess,load_snapshot
def main():
    s=load_snapshot()
    for temperature in [80000,0]:
        s["target_temperature_mc"]=temperature
        r=assess(s,POLICY,"2026-12-17T12:30:30Z")
        g=r["growth_um"];gap=r["remaining_gap_um"]
        print(temperature,g["numerator"],gap["numerator"],r["screen"])
if __name__=="__main__":main()
