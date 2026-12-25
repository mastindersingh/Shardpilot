"""Offline migration discovery and cost scenario planner. No API calls or live changes."""
import argparse
import json
import math
from pathlib import Path

CATALOG = {
    "BigPanda": {
        "candidate": "Elastic ingest pipelines, ECS-aligned events, enrichment and alerting; custom correlation/state logic and ticket routing",
        "checks": ["Inventory event sources, tags, deduplication keys and incident lifecycles",
                   "Replay alerts; compare deduplication, grouping, reopen behavior and false positives",
                   "Validate routing, ticket synchronization, maintenance suppression and operator workflow",
                   "Measure missed/duplicate incidents, alert latency, ingestion load and cost"],
        "gap": "Incident-level correlation and topology-based grouping are not automatically reproduced by Elastic alerting. Design and implement required logic."
    },
    "Tripwire": {
        "candidate": "Elastic Agent file integrity integration or Auditbeat; rules, dashboards and evidence storage",
        "checks": ["Inventory FIM policies, OS coverage, baseline/hash requirements and monitored paths",
                   "Compare controlled file create, modify, delete and permission-change tests",
                   "Validate tamper protection, assignment, retention, evidence export and alert delivery",
                   "Obtain security/compliance approval before retiring any tooling"],
        "gap": "FIM events alone do not replace policy compliance, baseline approval, agent protection or audit reporting; validate OS/version, supported paths and permissions."
    },
    "Dynatrace": {
        "candidate": "Elastic APM, OpenTelemetry instrumentation, logs, infrastructure metrics and synthetics",
        "checks": ["Inventory instrumentation, services, RUM, synthetics and dependencies",
                   "Verify trace propagation, sampling, latency, errors and service topology",
                   "Compare alert behavior, retention, overhead and operational experience",
                   "Validate gaps in automatic discovery, root-cause analysis and integrations"],
        "gap": "Specialized agent features, automated root cause, RUM or synthetics may not be equivalent; assess coexistence."
    },
    "Splunk": {
        "candidate": "Elastic Agent/Logstash, ingest pipelines, ECS, data streams, ILM and Kibana",
        "checks": ["Inventory sourcetypes, field extractions, ingest rates, SPL searches and dashboards",
                   "Map schemas and translate essential searches and detections with accuracy tests",
                   "Replay sample data and validate permissions, retention, search latency and alerts",
                   "Verify archive and regulatory requirements before retirement"],
        "gap": "SPL, apps, correlation searches and permissions need redesign or reimplementation, not automatic syntax translation."
    }
}
def numeric(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(name + " must be a finite nonnegative number")
    return value
def evaluate(data):
    product = data.get("product")
    if product not in CATALOG:
        raise ValueError("Unsupported assessment product")
    old = numeric(data.get("legacy_monthly"), "legacy_monthly")
    target = numeric(data.get("target_monthly"), "target_monthly")
    one = numeric(data.get("migration_one_time"), "migration_one_time")
    overlap = numeric(data.get("dual_run_months"), "dual_run_months")
    if int(overlap) != overlap or overlap > 12:
        raise ValueError("dual_run_months must be a whole number from 0 to 12")
    savings = old-target
    transition_premium=one + target*overlap
    first_year= savings*(12-overlap)-transition_premium
    # Break-even from project start versus staying with incumbent; both run during overlap.
    payback = overlap + transition_premium / savings if savings>0 else None
    return {"product":product,"currency":"USD","legacy_monthly":old,"target_monthly":target,
            "migration_one_time":one,"dual_run_months":overlap,
            "steady_state_monthly_savings":round(savings,2),"annualized_steady_state_savings":round(savings*12,2),
            "first_year_net_savings":round(first_year,2),"break_even_months_from_start":round(payback,2) if payback is not None else None,
            "candidate_design":CATALOG[product]["candidate"],"validation_checks":CATALOG[product]["checks"],
            "gap":CATALOG[product]["gap"],"disclaimer":"Scenario only; not a quote, migration tool, verified savings or product parity. Target cost must include Elastic licensing, hosting, storage, labor, integrations and residual legacy costs."}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scenario",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        result=evaluate(json.loads(a.scenario.read_text()))
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(result,indent=2)+"\n")
        print("Created scenario: "+str(a.output))
    except (OSError, ValueError, TypeError, AttributeError) as e:
        p.error(str(e))
if __name__ == "__main__": main()
