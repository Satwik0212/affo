import { apiClient, ApiClientError, assertApiMode } from './client';
import { isDemoMode } from './config';
import type { PaginatedList } from './types';

export interface ServiceabilityCheckRequest {
  pincode: string;
}

export interface ServiceabilitySlot {
  id: string;
  label: string;
  start_utc?: string | null;
  end_utc?: string | null;
}

export interface ServiceabilityCheckResponse {
  pincode: string;
  serviceable: boolean;
  city?: string | null;
  state?: string | null;
  min_order_minor?: number | null;
  delivery_fee_minor?: number | null;
  notes?: string | null;
  available_slots: ServiceabilitySlot[];
}

export interface AdminServiceablePincode {
  id: string;
  pincode: string;
  city: string;
  state: string;
  is_active: boolean;
  min_order_minor: number;
  delivery_fee_minor: number;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminServiceablePincodeCreate {
  pincode: string;
  city: string;
  state: string;
  is_active?: boolean;
  min_order_minor?: number;
  delivery_fee_minor?: number;
  notes?: string | null;
}

export interface AdminServiceablePincodeUpdate {
  city?: string;
  state?: string;
  is_active?: boolean;
  min_order_minor?: number;
  delivery_fee_minor?: number;
  notes?: string | null;
}

export const serviceabilityApi = {
  check(pincode: string): Promise<ServiceabilityCheckResponse> {
    if (isDemoMode()) return assertApiMode('serviceabilityApi.check');
    const payload: ServiceabilityCheckRequest = {
      pincode: pincode.trim(),
    };
    return apiClient.post<ServiceabilityCheckResponse>('/serviceability/check', payload);
  },

  listAdminPincodes(params?: {
    is_active?: boolean;
    query?: string;
    limit?: number;
    offset?: number;
  }): Promise<PaginatedList<AdminServiceablePincode>> {
    if (isDemoMode()) return assertApiMode('serviceabilityApi.listAdminPincodes');
    const qs = new URLSearchParams();
    if (params?.is_active !== undefined) qs.set('is_active', String(params.is_active));
    if (params?.query?.trim()) qs.set('query', params.query.trim());
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    if (params?.offset !== undefined) qs.set('offset', String(params.offset));
    const query = qs.toString();
    return apiClient.get<PaginatedList<AdminServiceablePincode>>(
      `/admin/serviceability/pincodes${query ? `?${query}` : ''}`
    );
  },

  createAdminPincode(
    payload: AdminServiceablePincodeCreate
  ): Promise<AdminServiceablePincode> {
    if (isDemoMode()) return assertApiMode('serviceabilityApi.createAdminPincode');
    return apiClient.post<AdminServiceablePincode>(
      '/admin/serviceability/pincodes',
      payload
    );
  },

  updateAdminPincode(
    pincodeId: string,
    payload: AdminServiceablePincodeUpdate
  ): Promise<AdminServiceablePincode> {
    if (isDemoMode()) return assertApiMode('serviceabilityApi.updateAdminPincode');
    return apiClient.patch<AdminServiceablePincode>(
      `/admin/serviceability/pincodes/${encodeURIComponent(pincodeId)}`,
      payload
    );
  },

  deleteAdminPincode(pincodeId: string): Promise<void> {
    if (isDemoMode()) return assertApiMode('serviceabilityApi.deleteAdminPincode');
    return apiClient.delete<void>(
      `/admin/serviceability/pincodes/${encodeURIComponent(pincodeId)}`
    );
  },
};

/** Format serviceability API errors across 401/403/404/409/422 and network failures. */
export function formatServiceabilityError(err: unknown, fallback: string): string {
  if (err instanceof ApiClientError) {
    switch (err.status) {
      case 401:
        return 'Authentication required. Please sign in and try again.';
      case 403:
        return 'You do not have permission to perform this serviceability action.';
      case 404:
        return 'Requested PIN code serviceability record was not found.';
      case 409:
        return err.message || 'This PIN code already exists or conflicts with an existing record.';
      case 422:
        return err.message || 'Please enter a valid 6-digit PIN code and required fields.';
      default:
        return err.message || fallback;
    }
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return fallback;
}
