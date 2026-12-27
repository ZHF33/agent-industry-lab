"""Manual exact OEE experiment; synthetic period, no services or writes."""
from pathlib import Path
from copy import deepcopy
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "oee-loss-review"))
from agent import POLICY, assess, load_snapshot

def show(value):
    return "undefined" if value is None else f'{value["numerator"]}/{value["denominator"]}'

def main():
    snapshot = load_snapshot()
    report = assess(snapshot, POLICY, "2026-12-06T12:30:30Z")
    for name in ["availability", "performance", "quality", "oee_direct"]:
        print(name + ":", show(report["ratios"][name]))
    print("losses_ms:", list(report["times_ms"]["losses"].values()))
    no_output = deepcopy(snapshot)
    no_output.update(total_count=0, good_count=0)
    report = assess(no_output, POLICY, "2026-12-06T12:30:30Z")
    print("no_output: quality=" + show(report["ratios"]["quality"]) + " oee=" + show(report["ratios"]["oee_direct"]))
    invalid = deepcopy(snapshot)
    invalid["total_count"] = 601
    try:
        assess(invalid, POLICY, "2026-12-06T12:30:30Z")
    except ValueError:
        print("over_performance: rejected")
    else:
        raise AssertionError("Expected inconsistent ideal-time basis to be rejected")

if __name__ == "__main__":
    main()
