"""Offline evidence-driven RCA demonstration. Never contacts external systems."""
import argparse, json
from pathlib import Path
from datetime import datetime

def dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

def investigate(case):
    # Ignore fixture truth during investigation; it is evaluated only by tests.
    baseline, current = case.get("baseline", {}), case.get("current", {})
    when = dt(case["incident_time"])
    signals = [s for s in case.get("signals", []) if abs((dt(s["time"])-when).total_seconds()) <= 900]
    def first(kind, predicate):
        return next((s for s in signals if s["type"] == kind and predicate(s)), None)
    syn = first("synthetic", lambda s: s.get("status") == "failed")
    trace = first("trace", lambda s: s.get("dependency") and s.get("total_ms", 0) > 0 and s.get("duration_ms", 0)/s["total_ms"] >= .8 and s.get("outcome") == "failure")
    log = first("log", lambda s: "connection pool acquisition timed out" in s.get("message","").lower() and s.get("service")==case["service"])
    change = first("deployment", lambda s: s.get("field")=="db.pool.max" and s.get("new",0)<s.get("old",0) and dt(s["time"])<=when)
    metric_evidence = first("metric", lambda s: "pool wait" in s.get("description","").lower())
    wait = baseline.get("pool_wait_ms")
    wait_spike = bool(wait and current.get("pool_wait_ms",0) >= 5*wait and metric_evidence)
    cpu_normal = current.get("cpu_pct") is not None and current["cpu_pct"] < 70
    mem_normal = current.get("memory_pct") is not None and current["memory_pct"] < 80
    checks = {
       "synthetic_failure": bool(syn), "dominant_database_trace": bool(trace),
       "pool_timeout_log": bool(log), "recent_pool_config_change": bool(change),
       "pool_wait_spike": wait_spike, "cpu_below_demo_threshold": cpu_normal,
       "memory_below_demo_threshold": mem_normal}
    decisive = bool(trace and log and wait_spike)
    supported = decisive and bool(change)
    priority = "P1" if syn and current.get("error_pct",0)>=10 else "P2"
    evidence = [s["id"] for s in (syn,trace,log,change,metric_evidence if wait_spike else None) if s]
    missing = [k for k in ("dominant_database_trace","pool_timeout_log","pool_wait_spike","recent_pool_config_change") if not checks[k]]
    hypothesis = "database_pool_exhaustion" if decisive else "unconfirmed"
    status = "supported_likely" if supported else ("partial_evidence" if decisive else "inconclusive")
    return {
       "case_id":case["case_id"],"service":case["service"],"environment":case["environment"],
       "region":case["region"],"incident_time":case["incident_time"],"priority":priority,
       "hypothesis":hypothesis,"status":status,"checks":checks,"evidence_ids":evidence,
       "missing_evidence":missing,
       "notes":"Correlation is not proof; verify database connection limits and change history. CPU and memory thresholds are illustrative, not proof of normality.",
       "next_steps":(["Review the deployment and validate connection pool configuration against DB capacity","Use an approved change process for rollback; rerun checkout probes"] if decisive else ["Collect the missing diagnostic signals; escalate to the service owner"]),
       "ticket_action":"Open critical incident immediately and enrich after investigation" if priority=="P1" else "Review and create/update incident according to policy",
       "baseline":baseline,"current":current,"mode":"synthetic_offline_no_write"
    }

def markdown(r):
    lines=["# ShardPilot synthetic RCA — "+r["case_id"],"", "**Offline example — no real incident created.**","",
           f"Service: {r['service']} | Environment: {r['environment']} | Region: {r['region']}",
           f"Priority: {r['priority']} | Finding: {r['hypothesis']} | Status: {r['status']}","",
           "## Evidence checks","| Check | Result |","|---|---|"]
    lines += [f"| {k.replace('_',' ')} | {'Present' if v else 'Absent / not confirmed'} |" for k,v in r["checks"].items()]
    lines += ["","Evidence IDs: "+(", ".join(r["evidence_ids"]) or "None"),"","Missing evidence: "+(", ".join(r["missing_evidence"]) or "None in this fixture"),"",
              "## Recommended actions",*[f"- {s}" for s in r["next_steps"]],"",r["notes"],"",r["ticket_action"]]
    return "\n".join(lines)+"\n"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--case",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    r=investigate(json.loads(args.case.read_text()))
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"rca.json").write_text(json.dumps(r,indent=2)+"\n")
    (args.out/"rca.md").write_text(markdown(r))
    (args.out/"servicenow-preview.json").write_text(json.dumps({"short_description":f"{r['priority']} {r['service']} synthetic diagnostic","description":markdown(r),"correlation_id":f"demo:{r['case_id']}:{r['environment']}","simulation_only":True},indent=2)+"\n")
    print(f"{r['case_id']}: {r['hypothesis']} / {r['status']} / {r['priority']}; OFFLINE ONLY")
if __name__=="__main__": main()
