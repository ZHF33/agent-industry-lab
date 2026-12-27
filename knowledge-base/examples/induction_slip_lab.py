from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"induction-slip-review"))
from agent import POLICY,assess,load_snapshot

def main():
    r=assess(load_snapshot(),POLICY,"2026-12-23T12:00:30Z")
    print("nominal:",r["nominal_slip"])
    print("interval:",r["slip_interval"])
    print("screen:",r["screen"])
if __name__=="__main__":main()
