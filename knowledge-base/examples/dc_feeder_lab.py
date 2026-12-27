from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"examples"/"dc-feeder-drop-review"))
from agent import POLICY,assess,load_snapshot

def main():
    r=assess(load_snapshot(),POLICY,"2026-12-19T12:00:30Z")
    for key in ("loop_resistance_uohm","drop_mv","predicted_load_mv","line_loss_mw"):
        print(key,r[key])
if __name__=="__main__":main()
