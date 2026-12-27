"""Manual finite-scenario classroom; no model, services or purchase calls."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "spare-order-quantity-review"))
from agent import POLICY, assess, load_snapshot

def main():
    snapshot = load_snapshot()
    result = assess(snapshot, POLICY, "2026-12-11T12:30:30Z")
    for row in result["candidates"]:
        print(f'order {row["order_qty"]}: expected_cost {row["cost_display"]}')
    selected = result["selected"]
    print(f'selected: {selected["order_qty"]} stockout_bp: {selected["stockout_probability_bp"]} worst_shortage: {selected["worst_shortage_qty"]}')
    value = selected["expected_shortage_qty"]
    print(f'expected_shortage: {value["numerator"]}/{value["denominator"]}')
    bad = deepcopy(snapshot)
    bad["scenarios"][0]["probability_bp"] = 2499
    try:
        assess(bad, POLICY, "2026-12-11T12:30:30Z")
    except ValueError as error:
        print("invalid_weights: rejected", error)

if __name__ == "__main__":
    main()
