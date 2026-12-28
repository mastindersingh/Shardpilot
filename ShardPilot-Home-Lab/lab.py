#!/usr/bin/env python3
"""ShardPilot home lab: stdlib-only local web control plane with optional real OTel collector."""
import argparse, base64, collections, getpass, json, os, re, secrets, shutil, statistics, subprocess, threading, time, urllib.request, urllib.error, urllib.parse, uuid, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT=Path(__file__).resolve().parent
PRIVATE=ROOT/".private"
SIGNALS=("traces","metrics","logs")
SERVICE="shardpilot-checkout-lab"
COLLECTOR_IMAGE="ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.167.0"
COLL_NAME="shardpilot-home-lab-otel"
OTLP="http://127.0.0.1:4318"

def private_json(path,data):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    path.parent.chmod(0o700)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,"w") as f: json.dump(data,f,indent=2)
    path.chmod(0o600)

def load_config():
    p=PRIVATE/"credentials.json"
    return json.loads(p.read_text()) if p.exists() else {}

def https_base(value,kind="generic"):
    u=urllib.parse.urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.port not in (None,443):
        raise ValueError("Enter a plain HTTPS endpoint without embedded credentials, query or custom port.")
    if kind=="pdi" and (not re.fullmatch(r"dev[0-9]+\.service-now\.com",u.hostname) or u.path not in ("","/")):
        raise ValueError("Only ServiceNow Personal Developer Instance URLs (https://dev12345.service-now.com) are allowed.")
    return value.rstrip("/")

def configure():
    """Interactive local wizard. Never accept secrets as command-line arguments."""
    c=load_config()
    print("Only configure accounts you own. Enter skips the provider; type CLEAR to remove its stored settings.")
    for key,label in [("elastic","Elastic Cloud managed OTLP endpoint"),("grafana","Grafana Cloud OTLP endpoint")]:
        old=c.get(key,{})
        v=input(f"{label} [{ 'configured; Enter keeps' if old else 'Enter skips'}]: ").strip()
        if v=="CLEAR": c.pop(key,None);continue
        if not v: continue
        endpoint=https_base(v)
        if key=="elastic":
            api=getpass.getpass("Elastic OTLP ingest API key (encoded): ").strip()
            if not api: raise ValueError("API key required")
            c[key]={"endpoint":endpoint,"key":api}
        else:
            user=input("Grafana OTLP instance ID: ").strip(); token=getpass.getpass("Grafana access-policy token: ").strip()
            if not (user and token): raise ValueError("Instance ID and token required")
            c[key]={"endpoint":endpoint,"user":user,"token":token}
    realm=input("Splunk Observability realm (e.g. us0; Enter keeps/skips; CLEAR removes): ").strip()
    if realm=="CLEAR":c.pop("splunk",None)
    elif realm:
        if not re.fullmatch(r"[a-z0-9-]+",realm):raise ValueError("Invalid realm")
        token=getpass.getpass("Splunk Observability ingest token: ").strip()
        if not token: raise ValueError("Token required")
        c["splunk"]={"realm":realm,"token":token}
    endpoint=input("Optional Splunk Cloud Platform HEC endpoint (/services/collector; Enter keeps/skips; CLEAR removes): ").strip()
    if endpoint=="CLEAR":c.pop("hec",None)
    elif endpoint:
        token=getpass.getpass("Splunk HEC token: ").strip(); index=input("HEC index (Enter uses token default): ").strip()
        if not token: raise ValueError("Token required")
        c["hec"]={"endpoint":https_base(endpoint),"token":token,"index":index}
    sn=input("ServiceNow PDI URL (Enter keeps/skips; CLEAR removes): ").strip()
    if sn=="CLEAR":c.pop("snow",None)
    elif sn:
        endpoint=https_base(sn,"pdi");user=input("Dedicated PDI integration username: ").strip();pw=getpass.getpass("PDI integration password: ")
        if not(user and pw):raise ValueError("PDI username and password required")
        c["snow"]={"endpoint":endpoint,"user":user,"password":pw}
    private_json(PRIVATE/"credentials.json",c)
    print("Configuration saved locally, excluded from Git. No requests made. Start with ./start.sh --collector to activate configured telemetry exports.")

def basic(u,p):
    return "Basic "+base64.b64encode((u+":"+p).encode()).decode()

def collector_config(c):
    """JSON is valid YAML; authorization values stored in private config, never committed."""
    exporters={"debug":{"verbosity":"basic"}}; pipes={s:{"receivers":["otlp"],"processors":["memory_limiter","batch"],"exporters":["debug"]} for s in SIGNALS}
    def add(name,x,signals):
        exporters[name]=x
        for s in signals:pipes[s]["exporters"].append(name)
    if c.get("elastic"):
        x=c["elastic"];add("otlp_http/elastic",{"endpoint":https_base(x["endpoint"]),"headers":{"Authorization":"ApiKey "+x["key"]},"timeout":"10s"},SIGNALS)
    if c.get("grafana"):
        x=c["grafana"];add("otlp_http/grafana",{"endpoint":https_base(x["endpoint"]),"headers":{"Authorization":basic(x["user"],x["token"])},"timeout":"10s"},SIGNALS)
    if c.get("splunk"):
        x=c["splunk"];realm=x["realm"]
        if not re.fullmatch(r"[a-z0-9-]+",realm):raise ValueError("Invalid realm")
        host="https://ingest."+realm+".observability.splunkcloud.com"
        add("otlp_http/splunk",{"endpoint":host,"traces_endpoint":host+"/v2/trace/otlp","metrics_endpoint":host+"/v2/datapoint/otlp","headers":{"X-SF-Token":x["token"]},"timeout":"10s"},["metrics","traces"])
    if c.get("hec"):
        x=c["hec"];e={"endpoint":https_base(x["endpoint"]),"token":x["token"],"source":"shardpilot-home-lab","sourcetype":"otel","timeout":"10s"}
        if x.get("index"):e["index"]=x["index"]
        add("splunk_hec/platform",e,["logs"])
    return {"receivers":{"otlp":{"protocols":{"http":{"endpoint":"0.0.0.0:4318"}}}},
            "processors":{"memory_limiter":{"check_interval":"1s","limit_mib":128,"spike_limit_mib":32},"batch":{"timeout":"2s"}},
            "exporters":exporters,"service":{"pipelines":pipes}}

def start_collector(c):
    if not shutil.which("docker"):
        raise RuntimeError("Docker not found. Install Docker Engine, or run ./start.sh for offline practice.")
    p=PRIVATE/"collector.json";private_json(p,collector_config(c))
    # Avoid removing unrelated containers. This dedicated named container is launched only by this lab.
    r=subprocess.run(["docker","container","inspect",COLL_NAME],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    if r.returncode==0:
        meta=json.loads(r.stdout)[0]
        if meta.get("Config",{}).get("Labels",{}).get("com.shardpilot.lab")!="home":
            raise RuntimeError("Collector container name collision; existing container left unchanged.")
        subprocess.run(["docker","rm","-f",COLL_NAME],check=True,stdout=subprocess.DEVNULL)
    cmd=["docker","run","-d","--name",COLL_NAME,"--label","com.shardpilot.lab=home","--memory","384m","--user",f"{os.getuid()}:{os.getgid()}","-p","127.0.0.1:4318:4318","-v",f"{p}:/etc/otelcol-contrib/config.yaml:ro",COLLECTOR_IMAGE,"--config=/etc/otelcol-contrib/config.yaml"]
    print("Starting pinned OpenTelemetry Collector; first run downloads its image.")
    subprocess.run(cmd,check=True)
    print("Configured destinations:",", ".join(k for k in ("elastic","grafana","splunk","hec") if c.get(k)) or "local debug only")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
OPENER=urllib.request.build_opener(NoRedirect())
def http(method,url,body=None,headers=None,timeout=5):
    req=urllib.request.Request(url,data=body,headers=headers or {},method=method)
    with OPENER.open(req,timeout=timeout) as r:
        data=r.read(1024*1024)
        return r.status,data

def attrs(**kw):
    return [{"key":k.replace("_","."),"value":({"boolValue":v} if isinstance(v,bool) else {"intValue":str(v)} if isinstance(v,int) else {"doubleValue":v} if isinstance(v,float) else {"stringValue":str(v)})} for k,v in kw.items()]
def payloads(sample):
    """OTLP HTTP/JSON encoding: hex IDs, decimal-string nanoseconds. Collector converts to protobuf."""
    now=sample["end_ns"];start=sample["start_ns"];trace=sample["trace_id"];span=sample["span_id"];child=sample["child_id"];bad=not sample["ok"]
    resource={"attributes":attrs(service_name=SERVICE,deployment_environment_name="home-lab",service_version="1.0",lab_synthetic=True)}
    scope={"name":"shardpilot.home.lab","version":"1.0"}
    m=lambda name,val,unit:{"name":name,"unit":unit,"gauge":{"dataPoints":[{"timeUnixNano":str(now),"asDouble":float(val)}]}}
    common={"traceId":trace,"startTimeUnixNano":str(start),"endTimeUnixNano":str(now),"status":{"code":2 if bad else 1}}
    spans=[dict(common,spanId=span,name="GET /checkout",kind=2,attributes=attrs(http_request_method="GET",http_response_status_code=503 if bad else 200,url_path="/checkout")),dict(common,spanId=child,parentSpanId=span,name="orders-db connection acquisition (simulated)",kind=3,attributes=attrs(db_system_name="postgresql",lab_simulated=True))]
    log={"timeUnixNano":str(now),"severityNumber":17 if bad else 9,"severityText":"ERROR" if bad else "INFO","body":{"stringValue":"Simulated dependency connection pool acquisition timed out" if bad else "Lab checkout finished"},"traceId":trace,"spanId":span,"attributes":attrs(lab_failure=bad)}
    return {
        "traces":{"resourceSpans":[{"resource":resource,"scopeSpans":[{"scope":scope,"spans":spans}]}]},
        "metrics":{"resourceMetrics":[{"resource":resource,"scopeMetrics":[{"scope":scope,"metrics":[m("lab.checkout.duration",sample["latency_ms"],"ms"),m("lab.checkout.success",int(sample["ok"]),"1"),m("lab.database.pool.limit",sample["pool_limit"],"1")]}]}]},
        "logs":{"resourceLogs":[{"resource":resource,"scopeLogs":[{"scope":scope,"logRecords":[log]}]}]}
    }

class Lab:
    def __init__(self,c=None,collector=False):
        self.c=c or {};self.collector=collector;self.lock=threading.RLock();self.run_id=uuid.uuid4().hex
        self.samples=collections.deque(maxlen=120);self.events=collections.deque(maxlen=40);self.failure=False;self.running=False
        self.delivery={s:"disabled (offline)" for s in SIGNALS};self.ticket=None;self.status="Ready";self.last_report=None
        self.port=8080; self.stop=threading.Event();self.csrf=secrets.token_hex(24);self.generation=0
    def event(self,message):
        self.events.appendleft({"time":time.strftime("%H:%M:%S"),"message":message})
    def sample(self):
        with self.lock:
            current=self.failure;gen=self.generation
        start=time.time_ns();perf=time.perf_counter();trace=secrets.token_hex(16);span=secrets.token_hex(8);child=secrets.token_hex(8)
        try:
            # Real loopback HTTP call to an isolated lab dependency. It does not access a database.
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/dependency?fault={int(current)}",timeout=3) as r:ok=r.status==200
        except Exception:ok=False
        x={"end_ns":time.time_ns(),"start_ns":start,"ok":ok,"latency_ms":round((time.perf_counter()-perf)*1000,1),"trace_id":trace,"span_id":span,"child_id":child,"pool_limit":10 if current else 100,"fault":current}
        with self.lock:
            if gen!=self.generation:return
            self.samples.append(x)
        if self.collector:
            for sig,data in payloads(x).items():
                try:
                    status,body=http("POST",OTLP+"/v1/"+sig,json.dumps(data).encode(),{"Content-Type":"application/json"},timeout=2)
                    info=json.loads(body or b"{}");partial=info.get("partialSuccess",{})
                    state="collector accepted" if status==200 and not any(int(partial.get(k,0)) for k in ("rejectedSpans","rejectedDataPoints","rejectedLogRecords")) else "collector partial/error"
                except Exception as e:state=f"collector not confirmed ({type(e).__name__})"
                with self.lock:self.delivery[sig]=state
    def loop(self):
        while not self.stop.is_set():
            if self.running:self.sample()
            self.stop.wait(3)
    def report(self):
        with self.lock:
            points=list(self.samples)[-20:];current=[s for s in points if s["fault"]==self.failure][-5:];broken=self.failure;events=list(self.events)
            if not current:
                return {"status":"inconclusive","cause":"Waiting for telemetry","evidence":[],"recommendation":"Start probes and wait for several samples.","incident_id":self.run_id}
            errors=sum(not s["ok"] for s in current)
            evidence=[{"trace_id":s["trace_id"],"latency_ms":s["latency_ms"],"success":s["ok"],"pool_limit":s["pool_limit"]} for s in current]
            baseline=[s["latency_ms"] for s in points if not s["fault"] and s["ok"]]
            median=statistics.median(baseline) if baseline else None
            bad=broken and errors>=2
            status="likely supported" if bad and median is not None else "inconclusive" if broken or errors else "healthy"
            result={"status":status,"cause":"Simulated dependency pool failure" if bad else "Insufficient evidence" if broken or errors else "No active lab failure","error_count":errors,"samples":len(current),"baseline_ms":median,"current_median_ms":round(statistics.median(s["latency_ms"] for s in current),1),"evidence":evidence,"change_evidence":next((e for e in events if e["message"].startswith("Injected" if broken else "Restored")),None),"recommendation":"Click Fix simulated failure, then check recovery. No real remediation." if broken else "Continue monitoring; no remediation needed.","incident_id":self.run_id,"method":"deterministic lab RCA, not an LLM; simulated dependency"}
            self.last_report=result;return result
    def reset(self):
        with self.lock:
            self.samples.clear();self.failure=False;self.generation+=1; self.run_id=uuid.uuid4().hex;self.last_report=None;self.ticket=None;self.event("New lab run")
    def snapshot(self):
        with self.lock:
            points=list(self.samples);recent=points[-20:]; good=sum(s["ok"] for s in recent)
            return {"running":self.running,"fault":self.failure,"count":len(points),"success_pct":round(100*good/len(recent),1) if recent else None,"p95_ms":sorted(s["latency_ms"] for s in recent)[max(0,int((len(recent)*.95+.999999))-1)] if recent else None,"latencies":[s["latency_ms"] for s in recent],"events":list(self.events)[:12],"delivery":dict(self.delivery),"configured":[k for k in ("elastic","grafana","splunk","hec","snow") if self.c.get(k)],"ticket":self.ticket,"report":self.last_report,"note":"Collector acceptance is NOT vendor delivery; use vendor dashboard and Collector logs to confirm."}
    def ticket_action(self,real=False):
        # Browser asks explicit confirmation; operation is restricted to a developer instance.
        with self.lock:
            report=self.last_report or self.report()
            if report.get("status")!="likely supported":return {"status":"refused","message":"Investigate an active simulated failure with sufficient baseline evidence first."}
            incident="shardpilot-demo-"+report["incident_id"]
            data={"short_description":"[LAB] Checkout simulated outage","description":json.dumps(report,indent=2),"correlation_id":incident}
            if not real:return {"status":"preview only","payload":data}
            x=self.c.get("snow")
            if not x:return {"status":"not configured","message":"Run ./setup.sh with your developer instance, then restart."}
            root=https_base(x["endpoint"],"pdi")
            headers={"Authorization":basic(x["user"],x["password"]),"Accept":"application/json","Content-Type":"application/json"}
            q=urllib.parse.urlencode({"sysparm_query":"correlation_id="+incident,"sysparm_limit":"2","sysparm_fields":"sys_id,number"})
            try:
                _,raw=http("GET",root+"/api/now/table/incident?"+q,headers=headers,timeout=10)
                rows=json.loads(raw)["result"]
                if len(rows)>1:return {"status":"manual review","message":"More than one matching ticket; no write performed."}
                if rows:row=rows[0]
                else:
                    _,raw=http("POST",root+"/api/now/table/incident",json.dumps(data).encode(),headers,timeout=10);row=json.loads(raw)["result"]
                sid=row.get("sys_id","")
                if not re.fullmatch(r"[0-9a-f]{32}",sid):raise ValueError("invalid sys_id")
                # Existing ticket with same correlation ID is reused. Attachment checked before upload.
                aq=urllib.parse.urlencode({"sysparm_query":"table_name=incident^table_sys_id="+sid+"^file_name=shardpilot-rca.json","sysparm_fields":"sys_id","sysparm_limit":"2"})
                _,raw=http("GET",root+"/api/now/table/sys_attachment?"+aq,headers=headers,timeout=10)
                if not json.loads(raw)["result"]:
                    params=urllib.parse.urlencode({"table_name":"incident","table_sys_id":sid,"file_name":"shardpilot-rca.json"})
                    http("POST",root+"/api/now/attachment/file?"+params,json.dumps(report,indent=2).encode(),dict(headers,**{"Content-Type":"application/json"}),timeout=10)
                self.ticket={"status":"created or reused, attachment confirmed","number":row.get("number",""),"url":root+"/incident.do?sys_id="+sid}
                self.event("ServiceNow developer ticket confirmed")
                return self.ticket
            except Exception as e:
                # A POST might have succeeded. Never blindly retry; next invocation searches correlation id first.
                status=getattr(e,"code",None)
                return {"status":"not confirmed","message":f"PDI request failed ({status or type(e).__name__}). Check permissions, instance wake state, and existing ticket before retrying."}

HTML=(ROOT/"dashboard.html").read_text()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def respond(self,status,body,ctype="application/json"):
        b=body if isinstance(body,bytes) else json.dumps(body).encode();self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        lab=self.server.lab;path=urllib.parse.urlsplit(self.path)
        if path.path=="/":return self.respond(200,HTML.replace("__CSRF__",lab.csrf).encode(),"text/html; charset=utf-8")
        if path.path=="/api/status":return self.respond(200,lab.snapshot())
        if path.path=="/dependency":
            # Read-only lab behavior; does not toggle global state.
            bad=urllib.parse.parse_qs(path.query).get("fault")==["1"];time.sleep(.65 if bad else .035)
            return self.respond(503 if bad else 200,{"simulated":True,"ok":not bad})
        return self.respond(404,{"error":"Not found"})
    def do_POST(self):
        lab=self.server.lab
        if self.headers.get("X-Lab-Token")!=lab.csrf:return self.respond(403,{"error":"Invalid lab token"})
        action=self.path.removeprefix("/api/")
        if action=="start":
            with lab.lock:lab.running=True;lab.event("Synthetic traffic started")
        elif action=="pause":
            with lab.lock:lab.running=False;lab.event("Synthetic traffic paused")
        elif action=="fail":
            with lab.lock:lab.failure=True;lab.generation+=1;lab.event("Injected simulated pool limit 100 → 10")
        elif action=="fix":
            with lab.lock:lab.failure=False;lab.generation+=1;lab.event("Restored simulated pool limit 10 → 100")
        elif action=="reset":lab.reset()
        elif action=="investigate":return self.respond(200,lab.report())
        elif action=="preview-ticket":return self.respond(200,lab.ticket_action(False))
        elif action=="send-ticket":return self.respond(200,lab.ticket_action(True))
        else:return self.respond(404,{"error":"Unknown action"})
        return self.respond(200,lab.snapshot())

def main():
    p=argparse.ArgumentParser();p.add_argument("--setup",action="store_true");p.add_argument("--collector",action="store_true");p.add_argument("--port",type=int,default=8080);p.add_argument("--no-browser",action="store_true");args=p.parse_args()
    if args.setup:configure();return
    c=load_config();srv=ThreadingHTTPServer(("127.0.0.1",args.port),Handler);lab=Lab(c,args.collector);srv.lab=lab;lab.port=srv.server_port
    if args.collector:
        try:start_collector(c)
        except Exception:
            srv.server_close();raise
    worker=threading.Thread(target=lab.loop,daemon=True);worker.start()
    print(f"ShardPilot lab: http://127.0.0.1:{lab.port}/  (private, loopback only; Ctrl+C to stop)",flush=True)
    if not args.no_browser and not os.environ.get("CODESPACES"):webbrowser.open(f"http://127.0.0.1:{lab.port}/")
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        lab.stop.set();srv.server_close()
        if args.collector:subprocess.run(["docker","stop",COLL_NAME],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
if __name__=="__main__":main()
