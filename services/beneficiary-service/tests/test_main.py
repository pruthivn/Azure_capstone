from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_list_beneficiaries() -> None:
    assert client.get("/healthz").status_code == 200
    resp = client.get("/beneficiaries/cust-1001")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


def test_create_and_validate_beneficiary() -> None:
    created = client.post(
        "/beneficiaries",
        json={
            "customer_id": "cust-1002",
            "name": "Synthetic Partner",
            "target_account_id": "ACC-1001-01",
        },
    )
    assert created.status_code == 201
    ben_id = created.json()["beneficiary_id"]

    validated = client.post(
        "/beneficiaries/validate",
        json={"customer_id": "cust-1002", "beneficiary_id": ben_id},
    )
    assert validated.status_code == 200
    assert validated.json()["valid"] is True
