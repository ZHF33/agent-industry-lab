"""Manual fit classroom, no model or coefficient writeback."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"sensor-linear-fit-review"))
from agent import POLICY,assess,load_snapshot
def main():
    r=assess(load_snapshot(),POLICY,"2026-12-16T12:30:30Z")
    for key in ["slope","intercept_um","sum_squared_residual_um2"]:
        v=r[key];print(key+":",str(v["numerator"])+"/"+str(v["denominator"]))
    print("screen:",r["screen"])
if __name__=="__main__":main()
