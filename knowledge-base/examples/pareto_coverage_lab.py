"""Manual cumulative coverage experiment; synthetic counts, no services."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "defect-pareto-review"))
from agent import POLICY, assess, load_snapshot

def describe(label, report):
    share = report["selected_share"]
    value = "undefined" if share is None else f'{share["numerator"]}/{share["denominator"]}'
    print(f'{label}: selected={",".join(report["selected_category_ids"]) or "none"} share={value}')

def main():
    snapshot = load_snapshot()
    describe("base", assess(snapshot, POLICY, "2026-12-07T12:30:30Z"))
    tied = deepcopy(snapshot)
    for row, count in zip(tied["counts"], [60,10,10,10,10]):
        row["count"] = count
    describe("ties", assess(tied, POLICY, "2026-12-07T12:30:30Z"))
    zero = deepcopy(snapshot)
    zero["rejected_units"] = 0
    for row in zero["counts"]: row["count"] = 0
    describe("zero", assess(zero, POLICY, "2026-12-07T12:30:30Z"))

if __name__ == "__main__":
    main()
