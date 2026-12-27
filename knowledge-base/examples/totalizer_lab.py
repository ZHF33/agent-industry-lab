from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"water-totalizer-review"))
from agent import POLICY,assess,load_snapshot

def main():
    s=load_snapshot()
    r=assess(s,POLICY,"2026-12-20T12:00:30Z")
    print("normal:",r["status"],r["total_volume_ml"])
    s["readings"]=[{"at":"2026-12-20T11:59:40Z","count":980},{"at":"2026-12-20T12:00:20Z","count":40}]
    r=assess(s,POLICY,"2026-12-20T12:00:30Z")
    print("long_gap:",r["status"],r["total_volume_ml"],r["intervals"][0]["candidate_count"])
if __name__=="__main__":main()
