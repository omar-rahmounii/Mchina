# Mchina — DevOps Engineering Project

**Mchina** is a Morocco trip-planning and carpool-matching web application (FastAPI + React/TypeScript/Vite + PostgreSQL + Redis) transformed into a **secure, automated, containerized, observable, and Kubernetes-deployable** workload.

> The primary focus of this repository is **DevOps engineering**: containerization, CI/CD, shift-left security, Infrastructure as Code, configuration management, Kubernetes multi-environment orchestration, observability, and reliability engineering.

---

## Architecture Overview

```mermaid
flowchart LR
    Dev["Developer"] -->|push / PR| GH["GitHub Repository"]
    GH -->|Triggers| GHA["GitHub Actions CI/CD"]
    GHA --> Sec["Gitleaks · Trivy · SonarQube Cloud"]
    GHA --> QA["Ruff · Pytest · ESLint · TSC · Vite Build"]
    GHA -->|Push immutable sha-* tags| GHCR["GitHub Container Registry (GHCR)"]
    GHA -->|main auto to dev · staging/prod manual| K3s["Azure VM (Ubuntu 24.04 + K3s)"]

    subgraph AZ["Azure $100 Budget Deployment"]
        TF["Terraform (VNet, NSG, VM, Public IP, encrypted OS disk)"] --> K3s
        ANS["Ansible (OS hardening, UFW, fail2ban, K3s)"] --> K3s
        subgraph Apps["K3s Namespaces: dev / staging / prod"]
            ING["Traefik Ingress"] --> FE["Frontend (Unprivileged Nginx + React SPA)"]
            FE -->|/api proxy| BE["Backend (FastAPI, non-root)"]
            BE --> PG["PostgreSQL 16 (StatefulSet + PVC)"]
            BE --> RD["Redis 7 (Cache + DB fallback)"]
        end
        subgraph Mon["Namespace: monitoring"]
            PROM["Prometheus"] --> AM["Alertmanager"]
            PROM --> GRAF["Grafana"]
            ALLOY["Grafana Alloy"] --> LOKI["Loki"] --> GRAF
        end
    end
```

### Key Design Decisions
- **One immutable frontend image:** React is built once with `VITE_API_URL=/api`. Unprivileged Nginx strips `/api/` and reverse-proxies to `BACKEND_URL`, so the exact same image promotes across `dev` → `staging` → `prod`.
- **Graceful degradation:** Redis is a soft dependency. If Redis goes down, `GET /ready` stays `200` (`redis: "degraded"`) and `GET /public-searches` transparently falls back to PostgreSQL with bounded timeouts.
- **Zero secrets in Git/images:** All runtime credentials come from `.env` (local) or Kubernetes `Secret` / GitHub Secrets (cloud). Legacy pre-DevOps commits are documented in `.gitleaks.toml` and scoped strictly by commit SHA.
- **Cost-conscious cloud:** Single Azure VM running K3s with `local-path` PVCs. The current demo uses `Standard_B2as_v2`; Azure Blob remote state is documented as an optional backend but is not configured by default.

---

## Repository Structure

```text
Mchina/
├── .github/workflows/
│   ├── ci.yml                     # Gitleaks, Ruff, Pytest+cov, ESLint, Vite build, SonarQube, Trivy, GHCR
│   └── cd.yml                     # dev/staging promotion, prod manual approval, rollback workflow
├── backend/
│   ├── Dockerfile                 # Multi-stage python:3.12-slim, non-root (UID 10001), HEALTHCHECK
│   ├── pyproject.toml             # Ruff & pytest configuration
│   ├── requirements.txt           # Bounded runtime dependencies (incl. python-multipart, metrics)
│   ├── requirements-dev.txt       # Test & lint dependencies (excluded from production image)
│   ├── .env.example               # Backend env template
│   └── tests/                     # Unit & API tests (conftest.py, test_astar.py, test_api.py)
├── frontend/
│   ├── Dockerfile                 # Multi-stage node:22-alpine -> nginx-unprivileged (UID 101)
│   ├── nginx.conf                 # SPA routing, /api/ proxy, security headers, blocks /api/metrics
│   └── src/                       # React 19 + TypeScript + Vite SPA
├── infra/
│   ├── terraform/
│   │   ├── modules/network/       # Azure VNet, subnet, and least-privilege NSG
│   │   ├── modules/compute/       # Ubuntu 24.04 Azure VM, encrypted OS disk, static public IP
│   │   └── environments/main/     # Root stack, backend.tf.example, terraform.tfvars.example
│   └── ansible/
│       ├── playbooks/site.yml     # Server hardening + K3s installation
│       └── roles/{common,k3s}/    # Apt updates, SSH hardening, fail2ban, UFW, pinned K3s
├── k8s/
│   ├── base/                      # App Deployments, Postgres StatefulSet, Redis, Ingress, RBAC, NetworkPolicies
│   ├── overlays/{dev,staging,prod}/ # Namespace, image tag, host, ENV, replica & PVC overrides
│   └── monitoring/                # Prometheus, Alertmanager, alert rules, Loki, Alloy, Grafana + dashboard
├── docs/
│   ├── deployment-runbook.md      # Step-by-step deploy, verify, troubleshoot & rollback guide
│   └── demo-checklist.md          # Complete guide for presenting & demonstrating to your professor
├── docker-compose.yml             # Local full-stack environment with healthchecks & volumes
├── .env.example                   # Root Compose env template
├── .gitleaks.toml                 # Scoped Gitleaks config (full scan on all new commits)
└── sonar-project.properties       # SonarQube Cloud configuration
```

---

## Local Quickstart (Docker Compose)

1. Copy the root environment template and generate strong local secrets:
   ```bash
   cp .env.example .env
   # Set POSTGRES_PASSWORD and SECRET_KEY inside .env
   ```
2. Build and start the full stack (waits until all 4 containers pass healthchecks):
   ```bash
   docker compose up --build -d --wait
   ```
3. Verify services:
   - Frontend (via Nginx): `http://localhost:8080`
   - Proxied API health: `http://localhost:8080/api/health`
   - Proxied API readiness: `http://localhost:8080/api/ready`
   - Backend metrics (direct local only; blocked externally on `/api/metrics`): `http://localhost:8000/metrics`
4. Stop cleanly (add `-v` to wipe DB/Redis volumes):
   ```bash
   docker compose down
   ```

---

## Quality Checks & Testing

### Backend (from `backend/`)
```bash
ruff check .
pytest -v
```

### Frontend (from `frontend/`)
```bash
npm ci
npm run lint
npm run build
```

### Kubernetes Manifest Validation
```bash
kubectl kustomize k8s/overlays/dev
kubectl kustomize k8s/overlays/staging
kubectl kustomize k8s/overlays/prod
kubectl kustomize k8s/monitoring
```

---

## CI/CD, Infrastructure, and Observability

- **CI Pipeline** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)): Gitleaks → Ruff & Pytest (coverage XML) + ESLint & Vite Build → SonarQube Cloud (when `SONAR_TOKEN` is set) → Docker build + Trivy (`HIGH`/`CRITICAL`) → push immutable `sha-<short>` tags to GHCR.
- **CD & Rollback Pipeline** ([`.github/workflows/cd.yml`](.github/workflows/cd.yml)): successful `main` builds auto-deploy to `dev` using a self-hosted runner; staging/prod are dispatched manually, with required reviewer approval for prod. Rollback is also manual.
- **Observability Stack** ([`k8s/monitoring/`](k8s/monitoring/)):
  - **Metrics:** FastAPI `/metrics` (`prometheus-fastapi-instrumentator`) scraped by **Prometheus** across `dev`, `staging`, and `prod`.
  - **Logs:** **Grafana Alloy** collects pod logs via the Kubernetes API (no privileged `hostPath` mounts) and pushes to **Loki** (`tsdb` / `v13`, 7-day retention).
  - **Dashboards:** **Grafana** ships with pre-provisioned Prometheus/Loki datasources and the **Mchina Overview** dashboard.
  - **Alerts:** **Alertmanager** receives `MchinaBackendDown`, `MchinaHighHttp5xxRate`, `MchinaHighCpuUsage`, and `MchinaHighMemoryUsage`.

---

## Documentation

- [Deployment, Troubleshooting & Rollback Runbook](docs/deployment-runbook.md)
- [Professor Presentation & Live Demo Guide](docs/demo-checklist.md)

---

## Security Highlights

- Non-root containers everywhere: backend `10001`, frontend `101`, Redis `999`, Prometheus/Alertmanager `65534`, Loki `10001`, Alloy `473`, Grafana `472`.
- Kubernetes `NetworkPolicy` default-deny ingress per namespace + least-privilege `ServiceAccount` / RBAC.
- HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) and external `/api/metrics` blocked (`403`).
- Azure VM uses SSH key authentication and encrypted managed disks, and restricts SSH (`22`) and K3s API (`6443`) to `admin_cidr` only.
- Note: Rotate any local/shared passwords used prior to DevOps hardening and enable `exit-code: "1"` in Trivy after triaging upstream npm/base-image advisories.
