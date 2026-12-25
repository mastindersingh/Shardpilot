import sys, unittest, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from shardpilot import analyze,normalize,collect,GIB
class DiagnosticsTests(unittest.TestCase):
    def test_demo(self):
        s=json.loads((Path(__file__).resolve().parents[1]/"examples"/"synthetic.json").read_text())
        f=analyze(s)
        self.assertTrue({"health","unassigned","small_shard_average","disk","heap","cpu","write_rejections"} <= {x["code"] for x in f})
    def test_missing(self):
        f=analyze({"schema":1,"nodes":[]})
        self.assertTrue(all(x["severity"]=="unknown" for x in f))
    def test_red(self):
        self.assertEqual(analyze({"schema":1,"health":"red","nodes":[]})[0]["severity"],"critical")
    def test_normalization(self):
        s=normalize({"health":{"cluster_name":"secret","status":"green"},"stats":{},"nodes":{"nodes":{"secret-node":{"host":"secret-host","roles":["data_hot"],"fs":{"total":{"total_in_bytes":100,"available_in_bytes":10}}}}}})
        self.assertEqual(s["nodes"][0]["disk_used_pct"],90)
        self.assertNotIn("secret",json.dumps(s))
    def test_reject_insecure(self):
        with self.assertRaises(ValueError): collect("http://example.test","key")
    def test_no_autofix(self):
        f=analyze({"schema":1,"health":"red","nodes":[]})
        self.assertIn("Do not delete",f[0]["recommendation"])
if __name__=="__main__": unittest.main()
