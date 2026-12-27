"""Manual classroom experiment: drawing-limit intervals, synthetic data only."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "shaft-fit-review"))
from agent import POLICY, assess, load_snapshot, subtract_intervals

def main():
    result = assess(load_snapshot(), POLICY, "2026-12-05T12:30:30Z")
    for row in result["fits"]:
        gap = row["clearance_um"]
        print(f'{row["fit_id"]}: [{gap["lower"]},{gap["upper"]}] um {row["status"]}')
    limits = {"lower": 10, "upper": 20}
    print("box_x_minus_x:", subtract_intervals(limits, limits))
    print("same_scalar_x_minus_x:", 0)

if __name__ == "__main__":
    main()
