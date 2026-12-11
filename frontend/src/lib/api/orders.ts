import { apiClient, assertApiMode } from './client';
import { isDemoMode } from './config';
import type { Money, PaginatedList } from './types';

export interface ServiceabilityResponse {
  serviceable: boolean;
  available_slots: Array<{
    id: string;
    label: string;
    start_utc?: string;
    end_utc?: string;
  }>;
}

export interface CartItemPayload {
  variant_id: string;
  quantity: number;
}

export interface CartLine {
  variant_id: string;
  quantity: number;
  display_price?: Money | null;
  product_id?: string | null;
  product_name?: string | null;
  product_slug?: string | null;
  variant_label?: string | null;
  unit?: string | null;
  sku?: string | null;
  image_url?: string | null;
  available?: boolean;
  unavailable_reason?: string | null;
}

export interface CartResponse {
  items: CartLine[];
}

export interface QuoteRequest {
  address_id: string;
  slot_id?: string;
  coupon_code?: string;
  wallet_amount_minor?: number;
}

export interface SlotSnapshotDto {
  id: string;
  slot_date: string;
  label: string;
  start_time: string;
  end_time: string;
  cutoff_time: string;
  timezone: string;
}

export interface QuoteResponse {
  quote_id: string;
  expires_at: string;
  items: Array<{
    variant_id: string;
    name: string;
    quantity: number;
    unit_price: Money;
    line_total: Money;
    available?: boolean;
    issue?: string | null;
  }>;
  subtotal: Money;
  discount: Money;
  delivery_fee: Money;
  tax: Money;
  total: Money;
  wallet_applied: Money;
  amount_due: Money;
  issues: string[];
  slot_id?: string | null;
  slot_snapshot?: SlotSnapshotDto | null;
}

export interface CreateOrderRequest {
  address_id: string;
  slot_id?: string;
  coupon_code?: string;
  payment_method: 'cod';
  wallet_amount_minor?: number;
  quote_id?: string;
}

export interface OrderSummary {
  id: string;
  number: string;
  status: string;
  payment_status: string;
  total: Money;
  created_at: string;
}

export interface OrderStatusEventDto {
  id: string;
  from_status?: string | null;
  to_status: string;
  reason?: string | null;
  created_at: string;
}

export interface OrderDetail extends OrderSummary {
  payment_method?: string | null;
  cancellation_reason?: string | null;
  items: Array<{
    variant_id: string;
    name: string;
    unit?: string | null;
    sku?: string | null;
    quantity: number;
    unit_price: Money;
    line_total: Money;
  }>;
  subtotal?: Money | null;
  discount?: Money | null;
  delivery_fee?: Money | null;
  tax?: Money | null;
  wallet_applied?: Money | null;
  amount_due?: Money | null;
  address_snapshot?: Record<string, unknown> | null;
  slot_id?: string | null;
  slot_snapshot?: SlotSnapshotDto | null;
  status_events?: OrderStatusEventDto[];
  payment_action?: Record<string, unknown>;
}

export const ordersApi = {
  checkServiceability(pincode: string): Promise<ServiceabilityResponse> {
    if (isDemoMode()) {
      return Promise.resolve({
        serviceable: true,
        available_slots: [
          { id: 'morning', label: 'Morning (6 AM - 9 AM)' },
          { id: 'evening', label: 'Evening (4 PM - 7 PM)' },
        ],
      });
    }
    return apiClient.post<ServiceabilityResponse>('/serviceability/check', {
      pincode,
    });
  },

  getCart(): Promise<CartResponse> {
    if (isDemoMode()) {
      return Promise.resolve({ items: [] });
    }
    return apiClient.get<CartResponse>('/cart');
  },

  upsertCartItem(variantId: string, quantity: number): Promise<CartResponse> {
    if (isDemoMode()) {
      return Promise.resolve({ items: [{ variant_id: variantId, quantity }] });
    }
    return apiClient.put<CartResponse>(
      `/cart/items/${encodeURIComponent(variantId)}`,
      { quantity }
    );
  },

  removeCartItem(variantId: string): Promise<void> {
    if (isDemoMode()) {
      return Promise.resolve();
    }
    return apiClient.delete<void>(`/cart/items/${encodeURIComponent(variantId)}`);
  },

  getCheckoutQuote(
    payload: QuoteRequest,
    idempotencyKey?: string
  ): Promise<QuoteResponse> {
    if (isDemoMode()) return assertApiMode('ordersApi.getCheckoutQuote');
    const cleanKey = idempotencyKey?.trim();
    return apiClient.post<QuoteResponse>(
      '/checkout/quote',
      payload,
      cleanKey
        ? {
            headers: {
              'Idempotency-Key': cleanKey,
            },
          }
        : undefined
    );
  },

  createOrder(
    payload: CreateOrderRequest,
    idempotencyKey: string
  ): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('ordersApi.createOrder');
    const cleanKey = idempotencyKey.trim();
    if (!cleanKey) {
      return Promise.reject(new Error('Idempotency-Key is required to place an order.'));
    }
    return apiClient.post<OrderDetail>('/orders', payload, {
      headers: {
        'Idempotency-Key': cleanKey,
      },
    });
  },

  getOrders(cursor?: string, limit?: number): Promise<PaginatedList<OrderSummary>> {
    if (isDemoMode()) return assertApiMode('ordersApi.getOrders');
    const qs = new URLSearchParams();
    if (cursor) qs.set('cursor', cursor);
    if (limit !== undefined) qs.set('limit', String(limit));
    const query = qs.toString();
    return apiClient.get<PaginatedList<OrderSummary>>(`/orders${query ? `?${query}` : ''}`);
  },

  getOrderById(orderId: string): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('ordersApi.getOrderById');
    return apiClient.get<OrderDetail>(`/orders/${encodeURIComponent(orderId)}`);
  },

  cancelOrder(orderId: string, reason?: string): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('ordersApi.cancelOrder');
    return apiClient.post<OrderDetail>(
      `/orders/${encodeURIComponent(orderId)}/cancel`,
      reason ? { reason } : {}
    );
  },
};
