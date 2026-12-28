# ShardPilot synthetic RCA — DEMO-001

**Offline example — no real incident created.**

Service: checkout-api | Environment: lab | Region: us-central
Priority: P1 | Finding: database_pool_exhaustion | Status: supported_likely

## Evidence checks
| Check | Result |
|---|---|
| synthetic failure | Present |
| dominant database trace | Present |
| pool timeout log | Present |
| recent pool config change | Present |
| pool wait spike | Present |
| cpu below demo threshold | Present |
| memory below demo threshold | Present |

Evidence IDs: syn-01, trace-01, log-01, change-01, metric-01

Missing evidence: None in this fixture

## Recommended actions
- Review the deployment and validate connection pool configuration against DB capacity
- Use an approved change process for rollback; rerun checkout probes

Correlation is not proof; verify database connection limits and change history. CPU and memory thresholds are illustrative, not proof of normality.

Open critical incident immediately and enrich after investigation
