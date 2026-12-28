# ShardPilot Home Lab
**One portable control panel for Raspberry Pi, Linux, or GitHub Codespaces.**

No mandatory cloud subscription. The Python local lab is a dependency-free educational simulation. It generates real loopback HTTP traffic, measures request success and duration, sends OTLP telemetry to a local OpenTelemetry Collector when explicitly enabled, and produces a deterministic evidence-linked investigation. The dependency failure is simulated, not an actual PostgreSQL database or a production outage. External endpoints are optional and require your own free-tier/trial/developer accounts. An actual vendor integration cannot be verified until you supply credentials and see telemetry in your account.

## Quick start: no Docker or credentials needed
Requirements: Python 3.10+, a browser, Linux/Raspberry Pi OS or Codespaces. For any Pi, check `uname -m` and `python3 --version`; 64-bit Linux is recommended for the optional Collector. Extract with a file manager or unzip.
```bash
cd ShardPilot-Home-Lab
bash start.sh
```
Open http://127.0.0.1:8080 on the same machine. Use Chrome/Firefox on the Pi or a private forwarded port in Codespaces. Start traffic, wait for healthy probes, simulate a fault, wait for two failures, investigate, preview the incident, then fix the failure. Running healthy and failing probes are measured locally; request success/latency and the resulting RCA become visible in the dashboard. The report points to trace IDs and simulated pool-change evidence. Recovery is verified by subsequent successful requests; recent aggregate metrics reflect a rolling window, so they take time to recover.

Optional Raspberry Pi desktop shortcut: run `bash install-launcher.sh` once. Look for "ShardPilot Home Lab" in the app menu. Launches offline mode; use the terminal command below for cloud export.

## Browser cloud option: GitHub Codespaces
A GitHub Free personal account includes 120 core-hours and 15 GB-month storage per billing cycle. On a two-core machine, that's around 60 running hours if you do not consume the quota elsewhere. Review [official billing](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces). Keep paid spending disabled or use a $0 budget with enforcement; stop/delete unused codespaces. It is not permanent free server hosting.
1. Put this directory into your own GitHub repository (a private lab repo is preferable). Never upload the `.private` directory. If using the existing ShardPilot repo, copy this folder without replacing other files.
2. Open the repository, select Code → Codespaces → Create codespace (2 cores).
3. In the terminal, `cd ShardPilot-Home-Lab` and run `bash start.sh --no-browser`. Use the Ports panel to open port 8080; **keep visibility private**.
4. When finished, Ctrl+C and explicitly stop the Codespace. Deleting it removes retained storage.
5. For Docker-based cloud export, the dev container must have a working Docker engine. If not, use the default dev container with Docker-in-Docker feature or test offline first. No Docker is required for the local controls.
Do not launch using a public forwarded port.

## Connect cloud telemetry (optional)
First obtain the account, endpoint and scoped ingest credentials using the links below. Do not send credentials to other people, commit them, or enter them into chat.
```bash
bash setup.sh
bash start.sh --collector
```
This starts a pinned official contrib Collector container using Docker and a generated private configuration, then the control panel. The first run downloads the image. Docker must be installed and accessible to your account. The Collector listens only on loopback 4318 from the host and is stopped when the lab exits normally. Its private configuration is readable only by your local account. Use `docker logs shardpilot-home-lab-otel` to inspect export errors. The UI shows local collector acceptance, not proof of remote ingestion. Check the actual destination for service `shardpilot-checkout-lab`, recent timestamps and a matching trace ID before claiming success.

| Provider | Inputs | Output |
|---|---|---|
| [Elastic Cloud trial](https://www.elastic.co/cloud/cloud-trial-overview) | Managed OTLP HTTP base endpoint + encoded ingest API key from Elastic onboarding | Logs, metrics, traces |
| [Grafana Cloud free](https://grafana.com/pricing/) | OTLP base endpoint, numeric OTLP instance ID, access-policy token with the three write scopes | Logs, metrics, traces |
| [Splunk Observability Cloud Free Edition](https://help.splunk.com/en/splunk-observability-cloud/get-started/free-edition/splunk-observability-cloud-free-edition) or trial | Realm + ingest access token | Metrics and traces; limited by actual entitlement |
| [Splunk Cloud Platform trial](https://www.splunk.com/en_us/download/splunk-cloud.html) | Optional HEC endpoint + HEC token and index | Logs, separate from Observability Cloud |
| [ServiceNow PDI](https://developer.servicenow.com/) | dev-number instance URL + dedicated test user and password with required table and attachment ACLs | Incident + JSON attachment, only on explicit confirmation |

Splunk's no-expiry Free Edition is scoped to agent observability up to 15 hosts; do not assume full Splunk Core log access or exact AI SRE entitlement. Cloud trials expire. Grafana Free has quotas. No paid upgrade, payment method, cloud subscription, or LLM API is required for the offline lab. Avoid linking corporate telemetry or production credentials. Stop external exports when not testing.

The installer asks for an OTLP **base** URL, not a signal URL ending /v1/traces or /v1/metrics. Elastic's Managed OTLP endpoint differs from a cluster Elasticsearch REST endpoint. Paste the provider's exact onboarding endpoint, not a dashboard link. If using your owned Elastic 8.x APM Server instead, verify supported OTLP ingest path and authentication first; this wizard supports Managed OTLP API-key authentication, not arbitrary APM Server bearer auth.

Use Enter to skip an unconfigured provider/retain existing settings. Type CLEAR to remove a provider from config. Then restart the lab to apply. The credentials and generated collector config live in .private/ (0600). Never upload that directory, including in zip archives or screenshots.

## ServiceNow test
Request your free Personal Developer Instance. It can hibernate and may be reclaimed after inactivity; wake it on the developer portal if unavailable. Create a dedicated test user with scoped permissions to read/create incidents, read attachments and upload them. Do not use a production account. The program accepts only HTTPS dev<number>.service-now.com URLs, with no redirects. Test from the same device.
In the UI, inject failure and investigate. Preview ticket first. Then click the PDI integration button and explicitly confirm. It checks a run-specific correlation ID, creates an incident only when no existing match is found, and uploads the JSON evidence report once if missing. The result provides the validated test ticket link. This uses the standard Table and Attachment APIs. The local UI does not modify real systems or automatically close tickets.
Mocked API behavior is tested; actual PDI roles, attachment MIME settings, API limits and availability must be verified in your own instance. If a request times out, inspect PDI for an existing incident before retrying.

## Optional HolmesGPT AI SRE (separate step, not active by default)
The dashboard uses deterministic local RCA so your baseline works without model costs. To compare it to a real SRE agent, install HolmesGPT following [official CLI instructions](https://holmesgpt.dev/latest/installation/cli-installation/). Use its documented [Elasticsearch toolset](https://holmesgpt.dev/latest/data-sources/builtin-toolsets/elasticsearch/) with a separate read-only API key limited to your lab indices, or a Grafana/Prometheus toolset. Review configuration and disable write/remediation/shell tools. If desired, configure a compatible local Ollama model or authorized hosted model (may cost money). Example in that separate CLI:
```bash
holmes ask "Investigate service shardpilot-checkout-lab in environment home-lab during the past 15 minutes. Compare request symptoms, logs and traces. Cite evidence and say what is missing. Read only; do not modify any system."
```
This is an optional manual AI comparison, not embedded in the packaged dashboard or tested here. Keep the verified deterministic report separate from model-generated findings. No AI keys are collected by the wizard.

## Troubleshooting
- Port 8080 busy: `bash start.sh --port 8090`; open the new local URL.
- Docker missing: run offline first. Install the official Docker Engine for your OS if needed. Do not run scripts that blindly install dependencies as root.
- Collector fails: `docker logs shardpilot-home-lab-otel`. Confirm architecture, image availability, collector configuration, endpoint and permissions. On reopening use the same command to restart the lab's own collector. Stop it with `docker stop shardpilot-home-lab-otel` only if still running.
- Collector accepted, cloud empty: check exporter errors, ingest tokens, provider realm, endpoint, quotas, time range and service filtering. The UI is intentionally honest about the difference between local receipt and cloud acceptance.
- ServiceNow PDI errors: wake the instance, confirm REST ACLs, test via REST API Explorer, and check whether the incident already exists.
- Before committing or sharing, inspect `git status --short` and confirm .private/ is not tracked. Never publish secrets or real data.

## Tests
```bash
python3 -m unittest discover -s tests -v
```
Five tests cover local HTTP failure/recovery and dashboard endpoint, authorization token, OTLP routing, evidence absence, and mocked ServiceNow create/reuse/attachment behavior. Live Collector Docker execution, Raspberry Pi hardware, actual vendor accounts and live HolmesGPT have NOT been independently tested in this environment. Use your own credentials and the connection checklist to verify.

## Primary references
- [CNCF HolmesGPT](https://www.cncf.io/projects/holmesgpt/)
- [Collector Docker install](https://opentelemetry.io/docs/collector/install/docker/)
- [Elastic Managed OTLP](https://www.elastic.co/docs/solutions/observability/get-started/quickstart-elastic-cloud-otel-endpoint)
- [Grafana OTLP](https://grafana.com/docs/grafana-cloud/send-data/otlp/send-data-otlp/)
- [Splunk OTLP HTTP](https://help.splunk.com/en/splunk-observability-cloud/manage-data/splunk-distribution-of-the-opentelemetry-collector/get-started-with-the-splunk-distribution-of-the-opentelemetry-collector/collector-components/exporters/otlphttp-exporter)
- [Splunk HEC](https://help.splunk.com/en/splunk-observability-cloud/manage-data/splunk-distribution-of-the-opentelemetry-collector/get-started-with-the-splunk-distribution-of-the-opentelemetry-collector/collector-components/exporters/splunk-hec-exporter)
- [ServiceNow developer program](https://developer.servicenow.com/)
