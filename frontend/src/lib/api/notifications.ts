import { apiClient, assertApiMode } from './client';
import { isDemoMode } from './config';

export interface CustomerNotificationItem {
  id: string;
  channel: string;
  title: string;
  body: string;
  is_read: boolean;
  read_at?: string | null;
  created_at: string;
}

export interface CustomerNotificationListResponse {
  items: CustomerNotificationItem[];
  unread_count: number;
  next_cursor?: string | null;
  has_more: boolean;
}

export interface CustomerNotificationBulkReadResponse {
  marked_count: number;
  unread_count: number;
}

export const notificationsApi = {
  list(params?: {
    is_read?: boolean;
    cursor?: string;
    limit?: number;
  }): Promise<CustomerNotificationListResponse> {
    if (isDemoMode()) return assertApiMode('notificationsApi.list');
    const qs = new URLSearchParams();
    if (params?.is_read !== undefined) qs.set('is_read', String(params.is_read));
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<CustomerNotificationListResponse>(
      `/me/notifications${query ? `?${query}` : ''}`
    );
  },

  markRead(notificationId: string): Promise<CustomerNotificationItem> {
    if (isDemoMode()) return assertApiMode('notificationsApi.markRead');
    return apiClient.post<CustomerNotificationItem>(
      `/me/notifications/${encodeURIComponent(notificationId)}/read`,
      {}
    );
  },

  markAllRead(): Promise<CustomerNotificationBulkReadResponse> {
    if (isDemoMode()) return assertApiMode('notificationsApi.markAllRead');
    return apiClient.post<CustomerNotificationBulkReadResponse>(
      '/me/notifications/read-all',
      {}
    );
  },
};
