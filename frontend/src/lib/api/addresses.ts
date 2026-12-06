import { apiClient, assertApiMode } from './client';
import { isDemoMode } from './config';

export interface AddressDto {
  id: string;
  recipient_name: string;
  phone: string;
  line1: string;
  locality: string;
  city: string;
  pincode: string;
  delivery_note?: string | null;
  is_default: boolean;
}

export interface CreateAddressPayload {
  recipient_name: string;
  phone: string;
  line1: string;
  locality: string;
  city: string;
  pincode: string;
  delivery_note?: string;
  is_default?: boolean;
}

export type UpdateAddressPayload = Partial<CreateAddressPayload>;

export const addressesApi = {
  list(): Promise<AddressDto[]> {
    if (isDemoMode()) return assertApiMode('addressesApi.list');
    return apiClient.get<AddressDto[]>('/addresses');
  },

  create(payload: CreateAddressPayload): Promise<AddressDto> {
    if (isDemoMode()) return assertApiMode('addressesApi.create');
    return apiClient.post<AddressDto>('/addresses', payload);
  },

  update(id: string, payload: UpdateAddressPayload): Promise<AddressDto> {
    if (isDemoMode()) return assertApiMode('addressesApi.update');
    return apiClient.patch<AddressDto>(
      `/addresses/${encodeURIComponent(id)}`,
      payload
    );
  },

  remove(id: string): Promise<void> {
    if (isDemoMode()) return assertApiMode('addressesApi.remove');
    return apiClient.delete<void>(`/addresses/${encodeURIComponent(id)}`);
  },
};
