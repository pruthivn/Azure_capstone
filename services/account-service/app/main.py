"""Account Service - Synthetic account and balance management."""

import os
from threading import Lock
from typing import Dict, List

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")

app = FastAPI(title="Digital Banking - Account Service", version=APP_VERSION)

_lock = Lock()

# Synthetic accounts only
ACCOUNTS: Dict[str, dict] = {
    "ACC-1001-01": {
        "account_id": "ACC-1001-01",
        "customer_id": "cust-1001",
        "account_type": "CHECKING",
        "currency": "USD",
        "balance": 25000.00,
    },
    "ACC-1001-02": {
        "account_id": "ACC-1001-02",
        "customer_id": "cust-1001",
        "account_type": "SAVINGS",
        "currency": "USD",
        "balance": 75000.00,
    },
    "ACC-1002-01": {
        "account_id": "ACC-1002-01",
        "customer_id": "cust-1002",
        "account_type": "CHECKING",
        "currency": "USD",
        "balance": 18500.00,
    },
}


class BalanceChangeRequest(BaseModel):
    amount: float = Field(..., gt=0)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "healthy", "service": "account-service", "version": APP_VERSION}


@app.get("/readyz")
def readyz() -> dict:
    return {"status": "ready", "service": "account-service", "version": APP_VERSION}


@app.get("/version")
def version() -> dict:
    return {"service": "account-service", "version": APP_VERSION}


@app.get("/accounts", response_model=List[dict])
def list_accounts(customer_id: str | None = None) -> List[dict]:
    if customer_id:
        return [acc for acc in ACCOUNTS.values() if acc["customer_id"] == customer_id]
    return list(ACCOUNTS.values())


ACCOUNT_NOT_FOUND = "Account not found"


@app.get("/accounts/{account_id}")
def get_account(account_id: str) -> dict:
    account = ACCOUNTS.get(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=ACCOUNT_NOT_FOUND)
    return account


@app.post("/accounts/{account_id}/debit")
def debit_account(account_id: str, request: BalanceChangeRequest) -> dict:
    with _lock:
        account = ACCOUNTS.get(account_id)
        if not account:
            raise HTTPException(status_code=404, detail=ACCOUNT_NOT_FOUND)
        if account["balance"] < request.amount:
            raise HTTPException(status_code=400, detail="Insufficient balance")
        account["balance"] = round(account["balance"] - request.amount, 2)
        return {"status": "debited", "account": account}


@app.post("/accounts/{account_id}/credit")
def credit_account(account_id: str, request: BalanceChangeRequest) -> dict:
    with _lock:
        account = ACCOUNTS.get(account_id)
        if not account:
            raise HTTPException(status_code=404, detail=ACCOUNT_NOT_FOUND)
        account["balance"] = round(account["balance"] + request.amount, 2)
        return {"status": "credited", "account": account}
