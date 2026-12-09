import { apiClient, assertApiMode } from './client';
import { API_BASE_URL, isDemoMode } from './config';
import type { OrderDetail, OrderSummary } from './orders';
import type { CatalogueCategory, Money, PaginatedList } from './types';

export interface AdminOrderStatusPayload {
  status: string;
  reason?: string;
}

export interface AdminCodActionPayload {
  reason?: string;
}

export interface AdminInventoryAdjustmentPayload {
  variant_id: string;
  delta: number;
  reason: string;
}

export interface AdminInventoryAdjustmentResponse {
  movement_id: string;
  variant_id: string;
  on_hand: number;
  reserved: number;
  available?: number;
}

export interface AdminInventoryItem {
  variant_id: string;
  product_id: string;
  product_name: string;
  sku?: string;
  unit: string;
  on_hand: number;
  reserved: number;
  available?: number;
}

export interface AdminInventoryMovementItem {
  id: string;
  variant_id: string;
  movement_type: string;
  delta_on_hand: number;
  delta_reserved: number;
  resulting_on_hand: number;
  resulting_reserved: number;
  reason: string;
  actor_user_id?: string | null;
  reference_type?: string | null;
  reference_id?: string | null;
  created_at: string;
}

export interface AdminCustomerSummary {
  id: string;
  name: string;
  phone: string;
  email?: string;
  status: string;
  created_at: string;
}

export interface AdminReportSummary {
  total_orders: number;
  total_revenue: Money;
  pending_orders: number;
  active_products: number;
  total_customers: number;
}

export interface AdminProductVariantSummary {
  id: string;
  sku: string;
  label: string;
  unit: string;
  price: Money;
  is_active: boolean;
  on_hand: number;
  reserved: number;
  available: boolean;
}

export interface AdminProductDetail {
  id: string;
  slug: string;
  name: string;
  description: string;
  status: string;
  is_featured: boolean;
  category: CatalogueCategory;
  images: Array<{ url: string; alt: string }>;
  media_video_url?: string | null;
  variants: AdminProductVariantSummary[];
  total_on_hand: number;
  total_reserved: number;
  created_at: string;
  updated_at: string;
}

export const adminApi = {
  getProducts(params?: {
    status?: string;
    cursor?: string;
    limit?: number;
  }): Promise<PaginatedList<AdminProductDetail>> {
    if (isDemoMode()) return assertApiMode('adminApi.getProducts');
    const qs = new URLSearchParams();
    if (params?.status && params.status !== 'all') qs.set('status', params.status);
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<PaginatedList<AdminProductDetail>>(
      `/admin/products${query ? `?${query}` : ''}`
    );
  },

  getProductById(productId: string): Promise<AdminProductDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.getProductById');
    return apiClient.get<AdminProductDetail>(
      `/admin/products/${encodeURIComponent(productId)}`
    );
  },
  getOrders(params?: { status?: string; cursor?: string }): Promise<PaginatedList<OrderSummary>> {
    if (isDemoMode()) return assertApiMode('adminApi.getOrders');
    const qs = new URLSearchParams();
    if (params?.status && params.status !== 'all') qs.set('status', params.status);
    if (params?.cursor) qs.set('cursor', params.cursor);
    const query = qs.toString();
    return apiClient.get<PaginatedList<OrderSummary>>(`/admin/orders${query ? `?${query}` : ''}`);
  },

  getOrderById(orderId: string): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.getOrderById');
    return apiClient.get<OrderDetail>(`/admin/orders/${encodeURIComponent(orderId)}`);
  },

  updateOrderStatus(
    orderId: string,
    payload: AdminOrderStatusPayload
  ): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.updateOrderStatus');
    return apiClient.patch<OrderDetail>(
      `/admin/orders/${encodeURIComponent(orderId)}/status`,
      payload
    );
  },

  captureCodPayment(
    orderId: string,
    payload?: AdminCodActionPayload,
    idempotencyKey?: string
  ): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.captureCodPayment');
    const cleanKey = idempotencyKey?.trim();
    return apiClient.post<OrderDetail>(
      `/admin/orders/${encodeURIComponent(orderId)}/cod-capture`,
      payload ?? {},
      cleanKey ? { headers: { 'Idempotency-Key': cleanKey } } : undefined
    );
  },

  refuseCodPayment(
    orderId: string,
    payload?: AdminCodActionPayload,
    idempotencyKey?: string
  ): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.refuseCodPayment');
    const cleanKey = idempotencyKey?.trim();
    return apiClient.post<OrderDetail>(
      `/admin/orders/${encodeURIComponent(orderId)}/cod-refusal`,
      payload ?? {},
      cleanKey ? { headers: { 'Idempotency-Key': cleanKey } } : undefined
    );
  },

  getInventory(params?: {
    low_stock?: boolean;
    threshold?: number;
    cursor?: string;
    limit?: number;
  }): Promise<PaginatedList<AdminInventoryItem>> {
    if (isDemoMode()) return assertApiMode('adminApi.getInventory');
    const qs = new URLSearchParams();
    if (params?.low_stock) qs.set('low_stock', 'true');
    if (params?.threshold !== undefined) qs.set('threshold', String(params.threshold));
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<PaginatedList<AdminInventoryItem>>(
      `/admin/inventory${query ? `?${query}` : ''}`
    );
  },

  getInventoryMovements(
    variantId: string,
    params?: { cursor?: string; limit?: number }
  ): Promise<PaginatedList<AdminInventoryMovementItem>> {
    if (isDemoMode()) return assertApiMode('adminApi.getInventoryMovements');
    const qs = new URLSearchParams();
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<PaginatedList<AdminInventoryMovementItem>>(
      `/admin/inventory/${encodeURIComponent(variantId)}/movements${query ? `?${query}` : ''}`
    );
  },

  adjustInventory(
    payload: AdminInventoryAdjustmentPayload
  ): Promise<AdminInventoryAdjustmentResponse> {
    if (isDemoMode()) return assertApiMode('adminApi.adjustInventory');
    return apiClient.post<AdminInventoryAdjustmentResponse>(
      '/admin/inventory/adjustments',
      payload
    );
  },

  getCustomers(): Promise<PaginatedList<AdminCustomerSummary>> {
    if (isDemoMode()) return assertApiMode('adminApi.getCustomers');
    return apiClient.get<PaginatedList<AdminCustomerSummary>>('/admin/customers');
  },

  getSummary(): Promise<AdminReportSummary> {
    if (isDemoMode()) return assertApiMode('adminApi.getSummary');
    return apiClient.get<AdminReportSummary>('/admin/reports/summary');
  },

  exportOrdersCsvUrl(): string {
    return `${API_BASE_URL.replace(/\/+$/, '')}/admin/reports/orders.csv`;
  },
};
