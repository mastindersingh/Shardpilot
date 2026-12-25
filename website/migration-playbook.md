# ShardPilot – migration assessment and partner delivery playbook
## Goal
Identify whether incumbent monitoring/security spend can be reduced by Elastic consolidation while preserving necessary service, security and compliance outcomes. Independent concept, not a vendor certification or guaranteed replacement. No customer data or production changes.

## Scope
| Source | Candidate | Critical acceptance gate |
|---|---|---|
| BigPanda | Normalize events, enrich context, rules, custom correlation and tested ticket connectors | Match required deduplication, incidents, lifecycle, routing and suppression in a replay |
| Tripwire | Elastic Agent FIM or Auditbeat, security rules and audit evidence | Validate baseline, complete monitored scope, OS, permissions, tamper protection and compliance controls |
| Dynatrace | Elastic APM/OpenTelemetry, metrics, logs, synthetics | Coverage, service maps, user monitoring, alert quality, sampling and overhead |
| Splunk | Ingest pipelines, ECS mapping, data streams, ILM, Kibana | Search/detection parity, retention, security, performance and archived evidence |
No promise of full feature equivalence; residual tools may be needed.

## Delivery workflow
1. Discovery: authorized client inventory, use cases, contracts, baseline cost and pain points. No sensitive exports outside approved boundaries.
2. Scope gap matrix: each required workflow, current behavior, proposed Elastic equivalent, owner, acceptance criteria, risk, status.
3. Cost model: source licenses + hosting + labor vs target licensing + ingest + infrastructure + storage + staff + remaining legacy. Include migration engineering, dual run, termination obligations and contingency. Verify capacity and subscription requirements.
4. Lab: test synthetic data and approved sample events in isolated environment. No production changes.
5. Shadow/dual run: replay against incumbent. Compare incident grouping, false/ missed alerts, delay, FIM baseline coverage, data completeness, latency, etc. Establish agreed acceptance metrics.
6. Pilot migration and sign-off: staged rollout, rollback plan, retention/compliance review, approval by responsible owners. Keep incumbent available until all gates pass.
7. Post-cutover: validate actual invoices, SLOs, incident rates, retention and resource utilization. Continue read-only diagnostic reports.
## Technical sources
- BigPanda alert enrichment: https://docs.bigpanda.io/en/alert-enrichment--adr-
- Elastic observability alerting: https://www.elastic.co/docs/solutions/observability/incident-management/alerting
- Elastic FIM: https://www.elastic.co/docs/reference/integrations/fim
- Auditbeat FIM: https://www.elastic.co/docs/reference/beats/auditbeat/auditbeat-module-file_integrity

## Cost calculator
```bash
python3 src/migration_assessment.py --scenario examples/migration_scenario.json --output reports/demo/migration-scenario.json
```
All figures are hypothetical. The year-one calculation assumes legacy costs continue in full during overlap and target costs are charged throughout; after overlap the target cost includes any residual incumbent costs. Do not use a projected savings claim until validated with client invoices and approvals. No paid API calls, actual migration, vendor contract or customer data.
