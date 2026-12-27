# Mchina — Professor Live Demo & Presentation Guide

A practical, step-by-step playbook (approx. **12–15 minutes**) to present and prove your DevOps engineering work clearly to your professor.

---

## Before You Walk Into the Room (Pre-Demo Setup — 10 Minutes Prior)

### Checklist
- [ ] Push latest commits to GitHub so **CI Pipeline** has at least one green run on `main`.
- [ ] Open these browser tabs in order:
  1. GitHub repository (`README.md` Mermaid diagram visible)
  2. GitHub **Actions → CI Pipeline** (latest run showing Gitleaks, tests, Trivy, GHCR)
  3. GitHub **Packages** (`mchina-backend` and `mchina-frontend` with `sha-*` tags)
  4. GitHub **Settings → Environments → prod** (showing **Required reviewers** enabled)
  5. SonarQube Cloud dashboard (if configured with `SONAR_TOKEN`)
  6. Local app running at `http://localhost:8080` (**Docker Compose fallback ready even if university Wi-Fi fails!**)
  7. *(If Azure/K3s is live)* Port-forwarded tabs: Grafana (`:3000`), Prometheus (`:9090`), Alertmanager (`:9093`)
- [ ] Have a clean terminal open at the repo root (`Mchina/`).
- [ ] Never show `.env` contents or any real token/password on the projector!

## Assignment Rubric Readiness

This is an honest status check against the EMSI brief. The latest observed CD run deployed successfully to `dev`; that does not mean every rubric item is complete.

| Rubric area | Status | Evidence / remaining work |
|---|---|---|
| Git repository and application | **Done** | Personal public GitHub repository; FastAPI + React app is containerized. Only `main` exists, and GitHub reports it is not protected. |
| CI-01: push / merge-request pipeline | **Mostly done** | GitHub Actions runs on pushes and PRs targeting configured branches. Demonstrated on `main`; add branch protection and a regular feature-branch/PR workflow. |
| CI-02: tests and coverage | **Done** | Backend lint/tests and coverage report; frontend lint, type-check, and build pass in the observed CI run. |
| CI-03: static quality analysis | **Partial** | SonarCloud analysis exists, but the latest quality-gate status is failing with Security Rating E. Do not describe the quality gate as passing. |
| CI-04: versioned container images | **Done** | CI builds, scans, and publishes SHA-tagged backend/frontend images to public GHCR packages. |
| CD-01: automatic recette, manual production | **Partial** | A successful `main` build auto-deploys to `dev`. The rubric asks for automatic recette/staging and manual production approval; staging is not automatic. Confirm production reviewers are configured. |
| CD-02: rollback under five minutes | **Partial** | A rollback workflow exists. Time and demonstrate a rollback in `dev`; no timed proof is recorded yet. |
| IaC-01–05: Terraform and Ansible | **Partial** | Terraform provisions Azure networking, VM, disk, and IP; Ansible installs/hardens K3s. The Azure Blob backend is only an example, so Terraform state is local. Full recreation still needs multiple manual steps, including secrets and Kubernetes apply. |
| Cloud/Kubernetes | **Partial** | `dev`, `staging`, and `prod` manifests exist; only `dev` is confirmed live. Health probes, resource limits, ingress, Secrets, RBAC, and NetworkPolicies are configured. No HPA or ingress TLS configuration was found. |
| Monitoring and logs | **Partial** | Prometheus, Grafana, Loki, Alloy, and four alert rules are defined, but live deployment and testing of at least three alerts are not confirmed. Alertmanager has no email/Slack receiver configured. |
| Security | **Partial** | Gitleaks, Trivy, non-root containers, Kubernetes Secrets, RBAC, and NetworkPolicies are present. Trivy is advisory (`exit-code: "0"`), TLS is not configured, and the runner currently uses a cluster-admin kubeconfig. |
| Documentation and report | **Partial** | README, deployment runbook, and this demo checklist exist. A separate final report with evidence/screenshots is not present. |

**Highest-priority gaps for the rubric:** automate deployment to staging/recette, deploy and demonstrate monitoring plus three alerts, configure HTTPS, enable branch protection, and prepare a report. Also decide whether you can configure remote Terraform state and a one-command rebuild within the remaining time.

---

## Step-by-Step Demo Script

### Act 1 — Project Framing & Architecture (2 min)
**Show:** `README.md` (Mermaid diagram).

**What to say:**
> "Mchina is a Morocco trip-planning app with FastAPI, React/TypeScript, PostgreSQL, and Redis. My focus was **not** adding app features — it was turning an existing dev-only repo into a secure, automated, containerized, observable, and Kubernetes-deployable system."

**Key wins to mention (short bullets):**
- Audited the repo first: caught a missing `python-multipart` dependency, unpinned `SQLAlchemy 2.1` breaking `psycopg2`, hardcoded admin/DB credentials, and no health/metrics/tests.
- Moved all secrets out of code, added `/health`, `/ready`, `/metrics`, DB startup retries, Redis timeouts, atomic locking, and structured stdout logging.

---

### Act 2 — Dockerization & Hardening (2 min)
**Show:** `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, and terminal.

**Run live:**
```bash
docker compose ps
docker compose exec backend id
docker compose exec frontend id
docker images --filter "reference=mchina-*"
```

**Point out on screen:**
- Multi-stage builds keep images small (`mchina-frontend` ~76 MB, `mchina-backend` ~350 MB).
- Both run as **non-root users** (`uid=10001` backend, `uid=101` Nginx).
- **One immutable frontend image**: built with `VITE_API_URL=/api`, Nginx strips `/api/` and proxies to `BACKEND_URL`.
- Security headers + internal-only metrics:
```bash
curl -sI http://localhost:8080/ | findstr /I "X-Content-Type-Options X-Frame-Options Referrer-Policy"
curl -s -o NUL -w "GET /api/metrics -> HTTP %{http_code}\n" http://localhost:8080/api/metrics
```
*(Expect `403` on `/api/metrics` — proves metrics are NOT exposed publicly through Nginx.)*

---

### Act 3 — Reliability Demo: Live Redis Failure & Graceful Fallback (2 min)
*(Professors LOVE seeing live fault injection!)*

**Run live (Docker Compose):**
```bash
# 1. Healthy baseline
curl http://localhost:8080/api/ready
# -> {"status":"ready","database":"connected","redis":"connected"}

# 2. Kill Redis live
docker compose stop redis

# 3. Show API stays healthy & reports degraded softly (still HTTP 200!)
curl http://localhost:8080/api/ready
# -> {"status":"ready","database":"connected","redis":"degraded"}

# 4. Bring Redis back up
docker compose start redis
```
**What to say:**
> "Redis is a soft cache dependency with bounded timeouts. If Redis fails, the app degrades cleanly to PostgreSQL instead of throwing 500s or failing Kubernetes readiness probes."

*(If you also want to show the automated proof, run `backend\venv\Scripts\python.exe -m pytest -v` from `backend/` — point at `test_ready_reports_degraded_when_redis_down`, `test_ready_returns_503_when_database_fails`, and `test_pro_search_and_public_searches_redis_fallback`.)*

---

### Act 4 — Automated Tests, Lint, CI/CD & Shift-Left Security (3 min)
**Show:** GitHub Actions **CI Pipeline** tab + **Packages** + **Environments**.

**Walk through the pipeline stages:**
1. **Gitleaks** — full Git history secret scan (mention how legacy pre-DevOps commits were rotated/removed from `HEAD` and explicitly scoped by SHA in `.gitleaks.toml` while every new commit is scanned strictly).
2. **Backend CI** — Python 3.12, `ruff check .` (0 errors), `pytest --cov` (14 passing tests + `coverage.xml` uploaded for SonarQube).
3. **Frontend CI** — Node 22, `npm ci`, `npm run lint`, `tsc -b && vite build`, advisory `npm audit`.
4. **SonarQube Cloud** — static analysis + Python coverage report. Be transparent: its current quality gate fails the new-code security rating.
5. **Docker Build + Trivy + GHCR** — builds both images, scans for `HIGH`/`CRITICAL` CVEs, and pushes immutable `sha-<short>` tags. The scan is currently advisory (`exit-code: "0"`), not a release blocker.
6. **CD Pipeline** (`.github/workflows/cd.yml`) — a successful `main` build auto-deploys to `dev` on your self-hosted WSL runner. Staging/prod and rollback are manual; do not claim staging is auto-deployed.

---

### Act 5 — Infrastructure as Code (Terraform + Ansible) (2 min)
**Show:** `infra/terraform/` and `infra/ansible/` in your editor.

**Key points to highlight:**
- **Terraform modules** (`network` + `compute`): Azure VNet and NSG (only `80`/`443` public; `22`/`6443` restricted to `admin_cidr`; zero public DB/Redis/Grafana ports), Ubuntu 24.04 Azure VM, encrypted Standard SSD OS disk, and static public IP.
- **Terraform state:** `backend.tf.example` documents Azure Blob remote state and locking, but this backend is not configured for the deployed stack; current state is local.
- **Ansible** (`playbooks/site.yml`): idempotent OS hardening (SSH root/password disabled, `fail2ban`, `unattended-upgrades`, UFW), pinned K3s install (`v1.31.4+k3s1`), creates namespaces `dev`, `staging`, `prod`, `monitoring`, fetches kubeconfig with `0600` perms.
- Terraform, Ansible, secret creation, and Kubernetes deployment are separate steps; full destroy-and-recreate is not currently a single command.

---

### Act 6 — Kubernetes Multi-Env Deployment (2 min)
**Show:** The live application is currently deployed in `dev`; the other overlays can be rendered locally but are not confirmed deployed.

```bash
kubectl kustomize k8s/overlays/prod
```
*(For the live `dev` namespace):*
```bash
kubectl get nodes
kubectl get pods -n dev
kubectl get ingress -n dev
kubectl get pvc -A
kubectl get networkpolicy -n dev
```

**Highlight:**
- Kustomize base + `dev` / `staging` / `prod` overlays (different namespaces, hostnames, image tags, `ENV`, replicas: `2` in `prod`, `5Gi` Postgres PVC in `prod`).
- `StatefulSet` + PVC for PostgreSQL persistence.
- `startupProbe`, `readinessProbe` (`/ready`), `livenessProbe` (`/health`), resource requests/limits, `RollingUpdate` (`maxUnavailable: 0`).
- Least-privilege **RBAC** (`mchina-ci-deployer` Role scoped to rollouts only; app pods have `automountServiceAccountToken: false`).
- **NetworkPolicies**: `default-deny-ingress` + explicit pod-to-pod allowlist.
- The rubric also asks for HPA and TLS; neither is configured in the current manifests.

*(Live self-healing if on K3s):*
```bash
kubectl delete pod -n dev -l app=mchina-backend --wait=false
kubectl get pods -n dev -w
```

---

### Act 7 — Observability & Alerting (2 min)
**Show:** Direct `/metrics` locally. Kubernetes monitoring manifests exist, but do not present Grafana/Prometheus/Alertmanager as live unless you have deployed and verified them.

**Local proof (works even without Azure):**
```bash
curl -s http://localhost:8000/metrics | findstr /B "http_requests_total process_cpu_seconds_total"
```

**If you have deployed monitoring to K3s (port-forwarded):**
1. **Prometheus (`:9090`)** → *Status → Targets* (all `mchina-backend` pods `UP` across `dev`/`staging`/`prod`).
2. **Grafana (`:3000`)** → *Dashboards → Mchina → Mchina Overview* (req/s, p95 latency, HTTP 5xx ratio, CPU, RSS memory, and **Loki log stream** from Grafana Alloy).
3. **Alertmanager (`:9093`)** → show the four configured rules. Alertmanager currently has no external notification receiver; for the rubric, deploy the stack and demonstrate at least three firing alerts.

---

## Likely Professor Questions & Short Answers

1. **Why K3s on a VM instead of Azure Kubernetes Service (AKS)?**
   > K3s is lightweight and lets this student-credit deployment demonstrate Kubernetes Deployments, StatefulSets, PVCs, Ingress, RBAC, and NetworkPolicies on a single VM. AKS is a managed alternative with a different cost and operations profile.
2. **Why `VITE_API_URL=/api` instead of hardcoding environment URLs?**
   > Vite bakes `VITE_*` variables at build time. Using a relative `/api` path with Nginx proxying to `BACKEND_URL` lets us build **one immutable image** and promote the exact same digest from `dev` → `staging` → `prod`.
3. **Why does `.gitleaks.toml` allowlist two commits?**
   > Those two pre-DevOps commits contained local dev credentials that were removed from `HEAD` and documented for rotation. Rather than blindly disabling Gitleaks, only those two exact commit SHAs are allowlisted; every new commit and PR is scanned strictly.
4. **How do you prevent database data loss if a pod restarts?**
   > PostgreSQL runs as a `StatefulSet` backed by a `PersistentVolumeClaim` (`local-path` on K3s, named volume in Docker Compose), so data survives pod restarts and image rollouts.
5. **How does Grafana Alloy collect logs securely?**
   > It uses `loki.source.kubernetes` to stream logs via the Kubernetes API with a read-only `ClusterRole` (`pods`, `pods/log`) — no privileged `hostPath` mounts to `/var/log/pods` are required.
6. **Why didn't you block merges on Trivy immediately?**
   > Trivy scans every build in CI for `HIGH`/`CRITICAL` fixable CVEs; it starts advisory (`exit-code: "0"`) while triaging upstream npm/base-image findings, and flips cleanly to blocking (`exit-code: "1"`) once clean.
7. **How do you roll back a bad release?**
   > The CD workflow supports manual rollback, and Kubernetes supports `kubectl rollout undo`. I will demonstrate the rollback in `dev` and record the time; production rollback is not claimed as tested.

---

## Backup Plan If Internet or Azure Is Down
You can still demonstrate local components offline, but this does not replace the rubric's live cloud deployment and monitoring requirements:
1. `docker compose up -d --wait` (live multi-stage non-root stack, headers, `/api/metrics` `403`, `/metrics` `200`, Redis outage fallback).
2. `ruff check .` + `pytest -v` (automated tests proving A\*, auth, DB `503` readiness, Redis fallback, and Prometheus metrics).
3. `kubectl kustomize k8s/overlays/prod` & `kubectl kustomize k8s/monitoring` (real rendered K8s & observability manifests).
4. Screenshots/PDF export of your latest green GitHub Actions run, GHCR packages, and Grafana dashboard saved in advance.
