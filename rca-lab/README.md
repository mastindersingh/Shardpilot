# ShardPilot AI SRE — RCA lab

**Status: independently developed, synthetic, read-only proof of concept.** No production Elastic, ServiceNow, employer or customer data; no AI calls or external writes. The demo is deterministic, not a trained AI model or a production-ready RCA engine.

![Proposed architecture](docs/shardpilot-architecture.svg)

## Goal
When an alert occurs, investigate application health across logs, metrics, APM traces, synthetic checks and recent changes; produce evidence-linked likely-cause findings; preserve the existing ServiceNow incident lifecycle. No replacement of the monitoring platform is required. This is a possible design, not proof of a unique market gap.

## Run in two commands (Python 3.10+)
```bash
python3 -m unittest discover -s tests -v
python3 src/rca_demo.py --case examples/checkout_timeout.json --out reports/demo
```
Outputs: `reports/demo/rca.md`, `rca.json`, and `servicenow-preview.json` (payload preview only, never submitted). Expected: database pool exhaustion, supported likely hypothesis, P1. The tests include missing evidence, stale changes, no telemetry and label-leak prevention.

## Detailed design
Read [architecture and case study](docs/design-and-case-study.md). The diagram source and SVG are also provided for edits or embedding.

## GitHub setup
This package is an additive overlay for the existing ShardPilot repository. From a clean branch, copy the `rca-lab/` folder to your repo root and merge the supplied workflow file into `.github/workflows/`. Do **not** replace the existing repository. Review all files and exclude live logs, credentials and private configuration. On the public repository, publish synthetic fixtures only. After review, commit and push your branch, open a PR, and after merge choose Actions → ShardPilot synthetic RCA → Run workflow. The workflow runs the tests and generates synthetic artifacts, no live system access. GitHub Actions execution has not been verified in this package.
