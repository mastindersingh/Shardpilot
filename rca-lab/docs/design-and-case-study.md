# Architecture & case study: Application health investigation and ServiceNow incident enrichment

## 1. Problem and why it matters
Production alerts normally identify symptoms, not causes. Responders open several dashboards, investigate infrastructure/APM/logs, and search changes manually. For a financial or other regulated enterprise, the tool must create a defensible record rather than a fluent but unverified answer.

Goal: one scoped investigation packet, with each finding linked to evidence, an explicit uncertainty state, operational impact and recommended next checks. ServiceNow remains the incident system of record.

## 2. Proposed runtime architecture
- **Ingestion:** existing Elastic Agent, Beats, Logstash, APM agents and synthetic monitors. Do not install an AI model on every host. Normalize identifiers through ECS and service catalog mappings. Keep production and non-production separate.
- **Application context:** maintain a registry per service, environment, region, owning team, severity policy, CI ID, dependencies, approved indices, synthetic monitor IDs and expected time windows. Infrastructure metrics often carry host/pod IDs instead of service.name; use the service-to-resource mapping rather than assuming every record has the same field.
- **Alert ingress:** Kibana rule/Watcher posts a small authorized payload: alert ID, service, environment, region, timestamp, severity, CI, monitor ID. Authenticate webhooks, validate schema and deduplicate retries. Put the job into a durable queue in production. P1 creates a ticket/page immediately using existing policy; investigation enriches it asynchronously. Do not suppress an alert simply because AI cannot determine its cause.
- **Deterministic collector:** a central Python worker performs bounded Elasticsearch searches (_msearch for parallel searches). Collect short incident windows and a comparable baseline. Capture evidence identifiers, query/time range and aggregate results. Log failures, timeouts and ingestion lag as unknowns; never treat missing data as healthy.
- **Investigation:** start with explicit hypothesis checks. Later expose narrow functions to an approved LLM via tool calling or MCP: check_logs, check_metrics, check_traces, check_synthetics, check_changes, get_past_incidents. The model plans the next query, compares hypotheses and returns structured findings with sources; deterministic policy validates scope, costs and outputs.
- **Reporting:** persist a compact report with observed fact, interpretation, likely cause, alternatives, missing checks, service impact and suggested mitigation. Include links to approved Kibana views or evidence IDs, not unredacted payloads. Ticket using ServiceNow's supported incident and attachment APIs with separately scoped credentials. For a retry update by explicit correlation ID/incident ID; never create duplicates or close incidents automatically on model output.
- **Controls:** read-only telemetry account scoped to approved streams, separate write identity for tickets, TLS, secret manager, index/query allowlists, limits on query concurrency and lookback, redaction before model inference, audit log and human remediation approval. Treat log messages and retrieved docs as untrusted data; never execute instructions in them.

## 3. Elastic 8.x and 9.x
| Component | Elastic 8.x approach | Elastic 9.4+ approach |
|---|---|---|
| Data collection | Existing Elastic Agent/APM/synthetics | Same |
| Alert-triggered investigation | External Python + Kibana webhook/Watcher | Native Elastic Workflows and Agent Builder |
| Query tools | REST _msearch, aggregations; version-compatible ES|QL | Native search and agent tools, plus custom tools |
| RCA | Deterministic checks + optional approved LLM | Agent investigation and case generation |
| Ticket enrichment | ServiceNow ITSM or REST API | Native workflows/connectors where supported |
| Validation | Independent replay and test fixtures | Still required, regardless of platform |

AI Assistant alert action exists in 8.19 as technical preview. Agent Builder and Workflows depend on version, deployment, subscription and approved inference model. A 9.x upgrade is not required for this lab. Production transitions should follow the official upgrade path and test CCR, ingestion and alert rules.

## 4. Reproducible synthetic case: Checkout service failure
The fixture is entirely invented. It uses 5 evidence records, baseline/current aggregate snapshots, and an independent expected label used only by the test.

| Time (UTC) | Evidence | Observed |
|---|---|---|
| 12:00 | Change-01 | DB connection pool maximum changed from 100 to 10 |
| 12:05 | Syn-01 | Submit-checkout synthetic step failed |
| 12:05 | Metric-01 | Pool wait p95 3,800ms versus 12ms baseline; CPU 38%, memory 54% |
| 12:05:02 | Trace-01 | DB span 3,900ms in 4,100ms failed transaction |
| 12:05:02 | Log-01 | Connection pool acquisition timeout on checkout service |

Overall p95 latency rises from 220ms to 4,100ms; errors rise from 0.2% to 18.5%. In this lab, an affected checkout synthetic plus >10% errors yields P1. Each real service needs its own severity policy.

Agent output: supported likely hypothesis of DB connection pool exhaustion after the config change. It is not proven until responders verify database limits, config change impact and recovery. CPU and memory being below illustrative thresholds is not sufficient to exclude infrastructure issues.

Counterexample: remove the diagnostic error log. The synthetic still fails and a P1 still gets flagged but the RCA engine returns inconclusive. Remove change evidence: it reports partial evidence, not a proven change cause. This demonstrates why cost filtering must preserve diagnostic fields. The engine ignores the ground-truth label and filters event records to a narrow time window.

## 5. Evaluation before rollout
Run controlled replays from a test environment. Compare results with human-labeled incidents without showing the final postmortem to the investigator. Include failed probes without infrastructure problems, high latency without database errors, stale changes, similar alerts across regions, missing telemetry and contradictory evidence. Measure:
- Root-cause hypothesis correctness among investigated incidents; track inconclusive separately.
- Evidence accuracy: every factual claim reproducible from a cited query or source.
- Time to first useful evidence, time to mitigation and mean time to resolve.
- Duplicate ticket count, wrong assignment, false suppression and missing data coverage.
- Query volume and added inference/compute cost; no uncontrolled autopaging.

Reject any missed critical incident or unsupported high-confidence causal claim during the initial lab acceptance. Do not execute remediation until separate authorization, runbook validation and a documented human approval path.

## 6. Migration and cost-saving assurance
Replay one labeled failure three ways: A=current system/full data, B=replacement/full data, C=replacement/filtered data. Compare A to B for migration regressions and B to C for filter regressions. Use fixture truth independently of both tools. Check grouping, route, synthetic failures, diagnostic fields and whether a reviewer can reach the same likely cause. The included missing-log unit test illustrates the C branch, but the lab does not simulate actual platforms. Keep avoidable bytes separate from contract savings; if license commitments are fixed, lower ingestion may not yield immediate bill reductions.

## 7. Suggested next implementation stages
1. Run the synthetic lab without cloud spend.
2. Add a customer-approved service map and scoped read-only collector in a sandbox. Confirm field mappings, namespace, query performance and evidence links. Do not use shared public runners or public artifacts for live data.
3. Evaluate at least several distinct failure families and negative cases against ground truth. Add a model only if it improves measured results.
4. Deliver a ServiceNow integration in a non-production instance, test idempotency, attachment size limits, permissions and retry behavior. Let existing P1 escalation proceed unchanged.
5. Pilot in shadow mode and compare engineer findings. Validate with operations, security and budget owners before production or commercial use.

## 8. Technical references and competitors
- [Elastic 8.19 Fleet and Agent](https://www.elastic.co/guide/en/fleet/8.19/fleet-overview.html)
- [8.19 multi-search API](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/search-multi-search.html)
- [Elastic 8.19 APM data streams](https://www.elastic.co/guide/en/observability/8.19/apm-data-streams.html)
- [Elastic automated RCA](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)
- [ServiceNow connector actions](https://www.elastic.co/docs/reference/kibana/connectors-kibana/servicenow-search-action-type)
- [Rootly investigation rules](https://docs.rootly.com/ai/ai-sre/investigation-rules-api)
- [Resolve AI SRE](https://resolve.ai/product/overview)
- [IncidentFox architecture](https://github.com/incidentfox/incidentfox/blob/main/docs/ARCHITECTURE.md) (archived repo; reference only)
- [incident.io AI SRE](https://incident.io/solution/ai-sre)

These companies already address substantial parts of this design. An opportunity must be tested on independent migration parity, cost and evidence retention, not assumed from feature overlap.

## 9. Skills roadmap
Python/REST → Elasticsearch search and aggregations → ECS/service identity → FastAPI worker + queue → typed tool calls/MCP → structured LLM outputs → replay and evaluation → least privilege, audit, ServiceNow lifecycle. Start with deterministic behavior, then layer AI only where it improves measured performance.
