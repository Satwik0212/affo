import { apiClient, assertApiMode } from './client';
import { API_BASE_URL, isDemoMode } from './config';
import type { OrderDetail, OrderSummary } from './orders';
import type { Money, PaginatedList } from './types';

export interface AdminOrderStatusPayload {
  status: string;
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
}

export interface AdminInventoryItem {
  variant_id: string;
  product_id: string;
  product_name: string;
  sku?: string;
  unit: string;
  on_hand: number;
  reserved: number;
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

export const adminApi = {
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

  captureCodPayment(orderId: string): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.captureCodPayment');
    return apiClient.post<OrderDetail>(
      `/admin/orders/${encodeURIComponent(orderId)}/cod-capture`
    );
  },

  getInventory(): Promise<AdminInventoryItem[]> {
    if (isDemoMode()) return assertApiMode('adminApi.getInventory');
    return apiClient.get<AdminInventoryItem[]>('/admin/inventory');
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
