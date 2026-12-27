from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"downtime-union-review"))
from agent import POLICY, assess, load_snapshot

def main():
    r=assess(load_snapshot(),POLICY,"2026-12-18T12:10:30Z")
    print("raw_s:",r["raw_clipped_us"]//1000000)
    print("union_s:",r["union_stop_us"]//1000000)
    print("repeated_s:",r["repeated_us"]//1000000)
    print("non_stop:",r["non_stop_fraction"])

if __name__=="__main__":main()
