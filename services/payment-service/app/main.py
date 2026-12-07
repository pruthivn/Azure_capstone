"""Payment Service - Critical fund-transfer orchestrator with SRE metrics."""

import hashlib
import os
import re
import socket
from threading import Lock
import time
from typing import Dict
from urllib.parse import quote

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
import httpx
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")
ACCOUNT_SERVICE_URL = os.getenv("ACCOUNT_SERVICE_URL", "http://account-service:8002")
BENEFICIARY_SERVICE_URL = os.getenv(
    "BENEFICIARY_SERVICE_URL", "http://beneficiary-service:8003"
)
TRANSACTION_SERVICE_URL = os.getenv(
    "TRANSACTION_SERVICE_URL", "http://transaction-service:8005"
)
REQUEST_TIMEOUT_SEC = float(os.getenv("DOWNSTREAM_TIMEOUT_SEC", "5.0"))

app = FastAPI(title="Digital Banking - Payment Service", version=APP_VERSION)

_metrics_lock = Lock()
_metrics: Dict[str, float] = {
    "valid_requests_total": 0,
    "successful_requests_total": 0,
    "unexpected_errors_total": 0,
    "latency_within_500ms_total": 0,
}


_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,32}$")


def _safe_identifier(value: str, field_name: str) -> str:
    if not _SAFE_ID_RE.fullmatch(value):
        raise HTTPException(status_code=400, detail=f"Invalid {field_name} format")
    return quote(value, safe="")


class TransferRequest(BaseModel):
    customer_id: str = Field(..., min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    source_account_id: str = Field(..., min_length=4, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    beneficiary_id: str = Field(..., min_length=4, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    amount: float = Field(..., gt=0, le=100000)
    description: str = Field(default="Digital banking fund transfer")


def _record_sli(success: bool, duration_ms: float, unexpected_error: bool = False) -> None:
    with _metrics_lock:
        _metrics["valid_requests_total"] += 1
        if success:
            _metrics["successful_requests_total"] += 1
        if unexpected_error:
            _metrics["unexpected_errors_total"] += 1
        if duration_ms <= 500.0:
            _metrics["latency_within_500ms_total"] += 1


@app.get("/healthz")
def healthz() -> dict:
    return {
        "status": "healthy",
        "service": "payment-service",
        "version": APP_VERSION,
        "pod": socket.gethostname(),
    }


@app.get("/readyz")
def readyz() -> dict:
    return {
        "status": "ready",
        "service": "payment-service",
        "version": APP_VERSION,
        "pod": socket.gethostname(),
    }


@app.get("/version")
def version() -> dict:
    return {
        "service": "payment-service",
        "version": APP_VERSION,
        "pod": socket.gethostname(),
    }


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    """Expose Prometheus-compatible SLI counters for observability."""
    with _metrics_lock:
        total = int(_metrics["valid_requests_total"])
        ok = int(_metrics["successful_requests_total"])
        err = int(_metrics["unexpected_errors_total"])
        fast = int(_metrics["latency_within_500ms_total"])

    availability_pct = (ok / total * 100.0) if total else 100.0
    latency_slo_pct = (fast / total * 100.0) if total else 100.0
    error_pct = (err / total * 100.0) if total else 0.0

    lines = [
        "# HELP payment_valid_requests_total Total valid payment requests",
        "# TYPE payment_valid_requests_total counter",
        f'payment_valid_requests_total{{version="{APP_VERSION}"}} {total}',
        "# HELP payment_successful_requests_total Successful payment requests",
        "# TYPE payment_successful_requests_total counter",
        f'payment_successful_requests_total{{version="{APP_VERSION}"}} {ok}',
        "# HELP payment_unexpected_errors_total Unexpected payment service errors",
        "# TYPE payment_unexpected_errors_total counter",
        f'payment_unexpected_errors_total{{version="{APP_VERSION}"}} {err}',
        "# HELP payment_latency_within_500ms_total Requests completing within 500ms",
        "# TYPE payment_latency_within_500ms_total counter",
        f'payment_latency_within_500ms_total{{version="{APP_VERSION}"}} {fast}',
        f"payment_availability_sli_percent {availability_pct:.4f}",
        f"payment_latency_sli_percent {latency_slo_pct:.4f}",
        f"payment_error_sli_percent {error_pct:.4f}",
    ]
    return "\n".join(lines) + "\n"


@app.post("/simulate/load")
def simulate_cpu_load(iterations: int = 120000) -> dict:
    """Bounded CPU work endpoint to demonstrate Kubernetes HPA autoscaling."""
    bounded = max(1000, min(iterations, 500000))
    digest = b"digital-banking-hpa-load"
    for _ in range(bounded):
        digest = hashlib.sha256(digest).digest()
    return {
        "status": "completed",
        "iterations": bounded,
        "pod": socket.gethostname(),
        "version": APP_VERSION,
    }


@app.post("/transfers", status_code=201)
async def create_transfer(request: TransferRequest) -> dict:
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SEC) as client:
            # 1. Validate beneficiary
            ben_resp = await client.post(
                f"{BENEFICIARY_SERVICE_URL}/beneficiaries/validate",
                json={
                    "customer_id": request.customer_id,
                    "beneficiary_id": request.beneficiary_id,
                },
            )
            if ben_resp.status_code == 404:
                _record_sli(success=False, duration_ms=(time.perf_counter() - start) * 1000)
                raise HTTPException(status_code=404, detail="Beneficiary not found")
            ben_resp.raise_for_status()
            safe_source_id = _safe_identifier(request.source_account_id, "source_account_id")
            safe_target_id = _safe_identifier(
                ben_resp.json()["beneficiary"]["target_account_id"],
                "target_account_id",
            )

            # 2. Debit source account
            debit_resp = await client.post(
                f"{ACCOUNT_SERVICE_URL}/accounts/{safe_source_id}/debit",
                json={"amount": request.amount},
            )
            if debit_resp.status_code in (400, 404):
                _record_sli(success=False, duration_ms=(time.perf_counter() - start) * 1000)
                raise HTTPException(
                    status_code=debit_resp.status_code,
                    detail=debit_resp.json().get("detail", "Debit rejected"),
                )
            debit_resp.raise_for_status()

            # 3. Credit target account (compensate source account on downstream failure)
            try:
                credit_resp = await client.post(
                    f"{ACCOUNT_SERVICE_URL}/accounts/{safe_target_id}/credit",
                    json={"amount": request.amount},
                )
                credit_resp.raise_for_status()
            except Exception as credit_exc:
                await client.post(
                    f"{ACCOUNT_SERVICE_URL}/accounts/{safe_source_id}/credit",
                    json={"amount": request.amount},
                )
                raise credit_exc

            # 4. Record transaction in Transaction Service
            tx_resp = await client.post(
                f"{TRANSACTION_SERVICE_URL}/transactions",
                json={
                    "customer_id": request.customer_id,
                    "source_account_id": request.source_account_id,
                    "target_account_id": safe_target_id,
                    "amount": request.amount,
                    "status": "COMPLETED",
                    "description": request.description,
                },
            )
            tx_resp.raise_for_status()
            tx_data = tx_resp.json()

        elapsed_ms = (time.perf_counter() - start) * 1000
        _record_sli(success=True, duration_ms=elapsed_ms)
        return {
            "transfer_status": "COMPLETED",
            "transaction": tx_data,
            "processed_by_pod": socket.gethostname(),
            "service_version": APP_VERSION,
            "latency_ms": round(elapsed_ms, 2),
        }
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        _record_sli(success=False, duration_ms=elapsed_ms, unexpected_error=True)
        raise HTTPException(
            status_code=502,
            detail=f"Downstream service communication error: {exc}",
        ) from exc
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        _record_sli(success=False, duration_ms=elapsed_ms, unexpected_error=True)
        raise HTTPException(
            status_code=500, detail=f"Unexpected payment error: {exc}"
        ) from exc
