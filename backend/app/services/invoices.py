"""Order receipt rendering service using immutable persisted order snapshots."""

from __future__ import annotations

import html
import re
from datetime import UTC
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.models.order import Order

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def format_minor_amount(amount_minor: int, currency: str) -> str:
    """Format an integer minor-unit amount with its 3-letter currency code."""
    safe_currency = html.escape(currency or "INR", quote=True)
    return f"{safe_currency} {amount_minor / 100:.2f}"


def get_receipt_filename(order_number: str) -> str:
    """Build a header-safe downloadable HTML receipt filename."""
    cleaned = _SAFE_FILENAME_RE.sub("-", order_number.strip()).strip("-")
    if not cleaned:
        cleaned = "order"
    return f"receipt-{cleaned}.html"


def _esc(value: Any) -> str:
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def _render_address_lines(address_snapshot: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    recipient = address_snapshot.get("recipient_name")
    if recipient:
        lines.append(_esc(recipient))
    phone = address_snapshot.get("phone")
    if phone:
        lines.append(f"Phone: {_esc(phone)}")
    line1 = address_snapshot.get("line1")
    locality = address_snapshot.get("locality")
    street_parts = [part for part in (line1, locality) if part]
    if street_parts:
        lines.append(", ".join(_esc(part) for part in street_parts))
    city = address_snapshot.get("city")
    pincode = address_snapshot.get("pincode")
    city_parts = [part for part in (city, pincode) if part]
    if city_parts:
        lines.append(" - ".join(_esc(part) for part in city_parts))
    delivery_note = address_snapshot.get("delivery_note")
    if delivery_note:
        lines.append(f"Delivery Note: {_esc(delivery_note)}")
    return lines


def render_order_receipt_html(order: Order) -> str:
    """Render a print-ready HTML Order Receipt strictly from immutable order snapshots."""
    order_number = _esc(order.order_number)
    created_at_str = _esc(order.created_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S UTC"))
    order_status = _esc(order.status.replace("_", " ").title())
    payment_method = _esc(order.payment_method.upper())
    payment_status = _esc(order.payment_status.replace("_", " ").title())
    currency = order.currency

    address_lines = _render_address_lines(order.address_snapshot or {})
    address_html = (
        "<br>".join(address_lines)
        if address_lines
        else "No delivery address snapshot recorded."
    )

    item_rows: list[str] = []
    for item in order.items:
        item_currency = item.currency or currency
        item_rows.append(
            "<tr>"
            f"<td>{_esc(item.name_snapshot)}</td>"
            f"<td>{_esc(item.unit_snapshot)}</td>"
            f"<td>{_esc(item.sku_snapshot)}</td>"
            f"<td class=\"num\">{item.quantity}</td>"
            f"<td class=\"num\">{format_minor_amount(item.unit_price_minor, item_currency)}</td>"
            f"<td class=\"num\">{format_minor_amount(item.line_total_minor, item_currency)}</td>"
            "</tr>"
        )
    items_tbody = "\n".join(item_rows)

    totals_rows = [
        ("Subtotal", format_minor_amount(order.subtotal_minor, currency)),
        ("Discount", f"-{format_minor_amount(order.discount_minor, currency)}"),
        ("Delivery Fee", format_minor_amount(order.delivery_fee_minor, currency)),
        ("Tax", format_minor_amount(order.tax_minor, currency)),
        ("Order Total", format_minor_amount(order.total_minor, currency)),
        ("Wallet Applied", f"-{format_minor_amount(order.wallet_applied_minor, currency)}"),
        ("Amount Due", format_minor_amount(order.amount_due_minor, currency)),
    ]
    totals_html = "\n".join(
        f"<tr{' class=\"total-row\"' if label in ('Order Total', 'Amount Due') else ''}>"
        f"<th>{_esc(label)}</th>"
        f"<td class=\"num\">{value}</td>"
        "</tr>"
        for label, value in totals_rows
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Order Receipt - {order_number}</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: #1f2937;
      margin: 2rem auto;
      max-width: 820px;
      padding: 0 1rem;
      line-height: 1.5;
    }}
    .header {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      border-bottom: 2px solid #e5e7eb;
      padding-bottom: 1rem;
      margin-bottom: 1.5rem;
    }}
    .brand {{ font-size: 1.25rem; font-weight: 700; color: #111827; }}
    .doc-title {{ font-size: 1.5rem; font-weight: 700; margin: 0.25rem 0 0; }}
    .meta {{ text-align: right; font-size: 0.9rem; color: #4b5563; }}
    .section {{ margin-bottom: 1.5rem; }}
    .section-title {{
      font-size: 0.85rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: #6b7280;
      margin-bottom: 0.4rem;
    }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 0.5rem; }}
    th, td {{ border-bottom: 1px solid #e5e7eb; padding: 0.6rem 0.5rem; text-align: left; }}
    th {{ font-size: 0.85rem; color: #4b5563; background: #f9fafb; }}
    .num {{ text-align: right; white-space: nowrap; }}
    .totals {{ max-width: 340px; margin-left: auto; }}
    .totals th {{ background: transparent; font-weight: 500; }}
    .total-row th, .total-row td {{
      font-weight: 700;
      color: #111827;
      border-top: 2px solid #d1d5db;
    }}
    .disclaimer {{
      margin-top: 2rem;
      padding: 0.75rem 1rem;
      background: #f3f4f6;
      border-radius: 6px;
      font-size: 0.85rem;
      color: #4b5563;
    }}
  </style>
</head>
<body>
  <header class="header">
    <div>
      <div class="brand">Annapurna</div>
      <h1 class="doc-title">Order Receipt</h1>
    </div>
    <div class="meta">
      <div><strong>Order Number:</strong> {order_number}</div>
      <div><strong>Order Date:</strong> {created_at_str}</div>
      <div><strong>Order Status:</strong> {order_status}</div>
      <div><strong>Payment:</strong> {payment_method} ({payment_status})</div>
    </div>
  </header>

  <section class="section">
    <div class="section-title">Delivery Address</div>
    <div>{address_html}</div>
  </section>

  <section class="section">
    <div class="section-title">Order Items</div>
    <table>
      <thead>
        <tr>
          <th>Item</th>
          <th>Unit</th>
          <th>SKU</th>
          <th class="num">Qty</th>
          <th class="num">Unit Price</th>
          <th class="num">Line Total</th>
        </tr>
      </thead>
      <tbody>
        {items_tbody}
      </tbody>
    </table>
  </section>

  <section class="section">
    <table class="totals">
      <tbody>
        {totals_html}
      </tbody>
    </table>
  </section>

  <footer class="disclaimer">
    This is an Order Receipt for your records and is not a GST Tax Invoice.
  </footer>
</body>
</html>
"""
