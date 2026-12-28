"""PostgreSQL persistence, constraint, and ORM metadata tests for S3 identity schema."""

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from sqlalchemy import (
    CheckConstraint,
    Engine,
    ForeignKeyConstraint,
    PrimaryKeyConstraint,
    UniqueConstraint,
    create_engine,
    select,
)
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import Base
from app.models import Address, DeletionRequest, User, UserSession
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    """Ensure the isolated test database is at Alembic head and yield an engine."""
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping PostgreSQL persistence tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)

    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(pg_engine: Engine) -> Generator[Session, None, None]:
    """Provide a savepoint-isolated session rolled back cleanly after each test."""
    with pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def _create_user(
    session: Session,
    *,
    name: str = "Asha Devi",
    phone: str | None = None,
    email: str | None = None,
    password_hash: str = "$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
    role: str = "customer",
    status: str = "active",
    phone_verified_at: datetime | None = None,
    email_verified_at: datetime | None = None,
) -> User:
    user = User(
        name=name,
        phone=phone if phone is not None else f"+9198{uuid.uuid4().int % 100_000_000:08d}",
        email=email,
        password_hash=password_hash,
        role=role,
        status=status,
        phone_verified_at=phone_verified_at,
        email_verified_at=email_verified_at,
    )
    session.add(user)
    session.commit()
    return user


def _create_address(
    session: Session,
    *,
    user_id: uuid.UUID,
    recipient_name: str = "Asha Devi",
    phone: str = "+919876543210",
    line1: str = "42 MG Road, Indiranagar",
    locality: str = "Indiranagar",
    city: str = "Bengaluru",
    pincode: str = "560038",
    delivery_note: str | None = None,
    is_default: bool = False,
) -> Address:
    address = Address(
        user_id=user_id,
        recipient_name=recipient_name,
        phone=phone,
        line1=line1,
        locality=locality,
        city=city,
        pincode=pincode,
        delivery_note=delivery_note,
        is_default=is_default,
    )
    session.add(address)
    session.commit()
    return address


# ---------------------------------------------------------------------------
# 1. ORM Metadata & Scope Verification (Unit)
# ---------------------------------------------------------------------------


def test_orm_metadata_scope_includes_approved_tables_only() -> None:
    expected_tables = {
        "categories",
        "products",
        "product_variants",
        "product_media",
        "users",
        "addresses",
        "user_sessions",
        "deletion_requests",
        "carts",
        "cart_items",
        "inventory_balances",
        "inventory_movements",
        "checkout_quotes",
        "checkout_quote_items",
        "orders",
        "order_items",
        "order_status_events",
        "inventory_reservations",
        "payment_attempts",
        "payment_events",
        "idempotency_records",
        "reviews",
        "wallets",
        "wallet_transactions",
        "referral_codes",
        "referrals",
        "coupons",
        "notifications",
        "audit_events",
        "contact_requests",
        "serviceable_pincodes",
        "delivery_slots",
        "store_settings",
    }
    assert set(Base.metadata.tables.keys()) == expected_tables

    for deferred_table in (
        "otp_challenges",
        "delivery_zones",
        "inventory",
        "payments",
        "refunds",
        "wallet",
    ):
        assert deferred_table not in Base.metadata.tables


def test_identity_orm_naming_conventions_constraints_indexes_and_identifier_lengths() -> None:
    expected_pks = {
        "users": "pk_users",
        "addresses": "pk_addresses",
        "user_sessions": "pk_user_sessions",
        "deletion_requests": "pk_deletion_requests",
    }
    expected_fks = {
        "users": set(),
        "addresses": {"fk_addresses_user_id_users"},
        "user_sessions": {"fk_user_sessions_user_id_users"},
        "deletion_requests": {"fk_deletion_requests_user_id_users"},
    }
    expected_fk_ondelete = {
        "addresses": {"fk_addresses_user_id_users": "CASCADE"},
        "user_sessions": {"fk_user_sessions_user_id_users": "CASCADE"},
        "deletion_requests": {"fk_deletion_requests_user_id_users": "RESTRICT"},
    }
    expected_uqs = {
        "users": {"uq_users_phone"},
        "addresses": set(),
        "user_sessions": {"uq_user_sessions_token_hash"},
        "deletion_requests": set(),
    }
    expected_cks = {
        "users": {
            "ck_users_name_non_empty",
            "ck_users_phone_non_empty",
            "ck_users_password_hash_non_empty",
            "ck_users_role_valid",
            "ck_users_status_valid",
        },
        "addresses": {
            "ck_addresses_recipient_name_non_empty",
            "ck_addresses_phone_non_empty",
            "ck_addresses_line1_non_empty",
            "ck_addresses_locality_non_empty",
            "ck_addresses_city_non_empty",
            "ck_addresses_pincode_six_digits",
        },
        "user_sessions": {
            "ck_user_sessions_token_hash_non_empty",
        },
        "deletion_requests": {
            "ck_deletion_requests_status_valid",
        },
    }
    expected_indexes = {
        "users": {"uq_users_email_lower", "ix_users_role_status"},
        "addresses": {"ix_addresses_user_id", "uq_addresses_default_per_user"},
        "user_sessions": {"ix_user_sessions_user_id_expires_at"},
        "deletion_requests": {"uq_deletion_requests_pending_per_user"},
    }

    for table_name in expected_pks:
        table = Base.metadata.tables[table_name]
        pks = [c.name for c in table.constraints if isinstance(c, PrimaryKeyConstraint)]
        fk_constraints = [c for c in table.constraints if isinstance(c, ForeignKeyConstraint)]
        fks = {c.name for c in fk_constraints}
        uqs = {c.name for c in table.constraints if isinstance(c, UniqueConstraint)}
        cks = {c.name for c in table.constraints if isinstance(c, CheckConstraint)}
        ixs = {ix.name for ix in table.indexes}

        assert pks == [expected_pks[table_name]]
        assert fks == expected_fks[table_name]
        assert uqs == expected_uqs[table_name]
        assert cks == expected_cks[table_name]
        assert ixs == expected_indexes[table_name]

        for fk_constraint in fk_constraints:
            assert fk_constraint.name is not None
            assert fk_constraint.ondelete == expected_fk_ondelete[table_name][fk_constraint.name]

        for ck_name in cks:
            assert ck_name is not None
            assert not ck_name.startswith(f"ck_{table_name}_ck_")

        for identifier in [*pks, *fks, *uqs, *cks, *ixs]:
            assert identifier is not None
            assert len(identifier) <= 63

    users_indexes = {ix.name: ix for ix in User.__table__.indexes}
    email_ix = users_indexes["uq_users_email_lower"]
    assert email_ix.unique is True
    assert email_ix.dialect_options["postgresql"].get("where") is not None

    address_indexes = {ix.name: ix for ix in Address.__table__.indexes}
    default_addr_ix = address_indexes["uq_addresses_default_per_user"]
    assert default_addr_ix.unique is True
    assert default_addr_ix.dialect_options["postgresql"].get("where") is not None

    deletion_indexes = {ix.name: ix for ix in DeletionRequest.__table__.indexes}
    pending_del_ix = deletion_indexes["uq_deletion_requests_pending_per_user"]
    assert pending_del_ix.unique is True
    assert pending_del_ix.dialect_options["postgresql"].get("where") is not None


# ---------------------------------------------------------------------------
# 2. Users Persistence, Defaults, Roles, Statuses & Uniqueness
# ---------------------------------------------------------------------------


def test_user_defaults_and_valid_roles_and_statuses(db_session: Session) -> None:
    user = User(
        name="Kavya Rao",
        phone="+919876500001",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$salt$hash",
    )
    db_session.add(user)
    db_session.commit()

    assert user.id is not None
    assert user.role == "customer"
    assert user.status == "active"
    assert user.email is None
    assert user.phone_verified_at is None
    assert user.email_verified_at is None
    assert user.created_at is not None
    assert user.updated_at is not None

    for role in ("admin", "customer"):
        user.role = role
        db_session.commit()

    for status in ("suspended", "pending_deletion", "deleted", "active"):
        user.status = status
        db_session.commit()


def test_user_rejects_invalid_role_and_status(db_session: Session) -> None:
    for bad_role in ("superadmin", "owner", "", "CUSTOMER"):
        db_session.add(
            User(
                name="Bad Role",
                phone=f"+9198{uuid.uuid4().int % 100_000_000:08d}",
                password_hash="hash-value",
                role=bad_role,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    for bad_status in ("inactive", "disabled", "", "ACTIVE"):
        db_session.add(
            User(
                name="Bad Status",
                phone=f"+9198{uuid.uuid4().int % 100_000_000:08d}",
                password_hash="hash-value",
                status=bad_status,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


@pytest.mark.parametrize("bad_value", ["", "   ", "\t", "\n", "   \t\n"])
def test_user_rejects_empty_or_whitespace_fields(db_session: Session, bad_value: str) -> None:
    bad_records = [
        User(name=bad_value, phone="+919876500010", password_hash="valid-hash"),
        User(name="Valid Name", phone=bad_value, password_hash="valid-hash"),
        User(name="Valid Name", phone="+919876500011", password_hash=bad_value),
    ]
    for record in bad_records:
        db_session.add(record)
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_user_rejects_duplicate_phone(db_session: Session) -> None:
    _create_user(db_session, name="User One", phone="+919876500020")
    duplicate = User(
        name="User Two",
        phone="+919876500020",
        password_hash="valid-hash",
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_user_email_case_insensitive_partial_unique_and_multiple_nulls(db_session: Session) -> None:
    _create_user(db_session, name="Alice Mixed", phone="+919876500030", email="Alice@Example.com")

    conflicting_user = User(
        name="Alice Lower",
        phone="+919876500031",
        email="alice@example.com",
        password_hash="valid-hash",
    )
    db_session.add(conflicting_user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    null_email_user_1 = _create_user(
        db_session, name="Phone Only 1", phone="+919876500032", email=None
    )
    null_email_user_2 = _create_user(
        db_session, name="Phone Only 2", phone="+919876500033", email=None
    )
    assert null_email_user_1.email is None
    assert null_email_user_2.email is None


# ---------------------------------------------------------------------------
# 3. Addresses Persistence, Pincode, Partial Unique Default & Cascade Delete
# ---------------------------------------------------------------------------


def test_address_defaults_and_ordering(db_session: Session) -> None:
    user = _create_user(db_session, phone="+919876500040")
    non_default = _create_address(
        db_session, user_id=user.id, line1="10 First St", is_default=False
    )
    assert non_default.is_default is False
    assert non_default.delivery_note is None
    assert non_default.created_at is not None
    assert non_default.updated_at is not None

    default_addr = _create_address(
        db_session,
        user_id=user.id,
        line1="20 Main Ave",
        delivery_note="Leave with security",
        is_default=True,
    )
    assert default_addr.is_default is True
    assert default_addr.delivery_note == "Leave with security"

    db_session.expire(user, ["addresses"])
    assert [addr.id for addr in user.addresses] == [default_addr.id, non_default.id]


@pytest.mark.parametrize("bad_value", ["", "   ", "\t", "\n"])
def test_address_rejects_empty_or_whitespace_required_fields(
    db_session: Session, bad_value: str
) -> None:
    user = _create_user(db_session, phone="+919876500041")

    for field in ("recipient_name", "phone", "line1", "locality", "city"):
        kwargs: dict[str, object] = {
            "user_id": user.id,
            "recipient_name": "Asha Devi",
            "phone": "+919876543210",
            "line1": "42 MG Road",
            "locality": "Indiranagar",
            "city": "Bengaluru",
            "pincode": "560038",
        }
        kwargs[field] = bad_value
        db_session.add(Address(**kwargs))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_address_pincode_validation(db_session: Session) -> None:
    user = _create_user(db_session, phone="+919876500042")

    for valid_pincode in ("560001", "000000"):
        addr = _create_address(db_session, user_id=user.id, pincode=valid_pincode)
        assert addr.pincode == valid_pincode

    for invalid_pincode in ("56001", "56000A", "5600011", "", "   "):
        db_session.add(
            Address(
                user_id=user.id,
                recipient_name="Asha Devi",
                phone="+919876543210",
                line1="42 MG Road",
                locality="Indiranagar",
                city="Bengaluru",
                pincode=invalid_pincode,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    db_session.add(
        Address(
            user_id=user.id,
            recipient_name="Asha Devi",
            phone="+919876543210",
            line1="42 MG Road",
            locality="Indiranagar",
            city="Bengaluru",
            pincode="12345678901",
        )
    )
    with pytest.raises(DataError):
        db_session.commit()
    db_session.rollback()


def test_address_partial_unique_default_per_user(db_session: Session) -> None:
    user_a = _create_user(db_session, phone="+919876500043")
    user_b = _create_user(db_session, phone="+919876500044")

    _create_address(db_session, user_id=user_a.id, line1="A Default", is_default=True)
    _create_address(db_session, user_id=user_a.id, line1="A Secondary 1", is_default=False)
    _create_address(db_session, user_id=user_a.id, line1="A Secondary 2", is_default=False)
    _create_address(db_session, user_id=user_b.id, line1="B Default", is_default=True)

    second_default_for_a = Address(
        user_id=user_a.id,
        recipient_name="Asha Devi",
        phone="+919876543210",
        line1="A Second Default",
        locality="Indiranagar",
        city="Bengaluru",
        pincode="560038",
        is_default=True,
    )
    db_session.add(second_default_for_a)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_user_on_delete_cascade_removes_addresses(db_session: Session) -> None:
    user = _create_user(db_session, phone="+919876500045")
    _create_address(db_session, user_id=user.id, is_default=True)
    _create_address(db_session, user_id=user.id, line1="43 MG Road", is_default=False)

    db_session.delete(user)
    db_session.commit()
    db_session.expire_all()

    remaining = db_session.scalars(
        select(Address.id).where(Address.user_id == user.id)
    ).all()
    assert remaining == []


# ---------------------------------------------------------------------------
# 4. User Sessions Persistence, Token Hash Uniqueness & Cascade Delete
# ---------------------------------------------------------------------------


def test_user_session_creation_revocation_and_constraints(db_session: Session) -> None:
    user = _create_user(db_session, phone="+919876500050")
    expires_at = datetime.now(UTC) + timedelta(days=7)

    session_row = UserSession(
        user_id=user.id,
        token_hash="sha256:9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
        expires_at=expires_at,
    )
    db_session.add(session_row)
    db_session.commit()

    assert session_row.id is not None
    assert session_row.revoked_at is None
    assert session_row.created_at is not None

    revoked_at = datetime.now(UTC)
    session_row.revoked_at = revoked_at
    db_session.commit()
    db_session.expire(session_row)
    assert session_row.revoked_at == revoked_at

    # Duplicate token_hash rejected.
    db_session.add(
        UserSession(
            user_id=user.id,
            token_hash=session_row.token_hash,
            expires_at=expires_at,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Empty / whitespace token_hash rejected.
    for bad_token_hash in ("", "   ", "\t", "\n"):
        db_session.add(
            UserSession(
                user_id=user.id,
                token_hash=bad_token_hash,
                expires_at=expires_at,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_user_on_delete_cascade_removes_user_sessions(db_session: Session) -> None:
    user = _create_user(db_session, phone="+919876500051")
    expires_at = datetime.now(UTC) + timedelta(days=1)
    db_session.add_all(
        [
            UserSession(user_id=user.id, token_hash="hash-1", expires_at=expires_at),
            UserSession(user_id=user.id, token_hash="hash-2", expires_at=expires_at),
        ]
    )
    db_session.commit()

    db_session.delete(user)
    db_session.commit()
    db_session.expire_all()

    remaining = db_session.scalars(
        select(UserSession.id).where(UserSession.user_id == user.id)
    ).all()
    assert remaining == []


# ---------------------------------------------------------------------------
# 5. Deletion Requests Persistence, Partial Unique Pending & ON DELETE RESTRICT
# ---------------------------------------------------------------------------


def test_deletion_request_defaults_statuses_and_partial_unique_pending(
    db_session: Session,
) -> None:
    user_a = _create_user(db_session, phone="+919876500060")
    user_b = _create_user(db_session, phone="+919876500061")

    req_a_pending = DeletionRequest(user_id=user_a.id)
    db_session.add(req_a_pending)
    db_session.commit()

    assert req_a_pending.id is not None
    assert req_a_pending.status == "pending"
    assert req_a_pending.submitted_at is not None
    assert req_a_pending.resolved_at is None

    # Second pending request for same user rejected.
    db_session.add(DeletionRequest(user_id=user_a.id, status="pending"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Different user can simultaneously have a pending request.
    req_b_pending = DeletionRequest(user_id=user_b.id, status="pending")
    db_session.add(req_b_pending)
    db_session.commit()

    # Historical resolved requests alongside a pending request or multiple resolved
    # requests are allowed.
    resolved_time = datetime.now(UTC)
    db_session.add_all(
        [
            DeletionRequest(user_id=user_a.id, status="rejected", resolved_at=resolved_time),
            DeletionRequest(user_id=user_a.id, status="completed", resolved_at=resolved_time),
            DeletionRequest(user_id=user_a.id, status="approved", resolved_at=resolved_time),
        ]
    )
    db_session.commit()

    # Invalid status rejected.
    for bad_status in ("cancelled", "in_progress", "", "PENDING"):
        db_session.add(DeletionRequest(user_id=user_b.id, status=bad_status))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_user_on_delete_restrict_blocks_deleting_user_with_deletion_request(
    db_session: Session,
) -> None:
    user = _create_user(db_session, phone="+919876500062")
    _create_address(db_session, user_id=user.id, is_default=True)
    db_session.add(
        UserSession(
            user_id=user.id,
            token_hash="session-with-deletion-request",
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )
    db_session.add(
        DeletionRequest(
            user_id=user.id,
            status="completed",
            resolved_at=datetime.now(UTC),
        )
    )
    db_session.commit()

    db_session.delete(user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Verify the user and related rows remain intact after RESTRICT rollback.
    assert db_session.get(User, user.id) is not None


def test_identity_edge_case_transitions_pincode_newline_and_loaded_restrict(
    db_session: Session,
) -> None:
    user = _create_user(db_session, phone="+919876500070")

    # Pincode regex must reject trailing/leading newlines.
    for newline_pincode in ("560001\n", "\n560001"):
        db_session.add(
            Address(
                user_id=user.id,
                recipient_name="Asha Devi",
                phone="+919876543210",
                line1="42 MG Road",
                locality="Indiranagar",
                city="Bengaluru",
                pincode=newline_pincode,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # Toggling is_default from True -> False allows promoting a new default address.
    first_default = _create_address(
        db_session, user_id=user.id, line1="Old Default", is_default=True
    )
    first_default.is_default = False
    db_session.commit()

    second_default = _create_address(
        db_session, user_id=user.id, line1="New Default", is_default=True
    )
    assert first_default.is_default is False
    assert second_default.is_default is True

    # Transitioning a pending deletion request to approved allows a new pending request.
    first_req = DeletionRequest(user_id=user.id, status="pending")
    db_session.add(first_req)
    db_session.commit()

    first_req.status = "approved"
    first_req.resolved_at = datetime.now(UTC)
    db_session.commit()

    second_req = DeletionRequest(user_id=user.id, status="pending")
    db_session.add(second_req)
    db_session.commit()
    assert second_req.status == "pending"

    # Loaded collections on User must still honor ON DELETE RESTRICT (no SET NULL).
    db_session.add(
        UserSession(
            user_id=user.id,
            token_hash="loaded-restrict-session",
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )
    db_session.commit()
    _ = user.addresses, user.sessions, user.deletion_requests

    db_session.delete(user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
