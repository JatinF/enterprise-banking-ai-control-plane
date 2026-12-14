# language: Python 3.12, file: tests/integration/test_api_gateway.py
from fastapi.testclient import TestClient

from apps.api.main import app

client = TestClient(app)


def _auth_header(roles: list[str] | None = None) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/dev-token",
        json={"subject": "test-officer", "tenant_id": "tenant-retail-bank", "roles": roles or ["platform_admin"]},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_metrics() -> None:
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").json()["audit_chain_valid"] is True
    assert client.get("/metrics").status_code == 200


def test_end_to_end_banking_ai_endpoints() -> None:
    headers = _auth_header(["platform_admin"])

    chat_res = client.post(
        "/api/v1/chat",
        headers={**headers, "Idempotency-Key": "idem-1"},
        json={"query": "What is required for KYC customer identity verification?"},
    )
    assert chat_res.status_code == 200
    assert chat_res.json()["abstained"] is False
    assert len(chat_res.json()["citations"]) >= 1

    fraud_res = client.post(
        "/api/v1/fraud/score",
        headers=headers,
        json={
            "transaction_id": "SYN-API-1",
            "account_id": "SYN-ACCT-99",
            "amount_usd": 15000.0,
            "channel": "wire",
            "country": "RU",
            "velocity_24h": 11,
            "is_new_device": True,
            "merchant_risk_score": 0.9,
        },
    )
    assert fraud_res.status_code == 200
    assert fraud_res.json()["human_review_required"] is True

    eval_res = client.post("/api/v1/models/evaluate", headers=headers)
    assert eval_res.status_code == 200
    assert eval_res.json()["passed_quality_gates"] is True

    audit_res = client.get("/api/v1/audit/events", headers=headers)
    assert audit_res.status_code == 200
    assert audit_res.json()["chain_valid"] is True
