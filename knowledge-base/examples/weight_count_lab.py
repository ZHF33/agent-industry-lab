from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"count-by-weight-review"))
from agent import POLICY,assess,load_snapshot

def main():
    s=load_snapshot()
    r=assess(s,POLICY,"2026-12-21T12:00:30Z")
    print("baseline:",r["count_bounds"],r["selected_count"])
    s["gross_error_mg"]=100
    tight={**POLICY,"source":"weigh-policy-tight-classroom","piece_min_mg":999,"piece_max_mg":1001}
    r=assess(s,tight,"2026-12-21T12:00:30Z")
    print("tight:",r["count_bounds"],r["selected_count"])
if __name__=="__main__":main()
