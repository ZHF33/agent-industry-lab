"""Nine domain test groups; source only, not executed in this delivery."""
import copy
import json
import unittest
from agent import POLICY, assess, execute, load_snapshot, unique_object

AS_OF = "2026-12-31T12:00:30Z"


class DomainTests(unittest.TestCase):
    def evaluate(self, snapshot=None, policy=None, as_of=AS_OF):
        return assess(load_snapshot() if snapshot is None else snapshot,
                      copy.deepcopy(POLICY) if policy is None else policy, as_of)

    def test_demo_four_compatible(self):
        report = self.evaluate()
        self.assertEqual(report["status"], "ambiguous_candidates")
        self.assertIsNone(report["selected_frequency_hz"])
        self.assertEqual([x["remainder_hz"] for x in report["candidates"]], [100, 900, 100, 900])
        self.assertEqual([x["folded_frequency_hz"] for x in report["candidates"]], [100] * 4)
        self.assertEqual(report["compatible_candidate_ids"], ["F1", "F2", "F3", "F4"])
        for key in ("sampling_updated", "equipment_controlled", "actions_executed"):
            self.assertIs(report[key], False)

    def test_single_and_no_match(self):
        s = load_snapshot()
        s["candidates"] = [{"id": "only", "frequency_hz": 900}]
        r = self.evaluate(s)
        self.assertEqual(r["status"], "single_within_declared_candidates")
        self.assertEqual(r["selected_frequency_hz"], 900)
        s["candidates"][0]["frequency_hz"] = 200
        r = self.evaluate(s)
        self.assertEqual(r["status"], "no_compatible_candidates")
        self.assertIsNone(r["selected_frequency_hz"])

    def test_dc_and_nyquist(self):
        for frequency in (0, 500):
            s = load_snapshot()
            s.update(observed_frequency_hz=frequency, absolute_error_hz=0,
                     candidates=[{"id": "endpoint", "frequency_hz": frequency}])
            r = self.evaluate(s)
            self.assertEqual(r["selected_frequency_hz"], frequency)
            self.assertIs(r["candidates"][0]["at_dc_or_nyquist"], True)
            self.assertIn("degeneracy", r["warnings"][1])

    def test_observation_bounds_and_odd_fs(self):
        for center, error, fs in [(0, 1, 1000), (500, 1, 1000), (500, 0, 999)]:
            s = load_snapshot()
            s.update(observed_frequency_hz=center, absolute_error_hz=error, sampling_rate_hz=fs)
            with self.assertRaises(ValueError): self.evaluate(s)
        s = load_snapshot()
        s.update(observed_frequency_hz=499, absolute_error_hz=0, sampling_rate_hz=999,
                 candidates=[{"id": "odd", "frequency_hz": 500}])
        self.assertEqual(self.evaluate(s)["selected_frequency_hz"], 500)
        s.update(observed_frequency_hz=100, absolute_error_hz=1, sampling_rate_hz=1000,
                 candidates=[{"id": "lower", "frequency_hz": 99}, {"id": "upper", "frequency_hz": 101}])
        self.assertEqual(len(self.evaluate(s)["compatible_candidate_ids"]), 2)

    def test_strict_integer_ranges(self):
        for key, bad in [("sampling_rate_hz", [True, 0, 100001, 1000.0]),
                         ("observed_frequency_hz", [False, -1, 50001, 100.0]),
                         ("absolute_error_hz", [True, -1, 11, 1.0])]:
            for value in bad:
                s = load_snapshot(); s[key] = value
                with self.assertRaises(ValueError): self.evaluate(s)
        for value in [True, -1, 1000001, 100.0]:
            s = load_snapshot(); s["candidates"][0]["frequency_hz"] = value
            with self.assertRaises(ValueError): self.evaluate(s)
        for fs, frequency in [(1, 1000000), (100000, 0)]:
            s = load_snapshot(); s.update(sampling_rate_hz=fs, observed_frequency_hz=0, absolute_error_hz=0,
                                         candidates=[{"id": "bound", "frequency_hz": frequency}])
            self.assertEqual(self.evaluate(s)["selected_frequency_hz"], frequency)

    def test_candidate_shape_count_uniqueness(self):
        invalid = [[], [{"id": str(i), "frequency_hz": i} for i in range(9)],
                   [{"id": "same", "frequency_hz": 1}, {"id": "same", "frequency_hz": 2}],
                   [{"id": "a", "frequency_hz": 1}, {"id": "b", "frequency_hz": 1}],
                   [{"id": " ", "frequency_hz": 1}], [{"id": "a", "frequency_hz": 1, "extra": 1}]]
        for candidates in invalid:
            s = load_snapshot(); s["candidates"] = candidates
            with self.assertRaises(ValueError): self.evaluate(s)
        s = load_snapshot(); s["candidates"] = [{"id": str(i), "frequency_hz": i} for i in range(8)]
        self.assertEqual(len(self.evaluate(s)["candidates"]), 8)

    def test_declarations_units_and_identity(self):
        keys = ["uniform_sampling", "clock_confirmed", "no_resampling", "real_sinusoid_declared", "declared_complete"]
        for key in keys:
            for value in [False, 1, "true"]:
                s = load_snapshot(); s[key] = value
                with self.assertRaises(ValueError): self.evaluate(s)
        for key, value in [("frequency_unit", "kHz"), ("acquisition_id", "DAQ-02"), ("review_id", "other")]:
            s = load_snapshot(); s[key] = value
            with self.assertRaises(ValueError): self.evaluate(s)
        policy = copy.deepcopy(POLICY); policy["acquisition_id"] = "DAQ-02"
        with self.assertRaises(ValueError): self.evaluate(policy=policy)

    def test_freshness_exact_microseconds(self):
        self.evaluate(as_of="2026-12-31T12:01:00Z")
        self.evaluate(as_of="2026-12-31T13:01:00+01:00")
        for timestamp in ["2026-12-31T12:01:00.000001Z", "2026-12-31T11:59:59.999999Z",
                          "2026-12-31T12:00:30", "2026-12-31T12:00:30.0000001Z"]:
            with self.assertRaises(ValueError): self.evaluate(as_of=timestamp)
        s = load_snapshot(); s["issued_at"] = "2026-12-31T12:00:30.000001Z"
        with self.assertRaises(ValueError): self.evaluate(s)
        policy = copy.deepcopy(POLICY); policy["issued_at"] = "2026-12-31T12:00:30.000001Z"
        with self.assertRaises(ValueError): self.evaluate(policy=policy)

    def test_duplicate_json_and_tool_scope(self):
        for raw in ['{"x":1,"x":2}', '{"outer":{"x":1,"x":2}}']:
            with self.assertRaises(ValueError): json.loads(raw, object_pairs_hook=unique_object)
        for name, arguments in [("control", {"review_id": "ALIAS-DEMO-A"}),
                                ("compute_aliases", {"review_id": "other"}),
                                ("compute_aliases", {"review_id": "ALIAS-DEMO-A", "extra": True})]:
            with self.assertRaises(ValueError): execute(name, arguments, "ALIAS-DEMO-A", AS_OF, load_snapshot())


if __name__ == "__main__":
    unittest.main()
