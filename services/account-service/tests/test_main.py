from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_accounts() -> None:
    assert client.get("/healthz").status_code == 200
    resp = client.get("/accounts", params={"customer_id": "cust-1001"})
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


def test_debit_and_credit_flow() -> None:
    before = client.get("/accounts/ACC-1001-01").json()["balance"]
    debit = client.post("/accounts/ACC-1001-01/debit", json={"amount": 100.0})
    assert debit.status_code == 200
    assert debit.json()["account"]["balance"] == round(before - 100.0, 2)

    credit = client.post("/accounts/ACC-1001-01/credit", json={"amount": 100.0})
    assert credit.status_code == 200
    assert credit.json()["account"]["balance"] == before


def test_insufficient_balance() -> None:
    resp = client.post("/accounts/ACC-1001-01/debit", json={"amount": 9999999.0})
    assert resp.status_code == 400


def test_account_not_found() -> None:
    assert client.get("/accounts/ACC-UNKNOWN").status_code == 404
    assert client.post("/accounts/ACC-UNKNOWN/debit", json={"amount": 10.0}).status_code == 404
    assert client.post("/accounts/ACC-UNKNOWN/credit", json={"amount": 10.0}).status_code == 404
