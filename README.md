<div align="center">

# AquaPulse

### Water quality, in clear view.

An end-to-end DevOps capstone: explore sample watershed readings in a polished dashboard, then follow the code through automated checks, a secure container, Kubernetes canary delivery, and live observability.

[![CI](https://github.com/nikhil965/capstone-project/actions/workflows/ci.yml/badge.svg)](https://github.com/nikhil965/capstone-project/actions/workflows/ci.yml)
[![Release](https://github.com/nikhil965/capstone-project/actions/workflows/release.yml/badge.svg)](https://github.com/nikhil965/capstone-project/actions/workflows/release.yml)

[Open the live app](https://aquapulse-5ccc.onrender.com) · [GitHub repository](https://github.com/nikhil965/capstone-project) · [Capstone report](docs/CAPSTONE.md) · [API reference](docs/API.md) · [Deployment guide](docs/DEPLOYMENT.md)

[![Open the live AquaPulse app](https://img.shields.io/badge/Live%20demo-AquaPulse-65dcc1?style=for-the-badge)](https://aquapulse-5ccc.onrender.com)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/nikhil965/capstone-project)

![White-and-blue AquaPulse dashboard preview](docs/screenshots/dashboard.svg)

</div>

## What is AquaPulse?

AquaPulse is a reproducible water-quality monitoring demo and a complete software-delivery capstone. Its web dashboard presents sample station readings, zone filters, network-health summaries, and alerts. It also includes interactive pH/turbidity/temperature trend charts, a schematic map of five sample stations in Indian states, explainable threshold insights, and downloadable PDF/Excel snapshots.

The project also demonstrates how a change can move from GitHub to a tested, scanned image and—when explicitly configured—to a Kubernetes canary. Prometheus, Grafana, structured logs, health probes, and a rollback runbook show how that release can be observed and recovered.

> **Educational demo only:** readings, chart history, station locations, and thresholds are illustrative. No real sensors or AI model are connected; the insight panel uses transparent rules. This is not regulatory or public-health advice. There is no authentication, durable database, or alert-delivery integration. Do not use the public demo for sensitive data.

## Run the project

### Option A — Python

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m aquapulse
```

Open [http://localhost:8080](http://localhost:8080). The demo loads deterministic readings; sensor hardware, credentials, and cloud accounts are not required.

### Option B — dashboard, Prometheus, and Grafana

Requires Docker Engine and the Docker Compose plugin.

```bash
docker compose up --build
```

| Service | Address | What to look at |
|---|---|---|
| AquaPulse | [localhost:8080](http://localhost:8080) | Dashboard, JSON API, health checks, and metrics |
| Prometheus | [localhost:9090](http://localhost:9090) | Scrape target `aquapulse` and exported metrics |
| Grafana | [localhost:3000](http://localhost:3000) | Provisioned AquaPulse operations dashboard |

Grafana's local-demo login is `admin` / `aquapulse-demo`. Override the password before sharing the machine or exposing the service:

```bash
GRAFANA_PASSWORD='choose-a-local-password' docker compose up --build
```

Compose publishes these demo services on the local loopback interface. Stop the stack with `Ctrl+C`, or run `docker compose down` in another terminal.

### Option C — public Render deployment

**The live app is deployed:** [aquapulse-5ccc.onrender.com](https://aquapulse-5ccc.onrender.com). Health, analytics, insights, and both PDF and Excel downloads have been verified. The included [`render.yaml`](render.yaml) describes the Render service, uses Render's assigned `PORT`, and checks `/healthz`. Free services may sleep when idle and take time to wake up.

## Try the API

```bash
curl -fsS http://localhost:8080/healthz
curl -fsS http://localhost:8080/api/v1/summary
curl -fsS 'http://localhost:8080/api/v1/readings?site=East%20Reach'
curl -fsS http://localhost:8080/api/v1/alerts
curl -fsS 'http://localhost:8080/api/v1/analytics?hours=24'
curl -fsS http://localhost:8080/api/v1/insights
curl -fOJ http://localhost:8080/api/v1/reports/water-quality.pdf
curl -fOJ http://localhost:8080/api/v1/reports/water-quality.xlsx
curl -fsS http://localhost:8080/metrics
```

| Endpoint | Purpose |
|---|---|
| `GET /` | Responsive monitoring dashboard |
| `GET /healthz`, `GET /readyz` | Kubernetes liveness and readiness probes |
| `GET /api/v1/summary` | Station, health, alert, and zone totals |
| `GET /api/v1/readings` | Sample readings; optionally filter by a known `site` |
| `GET /api/v1/alerts` | Out-of-range sample readings |
| `GET /api/v1/analytics?hours=24` | Synthetic pH, turbidity, and temperature trends; supports 24, 72, or 168 hours |
| `GET /api/v1/insights` | Explainable threshold observations and recommended checks (rule-based, not an AI model) |
| `GET /api/v1/reports/water-quality.pdf` | Download a formatted PDF snapshot |
| `GET /api/v1/reports/water-quality.xlsx` | Download an Excel workbook with readings and insights |
| `GET /metrics` | Prometheus request counter and sensor gauges |

Example summary from the included five-station dataset:

```json
{
  "attention": 1,
  "healthy": 4,
  "sites": 3,
  "total": 5
}
```

The map uses fictional sample points in Uttarakhand, Himachal Pradesh, Assam, Odisha, and Karnataka. The pH demonstration range is 6.5–8.5 inclusive; turbidity alert threshold is above 5 NTU; temperature alert threshold is above 32 °C. See the [API reference](docs/API.md) for response details and caveats.

## Architecture

```mermaid
flowchart LR
  Dev[Commit or pull request] --> CI[GitHub Actions]
  CI --> Test[Tests · Ruff · Bandit · pip-audit]
  CI --> Scan[Build image · Trivy scan]
  Test --> Registry[GHCR image tagged with commit SHA]
  Scan --> Registry
  Registry --> CD[Optional GitHub OIDC deployment]
  CD --> K8s[Kubernetes + Argo Rollouts canary]
  App[AquaPulse Flask API and dashboard] --> Metrics[/metrics/]
  App --> Logs[Structured JSON stdout]
  K8s --> App
  Metrics --> Prom[Prometheus]
  Prom --> Grafana[Grafana dashboard]
  TF[Terraform: AWS VPC + EKS] -. optional and billable .-> K8s
```

**Delivery flow:** pull requests run test, lint, dependency, and image security checks. A push to `main` publishes a commit-SHA-tagged GHCR image and an SPDX SBOM. Deployment is opt-in: configure the AWS OIDC and EKS repository variables from the [deployment guide](docs/DEPLOYMENT.md), and the workflow applies the immutable image through the Kubernetes Kustomize overlay and waits for the Argo Rollouts canary.

## Verify locally

```bash
python -m pip install -r requirements-dev.txt
pytest -q
ruff check .
bandit -q -r aquapulse
pip-audit -r requirements.txt
```

The focused test suite covers dashboard/static assets, liveness/readiness, summary consistency, zone filtering, Indian state data, chart APIs, rule-based insights, PDF/Excel generation, alerts, Prometheus output, security headers, and JSON 404 responses.

## Repository map

```text
aquapulse/                  Flask API, dashboard, Indian demo locations, charts, exports
tests/                      Endpoint and behavior tests
.github/workflows/          CI security gates and image release / optional CD
.github/dependabot.yml      Dependency, action, container, and Terraform updates
deploy/kubernetes/          Namespace, canary rollout, services, ingress, monitoring
deploy/monitoring/          Prometheus scrape config and provisioned Grafana dashboard
infra/terraform/             Optional AWS VPC and EKS infrastructure
render.yaml                  One-click public demo deployment blueprint
docs/CAPSTONE.md             Submission-ready report and evidence checklist
docs/API.md                  Endpoint and threshold reference
docs/DEPLOYMENT.md           Local, cluster, cloud, and recovery runbooks
docs/screenshots/            Illustrative dashboard preview
```

## Capstone and deployment notes

- **Report:** [docs/CAPSTONE.md](docs/CAPSTONE.md) includes the problem, architecture, implementation mapping, reproducible tests, verified CI results, limitations, and a ZOSIMA submission checklist. Add your student details and fresh environment screenshots before submission.
- **Kubernetes:** requires a cluster with Argo Rollouts, plus the documented ingress and Prometheus Operator components.
- **AWS:** Terraform is optional and billable. Review and narrow the EKS API endpoint CIDRs before applying; configure encrypted remote Terraform state for team/production use.
- **Production hardening:** add identity and access control, TLS, durable telemetry storage, calibrated real sensor inputs, managed secrets, alert delivery, backups, reviewed immutable Action pins, and metric-gated promotion.

The Compose stack is the recommended faculty demo: it runs locally without provisioning cloud infrastructure.
