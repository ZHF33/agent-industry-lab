"""Read-only lab: reuse the synthetic pressure replay without a model."""
import sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2] / "examples" / "pressure-hysteresis-review"
sys.path.insert(0, str(CASE))
from agent import POLICY, assess, load_snapshot, next_state

def main():
    result = assess(load_snapshot(), POLICY, "2026-11-24T12:33:25Z")
    print("states:", ",".join(row["state"] for row in result["trace"]))
    print(f'entries={result["low_entries"]} recoveries={result["low_to_normal_recoveries"]} gaps={result["gap_resets"]}')
    stale = assess(load_snapshot(), POLICY, "2026-11-24T13:00:00Z")
    print("late_review:", stale["state_at_review"])
    print("same_value:", next_state("normal",625,600,650), next_state("low",625,600,650))

if __name__ == "__main__":
    main()
