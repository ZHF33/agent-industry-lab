from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"sensor-lag-review"))
from agent import POLICY,assess,load_snapshot

def main():
    r=assess(load_snapshot(),POLICY,"2026-12-26T12:00:30Z")
    print("selected:",r["selected_lag_steps"],r["selected_lag_ms"])
    print("score:",r["best_r_squared"])
    print("pairs:",r["pair_count"],"boundary:",r["best_at_search_boundary"])
if __name__=="__main__":main()
