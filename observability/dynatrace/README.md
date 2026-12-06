# Dynatrace Observability Setup on AKS

## 1. Install Dynatrace Operator via Helm
```bash
kubectl create namespace dynatrace
helm install dynatrace-operator oci://public.ecr.aws/dynatrace/dynatrace-operator \
  --namespace dynatrace \
  --atomic
```

## 2. Create Dynatrace API & Data Ingest Secret
Generate an **Operator token** and **Data ingest token** in Dynatrace (`Access tokens`), then run:
```bash
kubectl -n dynatrace create secret generic dynakube \
  --from-literal="apiToken=<DYNATRACE_OPERATOR_TOKEN>" \
  --from-literal="dataIngestToken=<DYNATRACE_INGEST_TOKEN>"
```

## 3. Configure & Apply `dynakube.yaml`
Update `apiUrl` in `observability/dynatrace/dynakube.yaml` with your Dynatrace Environment ID, then apply:
```bash
kubectl apply -f observability/dynatrace/dynakube.yaml
kubectl -n dynatrace get pods -w
```

## 4. Import Dashboard & SLOs
- In Dynatrace UI: **Dashboards -> Upload JSON** -> select `observability/dynatrace/dashboard-digital-banking.json`.
- Navigate to **Kubernetes** -> select your AKS cluster -> drill down through:
  `AKS Cluster -> Deployment (payment-service) -> ReplicaSet -> Pod -> Container -> Service -> Distributed Trace -> Downstream Dependencies (beneficiary-service, account-service, transaction-service)`.
