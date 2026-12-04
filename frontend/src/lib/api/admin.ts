import { apiClient, assertApiMode } from './client';
import { isDemoMode } from './config';
import type { OrderDetail } from './orders';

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

export const adminApi = {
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

  adjustInventory(
    payload: AdminInventoryAdjustmentPayload
  ): Promise<AdminInventoryAdjustmentResponse> {
    if (isDemoMode()) return assertApiMode('adminApi.adjustInventory');
    return apiClient.post<AdminInventoryAdjustmentResponse>(
      '/admin/inventory/adjustments',
      payload
    );
  },
};
