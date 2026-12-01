# AquaPulse
## End-to-End DevOps Automation for Water-Quality Monitoring

| Submission detail | Value |
|---|---|
| Student name | _Enter your name_ |
| Student ID | _Enter your student ID_ |
| Course / section | _Enter course and section_ |
| Faculty | _Enter faculty name, if required_ |
| Submission date | _Enter date_ |
| GitHub repository | [github.com/nikhil965/capstone-project](https://github.com/nikhil965/capstone-project) |

> **Submission guidance:** This is the editable capstone report. Complete the student details, capture screenshots from your own running demo, export this Markdown to PDF if required, and upload the report and repository link to ZOSIMA. The repository's SVG dashboard is an illustrative preview, not a screenshot of a live deployment.

---

## Abstract

Software teams need a reliable way to move changes from source control to production while keeping releases observable, secure, and recoverable. This project demonstrates that lifecycle through AquaPulse, an educational water-quality monitoring application. A responsive dashboard presents sample station readings, zone-level filtering, and threshold alerts; a Flask API exposes the same data and Prometheus metrics.

The application is packaged as a non-root container. GitHub Actions verifies changes, scans dependencies and the built image, publishes commit-addressed images to GitHub Container Registry (GHCR), and creates an SPDX software bill of materials (SBOM). A Render Blueprint provides a direct path to a public demo after the repository owner authorizes a Render account. An optional GitHub OIDC deployment path applies Kubernetes manifests and waits for an Argo Rollouts canary. Prometheus, Grafana, JSON logs, health checks, and recovery instructions provide an operations view. Terraform describes an optional AWS VPC and EKS cluster.

The repository is reproducible locally with Python or Docker Compose and is also deployed as a public Render demo at [aquapulse-5ccc.onrender.com](https://aquapulse-5ccc.onrender.com). Its health endpoint and sample-reading API were checked after deployment. CI has verified the application checks, container build, and image scan. An AWS/Kubernetes cluster was not provisioned for this submission.

**Keywords:** DevOps, CI/CD, Docker, Kubernetes, Argo Rollouts, Terraform, Prometheus, Grafana, software supply chain.

## 1. Problem statement

Water-quality monitoring teams must identify measurements that warrant attention and deliver updates to monitoring software without introducing avoidable downtime. A dashboard alone does not demonstrate how the software is tested, secured, deployed, monitored, and recovered.

The capstone problem is therefore:

> How can a small monitoring application be delivered through a reproducible, observable, and security-conscious software lifecycle, from a code change through an optional production-style Kubernetes release?

AquaPulse answers this with a working sample-data application and an end-to-end automation design. Its scope is deliberately educational. It does not collect real sensor data, provide public-health guidance, persist telemetry, or replace certified environmental monitoring.

## 2. Objectives and acceptance criteria

| Objective | Acceptance evidence |
|---|---|
| Present water readings clearly | Responsive dashboard, site filter, health summary, station table, and attention list |
| Show station geography | Schematic India map and location labels for five fictional sample stations in five states |
| Explore water-quality trends | Interactive pH, turbidity, and temperature charts with selectable time ranges |
| Explain unusual values | Transparent threshold-based insights with findings and suggested verification steps |
| Export useful evidence | Downloadable PDF summary and formatted Excel workbook |
| Expose a stable service interface | Documented JSON API, liveness/readiness routes, analytics, insights, exports, and Prometheus metrics |
| Make development repeatable | Python quick start, Docker Compose stack, and documented verification commands |
| Verify changes automatically | GitHub Actions tests, Ruff, Bandit, pip-audit, container build, and Trivy image scan |
| Publish traceable release artifacts | Commit-SHA image in GHCR and downloadable SPDX SBOM |
| Demonstrate a safer rollout strategy | Kubernetes Argo Rollouts canary, readiness gates, pauses, and rollback history |
| Include operations visibility | Prometheus scrape configuration, provisioned Grafana dashboard, and structured application logs |
| Describe infrastructure as code | Optional versioned Terraform configuration for AWS networking and EKS |
| Document honest operating boundaries | Deployment prerequisites, recovery steps, costs, and non-production limitations |

## 3. System architecture

```mermaid
flowchart LR
  Developer[Developer commit / pull request] --> CI[GitHub Actions CI]
  CI --> Quality[pytest · Ruff · Bandit · pip-audit]
  CI --> ImageBuild[Docker build · Trivy scan]
  Quality --> GHCR[GHCR: immutable SHA image]
  ImageBuild --> GHCR
  GHCR --> Release[Release workflow · SPDX SBOM]
  Release --> OIDC[Optional GitHub OIDC to AWS]
  OIDC --> Rollout[Kubernetes · Argo Rollouts]
  Rollout --> App[AquaPulse Flask service]
  Browser[Operator browser] --> App
  App --> Metrics[/metrics/]
  App --> Logs[JSON logs to stdout]
  Metrics --> Prometheus[Prometheus]
  Prometheus --> Grafana[Grafana dashboard]
  Terraform[Optional Terraform VPC + EKS] -. billable infrastructure .-> Rollout
```

### 3.1 Components and responsibilities

| Component | Responsibility |
|---|---|
| AquaPulse web UI | Renders summary cards, sample readings, India map, interactive charts, explainable insights, and report links |
| Flask API | Serves health checks, summary, readings, alerts, synthetic analytics, rule-based insights, exports, and Prometheus metrics |
| Report generators | Creates a PDF station summary with ReportLab and a styled two-sheet Excel workbook with openpyxl |
| Docker image | Packages the app on Python 3.12 slim, installs pinned runtime dependencies, and runs Gunicorn as a non-root user |
| GitHub Actions CI | Runs tests and static/security checks on pull requests and pushes to `main`; builds and scans the image |
| GitHub Actions Release | Publishes commit-addressed GHCR image and SBOM; deployment job is conditional on explicit configuration |
| Render Blueprint | Creates an optional public demo service using the Dockerfile and `/healthz` check after account authorization |
| Kubernetes / Argo Rollouts | Runs three application replicas with probes and resource bounds; progresses the new revision through staged canary weights |
| Prometheus / Grafana | Scrapes application metrics and displays request rates and configured/attention sensor totals |
| Terraform | Describes optional AWS VPC, NAT gateway, EKS control plane, and managed worker nodes |

### 3.2 Design decisions

1. **Deterministic sample readings:** The dataset is bundled in the service so the main demo works without hardware, accounts, or network APIs. Fictional sample coordinates map to Dehradun (Uttarakhand), Shimla (Himachal Pradesh), Guwahati (Assam), Bhubaneswar (Odisha), and Bengaluru (Karnataka). These are not real installed sensor locations.
2. **Read-only API:** The demo does not accept sensor writes, reducing unnecessary state and input complexity for the capstone.
3. **Immutable release tags:** CI publishes a commit-SHA image; the deployment workflow renders that exact image into the Kustomize configuration rather than selecting a moving `latest` tag.
4. **Canary rollout:** Argo Rollouts increases traffic/replica weight in stages (20%, 50%, then 100%) with pauses. Probes prevent unready pods from serving; rollout history supports undo.
5. **Opt-in cloud deployment:** The local stack is the no-cost evaluation path. AWS is not provisioned automatically; Terraform and OIDC deployment require deliberate configuration and cloud-cost review.
6. **Transparent insights and synthetic trends:** Charts use generated points derived from the bundled readings; insights apply documented threshold rules. Neither feature is a sensor history or a generative AI diagnosis.

## 4. Application behavior and API

The dashboard displays five fictional stations across three watershed zones and five Indian states. The sample set includes four stations within the demo thresholds and one station with out-of-range pH and turbidity to make the attention workflow visible. The map is a hand-drawn schematic for visualizing approximate sample points, not a geographic boundary map.

| Measurement | Demonstration rule |
|---|---|
| pH | In range from 6.5 to 8.5, inclusive |
| Turbidity | Attention when greater than 5 NTU |
| Temperature | Attention when greater than 32 °C |

These are application-demo rules only; they are not medical, legal, regulatory, or safety recommendations.

| Route | Result |
|---|---|
| `GET /` | Dashboard page |
| `GET /healthz` | Liveness response |
| `GET /readyz` | Readiness response and configured station count |
| `GET /api/v1/summary` | Station, healthy, attention, and zone totals |
| `GET /api/v1/readings` | Readings and available zones |
| `GET /api/v1/readings?site=East%20Reach` | Readings for an exact, known zone |
| `GET /api/v1/alerts` | Out-of-range sample readings |
| `GET /api/v1/analytics?hours=24` | Synthetic pH/turbidity/temperature series (24, 72, or 168 hours) |
| `GET /api/v1/insights` | Transparent threshold findings and suggested checks |
| `GET /api/v1/reports/water-quality.pdf` | Downloadable PDF snapshot |
| `GET /api/v1/reports/water-quality.xlsx` | Downloadable Excel workbook |
| `GET /metrics` | Prometheus request counter and sensor gauges |

The API returns HTTP 400 for an unknown zone or unsupported analytics range and JSON 404 responses for unknown routes. Chart time series are generated from each sample's latest values to make trends interactive; they are not historic field observations. “Water intelligence” is a small, explainable rules engine—not an external AI model—and its recommended checks are not water-safety guidance. See [API.md](API.md) for request/response details and examples.

## 5. End-to-end delivery workflow

1. A developer pushes a branch or opens a pull request.
2. GitHub Actions installs the development dependencies and runs `pytest`, Ruff, Bandit, and `pip-audit`.
3. CI builds the Docker image and runs Trivy against OS and Python library packages, failing on unfixed HIGH or CRITICAL findings.
4. A push to `main` triggers the release workflow, which publishes a commit-SHA image to GHCR and uploads an SPDX SBOM artifact.
5. If the repository variable `DEPLOY_ROLE_ARN` is configured, the protected production job uses short-lived GitHub OIDC credentials to access AWS, applies the Kubernetes manifests, and waits for the canary rollout. Without that variable, deployment is skipped.
6. Prometheus scrapes `/metrics`; Grafana displays the provisioned dashboard. JSON logs are written to stdout for container and cluster log collection.
7. If a rollout is unhealthy, the operator investigates probes, logs, and dashboards, then uses Argo Rollouts undo to restore the previous revision.

For a public demonstration without AWS, the repository owner can authorize Render using the README's **Deploy to Render** button. That service is separate from the GitHub Kubernetes release workflow and is not created until the Render Blueprint is confirmed.

### Workflow triggers

| Workflow | Trigger | Main output |
|---|---|---|
| `CI` | Pull request; push to `main` | Test and security results; image build and vulnerability scan |
| `Release` | Push to `main`; manual dispatch | GHCR image and SBOM; optional configured deployment |
| Dependabot | Scheduled dependency checks | Update pull requests for Python, Actions, Docker, and Terraform |

## 6. Security and reliability controls

### Implemented controls

- Runtime dependencies are pinned; CI audits Python dependencies.
- CI scans the built image for HIGH and CRITICAL vulnerabilities. The image build upgrades OS packages to include current security updates.
- The application container runs as an unprivileged user.
- Kubernetes pods use a restricted namespace policy, non-root execution, a read-only root filesystem, dropped Linux capabilities, disabled privilege escalation, and a RuntimeDefault seccomp profile.
- CPU and memory requests/limits are set; liveness and readiness probes are configured.
- The Kubernetes service account token is not mounted into the application pod.
- GitHub Actions uses least-privilege job permissions. Optional AWS deploy uses OIDC instead of stored AWS access keys.
- Application request logs are structured JSON and record route templates rather than query strings.
- Three rollout revisions are retained; canary pauses and `maxUnavailable: 0` support safer progression and recovery.
- Dependabot monitors dependency and infrastructure automation updates.

### Boundaries and remaining production work

The demo has no user authentication, authorization, write endpoint, TLS termination, persistent store, real instrument integration, notification channel, or backup mechanism. The Compose Grafana password is intentionally a public demo credential. The optional Terraform EKS endpoint defaults to public access; narrow the allowed CIDRs before applying outside a disposable demo. Terraform state defaults to local and should be moved to an encrypted, access-controlled backend with locking for team use.

The CI scan is evidence about the image at a point in time, not a security certification. Third-party Actions are referenced by version tags rather than immutable SHAs; production hardening should review and pin their full commit hashes. Canary pauses are timed; this configuration does not automatically evaluate application-specific Prometheus error-rate or latency gates.

For real monitoring, add calibrated instruments, authenticated ingestion, validated domain thresholds, persistent and backed-up telemetry storage, access control, TLS, alert delivery, audit retention, operational ownership, and regulatory review.

## 7. Reproduction instructions

### 7.1 Run the app and tests with Python

From the repository root (Python 3.11+):

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
pytest -q
ruff check .
bandit -q -r aquapulse
pip-audit -r requirements.txt
python -m aquapulse
```

On Windows, activate the environment using `.venv\Scripts\Activate.ps1`.

### 7.2 Run the integrated local stack

Requires Docker Engine and Docker Compose:

```bash
docker compose up --build
```

Open the app at `http://localhost:8080`, Prometheus at `http://localhost:9090`, and Grafana at `http://localhost:3000`. Test service endpoints:

```bash
curl -fsS http://localhost:8080/healthz
curl -fsS http://localhost:8080/api/v1/summary
curl -fsS http://localhost:8080/metrics
```

Compose binds its published demo ports to loopback. The password is public demo material; do not expose Grafana without replacing it. Additional cluster and AWS steps are in [DEPLOYMENT.md](DEPLOYMENT.md).

## 8. Test plan and verified results

### 8.1 Application tests

The automated tests exercise:

1. Liveness and readiness JSON responses.
2. Dashboard, CSS, and JavaScript asset delivery.
3. Consistency between sensor totals and healthy/attention counts.
4. Filtering by known site; India state data and rejection of an unknown site.
5. Analytics series shape, supported time ranges, and invalid-range handling.
6. Rule-based insight explanations and recommendations.
7. Valid PDF download and Excel workbook structure/content.
8. Alert creation, Prometheus metrics, security response headers, and JSON 404 behavior.

### 8.2 Recorded outcomes

The following results are from the committed GitHub revision and actual workflow runs, not estimates:

| Validation | Recorded result | Evidence |
|---|---|---|
| Application tests | **Passed: 10 tests** | [CI run 46641031819](https://github.com/nikhil965/capstone-project/actions/runs/46641031819) |
| Ruff lint | **Passed** | Same CI run |
| Bandit source scan | **Passed** | Same CI run |
| Python dependency audit | **Passed; no known vulnerabilities** | Same CI run |
| Docker image build | **Passed** | Same CI run |
| Trivy image scan | **Passed; no blocking HIGH/CRITICAL findings** | Same CI run |
| Release image and SBOM | **Passed** | [Release run 46641031818](https://github.com/nikhil965/capstone-project/actions/runs/46641031818) |
| Local HTTP smoke test | **Passed**: app endpoints and report downloads | Automated application tests |
| Public Render service | **Previous revision still serving**: `/healthz` works, but new analytics route returns 404 | [Open deployed app](https://aquapulse-5ccc.onrender.com) |
| Kubernetes canary in AWS | **Not run** | Deployment is opt-in and no cluster was provisioned |
| Terraform plan/apply | **Not run** | AWS infrastructure is optional and billable |

The compose file, YAML manifests, dashboard JSON, and browser JavaScript syntax were validated locally. A local Docker image build was not available because package-index networking from the local Docker build environment timed out; the GitHub-hosted Docker build and Trivy scan completed successfully. Terraform CLI was not installed in the local workspace, so this report does not claim `terraform validate` or an AWS apply.

The existing public service at [aquapulse-5ccc.onrender.com](https://aquapulse-5ccc.onrender.com) responds to `/healthz`, but the feature revision's new analytics route returned 404 during verification. The new revision is pushed and its GitHub CI and release workflows passed; confirm the Render deployment finishes before presenting the new features as live. The free instance may sleep when idle, so its first request after inactivity may take longer.

### 8.3 Screenshot and evidence checklist

![Illustrative AquaPulse dashboard preview](screenshots/dashboard.svg)

The image above is a designed dashboard preview committed to the project. For a faculty submission, capture fresh screenshots from your own run and add them to this report or upload them alongside it:

- [ ] Capture the live dashboard at [aquapulse-5ccc.onrender.com](https://aquapulse-5ccc.onrender.com) with summary cards, station table, and attention alert visible.
- [ ] Grafana AquaPulse operations dashboard with Prometheus data.
- [x] Passing [GitHub Actions CI run](https://github.com/nikhil965/capstone-project/actions/runs/46641031819) showing both test and container jobs.
- [x] Successful [Release workflow](https://github.com/nikhil965/capstone-project/actions/runs/46641031818) showing image publication and SBOM artifact.
- [ ] (Optional) Argo Rollouts canary progressing in a configured Kubernetes cluster.
- [ ] Add actual student/course details to the submission header.

Do not label the preview as a screenshot of a running cluster. The canary and AWS infrastructure screenshots are optional because cloud deployment is not enabled by default and may incur costs.

## 9. Operational recovery

1. Inspect rollout and pod readiness: `kubectl -n aquapulse argo rollouts get rollout aquapulse` and `kubectl -n aquapulse get pods`.
2. Review recent logs: `kubectl -n aquapulse logs -l app.kubernetes.io/name=aquapulse --since=15m`.
3. Check Prometheus target health and the Grafana AquaPulse dashboard.
4. For a failed release, run `kubectl -n aquapulse argo rollouts undo aquapulse`, then confirm the prior revision becomes healthy.
5. Remember that sample readings are in memory. This demo has no production data-recovery or backup path.

## 10. Limitations and future enhancements

| Current limitation | Reasonable next step |
|---|---|
| In-memory, fictional readings | Integrate authenticated sensor ingestion and a durable time-series store |
| No authentication or user roles | Add identity provider integration, authorization policy, and audit events |
| No notifications | Route validated alerts to an owned notification system with deduplication |
| Timed canary pauses only | Add Argo Rollouts analysis templates using Prometheus error-rate and latency SLOs |
| Optional AWS endpoint is public by default | Restrict CIDRs or run a private endpoint with an in-network deployment runner |
| Terraform local state default | Configure remote encryption, versioning, and state locking |
| Demo ingress hostname and controller assumptions | Configure DNS, certificate management, ingress policy, and cluster-specific selectors |
| Static screenshots | Capture live app, Grafana, CI, and canary evidence for each evaluation run |

## 11. Conclusion

AquaPulse demonstrates the main stages of an end-to-end DevOps lifecycle in one accessible project: source control, automated verification, vulnerability scanning, immutable container publication, optional infrastructure provisioning, canary-based Kubernetes deployment, metrics, logs, and rollback guidance. Its local Compose stack provides a repeatable demonstration without cloud setup, while CI results provide verifiable evidence of the tested application and container path.

The project also makes its boundaries explicit. A successful demonstration pipeline does not turn fictional readings into operational water-quality data, nor does it replace authentication, durable storage, expert-reviewed thresholds, or a production security review. Those additions are essential before adapting the capstone to a real monitoring service.

## 12. Final ZOSIMA checklist

- [ ] Enter name, student ID, course, faculty, and submission date.
- [ ] Confirm the [GitHub repository](https://github.com/nikhil965/capstone-project) is accessible to faculty.
- [ ] Upload this completed report (PDF if required) and the project link.
- [ ] Attach fresh dashboard and Grafana screenshots from your local Compose run.
- [x] Include the passing [CI run](https://github.com/nikhil965/capstone-project/actions/runs/46641031819) and [Release run](https://github.com/nikhil965/capstone-project/actions/runs/46641031818).
- [ ] Do not claim AWS or Kubernetes deployment unless you actually provision and verify it.
