from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_ready() -> None:
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200
    assert client.get("/version").json()["service"] == "login-service"


def test_login_and_verify_success() -> None:
    resp = client.post(
        "/login",
        json={"username": "alice.synth", "password": "BankDemo@1001"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["customer_id"] == "cust-1001"
    verify = client.get(
        "/verify",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert verify.status_code == 200
    assert verify.json()["valid"] is True


def test_login_invalid_credentials() -> None:
    resp = client.post(
        "/login",
        json={"username": "alice.synth", "password": "wrong-password"},
    )
    assert resp.status_code == 401
