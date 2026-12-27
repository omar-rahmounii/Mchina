# Mchina Deployment, Troubleshooting & Rollback Runbook

This runbook walks through deploying Mchina end-to-end on a low-cost Azure VM (K3s), verifying every DevOps layer, troubleshooting common failures, and rolling back safely.

---

## 1. Prerequisites

- GitHub repository pushed to `origin` (`https://github.com/omar-rahmounii/Mchina`)
- Tools on your workstation (or WSL2/Ubuntu): `git`, `docker`, `kubectl`, `terraform >= 1.10`, `ansible`
- Azure account with a usable subscription and a budget of roughly USD 100
- Azure CLI: `az login` and `az account set --subscription <subscription-id>`
- An SSH key: `ssh-keygen -t ed25519 -f ~/.ssh/mchina-azure`
- Optional free-tier **SonarQube Cloud** project connected to the repo

---

## 2. Configure GitHub Repository (One-Time)

1. **Environments** (*Settings → Environments*):
   - Create `dev`, `staging`, and `prod`.
   - On `prod`, enable **Required reviewers** and add yourself (enforces manual approval before production deployment).
2. **Secrets** (*Settings → Secrets and variables → Actions → Secrets*):
   - `SONAR_TOKEN` — token from SonarQube Cloud (if using SonarQube Cloud).
   - No kubeconfig GitHub secret is used: deployment jobs read the kubeconfig from the self-hosted runner.
3. **Self-hosted runner**:
   - The current demo runner is on the WSL2 workstation (`KesukiUrahara`), under Linux user `omar`; it is not on the Azure VM.
   - Keep WSL and the runner process online for automatic deployment. CI/test jobs remain on GitHub-hosted runners.
   - The workflow reads `/home/omar/.kube/config`. Create it from the Ansible-fetched kubeconfig in the project root:
     `install -m 600 infra/ansible/kubeconfig.yaml ~/.kube/config`
   - Verify the exact workflow path with `KUBECONFIG=/home/omar/.kube/config kubectl get nodes`.
   - This kubeconfig currently grants cluster-admin access. Do not commit or share it; a dedicated least-privilege CI service account is preferable beyond the demo.
4. **Environment variable** (*Settings → Environments → dev → Environment variables*):
   - Set `ENABLE_K8S_DEPLOY` to `true` after the runner and cluster are ready.
   - Configure this variable separately in `staging` or `prod` only when enabling those deployments.
5. **Package visibility**:
   - After the first push to `main` builds GHCR images, check *Packages* in GitHub and either make the two images public or create an `imagePullSecret` in each K8s namespace (`dev`, `staging`, `prod`).

---

## 3. Provision Azure Infrastructure (Terraform)

```bash
cd infra/terraform/environments/main

# Optional (recommended): configure an Azure Storage account and Blob container,
# copy backend.tf.example -> backend.tf, and set the storage account details.

cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars:
# subscription_id, azure_region, admin_cidr, and ssh_public_key.
# Budget default: Standard_B2s, 64 GB StandardSSD_LRS, Static Standard public IP.

terraform init
terraform validate
terraform plan
terraform apply
```

Record the outputs:
```bash
terraform output public_ip
terraform output ssh_command
```

> **$100 budget tip:** Start with `Standard_B2s` in a low-cost region and set an Azure Cost Management budget/alert at $20, $50, $75, and $90. The VM, OS disk, and public IP are the main ongoing costs. When not demoing, run `az vm deallocate -g <resource-group> -n mchina-k3s-node` or `terraform destroy`; deallocation stops compute charges but does not remove disk/IP/storage charges.

Example Azure setup:

```bash
az account show --query "{subscription:id, name:name}" -o table
az vm list-skus --location "West Europe" --size Standard_B2s --output table
az consumption budget list 2>/dev/null || true
```

---

## 4. Configure Server & Install K3s (Ansible)

```bash
cd infra/ansible
ansible-galaxy collection install -r requirements.yml

cp inventory.ini.example inventory.ini
# Replace ansible_host with Terraform's public_ip and verify key path

ansible-playbook playbooks/site.yml --syntax-check
ansible-playbook playbooks/site.yml
```

This hardens Ubuntu 24.04 (safe updates, `unattended-upgrades`, SSH root/password disabled, `fail2ban`, UFW), installs pinned K3s (`v1.31.4+k3s1`), creates namespaces `dev`, `staging`, `prod`, and `monitoring`, and writes the rewritten kubeconfig to `infra/ansible/kubeconfig.yaml` (gitignored).

Test connectivity:
```bash
export KUBECONFIG="$(pwd)/kubeconfig.yaml"
kubectl get nodes
kubectl get namespaces
```

The self-hosted WSL runner uses the kubeconfig copied into its Linux user's `~/.kube/config`. Keep K3s API port `6443` restricted to `admin_cidr`; do not open it to the internet for GitHub-hosted runners.

---

## 5. Create Secrets & Deploy Mchina to Kubernetes

Generate strong secrets (never commit them):

```bash
for NS in dev staging prod; do
  kubectl create secret generic mchina-secret -n "$NS" \
    --from-literal=POSTGRES_DB=mchina_db \
    --from-literal=POSTGRES_USER=mchina \
    --from-literal=POSTGRES_PASSWORD="$(openssl rand -base64 24)" \
    --from-literal=SECRET_KEY="$(openssl rand -hex 32)" \
    --dry-run=client -o yaml | kubectl apply -f -
done

kubectl create secret generic grafana-admin-secret -n monitoring \
  --from-literal=GF_SECURITY_ADMIN_USER=admin \
  --from-literal=GF_SECURITY_ADMIN_PASSWORD="$(openssl rand -base64 18)" \
  --dry-run=client -o yaml | kubectl apply -f -
```

Apply environments and monitoring:
```bash
kubectl apply -k k8s/overlays/dev
kubectl apply -k k8s/overlays/staging
kubectl apply -k k8s/overlays/prod
kubectl apply -k k8s/monitoring
```

Verify rollouts:
```bash
kubectl get pods -n dev
kubectl get pods -n staging
kubectl get pods -n prod
kubectl get pods -n monitoring
kubectl get pvc -A
```

---

## 6. Access Observability UIs Safely (Port-Forward)

Prometheus, Grafana, Alertmanager, and Loki are **never exposed publicly**. Access them securely through `kubectl port-forward`:

```bash
# Grafana (http://localhost:3000) — check "Dashboards -> Mchina -> Mchina Overview"
kubectl port-forward -n monitoring svc/grafana 3000:3000

# Prometheus (http://localhost:9090) — check Status -> Targets & Alerts
kubectl port-forward -n monitoring svc/prometheus 9090:9090

# Alertmanager (http://localhost:9093) — check active/firing alerts
kubectl port-forward -n monitoring svc/alertmanager 9093:9093
```

---

## 7. Verify Alerts & Self-Healing

1. **Pod self-healing:**
   ```bash
   kubectl delete pod -n prod -l app=mchina-backend --wait=false
   kubectl get pods -n prod -w
   ```
   Kubernetes immediately recreates the deleted pod while the second replica keeps serving traffic.

2. **Trigger `MchinaBackendDown` alert:**
   ```bash
   kubectl scale deployment/mchina-backend -n dev --replicas=0
   # Wait ~1–2 minutes -> verify firing in Prometheus /alerts and Alertmanager :9093
   kubectl scale deployment/mchina-backend -n dev --replicas=1
   ```

3. **Redis graceful fallback:**
   - Stop Redis in Compose (`docker compose stop redis`) or scale to `0` in K8s (`kubectl scale deployment/mchina-redis -n dev --replicas=0`).
   - Confirm `/api/ready` returns HTTP `200` with `"redis": "degraded"`.
   - Confirm `/api/public-searches?window=1h` still returns data from PostgreSQL instead of `500`.
   - Restore Redis and confirm `/api/ready` returns `"redis": "connected"`.

---

## 8. Rollback Procedures

### Option A — GitHub Actions (Recommended)
1. Go to **Actions → CD Pipeline → Run workflow**.
2. Choose `action: rollback`, `target_env: prod` (or `staging`/`dev`).
3. Approve if targeting `prod`.

### Option B — Direct `kubectl`
```bash
kubectl rollout history deployment/mchina-backend -n prod
kubectl rollout undo deployment/mchina-backend -n prod
kubectl rollout undo deployment/mchina-frontend -n prod
kubectl rollout status deployment/mchina-backend -n prod --timeout=180s
kubectl rollout status deployment/mchina-frontend -n prod --timeout=180s
```

### Option C — Pin a Known-Good GHCR Image Tag
```bash
kubectl set image deployment/mchina-backend backend=ghcr.io/omar-rahmounii/mchina-backend:sha-<GOOD_SHA> -n prod
kubectl rollout status deployment/mchina-backend -n prod --timeout=180s
```

---

## 9. Troubleshooting Checklist

| Symptom | Likely Cause | Fix |
|---|---|---|
| `ImagePullBackOff` | Private GHCR image or wrong tag | Check tag exists in GHCR; make package public or add `imagePullSecret` |
| Backend `CrashLoopBackOff` | Missing `mchina-secret` or DB still starting | `kubectl logs -n <ns> deploy/mchina-backend`; verify `mchina-secret` keys |
| `502 Bad Gateway` on `/api/` | Backend pod not Ready or NetworkPolicy mismatch | Check `kubectl get pods -n <ns>`, `/ready`, and `app: mchina-frontend/backend` labels |
| Login cookie not sent in browser | `ENV=production` over plain HTTP (`Secure=True`) | Serve `prod` via HTTPS or temporarily set `ENV: "staging"` for HTTP-only demo |
| Prometheus target `DOWN` | `monitoring` namespace label missing or port mismatch | Check `allow-monitoring-to-backend` NetworkPolicy and `kubernetes.io/metadata.name: monitoring` |
| No logs in Grafana Loki panel | Alloy RBAC missing or wrong namespace | Check `kubectl logs -n monitoring ds/grafana-alloy` and `loki:3100/ready` |
| Terraform `admin_cidr` locked out | Your home/university IP changed | Update `admin_cidr` in `terraform.tfvars` and run `terraform apply` |
