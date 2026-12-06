from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_seeded_history() -> None:
    assert client.get("/healthz").status_code == 200
    resp = client.get("/transactions/cust-1001")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_record_and_fetch_transaction() -> None:
    created = client.post(
        "/transactions",
        json={
            "customer_id": "cust-1001",
            "source_account_id": "ACC-1001-01",
            "target_account_id": "ACC-1002-01",
            "amount": 125.50,
            "description": "Unit test transfer",
        },
    )
    assert created.status_code == 201
    tx_id = created.json()["transaction_id"]

    fetched = client.get(f"/transactions/id/{tx_id}")
    assert fetched.status_code == 200
    assert fetched.json()["amount"] == 125.50
