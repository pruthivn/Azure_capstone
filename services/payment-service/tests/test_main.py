from fastapi.testclient import TestClient
import httpx
from app.main import app

client = TestClient(app)


class _MockResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "mock error",
                request=httpx.Request("POST", "http://mock"),
                response=httpx.Response(self.status_code),
            )


def test_health_ready_version_and_metrics() -> None:
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200
    assert client.get("/version").json()["service"] == "payment-service"
    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "payment_availability_sli_percent" in metrics.text


def test_transfer_success_with_mocked_downstream(monkeypatch) -> None:
    async def mock_post(self, url: str, json: dict | None = None, **kwargs):
        if "/beneficiaries/validate" in url:
            return _MockResponse(
                200,
                {
                    "valid": True,
                    "beneficiary": {"target_account_id": "ACC-1002-01"},
                },
            )
        if "/debit" in url:
            return _MockResponse(200, {"status": "debited"})
        if "/credit" in url:
            return _MockResponse(200, {"status": "credited"})
        if "/transactions" in url:
            return _MockResponse(
                201,
                {
                    "transaction_id": "TX-TEST01",
                    "status": "COMPLETED",
                    "amount": json["amount"],
                },
            )
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)

    resp = client.post(
        "/transfers",
        json={
            "customer_id": "cust-1001",
            "source_account_id": "ACC-1001-01",
            "beneficiary_id": "BEN-2001",
            "amount": 500.0,
            "description": "Test transfer",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["transfer_status"] == "COMPLETED"
    assert data["transaction"]["transaction_id"] == "TX-TEST01"


def test_simulate_load_and_invalid_downstream_target(monkeypatch) -> None:
    load_resp = client.post("/simulate/load", params={"iterations": 1000})
    assert load_resp.status_code == 200
    assert load_resp.json()["status"] == "completed"

    async def mock_bad_target(self, url: str, json: dict | None = None, **kwargs):
        return _MockResponse(
            200,
            {"valid": True, "beneficiary": {"target_account_id": "../admin"}},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_bad_target)
    resp = client.post(
        "/transfers",
        json={
            "customer_id": "cust-1001",
            "source_account_id": "ACC-1001-01",
            "beneficiary_id": "BEN-2001",
            "amount": 50.0,
        },
    )
    assert resp.status_code == 400
