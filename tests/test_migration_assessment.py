import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from migration_assessment import evaluate
class MigrationScenarioTest(unittest.TestCase):
    def case(self,**changes):
        d={"product":"BigPanda","legacy_monthly":20000,"target_monthly":11000,"migration_one_time":35000,"dual_run_months":2}
        d.update(changes); return d
    def test_scenario(self):
        r=evaluate(self.case())
        self.assertEqual(r["steady_state_monthly_savings"],9000)
        self.assertEqual(r["first_year_net_savings"],33000)
        self.assertEqual(r["break_even_months_from_start"],8.33)
    def test_no_savings(self):
        self.assertIsNone(evaluate(self.case(target_monthly=25000))["break_even_months_from_start"])
    def test_invalid_costs(self):
        for v in (-1,float("nan"),True):
            with self.assertRaises(ValueError): evaluate(self.case(target_monthly=v))
    def test_overlap_bound(self):
        with self.assertRaises(ValueError): evaluate(self.case(dual_run_months=13))
    def test_coverage(self):
        for p in ("BigPanda","Tripwire","Dynatrace","Splunk"):
            r=evaluate(self.case(product=p)); self.assertEqual(len(r["validation_checks"]),4); self.assertTrue(r["gap"])
if __name__=="__main__": unittest.main()
