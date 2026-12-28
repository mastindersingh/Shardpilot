import copy, json, unittest
from pathlib import Path
from src.rca_demo import investigate
CASE=json.loads((Path(__file__).resolve().parents[1]/"examples/checkout_timeout.json").read_text())
class InvestigationTests(unittest.TestCase):
    def test_complete_evidence(self):
        r=investigate(CASE); self.assertEqual(r["hypothesis"],CASE["labels"]["expected_hypothesis"]);self.assertEqual(r["status"],"supported_likely");self.assertEqual(r["priority"],"P1")
    def test_missing_log_not_guessed(self):
        c=copy.deepcopy(CASE);c["signals"]=[s for s in c["signals"] if s["type"]!="log"]
        r=investigate(c);self.assertEqual(r["status"],"inconclusive");self.assertEqual(r["priority"],"P1")
    def test_no_change_partial(self):
        c=copy.deepcopy(CASE);c["signals"]=[s for s in c["signals"] if s["type"]!="deployment"]
        self.assertEqual(investigate(c)["status"],"partial_evidence")
    def test_stale_change_excluded(self):
        c=copy.deepcopy(CASE);next(s for s in c["signals"] if s["type"]=="deployment")["time"]="2026-12-01T10:00:00Z"
        self.assertEqual(investigate(c)["status"],"partial_evidence")
    def test_no_telemetry(self):
        c=copy.deepcopy(CASE);c["signals"]=[];c["current"]={}
        self.assertEqual(investigate(c)["status"],"inconclusive")
    def test_no_ground_truth_leakage(self):
        c=copy.deepcopy(CASE);c["labels"]={"expected_hypothesis":"wrong"}
        self.assertEqual(investigate(c),investigate(CASE))
if __name__=="__main__": unittest.main()
