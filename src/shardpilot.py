"""ShardPilot read-only Elasticsearch diagnostics. Python 3.10+, stdlib only."""
import argparse, json, os, sys, ssl, math
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, HTTPSHandler, HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError

GIB = 1024**3
LIMIT = 16 * 1024 * 1024
FIELDS = {
    "health": ("/_cluster/health", "status,number_of_nodes,number_of_data_nodes,active_primary_shards,active_shards,unassigned_shards,number_of_pending_tasks"),
    "stats": ("/_cluster/stats", "indices.count,indices.shards.total,indices.shards.primaries,indices.store.size_in_bytes"),
    "nodes": ("/_nodes/stats/jvm,fs,os,thread_pool", "nodes.*.roles,nodes.*.jvm.mem.heap_used_percent,nodes.*.fs.total.total_in_bytes,nodes.*.fs.total.available_in_bytes,nodes.*.os.cpu.percent,nodes.*.thread_pool.write.rejected,nodes.*.thread_pool.search.rejected")
}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def dig(d, *keys):
    for key in keys:
        if not isinstance(d, dict): return None
        d = d.get(key)
    return d

def number(value):
    return value if type(value) in (float,int) and math.isfinite(value) and value >= 0 else None

def pct(value):
    v=number(value)
    return v if v is not None and v <= 100 else None

def normalize(raw):
    h, s, n = [raw.get(k,{}) for k in ("health","stats","nodes")]
    node_data=dig(n,"nodes")
    nodes=[]
    for i, val in enumerate(node_data.values() if isinstance(node_data,dict) else [],1):
        total=number(dig(val,"fs","total","total_in_bytes"))
        avail=number(dig(val,"fs","total","available_in_bytes"))
        disk=round(100*(1-avail/total),1) if total and avail is not None and avail<=total else None
        roles=val.get("roles",[]) if isinstance(val,dict) else []
        if not isinstance(roles,list): roles=[]
        nodes.append({"node":f"node-{i:02}","data_node":any(isinstance(r,str) and (r=="data" or r.startswith("data_")) for r in roles),
                      "disk_used_pct":disk,"heap_used_pct":pct(dig(val,"jvm","mem","heap_used_percent")),
                      "cpu_pct":pct(dig(val,"os","cpu","percent")),
                      "write_rejected":number(dig(val,"thread_pool","write","rejected")),
                      "search_rejected":number(dig(val,"thread_pool","search","rejected"))})
    status=dig(h,"status")
    return {"schema":1,"captured_at":datetime.now(timezone.utc).isoformat(),"health":status if status in ("green","yellow","red") else "unknown",
        "node_count":number(dig(h,"number_of_nodes")),"data_node_count":number(dig(h,"number_of_data_nodes")),
        "unassigned_shards":number(dig(h,"unassigned_shards")),"pending_tasks":number(dig(h,"number_of_pending_tasks")),
        "index_count":number(dig(s,"indices","count")),"shard_count":number(dig(s,"indices","shards","total")),
        "primary_shards":number(dig(s,"indices","shards","primaries")),
        "store_bytes":number(dig(s,"indices","store","size_in_bytes")),"nodes":nodes}

def collect(url, api_key, ca_file=None):
    parsed=urlsplit(url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("","/"):
        raise ValueError("Use an authorized HTTPS cluster origin, without credentials, query or path.")
    if not api_key or "\n" in api_key or "\r" in api_key:
        raise ValueError("Set ES_API_KEY to an authorized encoded read-only API key.")
    opener=build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context(cafile=ca_file)))
    raw={}
    for key,(path,fields) in FIELDS.items():
        req=Request(url.rstrip("/")+path+"?filter_path="+fields,headers={"Authorization":"ApiKey "+api_key,"Accept":"application/json"},method="GET")
        try:
            with opener.open(req,timeout=20) as response:
                data=response.read(LIMIT+1)
                if len(data)>LIMIT: raise ValueError(f"{key}: response exceeds size limit")
                raw[key]=json.loads(data)
        except HTTPError as e: raise RuntimeError(f"{key}: HTTP {e.code}; verify version and permissions") from None
        except URLError: raise RuntimeError(f"{key}: connection/TLS failed") from None
    return normalize(raw)

def analyze(s):
    if not isinstance(s,dict) or s.get("schema")!=1 or not isinstance(s.get("nodes"),list):
        raise ValueError("Expected a schema 1 diagnostic snapshot")
    f=[]
    def add(level,code,evidence,action):
        f.append(dict(severity=level,code=code,evidence=evidence,recommendation=action))
    def missing(v): return number(v) is None
    health=s.get("health")
    if health=="red": add("critical","health","Cluster reports red health","Investigate unavailable primary shards; check allocation reasons and recovery options. Do not delete indices.")
    elif health=="yellow": add("high","health","Cluster reports yellow health","Investigate replica allocation, tier capacity and allocation rules.")
    elif health!="green": add("unknown","health","Health data unavailable","Confirm collector access and rerun.")
    u=number(s.get("unassigned_shards"))
    if u: add("high","unassigned",f"{u:g} unassigned shards","Review allocation explain in an approved maintenance workflow.")
    if missing(u): add("unknown","unassigned","Unassigned shard count missing","Verify cluster health API response.")
    total=number(s.get("shard_count")); size=number(s.get("store_bytes"))
    if total and size is not None:
        avg=size/total/GIB
        if avg<10 and total>=100: add("medium","small_shard_average",f"{avg:.1f} GiB average across {total:g} shards","Inspect per-index distribution, rollover and retention; validate workload before changing shard strategy.")
        if avg>50: add("medium","large_shard_average",f"{avg:.1f} GiB average shard size","Review actual shard distribution, recovery times and rollover policy.")
    else: add("unknown","shard_size","Insufficient aggregate shard metrics","Confirm cluster stats access; empty clusters cannot yield an average.")
    if not s["nodes"]: add("unknown","node_coverage","No node metrics returned","Check authorization and collection scope.")
    expected=number(s.get("node_count"))
    if expected is not None and len(s["nodes"])!=expected: add("unknown","node_coverage",f"Collected {len(s['nodes'])} of {expected:g} nodes","Check missing node stats before drawing conclusions.")
    for i,node in enumerate(s["nodes"],1):
        if not isinstance(node,dict): raise ValueError("Invalid node metric")
        name=f"node-{i:02}"
        for key, sample, warn, high, recommendation in [
            ("disk_used_pct","disk",80,90,"Check configured disk watermarks, retention and tier capacity; avoid automatic deletion."),
            ("heap_used_pct","heap",75,90,"Inspect sustained JVM pressure, GC and workload; confirm trends before resizing."),
            ("cpu_pct","cpu",80,95,"Correlate sustained CPU usage with indexing, query and merge workloads.")]:
            v=pct(node.get(key))
            if v is None: add("unknown",sample,f"{name}: metric unavailable","Collect metric before assessment.")
            elif v>=warn: add("high" if v>=high else "medium",sample,f"{name}: {v:g}% {sample} usage",recommendation)
        for pool in ("write","search"):
            v=number(node.get(pool+"_rejected"))
            if v: add("medium",pool+"_rejections",f"{name}: {v:g} cumulative {pool} rejections","Compare against a later sample to establish rejection rate; counters reset on restart.")
    if not f: add("info","no_flags","No configured threshold exceeded in this snapshot","Validate trends, peak demand, availability and actual spend. This is not a health guarantee.")
    rank={"critical":0,"high":1,"medium":2,"unknown":3,"info":4}
    f.sort(key=lambda x:rank[x["severity"]])
    return f

def write_reports(snapshot, findings, output):
    output.mkdir(parents=True,exist_ok=True)
    report={"diagnostic_snapshot":snapshot,"findings":findings}
    (output/"assessment.json").write_text(json.dumps(report,indent=2)+"\n")
    rows=["# ShardPilot | Diagnostic snapshot","","Read-only assessment. Thresholds are screening heuristics; one sample does not establish sustained pressure, root cause or savings.","",f"Cluster health: {snapshot.get('health','unknown')}","", "| Severity | Evidence | Recommended review |","|---|---|---|"]
    for f in findings: rows.append(f"| {f['severity'].upper()} | {f['evidence']} | {f['recommendation']} |")
    rows.extend(["","No changes were made. Customer approval, historical trends and workload testing are required before remediation."])
    (output/"assessment.md").write_text("\n".join(rows)+"\n")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot",type=Path)
    source.add_argument("--collect",action="store_true")
    p.add_argument("--output",type=Path,default=Path("reports/latest"))
    a=p.parse_args()
    try:
        if a.collect:
            s=collect(os.environ.get("ES_URL",""),os.environ.get("ES_API_KEY",""),os.environ.get("ES_CA_FILE") or None)
        else:
            if a.snapshot.stat().st_size>LIMIT: raise ValueError("Snapshot exceeds size limit")
            s=json.loads(a.snapshot.read_text())
        findings=analyze(s)
        write_reports(s,findings,a.output)
        print(f"Generated {len(findings)} findings in {a.output}")
    except (OSError, ValueError, RuntimeError, TypeError) as e:
        print(f"Diagnostic failed: {e}",file=sys.stderr); return 1
    return 0

if __name__=="__main__": sys.exit(main())
