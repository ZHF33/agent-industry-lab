"""Synthetic domain expectations; not model or hardware tests."""
import copy
import json
import unittest
from agent import assess, load_snapshot, POLICY, execute, unique_object

AS_OF = "2026-12-27T12:00:30Z"


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = load_snapshot()
        self.policy = copy.deepcopy(POLICY)

    def run_case(self):
        return assess(self.snapshot, self.policy, AS_OF)

    def test_compound_trace(self):
        r = self.run_case()
        self.assertEqual(r["output_over_input_ratio"], {"numerator": 1, "denominator": 9})
        self.assertEqual(r["stages"][0]["output_rpm"], {"numerator": -300, "denominator": 1})
        self.assertEqual(r["output_rpm"], {"numerator": 100, "denominator": 1})
        self.assertEqual(r["status"], "within_demo_band")
        self.assertFalse(r["drive_updated"])
        self.assertFalse(r["hardware_certified"])

    def test_zero_and_reverse(self):
        for value, output, direction in [(0, 0, "stopped"), (-900, -100, "negative")]:
            self.snapshot["input_speed_rpm"] = value
            r = self.run_case()
            self.assertEqual(r["output_rpm"], {"numerator": output, "denominator": 1})
            self.assertEqual(r["output_direction"], direction)
            self.assertEqual(r["status"], "below_demo_band")
            self.assertEqual(r["output_over_input_ratio"], {"numerator": 1, "denominator": 9})

    def test_single_mesh_and_exact_fraction(self):
        self.snapshot["stages"] = self.snapshot["stages"][:1]
        self.snapshot["gears"] = self.snapshot["gears"][:2]
        self.snapshot["input_speed_rpm"] = 1
        self.policy["output_shaft"] = "B"
        r = self.run_case()
        self.assertEqual(r["output_rpm"], {"numerator": -1, "denominator": 3})

    def test_closed_signed_band(self):
        for value, status in [(810, "within_demo_band"), (990, "within_demo_band"),
                              (801, "below_demo_band"), (999, "above_demo_band")]:
            self.snapshot["input_speed_rpm"] = value
            self.assertEqual(self.run_case()["status"], status)

    def test_disconnected_order_cycle_and_terminal(self):
        original = copy.deepcopy(self.snapshot)
        for mutation in ("reverse", "cycle", "terminal"):
            self.snapshot = copy.deepcopy(original)
            if mutation == "reverse":
                self.snapshot["stages"].reverse()
            elif mutation == "cycle":
                self.snapshot["gears"][3]["shaft"] = "A"
            else:
                self.policy["output_shaft"] = "D"
            with self.assertRaises(ValueError):
                self.run_case()

    def test_identity_and_coverage(self):
        original = copy.deepcopy(self.snapshot)
        for mutation in ("duplicate", "unused", "unknown"):
            self.snapshot = copy.deepcopy(original)
            if mutation == "duplicate":
                self.snapshot["gears"][3]["id"] = "G1"
            elif mutation == "unused":
                self.snapshot["gears"].append({"id": "G5", "shaft": "D", "teeth": 30, "module_um": 2000})
            else:
                self.snapshot["stages"][0]["driver"] = "MISSING"
            with self.assertRaises((ValueError, KeyError)):
                self.run_case()

    def test_contract_and_module(self):
        original = copy.deepcopy(self.snapshot)
        for mutation in ("boolean", "module", "mesh", "declaration", "view"):
            self.snapshot = copy.deepcopy(original)
            if mutation == "boolean":
                self.snapshot["gears"][0]["teeth"] = True
            elif mutation == "module":
                self.snapshot["gears"][0]["module_um"] = 4000
            elif mutation == "mesh":
                self.snapshot["stages"][0]["mesh"] = "internal"
            elif mutation == "declaration":
                self.snapshot["rigid_same_shaft"] = 1
            else:
                self.snapshot["direction_convention"] = "mixed_view"
            with self.assertRaises(ValueError):
                self.run_case()

    def test_freshness_inclusive(self):
        assess(self.snapshot, self.policy, "2026-12-27T12:05:00Z")
        for stamp in ("2026-12-27T12:05:00.000001Z", "2026-12-27T11:59:59Z"):
            with self.assertRaises(ValueError):
                assess(self.snapshot, self.policy, stamp)

    def test_budget_and_band(self):
        for value in ([], self.snapshot["stages"] * 3):
            self.snapshot["stages"] = value
            with self.assertRaises(ValueError):
                self.run_case()
        self.snapshot = load_snapshot()
        self.policy["output_min_rpm"] = 111
        with self.assertRaises(ValueError):
            self.run_case()

    def test_tool_scope_and_duplicate_json(self):
        with self.assertRaises(ValueError):
            execute("compute_speeds", {"review_id": "OTHER"}, "GEAR-DEMO-A", AS_OF, self.snapshot)
        with self.assertRaises(ValueError):
            json.loads('{"teeth":20,"teeth":60}', object_pairs_hook=unique_object)


if __name__ == "__main__":
    unittest.main()
