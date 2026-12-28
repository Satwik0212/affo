"""ORM model registry for Alembic metadata discovery."""

from app.db.base import Base
from app.models.address import Address
from app.models.audit_event import AuditEvent
from app.models.cart import Cart, CartItem
from app.models.category import Category
from app.models.checkout_quote import CheckoutQuote, CheckoutQuoteItem
from app.models.contact_request import ContactRequest
from app.models.coupon import Coupon
from app.models.deletion_request import DeletionRequest
from app.models.delivery_slot import DeliverySlot
from app.models.idempotency import IdempotencyRecord
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.models.inventory_reservation import InventoryReservation
from app.models.notification import Notification
from app.models.order import Order
from app.models.order_event import OrderStatusEvent
from app.models.order_item import OrderItem
from app.models.payment import PaymentAttempt
from app.models.payment_event import PaymentEvent
from app.models.product import Product
from app.models.product_media import ProductMedia
from app.models.product_variant import ProductVariant
from app.models.referral import Referral, ReferralCode
from app.models.review import Review
from app.models.serviceability import ServiceablePincode
from app.models.store_setting import StoreSetting
from app.models.user import User
from app.models.user_session import UserSession
from app.models.wallet import Wallet, WalletTransaction

__all__ = [
    "Base",
    "Category",
    "Product",
    "ProductVariant",
    "ProductMedia",
    "User",
    "Address",
    "UserSession",
    "DeletionRequest",
    "Cart",
    "CartItem",
    "InventoryBalance",
    "InventoryMovement",
    "CheckoutQuote",
    "CheckoutQuoteItem",
    "InventoryReservation",
    "Order",
    "OrderItem",
    "OrderStatusEvent",
    "PaymentAttempt",
    "PaymentEvent",
    "IdempotencyRecord",
    "Review",
    "Wallet",
    "WalletTransaction",
    "ReferralCode",
    "Referral",
    "Coupon",
    "Notification",
    "AuditEvent",
    "ContactRequest",
    "ServiceablePincode",
    "DeliverySlot",
    "StoreSetting",
]
