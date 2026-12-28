import json, threading, unittest, urllib.request, urllib.error
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import lab

class Tests(unittest.TestCase):
    def test_config_routes(self):
        c={"elastic":{"endpoint":"https://elastic.example/otlp","key":"fake"},"grafana":{"endpoint":"https://grafana.example/otlp","user":"1","token":"fake"},"splunk":{"realm":"us0","token":"fake"},"hec":{"endpoint":"https://hec.example/services/collector","token":"fake","index":""}}
        out=lab.collector_config(c)
        self.assertIn("otlp_http/elastic",out["service"]["pipelines"]["logs"]["exporters"])
        self.assertNotIn("otlp_http/splunk",out["service"]["pipelines"]["logs"]["exporters"])
        self.assertIn("otlp_http/splunk",out["service"]["pipelines"]["traces"]["exporters"])
        self.assertIn("splunk_hec/platform",out["service"]["pipelines"]["logs"]["exporters"])
    def test_production_snow_rejected(self):
        with self.assertRaises(ValueError):lab.https_base("https://prod.service-now.com","pdi")
        self.assertEqual(lab.https_base("https://dev12345.service-now.com/","pdi"),"https://dev12345.service-now.com")
    def test_local_end_to_end(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),lab.Handler)
        state=lab.Lab();state.port=server.server_port;server.lab=state
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            def post(action,token=True):
                req=urllib.request.Request(f"http://127.0.0.1:{state.port}/api/{action}",method="POST",headers={"X-Lab-Token":state.csrf} if token else {})
                return json.load(urllib.request.urlopen(req))
            with self.assertRaises(urllib.error.HTTPError) as cm:post("fail",False)
            self.assertEqual(cm.exception.code,403)
            with urllib.request.urlopen(f"http://127.0.0.1:{state.port}/") as r:self.assertIn(b"ShardPilot AI SRE lab",r.read())
            post("start");state.sample();state.sample();self.assertEqual(post("investigate")["status"],"healthy")
            post("fail");state.sample();state.sample();rca=post("investigate");self.assertEqual(rca["status"],"likely supported")
            self.assertEqual(post("preview-ticket")["status"],"preview only")
            self.assertEqual(post("send-ticket")["status"],"not configured")
            p=lab.payloads(state.samples[-1]);self.assertEqual(set(p),set(lab.SIGNALS));self.assertEqual(p["traces"]["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["traceId"],rca["evidence"][-1]["trace_id"])
            post("fix");state.sample();state.sample();self.assertEqual(post("investigate")["status"],"healthy")
        finally:server.shutdown();server.server_close();t.join()
    def test_snow_api_mock(self):
        state=lab.Lab({"snow":{"endpoint":"https://dev12345.service-now.com","user":"demo","password":"fake"}})
        state.last_report={"status":"likely supported","incident_id":state.run_id,"synthetic":True}
        row={"sys_id":"a"*32,"number":"INC001"}
        responses=[(200,b'{"result":[]}'),(201,json.dumps({"result":row}).encode()),(200,b'{"result":[]}'),(201,b'{"result":{}}')]
        with patch("lab.http",side_effect=responses) as mock:
            self.assertIn("confirmed",state.ticket_action(True)["status"]);self.assertEqual([i.args[0] for i in mock.call_args_list],["GET","POST","GET","POST"])
        responses=[(200,json.dumps({"result":[row]}).encode()),(200,b'{"result":[{"sys_id":"b"}]}')]
        with patch("lab.http",side_effect=responses) as mock:
            state.ticket_action(True);self.assertEqual([i.args[0] for i in mock.call_args_list],["GET","GET"])
    def test_no_guess_without_baseline(self):
        state=lab.Lab();state.failure=True
        self.assertEqual(state.report()["status"],"inconclusive")
if __name__=="__main__":unittest.main()
