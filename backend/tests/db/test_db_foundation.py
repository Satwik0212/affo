"""Unit tests for backend configuration, SQLAlchemy Base, and session lifecycle."""

from unittest.mock import MagicMock

import pytest
from sqlalchemy import CheckConstraint, Column, Integer, MetaData, String, Table, UniqueConstraint

from app.core.config import Settings, get_settings
from app.db.base import NAMING_CONVENTION, Base
from app.db.session import check_database_readiness, dispose_engine, get_db, get_engine


def test_settings_require_database_url_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = Settings(_env_file=None)
    assert settings.database_url is None
    with pytest.raises(RuntimeError, match="DATABASE_URL is not configured"):
        settings.require_database_url()


def test_base_naming_conventions_present() -> None:
    assert Base.metadata.naming_convention == NAMING_CONVENTION
    assert set(NAMING_CONVENTION.keys()) == {"ix", "uq", "ck", "fk", "pk"}


def test_composite_unique_and_check_constraint_naming_conventions() -> None:
    md = MetaData(naming_convention=NAMING_CONVENTION)
    table = Table(
        "sample_variants",
        md,
        Column("id", Integer, primary_key=True),
        Column("product_id", Integer, nullable=False),
        Column("sku", String(64), nullable=False),
        Column("unit_label", String(64), nullable=False),
        Column("price_minor", Integer, nullable=False),
        UniqueConstraint("product_id", "sku"),
        UniqueConstraint("product_id", "unit_label"),
        CheckConstraint("price_minor >= 0", name="price_minor_non_negative"),
    )

    uq_names = sorted(
        c.name for c in table.constraints if isinstance(c, UniqueConstraint) and c.name
    )
    ck_names = [c.name for c in table.constraints if isinstance(c, CheckConstraint) and c.name]

    assert uq_names == [
        "uq_sample_variants_product_id_sku",
        "uq_sample_variants_product_id_unit_label",
    ]
    assert ck_names == ["ck_sample_variants_price_minor_non_negative"]


def test_get_engine_fails_without_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    dispose_engine()
    get_settings.cache_clear()
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(
        "app.db.session.get_settings",
        lambda: Settings(_env_file=None),
    )

    with pytest.raises(RuntimeError, match="DATABASE_URL is not configured"):
        get_engine()

    dispose_engine()
    get_settings.cache_clear()


def test_get_db_rolls_back_on_exception_and_closes(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_session = MagicMock()
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: lambda: fake_session)

    gen = get_db()
    yielded = next(gen)
    assert yielded is fake_session

    with pytest.raises(ValueError, match="boom"):
        gen.throw(ValueError("boom"))

    fake_session.rollback.assert_called_once()
    fake_session.close.assert_called_once()


def test_check_database_readiness_executes_select_1() -> None:
    fake_conn = MagicMock()
    fake_engine = MagicMock()
    fake_engine.connect.return_value.__enter__.return_value = fake_conn

    assert check_database_readiness(engine=fake_engine) is True
    fake_conn.execute.assert_called_once()
