# SPDX-License-Identifier: MIT
"""Manual synthetic moisture lab. No model, network, heater or release calls.

Created for static review; this delivery does not execute the lab.
"""
import importlib.util
from copy import deepcopy
from fractions import Fraction
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "examples" / "moisture-basis-review" / "agent.py"
AS_OF = "2026-12-30T12:00:30Z"


def exact(value):
    """Decode the domain's explicit numerator/denominator representation."""
    return Fraction(value["numerator"], value["denominator"])


def show_interval(value):
    if value is None:
        return None
    return str(exact(value["minimum"])), str(exact(value["maximum"]))


def main():
    # Reading the domain by source path supports its hyphenated directory name.
    spec = importlib.util.spec_from_file_location("moisture_domain", SOURCE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load domain source: {SOURCE}")
    domain = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(domain)

    # A paper calculation, separate from report decoding, explains each step.
    mass_g = 100000
    w = Fraction(200, 1000)
    target = Fraction(100, 1000)
    dry_solids = mass_g * (1 - w)
    print("paper nominal dry basis:", w / (1 - w))
    print("paper nominal dry solids g:", dry_solids)
    print("paper nominal removal g:", mass_g * (w - target) / (1 - target))

    snapshot = domain.load_snapshot()
    result = domain.assess(snapshot, domain.POLICY, as_of=AS_OF)
    print("report nominal dry basis:", exact(result["nominal"]["dry_basis_ratio"]))
    print("report dry basis interval:", show_interval(result["dry_basis_ratio"]))
    print("report dry solids g:", show_interval(result["dry_solids_g"]))
    print("report final total g:", show_interval(result["final_total_g"]))
    print("report drying removal g:", show_interval(result["drying_removal_interval_g"]))
    print("report target relation:", result["target_relation"])

    # Counterexample: the target is wetter than the whole initial interval.
    below_target = deepcopy(snapshot)
    below_target.update(wet_basis_permille=50, absolute_error_permille=10)
    addition = domain.assess(below_target, domain.POLICY, as_of=AS_OF)
    print("below-target drying removal g:", show_interval(addition["drying_removal_interval_g"]))
    print("below-target signed projection g:", show_interval(addition["signed_removal_projection_g"]))
    print("below-target relation:", addition["target_relation"])


if __name__ == "__main__":
    main()
