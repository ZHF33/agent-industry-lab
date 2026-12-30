"""Nine domain test definitions; not executed during source publication."""
import copy
import json
import unittest
from agent import assess, execute, load_snapshot, POLICY, unique_object

AS_OF = "2026-12-30T12:00:30Z"


def q(numerator, denominator=1):
    return {"numerator": numerator, "denominator": denominator}


def bounds(low, high):
    return {"minimum": low, "maximum": high}


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = load_snapshot()
        self.policy = copy.deepcopy(POLICY)

    def result(self):
        return assess(self.snapshot, self.policy, AS_OF)

    def test_wet_twenty_is_dry_twentyfive(self):
        self.assertEqual(self.result()["nominal"]["dry_basis_ratio"], q(1, 4))
        self.assertNotEqual(self.result()["nominal"]["dry_basis_ratio"], q(1, 5))
        self.assertEqual(self.result()["wet_basis_ratio"], bounds(q(19, 100), q(21, 100)))

    def test_nominal_conservation_and_input_provenance(self):
        r = self.result()
        self.assertEqual(r["nominal"], {"dry_solids_g": q(80000), "initial_water_g": q(20000),
                         "dry_basis_ratio": q(1, 4), "final_total_g": q(800000, 9),
                         "final_water_g": q(80000, 9), "signed_removal_projection_g": q(100000, 9)})
        self.assertEqual(r["original_inputs"]["lot"], self.snapshot)
        for key in ("heater_updated", "lot_released", "actions_executed"):
            self.assertIs(r[key], False)

    def test_correlated_endpoint_monotonicity(self):
        r = self.result()
        self.assertEqual(r["dry_solids_g"], bounds(q(79000), q(81000)))
        self.assertEqual(r["initial_water_g"], bounds(q(19000), q(21000)))
        self.assertEqual(r["dry_basis_ratio"], bounds(q(19, 81), q(21, 79)))
        self.assertEqual(r["final_total_g"], bounds(q(790000, 9), q(90000)))
        self.assertEqual(r["final_water_g"], bounds(q(79000, 9), q(9000)))
        self.assertEqual(r["drying_removal_interval_g"], bounds(q(10000), q(110000, 9)))

    def test_exact_target_and_zero_target(self):
        self.snapshot.update(wet_basis_permille=100, absolute_error_permille=0)
        self.assertEqual(self.result()["drying_removal_interval_g"], bounds(q(0), q(0)))
        self.assertEqual(self.result()["target_relation"], "drying_or_at_target")
        self.policy["target_wet_permille"] = 0
        self.assertEqual(self.result()["final_water_g"], bounds(q(0), q(0)))
        self.assertEqual(self.result()["drying_removal_interval_g"], bounds(q(10000), q(10000)))

    def test_addition_and_cross_target_are_not_drying_estimates(self):
        self.snapshot.update(wet_basis_permille=50, absolute_error_permille=0)
        self.assertEqual(self.result()["target_relation"], "target_requires_addition")
        self.assertIsNone(self.result()["drying_removal_interval_g"])
        self.assertEqual(self.result()["signed_removal_projection_g"], bounds(q(-50000, 9), q(-50000, 9)))
        self.snapshot.update(wet_basis_permille=100, absolute_error_permille=10)
        self.assertEqual(self.result()["target_relation"], "mixed_target_relation")
        self.assertIsNone(self.result()["drying_removal_interval_g"])
        self.assertEqual(self.result()["signed_removal_projection_g"], bounds(q(-10000, 9), q(10000, 9)))
        self.snapshot.update(wet_basis_permille=110, absolute_error_permille=10)
        self.assertEqual(self.result()["target_relation"], "drying_or_at_target")

    def test_hundred_percent_singularity_and_bounds(self):
        for center, error in [(1000, 0), (999, 1), (0, 1), (-1, 0), (200, 101)]:
            self.snapshot.update(wet_basis_permille=center, absolute_error_permille=error)
            with self.assertRaises(ValueError):
                self.result()
        self.snapshot.update(wet_basis_permille=999, absolute_error_permille=0)
        self.policy["target_wet_permille"] = 999
        self.assertEqual(self.result()["nominal"]["dry_basis_ratio"], q(999))
        self.policy["target_wet_permille"] = 1000
        with self.assertRaises(ValueError):
            self.result()

    def test_strict_types_declarations_units_and_identity(self):
        baseline = copy.deepcopy(self.snapshot)
        for key, value in [("total_mass_g", True), ("total_mass_g", 0), ("total_mass_g", 1000001),
                           ("total_mass_g", 1.0), ("wet_basis_permille", "200"),
                           ("wet_basis_permille", True), ("absolute_error_permille", False),
                           ("homogeneous", 1), ("dry_solids_conserved", False), ("declared_complete", 1),
                           ("basis", "dry"), ("mass_unit", "kg"), ("lot_id", "OTHER")]:
            self.snapshot = {**baseline, key: value}
            with self.assertRaises(ValueError):
                self.result()
        self.snapshot = baseline
        self.policy["target_wet_permille"] = True
        with self.assertRaises(ValueError):
            self.result()

    def test_microsecond_freshness_future_and_offset(self):
        assess(self.snapshot, self.policy, "2026-12-30T12:01:00Z")
        assess(self.snapshot, self.policy, "2026-12-30T13:00:30+01:00")
        for stamp in ("2026-12-30T12:01:00.000001Z", "2026-12-30T11:59:59Z", "2026-12-30T12:00:30"):
            with self.assertRaises(ValueError):
                assess(self.snapshot, self.policy, stamp)

    def test_tool_scope_and_duplicate_json(self):
        with self.assertRaises(ValueError):
            execute("compute_drying", {"review_id": "OTHER"}, "MOIST-DEMO-A", AS_OF, self.snapshot)
        with self.assertRaises(ValueError):
            json.loads('{"lot":{"basis":"wet","basis":"dry"}}', object_pairs_hook=unique_object)


if __name__ == "__main__":
    unittest.main()
