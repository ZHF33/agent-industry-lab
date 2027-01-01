"""Domain test source only; no execution evidence supplied."""
import copy
import json
import unittest
from agent import POLICY, DECLARATIONS, execute, load_snapshot, project_affinity, unique_object

AS_OF = "2027-01-01T12:00:30Z"


class DomainTests(unittest.TestCase):
    def report(self, **changes):
        snapshot = load_snapshot()
        snapshot.update(changes)
        return project_affinity(snapshot, copy.deepcopy(POLICY), AS_OF)

    def test_exact_example(self):
        report = self.report()
        self.assertEqual(report["ratio"], {"minimum":"9/20", "nominal":"1/2", "maximum":"11/20"})
        self.assertEqual(report["flow_l_min"], {"minimum":"45", "nominal":"50", "maximum":"55"})
        self.assertEqual(report["head_m"], {"minimum":"81/10", "nominal":"10", "maximum":"121/10"})
        self.assertEqual(report["shaft_power_w"], {"minimum":"3645/4", "nominal":"1250", "maximum":"6655/4"})
        self.assertEqual(report["power_budget_status"], "crosses_budget")
        self.assertEqual(report["raw_inputs"]["as_of"], AS_OF)
        self.assertTrue(report["warnings"])
        for key in ("actions_executed", "pump_controlled", "speed_updated"):
            self.assertIs(report[key], False)

    def test_single_point_identity(self):
        report = self.report(target_speed_rpm=2000, target_speed_absolute_error_rpm=0)
        for field, value in (("ratio","1"),("flow_l_min","100"),("head_m","40"),("shaft_power_w","10000")):
            self.assertEqual(report[field], dict.fromkeys(("minimum","nominal","maximum"),value))

    def test_linear_square_cube(self):
        report = self.report(target_speed_rpm=4000, target_speed_absolute_error_rpm=0)
        for field, value in (("ratio","2"),("flow_l_min","200"),("head_m","160"),("shaft_power_w","80000")):
            self.assertEqual(report[field]["nominal"], value)

    def test_budget_boundaries(self):
        for power, status in ((1499,"within_budget"),(1500,"within_budget"),(1501,"exceeds_budget")):
            self.assertEqual(self.report(target_speed_rpm=2000,target_speed_absolute_error_rpm=0,reference_shaft_power_w=power)["power_budget_status"], status)
        # lower equals limit and upper exceeds it -> crosses; upper equals limit -> within.
        self.assertEqual(self.report(reference_speed_rpm=1000,target_speed_rpm=1100,target_speed_absolute_error_rpm=100,reference_shaft_power_w=1500)["power_budget_status"], "crosses_budget")
        self.assertEqual(self.report(reference_speed_rpm=1000,target_speed_rpm=900,target_speed_absolute_error_rpm=100,reference_shaft_power_w=1500)["power_budget_status"], "within_budget")

    def test_strict_bounds_and_speed_interval(self):
        fields = {"reference_speed_rpm":(1,100000),"target_speed_rpm":(1,100000),
                  "target_speed_absolute_error_rpm":(0,1000),"reference_flow_l_min":(1,100000),
                  "reference_head_m":(1,10000),"reference_shaft_power_w":(1,10000000)}
        for field, (low, high) in fields.items():
            for invalid in (True, False, 1.0, "1", None, low-1, high+1):
                with self.subTest(field=field, value=invalid), self.assertRaises((ValueError,TypeError)):
                    self.report(**{field:invalid})
            for valid in (low,high):
                self.report(**{"target_speed_rpm":2000, "target_speed_absolute_error_rpm":0, field:valid})
        for center,error in ((100,100),(99999,2)):
            with self.assertRaises(ValueError):
                self.report(target_speed_rpm=center,target_speed_absolute_error_rpm=error)
        self.report(target_speed_rpm=1001,target_speed_absolute_error_rpm=1000)
        self.report(target_speed_rpm=99000,target_speed_absolute_error_rpm=1000)

    def test_declarations_and_units(self):
        for field in DECLARATIONS + ("reference_values_exact",):
            for value in (False,1,"true",None):
                with self.subTest(field=field,value=value), self.assertRaises(ValueError):
                    self.report(**{field:value})
        for units in ({},{"speed":"Hz"},{"speed":"rpm","flow":"m3/h","head":"m","shaft_power":"W"}):
            with self.assertRaises(ValueError):
                self.report(units=units)

    def test_identity(self):
        for field in ("pump_id","review_id"):
            with self.assertRaises(ValueError):
                self.report(**{field:"OTHER"})
        for field in ("pump_id","review_id"):
            policy = copy.deepcopy(POLICY)
            policy[field] = "OTHER"
            with self.assertRaises(ValueError):
                project_affinity(load_snapshot(), policy, AS_OF)

    def test_freshness_microseconds(self):
        snapshot = load_snapshot()
        for as_of in ("2027-01-01T12:01:00Z","2027-01-01T07:01:00-05:00"):
            project_affinity(snapshot,POLICY,as_of)
        for as_of in ("2027-01-01T12:01:00.000001Z","2027-01-01T11:59:59.999999Z","2027-01-01T12:00:30","2027-01-01T12:00:30.0000001Z"):
            with self.assertRaises(ValueError):
                project_affinity(snapshot,POLICY,as_of)
        for item in ("snapshot","policy"):
            current,policy = copy.deepcopy(snapshot),copy.deepcopy(POLICY)
            (current if item=="snapshot" else policy)["issued_at"]="2027-01-01T12:00:30.000001Z"
            with self.assertRaises(ValueError):
                project_affinity(current,policy,AS_OF)

    def test_json_and_tool_scope(self):
        with self.assertRaises(ValueError):
            json.loads('{"outer":{"x":1,"x":2}}',object_pairs_hook=unique_object)
        for name,args,review in (("control_pump",{"review_id":"AFFINITY-DEMO-A"},"AFFINITY-DEMO-A"),
                                 ("lookup_pump",{},"AFFINITY-DEMO-A"),
                                 ("lookup_pump",{"review_id":"AFFINITY-DEMO-A","extra":1},"AFFINITY-DEMO-A"),
                                 ("lookup_pump",{"review_id":"OTHER"},"OTHER")):
            with self.assertRaises(ValueError):
                execute(name,args,review,AS_OF,load_snapshot())
        for name in ("lookup_policy","lookup_pump","project_affinity"):
            self.assertIsInstance(execute(name,{"review_id":"AFFINITY-DEMO-A"},"AFFINITY-DEMO-A",AS_OF,load_snapshot()),list)


if __name__ == "__main__":
    unittest.main()
