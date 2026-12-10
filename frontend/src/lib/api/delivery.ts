import { apiClient, assertApiMode } from './client';
import { isDemoMode } from './config';
import type { PaginatedList } from './types';

export interface DeliverySlotPublic {
  id: string;
  slot_date: string;
  label: string;
  start_time: string;
  end_time: string;
  cutoff_time: string;
  remaining_capacity: number;
  notes?: string | null;
}

export interface AvailableDeliverySlotsResponse {
  timezone: string;
  slots: DeliverySlotPublic[];
}

export interface AdminDeliverySlot {
  id: string;
  slot_date: string;
  label: string;
  start_time: string;
  end_time: string;
  cutoff_time: string;
  capacity: number;
  reserved_count: number;
  remaining_capacity: number;
  is_active: boolean;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminDeliverySlotCreate {
  slot_date: string;
  label: string;
  start_time: string;
  end_time: string;
  cutoff_time: string;
  capacity: number;
  is_active?: boolean;
  notes?: string | null;
}

export interface AdminDeliverySlotUpdate {
  slot_date?: string;
  label?: string;
  start_time?: string;
  end_time?: string;
  cutoff_time?: string;
  capacity?: number;
  is_active?: boolean;
  notes?: string | null;
}

export const deliveryApi = {
  getAvailableSlots(slotDate?: string): Promise<AvailableDeliverySlotsResponse> {
    if (isDemoMode()) return assertApiMode('deliveryApi.getAvailableSlots');
    const qs = slotDate ? `?slot_date=${encodeURIComponent(slotDate)}` : '';
    return apiClient.get<AvailableDeliverySlotsResponse>(`/delivery/slots${qs}`);
  },

  listAdminSlots(params?: {
    slot_date?: string;
    is_active?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<PaginatedList<AdminDeliverySlot>> {
    if (isDemoMode()) return assertApiMode('deliveryApi.listAdminSlots');
    const qs = new URLSearchParams();
    if (params?.slot_date) qs.set('slot_date', params.slot_date);
    if (params?.is_active !== undefined) qs.set('is_active', String(params.is_active));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    if (params?.offset !== undefined) qs.set('offset', String(params.offset));
    const query = qs.toString();
    return apiClient.get<PaginatedList<AdminDeliverySlot>>(
      `/admin/delivery/slots${query ? `?${query}` : ''}`
    );
  },

  createAdminSlot(payload: AdminDeliverySlotCreate): Promise<AdminDeliverySlot> {
    if (isDemoMode()) return assertApiMode('deliveryApi.createAdminSlot');
    return apiClient.post<AdminDeliverySlot>('/admin/delivery/slots', payload);
  },

  updateAdminSlot(
    slotId: string,
    payload: AdminDeliverySlotUpdate
  ): Promise<AdminDeliverySlot> {
    if (isDemoMode()) return assertApiMode('deliveryApi.updateAdminSlot');
    return apiClient.patch<AdminDeliverySlot>(
      `/admin/delivery/slots/${encodeURIComponent(slotId)}`,
      payload
    );
  },

  deleteAdminSlot(slotId: string): Promise<void> {
    if (isDemoMode()) return assertApiMode('deliveryApi.deleteAdminSlot');
    return apiClient.delete<void>(
      `/admin/delivery/slots/${encodeURIComponent(slotId)}`
    );
  },
};
