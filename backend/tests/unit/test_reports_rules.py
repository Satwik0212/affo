"""Unit tests for F21 IST date-range resolution and validation rules."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from app.core.errors import ValidationDomainError
from app.services.reports import IST, resolve_ist_date_range, sanitize_csv_cell


def test_default_date_range_uses_last_30_ist_days() -> None:
    # 2026-12-08 18:45:00 UTC == 2026-12-09 00:15:00+05:30 (IST)
    now_utc = datetime(2026, 12, 8, 18, 45, 0, tzinfo=UTC)
    start_dt, end_dt_excl, start_d, end_d = resolve_ist_date_range(now=now_utc)

    assert end_d == date(2026, 12, 9)
    assert start_d == date(2026, 12, 9) - timedelta(days=29)
    assert start_dt == datetime(2026, 11, 10, 0, 0, 0, tzinfo=IST)
    assert end_dt_excl == datetime(2026, 12, 10, 0, 0, 0, tzinfo=IST)


def test_explicit_date_range_inclusive_start_exclusive_end() -> None:
    start_dt, end_dt_excl, start_d, end_d = resolve_ist_date_range(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 7),
    )
    assert start_d == date(2026, 12, 1)
    assert end_d == date(2026, 12, 7)
    assert start_dt == datetime(2026, 12, 1, 0, 0, 0, tzinfo=IST)
    assert end_dt_excl == datetime(2026, 12, 8, 0, 0, 0, tzinfo=IST)


def test_all_time_returns_unbounded_and_rejects_mixed_dates() -> None:
    assert resolve_ist_date_range(all_time=True) == (None, None, None, None)

    with pytest.raises(ValidationDomainError, match="all_time"):
        resolve_ist_date_range(start_date=date(2026, 12, 1), all_time=True)


def test_inverted_date_range_rejected() -> None:
    with pytest.raises(ValidationDomainError, match="start_date"):
        resolve_ist_date_range(
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 5),
        )


def test_sanitize_csv_cell_escapes_formula_prefixes() -> None:
    assert sanitize_csv_cell("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    assert sanitize_csv_cell("-1+1") == "'-1+1"
    assert sanitize_csv_cell("@SUM(1,2)") == "'@SUM(1,2)"
    assert sanitize_csv_cell("\tcmd") == "'\tcmd"
    assert sanitize_csv_cell("\rcmd") == "'\rcmd"
    assert sanitize_csv_cell("AFFO-1001") == "AFFO-1001"
    assert sanitize_csv_cell(None) == ""
