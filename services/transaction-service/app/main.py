"""Transaction Service - Synthetic transaction status and history."""

from datetime import datetime, timezone
import os
from threading import Lock
from typing import Dict, List
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")

app = FastAPI(title="Digital Banking - Transaction Service", version=APP_VERSION)

_lock = Lock()

# Seeded synthetic transaction history
TRANSACTIONS: Dict[str, dict] = {
    "TX-SEED-001": {
        "transaction_id": "TX-SEED-001",
        "customer_id": "cust-1001",
        "source_account_id": "ACC-1001-01",
        "target_account_id": "ACC-1002-01",
        "amount": 250.00,
        "currency": "USD",
        "status": "COMPLETED",
        "description": "Synthetic seed transfer",
        "created_at": "2026-12-01T10:00:00Z",
    }
}


class CreateTransactionRequest(BaseModel):
    customer_id: str
    source_account_id: str
    target_account_id: str
    amount: float = Field(..., gt=0)
    currency: str = Field(default="USD")
    status: str = Field(default="COMPLETED")
    description: str = Field(default="Fund transfer")


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "healthy", "service": "transaction-service", "version": APP_VERSION}


@app.get("/readyz")
def readyz() -> dict:
    return {"status": "ready", "service": "transaction-service", "version": APP_VERSION}


@app.get("/version")
def version() -> dict:
    return {"service": "transaction-service", "version": APP_VERSION}


@app.post("/transactions", status_code=201)
def record_transaction(request: CreateTransactionRequest) -> dict:
    with _lock:
        tx_id = f"TX-{uuid.uuid4().hex[:8].upper()}"
        record = {
            "transaction_id": tx_id,
            "customer_id": request.customer_id,
            "source_account_id": request.source_account_id,
            "target_account_id": request.target_account_id,
            "amount": round(request.amount, 2),
            "currency": request.currency,
            "status": request.status,
            "description": request.description,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        TRANSACTIONS[tx_id] = record
        return record


@app.get("/transactions/{customer_id}", response_model=List[dict])
def get_customer_transactions(customer_id: str) -> List[dict]:
    items = [tx for tx in TRANSACTIONS.values() if tx["customer_id"] == customer_id]
    return sorted(items, key=lambda x: x["created_at"], reverse=True)


@app.get("/transactions/id/{transaction_id}")
def get_transaction_by_id(transaction_id: str) -> dict:
    tx = TRANSACTIONS.get(transaction_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx
