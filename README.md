# Digital Banking Fund Transfer Platform — Azure DevOps & SRE Capstone

End-to-end cloud-native transformation of a Digital Banking Fund Transfer platform on **Microsoft Azure** covering **Terraform IaC**, **GitHub Actions (OIDC)**, **Docker**, **Azure Container Registry (ACR)**, **Azure Kubernetes Service (AKS)**, **Azure Key Vault**, **Dynatrace Observability**, and **SRE Practices** (self-healing, autoscaling, zero-downtime rolling updates, and SLIs/SLOs).

> **Synthetic Data Only:** All customers, accounts, beneficiaries, and transactions are synthetic (`cust-1001`, `cust-1002`).

---

## Repository Structure

```text
├── .github/workflows/
│   ├── ci-cd-terraform.yml        # Terraform fmt/validate/plan/apply + Trivy IaC scan via Azure OIDC
│   └── ci-cd-microservices.yml    # Pytest -> SonarQube -> Trivy FS & Image Scan -> ACR -> AKS rolling deploy
├── sonar-project.properties       # SonarQube project configuration for Python microservices
├── docs/
│   └── architecture.md            # Azure, Application Dependency & CI/CD Mermaid diagrams
├── k8s/
│   └── base/                      # Namespace, ServiceAccount, SecretProviderClass, 5 services, HPA, PDB
├── observability/
│   └── dynatrace/
│       ├── dynakube.yaml          # Dynatrace Operator cloudNativeFullStack + ActiveGate
│       ├── dashboard-digital-banking.json
│       └── README.md
├── scripts/
│   ├── bootstrap-tfstate.ps1 / .sh
│   ├── smoke-test.py              # End-to-end Login -> Account -> Beneficiary -> Transfer -> History
│   ├── verify-self-healing.ps1
│   ├── verify-autoscaling.ps1
│   └── verify-rolling-update.ps1
├── services/
│   ├── login-service/             # Port 8001 - Synthetic auth & token verification
│   ├── account-service/           # Port 8002 - Synthetic accounts & debit/credit
│   ├── beneficiary-service/       # Port 8003 - Beneficiary management & validation
│   ├── payment-service/           # Port 8004 - Critical fund-transfer orchestrator + /metrics
│   └── transaction-service/       # Port 8005 - Transaction status & history
├── sre/
│   ├── slo-definitions.md         # Availability (99.9%), Latency (99% <= 500ms), Error SLI
│   └── dynatrace-slo.json
├── terraform/
│   ├── terraform.tfvars
│   ├── backend.hcl.example
│   ├── main.tf                    # RG, VNet/Subnets/NSG, ACR, AKS, Key Vault, RBAC, OIDC
│   ├── outputs.tf
│   ├── providers.tf
│   └── variables.tf
└── docker-compose.yml             # Local multi-service execution
```

---

## Quick Start

### 1. Run Unit Tests Locally
```powershell
foreach ($svc in @("login-service","account-service","beneficiary-service","payment-service","transaction-service")) {
  Push-Location "services\$svc"
  python -m pytest -v
  Pop-Location
}
```

### 2. Run Locally with Docker Compose + Smoke Test
```powershell
docker compose up --build -d
python scripts/smoke-test.py
docker compose down
```

---

## Azure Deployment Guide

### Step 1: Bootstrap Terraform Remote State (Azure Storage)
Run in PowerShell or Azure Cloud Shell (`az login` first):
```powershell
.\scripts\bootstrap-tfstate.ps1
```
Update `terraform/backend.hcl` (from `terraform/backend.hcl.example`) and verify `github_repository` in `terraform/terraform.tfvars`.

### Step 2: Provision Azure Infrastructure via Terraform
```powershell
cd terraform
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan
terraform apply tfplan
```
Capture the outputs for GitHub Actions:
```powershell
terraform output
```

### Step 3: Configure GitHub Actions OIDC & DevSecOps Security Secrets
In your GitHub repository (**Settings -> Secrets and variables -> Actions**):
- **Secrets:**
  - `AZURE_CLIENT_ID` (from `terraform output github_actions_client_id`)
  - `AZURE_TENANT_ID` (from `terraform output tenant_id`)
  - `AZURE_SUBSCRIPTION_ID` (your Azure subscription ID)
  - `SONAR_TOKEN` (authentication token from SonarCloud for SAST & Quality Gate)
- **Variables:**
  - `TFSTATE_RG`, `TFSTATE_STORAGE_ACCOUNT`, `TFSTATE_CONTAINER` (`tfstate`)
  - `AZURE_RESOURCE_GROUP`, `AKS_CLUSTER_NAME`, `ACR_NAME`, `ACR_LOGIN_SERVER`
  - `KEY_VAULT_NAME`, `KEYVAULT_IDENTITY_CLIENT_ID`, `WORKLOAD_IDENTITY_CLIENT_ID`

> **DevSecOps Security Gates & Pipeline Stages:**
> - **Gitleaks (`secret-scan`):** Scans full git history for leaked secrets or credentials.
> - **Lint, SAST & Dependency Audit (`code-quality`, `dependency-scan`):** Runs `flake8`, `bandit`, and `pip-audit` against hash-locked `requirements.txt`.
> - **Unit Tests & Coverage (`test`):** Runs `pytest --cov` across all 5 microservices and publishes combined `coverage.xml`.
> - **SonarCloud (`sonarqube`):** Static code analysis, coverage tracking, and Quality Gate check.
> - **Trivy Filesystem & Image Scan (`trivy-fs-scan`, `build-and-push`):** Runs `hadolint` on Dockerfiles, scans repository + built container images (`CRITICAL,HIGH`), and gates ACR push.
> - **AKS Rolling Deploy, Smoke Test & Notification (`deploy-aks`, `smoke-test`, `notify-slack`):** Deploys via Kustomize, verifies deployment readiness and `/healthz` / `/readyz` / `/version`, and optionally notifies Slack when `SLACK_WEBHOOK_URL` is configured.

### Step 4: Deploy Microservices via GitHub Actions
Push code to `main` or `master` (automatically triggers direct deployment to Azure) or run **Actions -> Digital Banking Microservices CI/CD -> Run workflow**.

### Step 5: Connect Dynatrace Observability
Follow [observability/dynatrace/README.md](observability/dynatrace/README.md) to deploy `dynakube.yaml` into AKS and import `dashboard-digital-banking.json` + `sre/dynatrace-slo.json`.

---

## Mandatory Demonstration Runbook (Checklist)

| # | Requirement | Command / Evidence |
| :--- | :--- | :--- |
| 1–2 | Terraform Azure Infra & AKS | `terraform state list` / `terraform output` & `.github/workflows/ci-cd-terraform.yml` |
| 3 | ACR configured | `az acr repository list --name <ACR_NAME> -o table` |
| 4–6 | Automated OIDC CI/CD & Versioned Images | GitHub Actions run logs + `az acr repository show-tags --name <ACR_NAME> --repository payment-service` |
| 7–8 | Pods, ReplicaSets, Deployments, Services | `kubectl -n digital-banking get deployments,replicasets,pods,services -o wide` |
| 9–10 | Self-healing & Zero Downtime on Pod Failure | `.\scripts\verify-self-healing.ps1 -PaymentBaseUrl http://<PAYMENT_LB_IP>` |
| 11–12 | HPA Autoscaling (`2 -> 5 -> 2`) | `.\scripts\verify-autoscaling.ps1 -PaymentBaseUrl http://<PAYMENT_LB_IP>` |
| 13–14 | Rolling Deployment (`v1.0 -> v1.1`) | Trigger workflow with `app_version=v1.1.0` and run `.\scripts\verify-rolling-update.ps1` |
| 15 | Dynatrace AKS & App Monitoring | Dynatrace Kubernetes view + `Digital Banking Fund Transfer` dashboard + Distributed Traces |
| 16–18 | SLIs/SLOs & Failure Impact | `curl http://<PAYMENT_LB_IP>/metrics` + `sre/slo-definitions.md` |

