"""Nine domain test groups; source only, not execution evidence."""
import copy
import json
import unittest
from agent import POLICY, DECLARATIONS, compute_turnover, execute, load_snapshot, unique_object

AS_OF = "2027-01-02T12:00:30Z"


class DomainTests(unittest.TestCase):
    def report(self, **changes):
        snapshot = load_snapshot()
        snapshot.update(changes)
        return compute_turnover(snapshot, copy.deepcopy(POLICY), AS_OF)

    def test_exact_example(self):
        report = self.report()
        self.assertEqual(report["nominal_turnover_minutes"], {"minimum":"90/11", "nominal":"10", "maximum":"110/9"})
        self.assertEqual(report["volume_l"], {"minimum":"900", "nominal":"1000", "maximum":"1100"})
        self.assertEqual(report["flow_l_min"], {"minimum":"90", "nominal":"100", "maximum":"110"})
        self.assertEqual(report["time_budget_status"], "crosses_budget")
        self.assertEqual(report["raw_inputs"]["as_of"], AS_OF)
        self.assertTrue(report["warnings"])
        for key in ("actions_executed", "vessel_controlled", "flow_updated"):
            self.assertIs(report[key], False)

    def test_zero_error(self):
        report = self.report(volume_absolute_error_l=0, flow_absolute_error_l_min=0)
        self.assertEqual(report["nominal_turnover_minutes"], dict.fromkeys(("minimum","nominal","maximum"),"10"))
        self.assertEqual(report["time_budget_status"], "within_budget")

    def test_flow_inverse_direction(self):
        report = self.report(volume_absolute_error_l=0)
        self.assertEqual(report["nominal_turnover_minutes"], {"minimum":"100/11", "nominal":"10", "maximum":"100/9"})
        doubled = self.report(volume_absolute_error_l=0, flow_l_min=200, flow_absolute_error_l_min=20)
        self.assertEqual(doubled["nominal_turnover_minutes"], {"minimum":"50/11", "nominal":"5", "maximum":"50/9"})
        self.assertEqual(self.report(flow_absolute_error_l_min=0)["nominal_turnover_minutes"], {"minimum":"9", "nominal":"10", "maximum":"11"})

    def test_budget_boundaries(self):
        for volume,status in ((1199,"within_budget"),(1200,"within_budget"),(1201,"exceeds_budget")):
            self.assertEqual(self.report(volume_l=volume,volume_absolute_error_l=0,flow_absolute_error_l_min=0)["time_budget_status"],status)
        self.assertEqual(self.report(volume_l=1300,volume_absolute_error_l=100,flow_absolute_error_l_min=0)["time_budget_status"],"crosses_budget")
        self.assertEqual(self.report(volume_l=1100,volume_absolute_error_l=100,flow_absolute_error_l_min=0)["time_budget_status"],"within_budget")

    def test_strict_bounds_and_positive_intervals(self):
        fields = {"volume_l":(1,1000000),"volume_absolute_error_l":(0,10000),"flow_l_min":(1,100000),"flow_absolute_error_l_min":(0,1000)}
        for field,(low,high) in fields.items():
            for invalid in (True,False,1.0,"1",None,low-1,high+1):
                with self.subTest(field=field,value=invalid), self.assertRaises((ValueError,TypeError)):
                    self.report(**{field:invalid})
            # Each endpoint has a valid accompanying interval, including maximal errors.
            for valid in (low,high):
                changes = {"volume_l":20000,"volume_absolute_error_l":0,"flow_l_min":2000,"flow_absolute_error_l_min":0,field:valid}
                self.report(**changes)
        for changes in ({"volume_l":100,"volume_absolute_error_l":100},{"volume_l":999999,"volume_absolute_error_l":2},{"flow_l_min":10,"flow_absolute_error_l_min":10},{"flow_l_min":99999,"flow_absolute_error_l_min":2}):
            with self.assertRaises(ValueError):
                self.report(**changes)
        self.report(volume_l=10001,volume_absolute_error_l=10000,flow_l_min=1001,flow_absolute_error_l_min=1000)
        self.report(volume_l=990000,volume_absolute_error_l=10000,flow_l_min=99000,flow_absolute_error_l_min=1000)

    def test_declarations_and_units(self):
        for field in DECLARATIONS:
            for value in (False,1,"true",None):
                with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                    self.report(**{field:value})
        for units in ({},{"volume":"L","flow":"L/s","time":"min"},{"volume":"L","flow":"L/min","time":"min","extra":"x"}):
            with self.assertRaises(ValueError):
                self.report(units=units)

    def test_identity(self):
        for field in ("source","vessel_id","review_id"):
            with self.assertRaises(ValueError):
                self.report(**{field:"OTHER"})
            policy = copy.deepcopy(POLICY)
            policy[field] = "OTHER"
            with self.assertRaises(ValueError):
                compute_turnover(load_snapshot(),policy,AS_OF)
        for field in ("max_age_seconds","nominal_time_budget_minutes"):
            for invalid in (True,1.0,"12",None,0,61):
                policy = copy.deepcopy(POLICY)
                policy[field] = invalid
                with self.assertRaises((ValueError,TypeError)):
                    compute_turnover(load_snapshot(),policy,AS_OF)

    def test_freshness_microseconds(self):
        snapshot = load_snapshot()
        for as_of in ("2027-01-02T12:00:00Z","2027-01-02T12:01:00Z","2027-01-02T07:01:00-05:00"):
            compute_turnover(snapshot,POLICY,as_of)
        for as_of in ("2027-01-02T12:01:00.000001Z","2027-01-02T11:59:59.999999Z","2027-01-02T12:00:30","2027-01-02T12:00:30.0000001Z"):
            with self.assertRaises(ValueError):
                compute_turnover(snapshot,POLICY,as_of)
        for item in ("snapshot","policy"):
            current,policy = copy.deepcopy(snapshot),copy.deepcopy(POLICY)
            (current if item=="snapshot" else policy)["issued_at"]="2027-01-02T12:00:30.000001Z"
            with self.assertRaises(ValueError):
                compute_turnover(current,policy,AS_OF)

    def test_json_and_tool_scope(self):
        with self.assertRaises(ValueError):
            json.loads('{"outer":{"x":1,"x":2}}',object_pairs_hook=unique_object)
        for name,args,review in (("control_vessel",{"review_id":"TURNOVER-DEMO-A"},"TURNOVER-DEMO-A"),("lookup_inventory",{},"TURNOVER-DEMO-A"),("lookup_inventory",{"review_id":"TURNOVER-DEMO-A","extra":1},"TURNOVER-DEMO-A"),("lookup_inventory",{"review_id":"OTHER"},"OTHER")):
            with self.assertRaises(ValueError):
                execute(name,args,review,AS_OF,load_snapshot())
        for name in ("lookup_policy","lookup_inventory","compute_turnover"):
            result = execute(name,{"review_id":"TURNOVER-DEMO-A"},"TURNOVER-DEMO-A",AS_OF,load_snapshot())
            self.assertIsInstance(result,list)
            self.assertIsInstance(result[0],dict)


if __name__ == "__main__":
    unittest.main()
