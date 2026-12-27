"""Manual classroom: reuse the synthetic exact gear-train tool; no model/services."""
import importlib.util
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "examples" / "gear-train-review" / "agent.py"


def main():
    spec = importlib.util.spec_from_file_location("gear_domain", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.assess(module.load_snapshot(), module.POLICY, "2026-12-27T12:00:30Z")
    for stage in result["stages"]:
        value = stage["output_rpm"]
        print(f"stage{stage['stage']} {stage['input_shaft']}->{stage['output_shaft']}: "
              f"{value['numerator']}/{value['denominator']} rpm")
    factor = result["output_over_input_ratio"]
    print(f"output/input: {factor['numerator']}/{factor['denominator']}")
    print("band:", result["status"])


if __name__ == "__main__":
    main()
