"""Read-only classroom lab: bounded subset search on the synthetic cut contract."""
import sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2] / "examples" / "single-bar-cut-review"
sys.path.insert(0, str(CASE))
from agent import POLICY, assess, load_snapshot

def main():
    result = assess(load_snapshot(), POLICY, "2026-11-26T12:30:30Z")
    print("selected:", ",".join(row["piece_id"] for row in result["selected"]))
    print(f'delivered={result["delivered_mm"]} kerf={result["kerf_loss_mm"]} remainder={result["remainder_mm"]}')
    print(f'checked={result["candidates_checked"]} feasible={result["feasible_candidates"]}')
    snapshot = load_snapshot()
    snapshot["requests"] = [{"piece_id":str(i),"length_mm":10} for i in range(11)]
    try:
        assess(snapshot, POLICY, "2026-11-26T12:30:30Z")
    except ValueError:
        print("eleven_requests: rejected")

if __name__ == "__main__":
    main()
