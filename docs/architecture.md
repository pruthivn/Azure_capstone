# Digital Banking DevOps-SRE Architecture

## 1. Azure Infrastructure Architecture (Terraform IaC)

```mermaid
flowchart TB
    TF["Terraform CLI / GitHub Actions"] -->|OIDC Login| ENTRA["Microsoft Entra ID"]
    TF -->|Remote State| TFSTATE[("Azure Storage Account\ntfstate Container")]
    TF -->|Provisions| RG["Azure Resource Group\n(digibank-rg)"]

    subgraph RG_BOX["Azure Resource Group"]
        VNET["Azure Virtual Network (10.20.0.0/16)"]
        SNET_AKS["Subnet: snet-aks (10.20.1.0/24) + NSG"]
        SNET_SVC["Subnet: snet-services (10.20.2.0/24)"]
        VNET --> SNET_AKS
        VNET --> SNET_SVC

        AKS["Azure Kubernetes Service (AKS)\nEntra ID RBAC + OIDC + Workload Identity"]
        ACR["Azure Container Registry (ACR)"]
        KV["Azure Key Vault\n(RBAC Enabled + CSI Driver)"]
        MI["Managed Identities\n(AKS, Workload, GitHub OIDC)"]

        SNET_AKS --> AKS
        AKS -->|AcrPull Role| ACR
        AKS -->|Key Vault Secrets User| KV
        MI -->|Federated Identity| AKS
    end
```

## 2. Application & Microservice Dependency Flow

```mermaid
flowchart LR
    USER["Customer / Evaluator"] -->|HTTPS/HTTP| LB["AKS LoadBalancer\n(payment-service:80)"]
    USER -->|Auth| LOGIN["Login Service\n(:8001)"]
    LB --> PAY["Payment Service\n(Critical - :8004)\n2..5 Replicas (HPA)"]

    PAY -->|1. Validate Beneficiary| BEN["Beneficiary Service\n(:8003)"]
    PAY -->|2. Debit & Credit| ACC["Account Service\n(:8002)"]
    PAY -->|3. Record History| TX["Transaction Service\n(:8005)"]

    KV[("Azure Key Vault\njwt-signing-secret")] -.->|CSI Secrets Store| LOGIN
```

## 3. End-to-End CI/CD & Dynatrace SRE Lifecycle

```mermaid
flowchart LR
    DEV["Developer Commit\n(e.g. Payment v1.0 -> v1.1)"] --> GH["GitHub Repository"]
    GH --> GHA["GitHub Actions\n(OIDC Auth - No Secrets)"]
    GHA -->|pytest Matrix| TEST["Unit & API Tests\n(All 5 Services)"]
    TEST -->|SAST & Quality Gate| SONAR["SonarQube Scan"]
    TEST -->|Vulns, Secrets, IaC| TRIVY_FS["Trivy Filesystem Scan"]
    SONAR --> BUILD["Docker Build"]
    TRIVY_FS --> BUILD
    BUILD -->|Image Scan Gate| TRIVY_IMG["Trivy Image Scan"]
    TRIVY_IMG -->|Clean Image| ACR["Push Versioned Image\nto ACR (:v1.1.0)"]
    ACR -->|RollingUpdate| AKS["AKS Namespace:\ndigital-banking"]
    AKS -->|OneAgent + ActiveGate| DT["Dynatrace Observability\nCluster -> Pod -> API -> Downstream"]
    DT -->|SLIs & Error Budget| SRE["SRE SLOs\n99.9% Avail / 99% < 500ms"]
```
