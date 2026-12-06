"""Contract tests for FastAPI core health, request correlation, and error envelopes."""

from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import ValidationDomainError
from app.main import create_app


class _SamplePayload(BaseModel):
    quantity: int


def _build_test_client() -> TestClient:
    test_app = create_app()

    @test_app.get("/_test/domain-error")
    async def raise_domain_error() -> None:
        raise ValidationDomainError(
            "Invalid quantity",
            fields=[{"field": "quantity", "message": "Must be positive"}],
        )

    @test_app.post("/_test/validate")
    async def validate_payload(payload: _SamplePayload) -> dict[str, int]:
        return {"quantity": payload.quantity}

    return TestClient(test_app)


def test_health_endpoints_return_ok_and_request_id() -> None:
    with _build_test_client() as client:
        root_res = client.get("/health")
        assert root_res.status_code == 200
        assert root_res.json() == {"status": "ok", "mode": "api"}
        assert root_res.headers.get("X-Request-Id")

        v1_res = client.get("/api/v1/health", headers={"X-Request-Id": "req-test-123"})
        assert v1_res.status_code == 200
        assert v1_res.json() == {"status": "ok", "mode": "api"}
        assert v1_res.headers.get("X-Request-Id") == "req-test-123"


def test_domain_error_returns_standard_envelope() -> None:
    with _build_test_client() as client:
        res = client.get("/_test/domain-error", headers={"X-Request-Id": "req-err-1"})

        assert res.status_code == 422
        assert res.json() == {
            "error": {
                "code": "validation_error",
                "message": "Invalid quantity",
                "request_id": "req-err-1",
                "fields": [{"field": "quantity", "message": "Must be positive"}],
            }
        }


def test_request_validation_error_returns_standard_envelope() -> None:
    with _build_test_client() as client:
        res = client.post(
            "/_test/validate",
            json={"quantity": "not-an-int"},
            headers={"X-Request-Id": "req-val-1"},
        )

        assert res.status_code == 422
        body = res.json()
        assert body["error"]["code"] == "validation_error"
        assert body["error"]["message"] == "Request validation failed"
        assert body["error"]["request_id"] == "req-val-1"
        assert body["error"]["fields"]
        assert body["error"]["fields"][0]["field"] == "body.quantity"
