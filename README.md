# AquaPulse

**Water quality, at a glance.** AquaPulse is a self-contained monitoring dashboard and DevOps capstone: sample sensor data flows through a documented API, a secure container, automated CI/CD, a Kubernetes canary rollout, and Prometheus/Grafana.

![AquaPulse monitoring dashboard](docs/screenshots/dashboard.svg)

## Run it

**Quick start (Python 3.11+):**

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m aquapulse
```

Open [http://localhost:8080](http://localhost:8080). The dashboard uses deterministic demonstration readings; no sensor hardware or API keys are needed.

**Docker Compose (app + Prometheus + Grafana):**

```bash
docker compose up --build
```

- Dashboard: http://localhost:8080
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (demo login `admin` / `aquapulse-demo`; change for non-local use)

Stop with `docker compose down`.

## Verify

```bash
pip install -r requirements-dev.txt
pytest -q
ruff check .
bandit -q -r aquapulse
```

See [API reference](docs/API.md), [architecture and capstone report](docs/CAPSTONE.md), and [deployment guide](docs/DEPLOYMENT.md). All paths and commands assume the repository root.

## Delivery lifecycle

1. Push or open a pull request: GitHub Actions runs tests, lint, dependency/security checks, and a container build/scan.
2. Push to `main`: the release workflow publishes an immutable SHA-tagged image to GHCR and records an SBOM.
3. Configure the optional AWS OIDC deployment prerequisites in the deployment guide: the same workflow applies the Kubernetes manifests and waits for the Argo Rollouts canary to complete.
4. Prometheus scrapes application metrics; Grafana ships with an importable dashboard. JSON logs are written to container stdout/stderr for cluster log collectors.

## Repository map

```text
aquapulse/                  Flask API, sample telemetry, metrics, web UI
tests/                      Endpoint and behavior tests
.github/workflows/          CI security gates and image release / deployment
deploy/kubernetes/          Namespace, canary rollout, services, ingress, monitoring
deploy/monitoring/          Prometheus scrape config and Grafana dashboard
infra/terraform/             AWS EKS infrastructure (opt-in)
docs/                       Capstone report, API and operational runbooks
```

The local Compose stack is intended for evaluation and development. AWS resources are **not** created by a workflow or by `docker compose`; Terraform deployment is opt-in and incurs cloud costs.
