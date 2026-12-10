import { authApi, type AuthCustomer, type DeletionRequestResponse } from './auth';

export type { AuthCustomer, DeletionRequestResponse };

export const profileApi = {
  getMe(): Promise<AuthCustomer> {
    return authApi.getMe();
  },

  updateMe(payload: { name?: string; email?: string; phone?: string }): Promise<AuthCustomer> {
    return authApi.updateMe(payload);
  },

  requestDeletion(): Promise<DeletionRequestResponse> {
    return authApi.requestDeletion();
  },

  listDeletionRequests(): Promise<DeletionRequestResponse[]> {
    return authApi.listDeletionRequests();
  },

  getDeletionRequest(requestId: string): Promise<DeletionRequestResponse> {
    return authApi.getDeletionRequest(requestId);
  },
};
