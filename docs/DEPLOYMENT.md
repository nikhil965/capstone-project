# Deployment and operations

## Local observability stack

Run `docker compose up --build`. The Python service exports `/metrics`; Prometheus scrapes it every 15 seconds and Grafana loads its datasource and AquaPulse dashboard automatically. The application writes structured JSON logs to stdout/stderr, which Docker retains and Kubernetes log agents can collect.

Compose binds demo services to the local loopback interface. The Grafana demo password is public and must be changed before exposing that service. Configure `GRAFANA_PASSWORD` in a local `.env` file to override it.

## Public demo deployment on Render

The Render Blueprint in `render.yaml` is deployed at [https://aquapulse-5ccc.onrender.com](https://aquapulse-5ccc.onrender.com). The live `/healthz` endpoint and sample-reading API were verified. The service builds the Dockerfile, uses Render's assigned `PORT`, and checks `/healthz`. For a new Render instance, click **Deploy to Render** in the README, authorize access to this GitHub repository, and confirm the Blueprint.

The free instance may sleep when idle, so the first request can take longer while it starts. The app uses sample data only; it has no authentication or persistent storage. Do not use the public service for sensitive or production data without adding the required controls.

The dashboard map, trend history, and reports are generated from fictional sample station data. The insights endpoint is a deterministic rules engine, not a connected AI model.

## Kubernetes prerequisites

- A Kubernetes cluster and `kubectl` context with namespace-scoped deployment permissions.
- Argo Rollouts controller and its `kubectl-argo-rollouts` plugin.
- NGINX Ingress Controller and Prometheus Operator (for the included Ingress and ServiceMonitor).
- An ingress DNS record/TLS termination configured for your environment. Change `aquapulse.example.com` in `deploy/kubernetes/ingress.yaml`.
- A GHCR package visible to the cluster; for a private package, configure `imagePullSecrets` using a least-privilege read-only token.

Apply and inspect:

```bash
kubectl apply -k deploy/kubernetes
kubectl -n aquapulse get pods,services,ingress
kubectl -n aquapulse port-forward service/aquapulse 8080:80
kubectl -n aquapulse argo rollouts get rollout aquapulse --watch
```

Kustomize references `ghcr.io/nikhil965/capstone-project:latest` for a manual demo. Prefer immutable commit-SHA tags for an actual release. The canary gradually adjusts replica weight (20%, 50%, then 100%) with pauses; it preserves old replicas during rollout, uses readiness/liveness probes, and retains three revisions. To roll back, run `kubectl -n aquapulse argo rollouts undo aquapulse`.

The included ServiceMonitor assumes a Prometheus Operator installation with the `release: prometheus` selector label. Update that selector to match your Prometheus installation.

## GitHub Actions release / CD

The `Release` workflow publishes `ghcr.io/<owner>/<repository>:sha-<commit>` and `:latest` on pushes to `main`. Publishing produces an SPDX SBOM artifact. Deployment runs only when the repository variable `DEPLOY_ROLE_ARN` is set; it uses GitHub OIDC (no stored AWS access keys), renders the immutable commit image tag into the Kustomize overlay, applies the manifests, and waits for the Argo Rollouts canary.

Configure these repository variables and AWS trust/permissions before enabling production deploys:

| Variable | Example |
|---|---|
| `DEPLOY_ROLE_ARN` | `arn:aws:iam::123456789012:role/aquapulse-github-deploy` |
| `AWS_REGION` | `us-west-2` |
| `EKS_CLUSTER_NAME` | `aquapulse` |

The IAM role trust policy must restrict `token.actions.githubusercontent.com` to this repository and the `main` branch, with `aud` set to `sts.amazonaws.com`. Grant only the EKS access entry/RBAC permissions needed to update the AquaPulse namespace and rollouts. Configure GHCR package visibility/pull access for the target cluster. Pin third-party Actions to reviewed commit SHAs in production.

The workflow waits through the 20% and 50% canary pauses before reporting success; it does not skip directly to full promotion. Review application health and Grafana during those windows; use manual promotion or a rollout analysis policy if human approval or metric-gated promotion is required. GitHub protected environments can require approvals.

## AWS infrastructure (optional, billable)

Terraform in `infra/terraform/` creates a VPC, NAT gateway, EKS control plane, and two managed `t3.medium` worker nodes by default. These resources incur charges. The EKS API endpoint is public for compatibility with the GitHub-hosted deployment runner; authentication is still IAM-backed. Restrict the endpoint CIDRs to your admin/deployment egress ranges, or use a private endpoint and a runner inside the VPC, before production use.

```bash
cd infra/terraform
terraform init
terraform fmt -check
terraform validate
terraform plan
# Review the plan carefully, then:
terraform apply
aws eks update-kubeconfig --region us-west-2 --name aquapulse
```

Set `TF_VAR_aws_region`, `TF_VAR_cluster_name`, or `TF_VAR_cluster_endpoint_public_access_cidrs` (for example, `["203.0.113.42/32"]`) to customize. The CIDR default is open for a first-time demo and should be narrowed before applying to production. Terraform state defaults to local; configure a private, encrypted remote backend with locking before team/production use. Destroy the stack with `terraform destroy` only when intentionally retiring the environment; this deletes its infrastructure and cluster data.

## Incident / recovery quick checks

1. Check `kubectl -n aquapulse argo rollouts get rollout aquapulse` and `kubectl -n aquapulse get pods`.
2. Inspect recent structured logs: `kubectl -n aquapulse logs -l app.kubernetes.io/name=aquapulse --since=15m`.
3. Inspect the Grafana AquaPulse dashboard and Prometheus target health.
4. If the release is unhealthy, `kubectl -n aquapulse argo rollouts undo aquapulse`; verify readiness and traffic.
5. Sample readings are deterministic and in-memory, not durable production telemetry. Back up or persist real sensor data in a managed database before using the design for live monitoring.
