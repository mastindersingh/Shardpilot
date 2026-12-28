# ShardPilot — Elastic migration and diagnostics
Independent educational, read-only technical prototype; no affiliation with Elastic or any employer. No live sales, customer data, billing or production changes enabled.

Public educational demo: https://shardpilot-private-demo.diligentaster10.chatgpt.site

## Quick start
Python 3.10+; standard library only.
```bash
python3 -m unittest discover -s tests -v
python3 src/shardpilot.py --snapshot examples/synthetic.json --output reports/demo
```
Open reports/demo/assessment.md. The synthetic data is entirely invented.

## Migration assessments
Assess consolidation opportunities from BigPanda, Tripwire, Dynatrace and Splunk using scoped capability checks and a transparent cost scenario. This is not a live converter or a parity guarantee.
```bash
python3 src/migration_assessment.py --scenario examples/migration_scenario.json --output reports/demo/migration-scenario.json
```
See docs/migration-playbook.md for discovery, gap analysis, lab, parallel run, approval and post-cutover review.

## Create your private GitHub repo
Review the files and ensure you can lawfully publish/operate them. Install Git, GitHub CLI (https://cli.github.com/) and Python. From this extracted folder, run in Bash or Git Bash:
```bash
bash scripts/publish_github.sh
```
Authenticate in your browser when asked; the script checks tests, asks for confirmation, creates a NEW private repository under your authenticated GitHub identity and pushes to main. No password or token should be pasted in source or chat. If a repository already exists, do not overwrite it; review the origin and push deliberately. If Git identity is not configured, Git will prompt you to configure your local name/email.
Alternatively use https://github.com/new (private repository), then push using your own authenticated Git CLI.

## Click-to-run diagnostics
On your own repository, open Actions → ShardPilot diagnostics (synthetic demo) → Run workflow → main → Run workflow. The workflow also runs on pushes/PRs. Once the run completes, download shardpilot-synthetic-assessment from Artifacts. It never connects to a live cluster or uses secrets. Workflow availability requires Actions enabled, write permission, and the workflow on the default branch. GitHub usage quotas apply.
See https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow

## Customer-controlled live collection (not activated)
Only after appropriate authorization, staging validation, written scope, client-approved network and monitoring privileges. Have an authorized admin supply a dedicated expiring cluster-monitor API key via the customer's secret manager. Do NOT use GitHub public runners for live cluster metrics or upload actual reports to public artifacts.
```bash
export ES_URL='https://your-authorized-cluster.example'
# ES_API_KEY supplied by the customer's approved secret manager.
python3 src/shardpilot.py --collect --output reports/latest
```
Optional ES_CA_FILE for approved CA. TLS certificate verification stays enabled. Only aggregate stats are collected; sanitized offline data may still be confidential. The collector has not been tested against a live deployment. See docs/operating-controls.md. No scheduled collection until customer approval.
## Repo folders
- src: Python CLI.
- tests: offline tests.
- examples: synthetic snapshot.
- deploy: Dockerfile, read-only role template, optional weekly runner.
- website: static demo source.
- .github/workflows: manual and automatic CI.
- scripts: safe GitHub publishing helper.
- docs: operating controls.

## Home lab and AI SRE practice

- [One-click Raspberry Pi / Codespaces home lab](ShardPilot-Home-Lab/README.md): local UI, synthetic fault injection, OpenTelemetry Collector config, optional test cloud destinations and ServiceNow PDI ticket preview/integration.
- [RCA architecture and deterministic synthetic case study](rca-lab/README.md): evidence-linked checkout incident, offline tests and design diagram.

Both labs are educational, use invented data and do not connect to anything unless you explicitly configure and enable integrations. Never commit private credentials or real incident data.

Run the home lab in a private Codespaces port or on your Raspberry Pi:
```bash
cd ShardPilot-Home-Lab
bash start.sh --no-browser
```
Open the forwarded private port 8080 in Codespaces, or http://127.0.0.1:8080 on your own device.
