"""Manual classroom: exact variance; no model, API or equipment calls."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "gauge-repeatability-review"))
from agent import POLICY, assess, load_snapshot

def main():
    snapshot = load_snapshot()
    result = assess(snapshot, POLICY, "2026-12-10T12:30:30Z")
    variance = result["sample_variance_um2"]
    print(f'count: {result["sample_count"]} mean_um: {result["mean_um"]}')
    print(f'range_um: {result["range_um"]} variance_um2: {variance["numerator"]}/{variance["denominator"]} sd_um: {result["sample_sd_um"]}')
    print("screen:", result["screen"])
    shifted = deepcopy(snapshot)
    for row in shifted["readings"]:
        row["value_um"] += 900000000
    other = assess(shifted, POLICY, "2026-12-10T12:30:30Z")
    print("shift_preserves_variance:", other["sample_variance_um2"] == variance)
    constant = deepcopy(snapshot)
    for row in constant["readings"]:
        row["value_um"] = 10000
    zero = assess(constant, POLICY, "2026-12-10T12:30:30Z")
    print(f'constant_sd_um: {zero["sample_sd_um"]} zero_observed_spread: {zero["zero_observed_spread"]}')

if __name__ == "__main__":
    main()
