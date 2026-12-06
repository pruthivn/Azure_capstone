# Site Reliability Engineering (SRE): SLIs, SLOs, and Error Budget

> **Disclaimer:** These targets are hackathon demonstration SLOs for synthetic workloads and do not represent production banking compliance requirements.

## 1. Critical Service Scope
- **Service:** `payment-service` (Fund-Transfer Processing)
- **Downstream Dependencies:** `beneficiary-service`, `account-service`, `transaction-service`

## 2. Service Level Indicators (SLIs) & Objectives (SLOs)

| Dimension | SLI Formula | Hackathon SLO Target | Error Budget (30-Day) | Measurement Source |
| :--- | :--- | :--- | :--- | :--- |
| **Availability** | `(Successful Valid Payment API Requests / Total Valid Payment API Requests) * 100` | **99.9%** | `0.1%` (~43.2 min/month) | Dynatrace `builtin:service.errors.server.successCount` & `/metrics` (`payment_availability_sli_percent`) |
| **Latency** | `(Valid Payment Requests <= 500 ms / Total Valid Payment Requests) * 100` | **99.0% <= 500 ms** | `1.0%` slow requests | Dynatrace `builtin:service.response.time` & `/metrics` (`payment_latency_sli_percent`) |
| **Error Rate** | `(Unexpected Failed Payment API Requests / Total Valid Payment API Requests) * 100` | **< 0.1%** | `0.1%` unexpected 5xx | Dynatrace `builtin:service.errors.server.rate` & `/metrics` (`payment_error_sli_percent`) |

## 3. Autoscaling & Resilience Rationale
- **Minimum Replicas (`2`):** Guarantees N+1 redundancy across pods so terminating 1 pod during self-healing or rolling deployment maintains 100% service availability (`PodDisruptionBudget: minAvailable: 1`).
- **Maximum Replicas (`5`):** Caps scale-out during synthetic load spikes while preventing cluster node exhaustion.
- **Target CPU (`65%`):** Triggers scale-out early enough (at `65%` of the `100m` CPU request) before request queuing degrades the `500 ms` latency SLO.
- **Probes:**
  - `readinessProbe` (`/readyz` every `5s`) ensures new pods only receive traffic when ready, preventing 502s during rolling updates (`maxSurge: 1, maxUnavailable: 0`).
  - `livenessProbe` (`/healthz` every `10s`) restarts hung containers automatically.

## 4. Simulated Failure Impact Analysis
When 1 `payment-service` pod is terminated (`kubectl delete pod`):
- **Traffic Routing:** Kubernetes `Service` immediately routes requests to the remaining healthy replica (`1/2`), keeping Availability SLI at **100%** during recovery.
- **Recovery Time:** ReplicaSet spawns a replacement pod and `readinessProbe` passes in ~5–10s, restoring `2/2` capacity with zero error-budget burn.
