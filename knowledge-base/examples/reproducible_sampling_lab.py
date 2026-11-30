"""Read-only classroom lab; reuse the published synthetic sampling case."""
import copy
import sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2] / "examples" / "inspection-sample-review"
sys.path.insert(0, str(CASE))
from agent import POLICY, assess, load_snapshot

def main():
    snapshot = load_snapshot()
    result = assess(snapshot, POLICY, "2026-11-23T13:00:00Z")
    for row in result["strata"]:
        print(f'{row["stratum"]}: requested={row["requested"]} selected={len(row["selected"])} shortage={row["shortage"]}')
    reverse = copy.deepcopy(snapshot)
    reverse["units"].reverse()
    print("same_after_reorder:", result == assess(reverse, POLICY, "2026-11-23T13:00:00Z"))
    duplicate = copy.deepcopy(snapshot)
    duplicate["units"].append(dict(snapshot["units"][0]))
    try:
        assess(duplicate, POLICY, "2026-11-23T13:00:00Z")
    except ValueError:
        print("duplicate_rejected: True")

if __name__ == "__main__":
    main()
