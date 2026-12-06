"""Integration contract tests for auth, HttpOnly cookies, profile, and addresses."""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Annotated

from fastapi import Depends
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user, require_admin
from app.core.errors import AuthorizationError, NotFoundError
from app.db.session import get_db
from app.main import create_app
from app.models.user import User
from app.schemas.address import AddressDto
from app.schemas.auth import AuthCustomer
from app.schemas.profile import DeletionRequestResponse
from app.services import auth as auth_service
from app.services import profile as profile_service


def _sample_user(*, role: str = "customer") -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        name="Asha Rao",
        email="asha@example.com",
        phone="9876543210",
        role=role,
        status="active",
        created_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
    )


def _client_with_dummy_db() -> tuple[TestClient, object]:
    app = create_app()

    async def override_get_db() -> AsyncIterator[object]:
        yield object()

    app.dependency_overrides[get_db] = override_get_db

    @app.get("/api/v1/_test/admin-only")
    async def admin_only(_: Annotated[User, Depends(require_admin)]) -> dict[str, bool]:
        return {"ok": True}

    return TestClient(app), app


def test_register_and_login_set_httponly_cookie_and_logout_clears(monkeypatch) -> None:
    user = _sample_user()
    dto = AuthCustomer(
        id=str(user.id),
        name=user.name,
        email=user.email,
        phone=user.phone,
        role="customer",
        created_at=user.created_at,
    )

    async def fake_register(_: object, __: object) -> tuple[AuthCustomer, str]:
        return dto, "opaque-token-reg"

    async def fake_login(_: object, __: object) -> tuple[AuthCustomer, str]:
        return dto, "opaque-token-login"

    revoked_tokens: list[str | None] = []

    async def fake_logout(_: object, raw_token: str | None) -> None:
        revoked_tokens.append(raw_token)

    monkeypatch.setattr(auth_service, "register_user", fake_register)
    monkeypatch.setattr(auth_service, "login_user", fake_login)
    monkeypatch.setattr(auth_service, "logout_session", fake_logout)

    client, _ = _client_with_dummy_db()

    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Asha Rao",
            "email": "asha@example.com",
            "phone": "9876543210",
            "password": "strongpassword123",
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["id"] == str(user.id)
    assert "HttpOnly" in reg_res.headers.get("set-cookie", "")
    assert "affo_session=opaque-token-reg" in reg_res.headers.get("set-cookie", "")

    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "9876543210", "password": "strongpassword123"},
    )
    assert login_res.status_code == 200
    assert "affo_session=opaque-token-login" in login_res.headers.get("set-cookie", "")

    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 204
    assert revoked_tokens == ["opaque-token-login"]


def test_me_requires_auth_and_supports_profile_and_deletion(monkeypatch) -> None:
    user = _sample_user()

    async def fake_authenticate(_: object, raw_token: str | None) -> SimpleNamespace:
        if raw_token != "valid-session":
            raise AuthorizationError(
                "Authentication required.",
                code="unauthorized",
                status_code=401,
            )
        return user

    async def fake_update_profile(_: object, __: object, payload: object) -> AuthCustomer:
        return AuthCustomer(
            id=str(user.id),
            name=getattr(payload, "name", None) or user.name,
            email=user.email,
            phone=user.phone,
            role="customer",
            created_at=user.created_at,
        )

    async def fake_request_deletion(_: object, __: object) -> DeletionRequestResponse:
        return DeletionRequestResponse(
            request_id="del-1",
            status="pending",
            submitted_at=datetime(2026, 12, 1, 11, 0, tzinfo=UTC),
        )

    monkeypatch.setattr(auth_service, "authenticate_session_token", fake_authenticate)
    monkeypatch.setattr(profile_service, "update_profile", fake_update_profile)
    monkeypatch.setattr(profile_service, "request_account_deletion", fake_request_deletion)

    client, _ = _client_with_dummy_db()

    unauth_res = client.get("/api/v1/me")
    assert unauth_res.status_code == 401
    assert unauth_res.json()["error"]["code"] == "unauthorized"

    client.cookies.set("affo_session", "valid-session")
    me_res = client.get("/api/v1/me")
    assert me_res.status_code == 200
    assert me_res.json()["name"] == "Asha Rao"

    patch_res = client.patch("/api/v1/me", json={"name": "Asha K"})
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Asha K"

    del_res = client.post("/api/v1/me/deletion-requests")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "pending"


def test_addresses_crud_and_admin_rbac(monkeypatch) -> None:
    customer = _sample_user(role="customer")
    admin = _sample_user(role="admin")
    addr = AddressDto(
        id="addr-1",
        recipient_name="Asha Rao",
        phone="9876543210",
        line1="12 MG Road",
        locality="Indiranagar",
        city="Bengaluru",
        pincode="560038",
        delivery_note="Ring bell",
        is_default=True,
    )

    async def fake_list_addresses(_: object, __: object) -> list[AddressDto]:
        return [addr]

    async def fake_create_address(_: object, __: object, ___: object) -> AddressDto:
        return addr

    async def fake_update_address(_: object, __: object, addr_id: str, ___: object) -> AddressDto:
        if addr_id != "addr-1":
            raise NotFoundError(f"Address {addr_id} not found")
        return addr

    async def fake_delete_address(_: object, __: object, addr_id: str) -> None:
        if addr_id != "addr-1":
            raise NotFoundError(f"Address {addr_id} not found")

    monkeypatch.setattr(profile_service, "list_addresses", fake_list_addresses)
    monkeypatch.setattr(profile_service, "create_address", fake_create_address)
    monkeypatch.setattr(profile_service, "update_address", fake_update_address)
    monkeypatch.setattr(profile_service, "delete_address", fake_delete_address)

    client, app = _client_with_dummy_db()
    app.dependency_overrides[get_current_user] = lambda: customer

    assert client.get("/api/v1/addresses").status_code == 200
    assert client.post(
        "/api/v1/addresses",
        json={
            "recipient_name": "Asha Rao",
            "phone": "9876543210",
            "line1": "12 MG Road",
            "locality": "Indiranagar",
            "city": "Bengaluru",
            "pincode": "560038",
            "is_default": True,
        },
    ).status_code == 201
    assert client.patch("/api/v1/addresses/addr-1", json={"city": "Bengaluru"}).status_code == 200
    assert client.patch("/api/v1/addresses/other", json={"city": "Bengaluru"}).status_code == 404
    assert client.delete("/api/v1/addresses/addr-1").status_code == 204

    # Customer is rejected on admin routes (403)
    forbidden_res = client.get("/api/v1/_test/admin-only")
    assert forbidden_res.status_code == 403
    assert forbidden_res.json()["error"]["code"] == "forbidden"

    # Admin is allowed
    app.dependency_overrides[get_current_user] = lambda: admin
    assert client.get("/api/v1/_test/admin-only").status_code == 200
