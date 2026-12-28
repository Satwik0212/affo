import { apiClient, assertApiMode } from './client';
import { API_BASE_URL, isDemoMode } from './config';
import type { ImageKitUploadAuth, OrderDetail, OrderSummary } from './orders';
import type { CatalogueCategory, Money, PaginatedList } from './types';

export interface AdminOrderStatusPayload {
  status: string;
  reason?: string;
}

export interface AdminCodActionPayload {
  reason?: string;
}

export interface AdminUpiActionPayload {
  reason?: string;
}

export interface AdminUpiQrConfig {
  upi_qr_enabled: boolean;
  upi_qr_image_url?: string | null;
  upi_id?: string | null;
  upi_payee_name?: string | null;
  updated_at?: string | null;
}

export interface AdminSaveUpiQrPayload {
  upi_qr_image_url: string;
  upi_id?: string | null;
  upi_payee_name?: string | null;
}

export interface AdminDeliveryDispatchMessageResponse {
  order_id: string;
  order_number: string;
  order_status: string;
  payment_method: string;
  payment_status: string;
  currency: string;
  total_minor: number;
  amount_due_minor: number;
  message_text: string;
  whatsapp_share_url: string;
  generated_at: string;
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

export interface AdminAuditEventItem {
  id: string;
  actor_user_id?: string | null;
  action: string;
  entity_type: string;
  entity_id?: string | null;
  request_id?: string | null;
  payload: Record<string, unknown>;
  created_at: string;
}

export type AdminNotificationChannel = 'in_app' | 'email' | 'sms' | 'whatsapp';

export interface AdminNotificationCreatePayload {
  target_user_id?: string | null;
  channel?: AdminNotificationChannel;
  title: string;
  body: string;
}

export interface AdminNotificationItem {
  id: string;
  user_id: string;
  channel: string;
  title: string;
  body: string;
  is_read: boolean;
  read_at?: string | null;
  created_at: string;
}

export interface AdminNotificationListResponse {
  items: AdminNotificationItem[];
  unread_count: number;
  next_cursor?: string | null;
  has_more: boolean;
}

export interface AdminNotificationBulkReadResponse {
  marked_count: number;
  unread_count: number;
}

export type AdminCustomerStatusFilter =
  | 'active'
  | 'suspended'
  | 'pending_deletion'
  | 'deleted';

export interface AdminCustomerSummary {
  id: string;
  name: string;
  phone: string;
  email?: string | null;
  status: string;
  created_at: string;
}

export interface AdminDeletionRequestSummary {
  id: string;
  status: string;
  submitted_at: string;
  resolved_at?: string | null;
}

export interface AdminCustomerDetail {
  id: string;
  name: string;
  phone: string;
  email?: string | null;
  status: string;
  phone_verified_at?: string | null;
  email_verified_at?: string | null;
  created_at: string;
  updated_at: string;
  order_count: number;
  deletion_requests: AdminDeletionRequestSummary[];
}

export interface AdminCustomerStatusPayload {
  status: 'active' | 'suspended';
  reason: string;
  expected_updated_at?: string | null;
}

export interface AdminDeletionRequestResolvePayload {
  action: 'approve' | 'reject';
  reason?: string;
}

export interface AdminReportQueryParams {
  start_date?: string;
  end_date?: string;
  all_time?: boolean;
}

export interface AdminReportSummary {
  total_orders: number;
  total_revenue: Money;
  gross_revenue: Money;
  collected_revenue: Money;
  net_revenue: Money;
  refunds_represented: boolean;
  pending_orders: number;
  active_products: number;
  total_customers: number;
  timezone: string;
  start_date?: string | null;
  end_date?: string | null;
  all_time: boolean;
}

export interface AdminRevenueTrendPoint {
  bucket_start: string;
  label: string;
  order_count: number;
  gross_revenue: Money;
  collected_revenue: Money;
  net_revenue: Money;
}

export interface AdminRevenueTrendsResponse {
  granularity: 'daily' | 'weekly' | 'monthly';
  timezone: string;
  start_date?: string | null;
  end_date?: string | null;
  all_time: boolean;
  refunds_represented: boolean;
  points: AdminRevenueTrendPoint[];
}

export interface AdminTopProductMetric {
  product_id: string;
  product_name: string;
  units_sold: number;
  gross_revenue: Money;
  collected_revenue: Money;
}

export interface AdminCategoryBreakdownItem {
  category_id: string;
  category_name: string;
  units_sold: number;
  gross_revenue: Money;
  collected_revenue: Money;
}

export interface AdminOrderStatusBreakdownItem {
  status: string;
  order_count: number;
  gross_revenue: Money;
}

export interface AdminAnalyticsBreakdownsResponse {
  timezone: string;
  start_date?: string | null;
  end_date?: string | null;
  all_time: boolean;
  top_products: AdminTopProductMetric[];
  categories: AdminCategoryBreakdownItem[];
  order_statuses: AdminOrderStatusBreakdownItem[];
}

function buildReportQuery(
  params?: AdminReportQueryParams & {
    granularity?: 'daily' | 'weekly' | 'monthly';
    limit?: number;
  }
): string {
  const qs = new URLSearchParams();
  if (params?.granularity) qs.set('granularity', params.granularity);
  if (params?.limit !== undefined) qs.set('limit', String(params.limit));
  if (params?.all_time) {
    qs.set('all_time', 'true');
  } else {
    if (params?.start_date) qs.set('start_date', params.start_date);
    if (params?.end_date) qs.set('end_date', params.end_date);
  }
  const query = qs.toString();
  return query ? `?${query}` : '';
}

export interface AdminProductVariantSummary {
  id: string;
  sku: string;
  label: string;
  unit: string;
  price: Money;
  compare_at_price?: Money | null;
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
  createCategory(payload: {
    name: string;
    sort_order?: number;
    is_active?: boolean;
  }): Promise<CatalogueCategory> {
    if (isDemoMode()) return assertApiMode('adminApi.createCategory');
    return apiClient.post<CatalogueCategory>('/admin/categories', payload);
  },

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

  confirmUpiPayment(
    orderId: string,
    payload?: AdminUpiActionPayload,
    idempotencyKey?: string
  ): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.confirmUpiPayment');
    const cleanKey = idempotencyKey?.trim();
    return apiClient.post<OrderDetail>(
      `/admin/orders/${encodeURIComponent(orderId)}/upi-confirm`,
      payload ?? {},
      cleanKey ? { headers: { 'Idempotency-Key': cleanKey } } : undefined
    );
  },

  rejectUpiPayment(
    orderId: string,
    payload?: AdminUpiActionPayload,
    idempotencyKey?: string
  ): Promise<OrderDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.rejectUpiPayment');
    const cleanKey = idempotencyKey?.trim();
    return apiClient.post<OrderDetail>(
      `/admin/orders/${encodeURIComponent(orderId)}/upi-reject`,
      payload ?? {},
      cleanKey ? { headers: { 'Idempotency-Key': cleanKey } } : undefined
    );
  },

  getUpiQrConfig(): Promise<AdminUpiQrConfig> {
    if (isDemoMode()) return assertApiMode('adminApi.getUpiQrConfig');
    return apiClient.get<AdminUpiQrConfig>('/admin/settings/upi-qr');
  },

  saveUpiQrConfig(payload: AdminSaveUpiQrPayload): Promise<AdminUpiQrConfig> {
    if (isDemoMode()) return assertApiMode('adminApi.saveUpiQrConfig');
    return apiClient.put<AdminUpiQrConfig>('/admin/settings/upi-qr', payload);
  },

  deleteUpiQrConfig(): Promise<AdminUpiQrConfig> {
    if (isDemoMode()) return assertApiMode('adminApi.deleteUpiQrConfig');
    return apiClient.delete<AdminUpiQrConfig>('/admin/settings/upi-qr');
  },

  generateDispatchMessage(
    orderId: string
  ): Promise<AdminDeliveryDispatchMessageResponse> {
    if (isDemoMode()) return assertApiMode('adminApi.generateDispatchMessage');
    return apiClient.post<AdminDeliveryDispatchMessageResponse>(
      `/admin/delivery/orders/${encodeURIComponent(orderId)}/dispatch-message`,
      {}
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

  getCustomers(params?: {
    query?: string;
    status?: AdminCustomerStatusFilter | 'all';
    cursor?: string;
    limit?: number;
  }): Promise<PaginatedList<AdminCustomerSummary>> {
    if (isDemoMode()) return assertApiMode('adminApi.getCustomers');
    const qs = new URLSearchParams();
    if (params?.query?.trim()) qs.set('query', params.query.trim());
    if (params?.status && params.status !== 'all') qs.set('status', params.status);
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<PaginatedList<AdminCustomerSummary>>(
      `/admin/customers${query ? `?${query}` : ''}`
    );
  },

  getCustomerDetail(customerId: string): Promise<AdminCustomerDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.getCustomerDetail');
    return apiClient.get<AdminCustomerDetail>(
      `/admin/customers/${encodeURIComponent(customerId)}`
    );
  },

  updateCustomerStatus(
    customerId: string,
    payload: AdminCustomerStatusPayload
  ): Promise<AdminCustomerDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.updateCustomerStatus');
    return apiClient.patch<AdminCustomerDetail>(
      `/admin/customers/${encodeURIComponent(customerId)}/status`,
      payload
    );
  },

  resolveCustomerDeletionRequest(
    customerId: string,
    requestId: string,
    payload: AdminDeletionRequestResolvePayload
  ): Promise<AdminCustomerDetail> {
    if (isDemoMode()) return assertApiMode('adminApi.resolveCustomerDeletionRequest');
    return apiClient.post<AdminCustomerDetail>(
      `/admin/customers/${encodeURIComponent(customerId)}/deletion-requests/${encodeURIComponent(requestId)}/resolve`,
      payload
    );
  },

  getSummary(params?: AdminReportQueryParams): Promise<AdminReportSummary> {
    if (isDemoMode()) return assertApiMode('adminApi.getSummary');
    return apiClient.get<AdminReportSummary>(`/admin/reports/summary${buildReportQuery(params)}`);
  },

  getTrends(
    params?: AdminReportQueryParams & { granularity?: 'daily' | 'weekly' | 'monthly' }
  ): Promise<AdminRevenueTrendsResponse> {
    if (isDemoMode()) return assertApiMode('adminApi.getTrends');
    return apiClient.get<AdminRevenueTrendsResponse>(
      `/admin/reports/trends${buildReportQuery(params)}`
    );
  },

  getBreakdowns(
    params?: AdminReportQueryParams & { limit?: number }
  ): Promise<AdminAnalyticsBreakdownsResponse> {
    if (isDemoMode()) return assertApiMode('adminApi.getBreakdowns');
    return apiClient.get<AdminAnalyticsBreakdownsResponse>(
      `/admin/reports/breakdowns${buildReportQuery(params)}`
    );
  },

  exportOrdersCsvUrl(params?: AdminReportQueryParams): string {
    return `${API_BASE_URL.replace(/\/+$/, '')}/admin/reports/orders.csv${buildReportQuery(params)}`;
  },

  async exportOrdersCsv(params?: AdminReportQueryParams): Promise<Blob> {
    if (isDemoMode()) return assertApiMode('adminApi.exportOrdersCsv');
    const response = await fetch(this.exportOrdersCsvUrl(params), {
      method: 'GET',
      credentials: 'include',
    });
    if (!response.ok) {
      let message = `CSV export failed (${response.status})`;
      try {
        const body = (await response.json()) as {
          error?: { message?: string };
          detail?: string;
        };
        message = body?.error?.message || body?.detail || message;
      } catch {
        // Ignore non-JSON error payloads
      }
      throw new Error(message);
    }
    return response.blob();
  },

  getAuditEvents(params?: {
    actor_user_id?: string;
    action?: string;
    entity_type?: string;
    entity_id?: string;
    start_date?: string;
    end_date?: string;
    cursor?: string;
    limit?: number;
  }): Promise<PaginatedList<AdminAuditEventItem>> {
    if (isDemoMode()) return assertApiMode('adminApi.getAuditEvents');
    const qs = new URLSearchParams();
    if (params?.actor_user_id?.trim()) qs.set('actor_user_id', params.actor_user_id.trim());
    if (params?.action?.trim()) qs.set('action', params.action.trim());
    if (params?.entity_type?.trim()) qs.set('entity_type', params.entity_type.trim());
    if (params?.entity_id?.trim()) qs.set('entity_id', params.entity_id.trim());
    if (params?.start_date) qs.set('start_date', params.start_date);
    if (params?.end_date) qs.set('end_date', params.end_date);
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<PaginatedList<AdminAuditEventItem>>(
      `/admin/audit-events${query ? `?${query}` : ''}`
    );
  },

  getAuditEvent(eventId: string): Promise<AdminAuditEventItem> {
    if (isDemoMode()) return assertApiMode('adminApi.getAuditEvent');
    return apiClient.get<AdminAuditEventItem>(
      `/admin/audit-events/${encodeURIComponent(eventId)}`
    );
  },

  getNotifications(params?: {
    is_read?: boolean;
    channel?: AdminNotificationChannel | 'all';
    cursor?: string;
    limit?: number;
  }): Promise<AdminNotificationListResponse> {
    if (isDemoMode()) return assertApiMode('adminApi.getNotifications');
    const qs = new URLSearchParams();
    if (params?.is_read !== undefined) qs.set('is_read', String(params.is_read));
    if (params?.channel && params.channel !== 'all') qs.set('channel', params.channel);
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<AdminNotificationListResponse>(
      `/admin/notifications${query ? `?${query}` : ''}`
    );
  },

  createNotification(
    payload: AdminNotificationCreatePayload
  ): Promise<AdminNotificationItem> {
    if (isDemoMode()) return assertApiMode('adminApi.createNotification');
    return apiClient.post<AdminNotificationItem>('/admin/notifications', payload);
  },

  markNotificationRead(notificationId: string): Promise<AdminNotificationItem> {
    if (isDemoMode()) return assertApiMode('adminApi.markNotificationRead');
    return apiClient.post<AdminNotificationItem>(
      `/admin/notifications/${encodeURIComponent(notificationId)}/read`,
      {}
    );
  },

  markAllNotificationsRead(): Promise<AdminNotificationBulkReadResponse> {
    if (isDemoMode()) return assertApiMode('adminApi.markAllNotificationsRead');
    return apiClient.post<AdminNotificationBulkReadResponse>(
      '/admin/notifications/read-all',
      {}
    );
  },

  getImageKitUploadAuth(purpose?: 'product' | 'payment_qr'): Promise<ImageKitUploadAuth> {
    if (isDemoMode()) return assertApiMode('adminApi.getImageKitUploadAuth');
    return apiClient.post<ImageKitUploadAuth>(
      '/admin/media/imagekit-auth',
      purpose ? { purpose } : {}
    );
  },
};
