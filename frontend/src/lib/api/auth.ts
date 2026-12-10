import { apiClient, assertApiMode } from './client';
import { isDemoMode } from './config';

export interface AuthCustomer {
  id: string;
  name: string;
  email?: string;
  phone: string;
  role?: 'customer' | 'admin' | 'owner';
  created_at: string;
}

export interface RegisterRequest {
  name: string;
  email?: string;
  phone: string;
  password: string;
}

export interface LoginRequest {
  identifier: string;
  password: string;
}

export interface DeletionRequestResponse {
  request_id: string;
  status: string;
  submitted_at: string;
  resolved_at?: string | null;
}

export const authApi = {
  register(payload: RegisterRequest): Promise<AuthCustomer> {
    if (isDemoMode()) return assertApiMode('authApi.register');
    return apiClient.post<AuthCustomer>('/auth/register', payload);
  },

  login(payload: LoginRequest): Promise<AuthCustomer> {
    if (isDemoMode()) return assertApiMode('authApi.login');
    return apiClient.post<AuthCustomer>('/auth/login', payload);
  },

  logout(): Promise<void> {
    if (isDemoMode()) {
      return Promise.resolve();
    }
    return apiClient.post<void>('/auth/logout');
  },

  getMe(): Promise<AuthCustomer> {
    if (isDemoMode()) return assertApiMode('authApi.getMe');
    return apiClient.get<AuthCustomer>('/me');
  },

  updateMe(payload: { name?: string; email?: string; phone?: string }): Promise<AuthCustomer> {
    if (isDemoMode()) return assertApiMode('authApi.updateMe');
    return apiClient.patch<AuthCustomer>('/me', payload);
  },

  requestDeletion(): Promise<DeletionRequestResponse> {
    if (isDemoMode()) return assertApiMode('authApi.requestDeletion');
    return apiClient.post<DeletionRequestResponse>('/me/deletion-requests');
  },

  listDeletionRequests(): Promise<DeletionRequestResponse[]> {
    if (isDemoMode()) return assertApiMode('authApi.listDeletionRequests');
    return apiClient.get<DeletionRequestResponse[]>('/me/deletion-requests');
  },

  getDeletionRequest(requestId: string): Promise<DeletionRequestResponse> {
    if (isDemoMode()) return assertApiMode('authApi.getDeletionRequest');
    return apiClient.get<DeletionRequestResponse>(
      `/me/deletion-requests/${encodeURIComponent(requestId)}`
    );
  },
};
