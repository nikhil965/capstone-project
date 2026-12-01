# AquaPulse: End-to-End DevOps Automation Capstone

**Project:** AquaPulse — Water Quality Monitoring and Delivery Platform

**Repository:** [github.com/nikhil965/capstone-project](https://github.com/nikhil965/capstone-project)

**Student:** _Add your name and student ID before submission_
**Submission note:** This Markdown report is the editable capstone document. Export or upload it to ZOSIMA with the repository link and screenshots from your own running environment.

## 1. Problem statement

Water-quality teams need a quick way to understand sensor readings, locate out-of-range values, and deliver monitoring software without risky manual releases. A useful capstone should demonstrate more than a dashboard: it should show how a code change becomes a tested, scanned artifact, how that artifact is deployed safely, and how operators observe or recover it.

AquaPulse solves this educational use case with an accessible monitoring UI and sample water sensor API, backed by an automated container-to-Kubernetes delivery workflow. It is intentionally a demonstration system: its sample data and thresholds are not regulatory guidance, and it is not a substitute for certified instruments or emergency monitoring.

## 2. Goals and success criteria

- Give operators a responsive overview of station health, readings, zones, and alerts.
- Expose documented, tested health, readiness, telemetry, and Prometheus metrics endpoints.
- Make local evaluation reproducible using Python or Docker Compose.
- Automate tests, linting, dependency review, security scanning, image publication, and optional cluster deployment.
- Use non-root containers, restricted Kubernetes security context, probes, resource bounds, and a staged canary.
- Provide operational evidence and recovery instructions suitable for a capstone review.

## 3. Architecture and design

```mermaid
flowchart LR
  Dev[Developer commit / pull request] --> CI[GitHub Actions: pytest, Ruff, Bandit, pip-audit, Trivy]
  CI --> Registry[GitHub Container Registry: SHA-tagged image + SBOM]
  Registry --> CD[Release workflow with GitHub OIDC]
  CD --> Rollout[Argo Rollouts canary on Kubernetes]
  Rollout --> App[AquaPulse Flask API + web dashboard]
  App --> Prom[Prometheus scrape /metrics]
  Prom --> Grafana[Grafana operations dashboard]
  App --> Logs[Structured JSON stdout/stderr]
  Terraform[Terraform: VPC + EKS] -. optional, billable .-> Rollout
```

The application separates the dashboard, API, and health/metrics routes while keeping the sample telemetry read-only and deterministic. The service runs with Gunicorn in a minimal Python image. Kubernetes uses an Argo Rollouts `Rollout` rather than a plain Deployment: canary replica weight progresses through 20%, 50%, and 100% with pauses. A stable Kubernetes Service serves ready pods; probes and `maxUnavailable: 0` protect availability during progression.

Terraform provisions an optional AWS VPC/EKS target. GitHub deployment is disabled unless `DEPLOY_ROLE_ARN` is configured, then authenticates with short-lived OIDC credentials. The local Compose stack provides an inexpensive path to demonstrate the app and observability without AWS.

## 4. Implementation

| Capability | Implementation evidence |
|---|---|
| Version control | GitHub repository, readable source tree, CI triggered on pull requests and `main` |
| Application | `aquapulse/`: responsive HTML/CSS/JS dashboard; Flask JSON API; filtered sensor readings and alerts |
| Containerization | `Dockerfile`: Python 3.12 slim base, unprivileged user, Gunicorn, healthcheck; `.dockerignore` |
| CI/CD | `.github/workflows/ci.yml` and `release.yml`; tests/scans, GHCR SHA tags, SBOM, optional OIDC deploy |
| Orchestration | `deploy/kubernetes/`: restricted namespace, health probes, resource bounds, Service, Ingress, ServiceMonitor |
| Advanced deployment | Argo Rollouts canary with staged replica weights, pauses, rollback history |
| Infrastructure as code | `infra/terraform/`: versioned VPC and EKS modules, private worker subnets, configurable inputs |
| Monitoring | `/metrics`, Prometheus scrape config, Grafana datasource and provisioned operations dashboard |
| Logging | Structured JSON request logs on stdout/stderr, with bounded route labels and no query-string logging |
| Security | Container non-root/read-only posture, dropped capabilities, restricted pod security, dependency and image scans |
| Recovery | Argo Rollouts undo, health/readiness endpoints, runbook, Terraform state and data durability caveats |

API contracts and threshold definitions are in [API.md](API.md); local, Kubernetes, cloud, and incident steps are in [DEPLOYMENT.md](DEPLOYMENT.md).

## 5. Reproduction and testing

### Local application

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
ruff check .
bandit -q -r aquapulse
python -m aquapulse
```

### Integrated local stack

```bash
docker compose up --build
curl -fsS http://localhost:8080/healthz
curl -fsS http://localhost:8080/api/v1/summary
curl -fsS http://localhost:8080/metrics
```

Open the dashboard at `http://localhost:8080`, Prometheus at `http://localhost:9090`, and Grafana at `http://localhost:3000`. To capture evidence for ZOSIMA, add screenshots of the rendered dashboard, Grafana AquaPulse dashboard, passing CI run, and (if available) a canary progressing in Argo Rollouts. The repository includes an illustrative dashboard preview at `docs/screenshots/dashboard.svg`; capture a fresh browser screenshot from the running deployment for environment-specific evidence.

### Results

The automated tests check liveness/readiness, summary consistency, zone filtering and invalid-zone handling, alert generation, Prometheus metrics, security response headers, and JSON 404 behavior. CI additionally runs Ruff, Bandit, dependency auditing, a container build, and a Trivy HIGH/CRITICAL scan. Record the actual result from your run here before submission:

| Check | Result / run link |
|---|---|
| `pytest -q` | _Fill with local/CI result_ |
| `ruff check .` | _Fill with local/CI result_ |
| Bandit and `pip-audit` | _Fill with CI result_ |
| Docker build and Trivy | _Fill with CI result_ |
| Kubernetes canary | _Fill if a cluster was provisioned_ |

## 6. Security, limitations, and ethics

CI checks known dependency and image vulnerabilities, but scanner output is time-dependent and a passing scan is not a security certification. The demo has no login, write endpoint, TLS termination, persistent store, or real sensor integration. Protect it behind an authenticated gateway before exposure; replace demo credentials, restrict package visibility, use a remote encrypted Terraform backend, and scope the OIDC role narrowly. Pin Actions by commit SHA for production supply-chain hardening.

Sample readings, alert limits, and status are illustrative. Real deployment requires validated sensor calibration, data provenance, regulatory review, an auditable data store, authentication/authorization, alert delivery, backups, and incident response with domain experts.

## 7. Conclusion

AquaPulse demonstrates the full delivery path from version-controlled code to an observable Kubernetes release. It combines a usable monitoring surface with automated verification, secure-by-default container and pod settings, staged canary deployment, metrics, structured logs, and infrastructure as code. The local stack makes the result repeatable for evaluation, while the report and runbook document the additional safeguards needed before real-world use.

## 8. Submission checklist

- [ ] Add student name, student ID, course, and date above.
- [ ] Confirm the GitHub repository is accessible to faculty.
- [ ] Run the local tests and paste actual results in Section 5.
- [ ] Attach fresh screenshots/results from the running system and CI.
- [ ] Upload this completed report and project link to ZOSIMA.
