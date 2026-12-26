"""Integration contract tests for public catalogue endpoints."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import create_app
from app.repositories import catalogue as catalogue_repo


def _make_sample_category(cat_id: uuid.UUID | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        id=cat_id or uuid.UUID("11111111-1111-1111-1111-111111111111"),
        name="Fruits",
        slug="fruits",
        parent_id=None,
    )


def _make_sample_product(
    *,
    prod_id: uuid.UUID,
    category: SimpleNamespace,
    name: str,
    price_minor: int,
    variant_id: uuid.UUID,
) -> SimpleNamespace:
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=prod_id,
        slug=name.lower().replace(" ", "-"),
        name=name,
        description=f"Fresh {name}",
        category=category,
        media_video_url=None,
        media=[
            SimpleNamespace(
                id=uuid.uuid4(),
                url="/images/products/apple.jpg",
                alt_text=name,
                media_type="image",
                is_primary=True,
                sort_order=0,
                created_at=now,
            )
        ],
        variants=[
            SimpleNamespace(
                id=variant_id,
                sku=f"SKU-{name[:4].upper()}",
                label="1 kg",
                unit="1 kg",
                price_minor=price_minor,
                currency="INR",
                is_active=True,
                sort_order=0,
            )
        ],
    )


def _client_with_dummy_db() -> TestClient:
    app = create_app()

    def override_get_db() -> Iterator[object]:
        yield object()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_get_categories_returns_paginated_envelope(monkeypatch) -> None:
    cat = _make_sample_category()

    monkeypatch.setattr(catalogue_repo, "list_active_categories", lambda _: [cat])

    with _client_with_dummy_db() as client:
        res = client.get("/api/v1/categories")
        assert res.status_code == 200
        assert res.json() == {
            "items": [
                {
                    "id": str(cat.id),
                    "name": "Fruits",
                    "slug": "fruits",
                    "parent_id": None,
                }
            ],
            "next_cursor": None,
            "has_more": False,
            "total_count": None,
        }


def test_get_products_supports_filters_pagination_and_money_dto(monkeypatch) -> None:
    cat = _make_sample_category()
    p1_id = uuid.UUID("22222222-2222-2222-2222-222222222222")
    v1_id = uuid.UUID("33333333-3333-3333-3333-333333333333")
    p1 = _make_sample_product(
        prod_id=p1_id,
        category=cat,
        name="Shimla Apple",
        price_minor=14000,
        variant_id=v1_id,
    )
    captured_kwargs: dict[str, object] = {}

    def fake_list_products(_: object, **kwargs: object):
        captured_kwargs.update(kwargs)
        next_cursor = catalogue_repo.encode_offset_cursor(1)
        return [p1], {v1_id: True}, next_cursor

    monkeypatch.setattr(catalogue_repo, "list_products", fake_list_products)

    with _client_with_dummy_db() as client:
        res = client.get(
            "/api/v1/products",
            params={
                "q": "apple",
                "category_id": str(cat.id),
                "available_only": "true",
                "sort": "price_asc",
                "limit": 1,
            },
        )
        assert res.status_code == 200
        assert captured_kwargs == {
            "q": "apple",
            "category_id": cat.id,
            "available_only": True,
            "sort": "price_asc",
            "cursor": None,
            "limit": 1,
        }

        body = res.json()
        assert body["next_cursor"] == catalogue_repo.encode_offset_cursor(1)
        assert body["has_more"] is True
        assert body["items"] == [
            {
                "id": str(p1_id),
                "slug": "shimla-apple",
                "name": "Shimla Apple",
                "description": "Fresh Shimla Apple",
                "category": {
                    "id": str(cat.id),
                    "name": "Fruits",
                    "slug": "fruits",
                    "parent_id": None,
                },
                "images": [{"url": "/images/products/apple.jpg", "alt": "Shimla Apple"}],
                "media_video_url": None,
                "variants": [
                    {
                        "id": str(v1_id),
                        "sku": "SKU-SHIM",
                        "label": "1 kg",
                        "unit": "1 kg",
                        "price": {"amount_minor": 14000, "currency": "INR"},
                        "compare_at_price": None,
                        "available": True,
                    }
                ],
            }
        ]


def test_get_product_by_id_returns_404_envelope_when_missing(monkeypatch) -> None:
    monkeypatch.setattr(catalogue_repo, "get_active_product_by_id", lambda _, __: None)

    missing_id = "44444444-4444-4444-4444-444444444444"
    with _client_with_dummy_db() as client:
        res = client.get(
            f"/api/v1/products/{missing_id}",
            headers={"X-Request-Id": "req-cat-404"},
        )
        assert res.status_code == 404
        assert res.json() == {
            "error": {
                "code": "not_found",
                "message": f"Product {missing_id} not found",
                "request_id": "req-cat-404",
            }
        }


def test_catalogue_repo_queries_require_active_variant() -> None:
    from sqlalchemy import create_mock_engine
    from sqlalchemy.dialects import postgresql

    captured_sql: list[str] = []

    class _FakeSession:
        def scalars(self, stmt):
            captured_sql.append(
                str(stmt.compile(dialect=postgresql.dialect()))
            )

            class _Res:
                def unique(self):
                    return self

                def all(self):
                    return []

            return _Res()

        def scalar(self, stmt):
            captured_sql.append(
                str(stmt.compile(dialect=postgresql.dialect()))
            )
            return None

    _ = create_mock_engine("postgresql+psycopg://", lambda *_, **__: None)
    catalogue_repo.list_products(_FakeSession())
    catalogue_repo.get_active_product_by_id(_FakeSession(), uuid.uuid4())
    assert len(captured_sql) == 2
    assert all("product_variants" in sql and "EXISTS" in sql for sql in captured_sql)
