"""Login Service - Synthetic customer authentication for Digital Banking."""

from datetime import datetime, timezone
import hashlib
import hmac
import os
import secrets
from typing import Dict

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel

APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")
JWT_SECRET = os.getenv("JWT_SIGNING_SECRET") or secrets.token_hex(32)

app = FastAPI(title="Digital Banking - Login Service", version=APP_VERSION)

# Synthetic customers only (hackathon compliance: no real PII)
SYNTHETIC_CUSTOMERS: Dict[str, Dict[str, str]] = {
    "cust-1001": {
        "customer_id": "cust-1001",
        "username": "alice.synth",
        "password_hash": hashlib.sha256(b"BankDemo@1001").hexdigest(),
        "full_name": "Alice Synthetic",
    },
    "cust-1002": {
        "customer_id": "cust-1002",
        "username": "bob.synth",
        "password_hash": hashlib.sha256(b"BankDemo@1002").hexdigest(),
        "full_name": "Bob Synthetic",
    },
}


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    customer_id: str
    full_name: str
    version: str


def _sign_token(customer_id: str) -> str:
    payload = f"{customer_id}:{int(datetime.now(timezone.utc).timestamp())}"
    sig = hmac.new(JWT_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def _verify_token(token: str) -> str:
    try:
        payload, sig = token.rsplit(".", 1)
        expected = hmac.new(
            JWT_SECRET.encode(), payload.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise ValueError("Invalid signature")
        customer_id, _ = payload.split(":", 1)
        if customer_id not in SYNTHETIC_CUSTOMERS:
            raise ValueError("Unknown customer")
        return customer_id
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from exc


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "healthy", "service": "login-service", "version": APP_VERSION}


@app.get("/readyz")
def readyz() -> dict:
    return {"status": "ready", "service": "login-service", "version": APP_VERSION}


@app.get("/version")
def version() -> dict:
    return {"service": "login-service", "version": APP_VERSION}


@app.post("/login", response_model=LoginResponse)
def login(request: LoginRequest) -> LoginResponse:
    pw_hash = hashlib.sha256(request.password.encode()).hexdigest()
    for user in SYNTHETIC_CUSTOMERS.values():
        if user["username"] == request.username and hmac.compare_digest(
            user["password_hash"], pw_hash
        ):
            return LoginResponse(
                access_token=_sign_token(user["customer_id"]),
                customer_id=user["customer_id"],
                full_name=user["full_name"],
                version=APP_VERSION,
            )
    raise HTTPException(status_code=401, detail="Invalid synthetic credentials")


@app.get("/verify")
def verify(authorization: str = Header(default="")) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    customer_id = _verify_token(token)
    return {
        "valid": True,
        "customer_id": customer_id,
        "full_name": SYNTHETIC_CUSTOMERS[customer_id]["full_name"],
    }
