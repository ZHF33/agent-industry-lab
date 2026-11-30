"""Read-only classroom lab; reuse the synthetic one-to-one matching tool."""
import sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2] / "examples" / "operator-qualification-review"
sys.path.insert(0, str(CASE))
from agent import POLICY, assess, load_snapshot

def main():
    result = assess(load_snapshot(), POLICY, "2026-11-25T12:30:30Z")
    for row in result["pairs"]:
        print(f'{row["job_id"]} -> {row["operator_id"]}')
    print("unmatched:", ",".join(result["unmatched_jobs"]))
    print("maximum_count:", result["matched_count"])
    snapshot = load_snapshot()
    snapshot["operators"][2]["available"] = True
    print("with_scan_available:", assess(snapshot, POLICY, "2026-11-25T12:30:30Z")["matched_count"])

if __name__ == "__main__":
    main()
