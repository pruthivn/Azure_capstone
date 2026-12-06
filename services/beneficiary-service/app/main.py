"""Beneficiary Service - Synthetic beneficiary management."""

import os
from threading import Lock
from typing import Dict, List
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")

app = FastAPI(title="Digital Banking - Beneficiary Service", version=APP_VERSION)

_lock = Lock()

# Synthetic beneficiaries only
BENEFICIARIES: Dict[str, dict] = {
    "BEN-2001": {
        "beneficiary_id": "BEN-2001",
        "customer_id": "cust-1001",
        "name": "Bob Synthetic",
        "target_account_id": "ACC-1002-01",
        "bank_name": "SynthBank East",
    },
    "BEN-2002": {
        "beneficiary_id": "BEN-2002",
        "customer_id": "cust-1001",
        "name": "Alice Savings",
        "target_account_id": "ACC-1001-02",
        "bank_name": "SynthBank Core",
    },
}


class CreateBeneficiaryRequest(BaseModel):
    customer_id: str = Field(..., min_length=3)
    name: str = Field(..., min_length=2)
    target_account_id: str = Field(..., min_length=4)
    bank_name: str = Field(default="SynthBank Core")


class ValidateBeneficiaryRequest(BaseModel):
    customer_id: str
    beneficiary_id: str


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "healthy", "service": "beneficiary-service", "version": APP_VERSION}


@app.get("/readyz")
def readyz() -> dict:
    return {"status": "ready", "service": "beneficiary-service", "version": APP_VERSION}


@app.get("/version")
def version() -> dict:
    return {"service": "beneficiary-service", "version": APP_VERSION}


@app.get("/beneficiaries/{customer_id}", response_model=List[dict])
def list_beneficiaries(customer_id: str) -> List[dict]:
    return [b for b in BENEFICIARIES.values() if b["customer_id"] == customer_id]


@app.post("/beneficiaries", status_code=201)
def create_beneficiary(request: CreateBeneficiaryRequest) -> dict:
    with _lock:
        ben_id = f"BEN-{uuid.uuid4().hex[:6].upper()}"
        record = {
            "beneficiary_id": ben_id,
            "customer_id": request.customer_id,
            "name": request.name,
            "target_account_id": request.target_account_id,
            "bank_name": request.bank_name,
        }
        BENEFICIARIES[ben_id] = record
        return record


@app.post("/beneficiaries/validate")
def validate_beneficiary(request: ValidateBeneficiaryRequest) -> dict:
    ben = BENEFICIARIES.get(request.beneficiary_id)
    if not ben or ben["customer_id"] != request.customer_id:
        raise HTTPException(status_code=404, detail="Beneficiary not found for customer")
    return {"valid": True, "beneficiary": ben}
