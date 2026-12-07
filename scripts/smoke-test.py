"""End-to-end synthetic smoke test across all 5 Digital Banking microservices."""

import os
import sys
import requests

LOGIN_URL = os.getenv("LOGIN_URL", "http://localhost:8001")
ACCOUNT_URL = os.getenv("ACCOUNT_URL", "http://localhost:8002")
BENEFICIARY_URL = os.getenv("BENEFICIARY_URL", "http://localhost:8003")
PAYMENT_URL = os.getenv("PAYMENT_URL", "http://localhost:8004")
TRANSACTION_URL = os.getenv("TRANSACTION_URL", "http://localhost:8005")


def main() -> int:
    demo_secret = os.getenv("DEMO_CUSTOMER_PASSWORD")
    if not demo_secret:
        raise SystemExit("Set DEMO_CUSTOMER_PASSWORD before running smoke-test.py")

    print("1. Logging in with synthetic customer alice.synth...")
    login_resp = requests.post(
        f"{LOGIN_URL}/login",
        json={"username": "alice.synth", "password": demo_secret},
        timeout=5,
    )
    login_resp.raise_for_status()
    token = login_resp.json()["access_token"]
    customer_id = login_resp.json()["customer_id"]
    print(f"   Authenticated customer: {customer_id}")

    verify_resp = requests.get(
        f"{LOGIN_URL}/verify",
        headers={"Authorization": f"Bearer {token}"},
        timeout=5,
    )
    verify_resp.raise_for_status()

    print("2. Fetching synthetic accounts & balances...")
    accounts = requests.get(
        f"{ACCOUNT_URL}/accounts", params={"customer_id": customer_id}, timeout=5
    ).json()
    print(f"   Accounts found: {[a['account_id'] for a in accounts]}")

    print("3. Listing beneficiaries...")
    beneficiaries = requests.get(
        f"{BENEFICIARY_URL}/beneficiaries/{customer_id}", timeout=5
    ).json()
    beneficiary_id = beneficiaries[0]["beneficiary_id"]
    print(f"   Selected beneficiary: {beneficiary_id}")

    print("4. Executing fund transfer via payment-service...")
    transfer = requests.post(
        f"{PAYMENT_URL}/transfers",
        json={
            "customer_id": customer_id,
            "source_account_id": "ACC-1001-01",
            "beneficiary_id": beneficiary_id,
            "amount": 100.0,
            "description": "End-to-end smoke test transfer",
        },
        timeout=10,
    )
    transfer.raise_for_status()
    tx_id = transfer.json()["transaction"]["transaction_id"]
    print(f"   Transfer COMPLETED: {tx_id} (pod={transfer.json()['processed_by_pod']})")

    print("5. Verifying transaction history...")
    history = requests.get(
        f"{TRANSACTION_URL}/transactions/{customer_id}", timeout=5
    ).json()
    assert any(tx["transaction_id"] == tx_id for tx in history), "Transaction missing!"
    print("   Transaction verified in transaction-service history.")

    metrics = requests.get(f"{PAYMENT_URL}/metrics", timeout=5).text
    print("6. Payment Service SLI snapshot:\n" + metrics)
    return 0


if __name__ == "__main__":
    sys.exit(main())
