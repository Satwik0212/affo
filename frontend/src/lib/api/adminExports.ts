import { API_BASE_URL, isDemoMode } from './config';
import { assertApiMode } from './client';

export type AdminExportDataset =
  | 'products'
  | 'inventory'
  | 'customers'
  | 'orders'
  | 'delivery-slots'
  | 'serviceability'
  | 'notifications'
  | 'audit-events'
  | 'all';

export interface AdminExportParams {
  start_date?: string;
  end_date?: string;
  all_time?: boolean;
}

const DATASET_ROUTES: Record<AdminExportDataset, { path: string; fallbackFilename: string }> = {
  products: { path: '/admin/exports/products.csv', fallbackFilename: 'products.csv' },
  inventory: { path: '/admin/exports/inventory.csv', fallbackFilename: 'inventory.csv' },
  customers: { path: '/admin/exports/customers.csv', fallbackFilename: 'customers.csv' },
  orders: { path: '/admin/exports/orders.csv', fallbackFilename: 'orders.csv' },
  'delivery-slots': {
    path: '/admin/exports/delivery-slots.csv',
    fallbackFilename: 'delivery-slots.csv',
  },
  serviceability: {
    path: '/admin/exports/serviceability.csv',
    fallbackFilename: 'serviceability.csv',
  },
  notifications: {
    path: '/admin/exports/notifications.csv',
    fallbackFilename: 'notifications.csv',
  },
  'audit-events': {
    path: '/admin/exports/audit-events.csv',
    fallbackFilename: 'audit-events.csv',
  },
  all: { path: '/admin/exports/all.zip', fallbackFilename: 'annapurna-exports-all.zip' },
};

export function extractFilenameFromDisposition(
  disposition: string | null,
  fallback: string
): string {
  if (!disposition) return fallback;
  const utf8Match = /filename\*=UTF-8''([^;\s]+)/i.exec(disposition);
  const rawName = utf8Match?.[1]
    ? decodeURIComponent(utf8Match[1])
    : /filename="?([^";]+)"?/i.exec(disposition)?.[1];
  if (!rawName) return fallback;
  const sanitized = rawName.replace(/[/\\?%*:|"<>]/g, '').trim();
  return sanitized || fallback;
}

function mapExportErrorMessage(status: number, serverMessage?: string): string {
  if (serverMessage) return serverMessage;
  switch (status) {
    case 401:
      return 'Authentication required. Please sign in as an administrator.';
    case 403:
      return 'Administrator permissions are required to export data.';
    case 404:
      return 'Export endpoint was not found.';
    case 422:
      return 'Invalid export filter parameters.';
    case 429:
      return 'Too many export requests. Please wait a moment and try again.';
    case 503:
      return 'Export service is temporarily unavailable. Please try again shortly.';
    case 500:
    default:
      return `Export failed (${status}). Please try again.`;
  }
}

export const adminExportsApi = {
  async download(
    dataset: AdminExportDataset,
    params?: AdminExportParams
  ): Promise<{ blob: Blob; filename: string }> {
    if (isDemoMode()) return assertApiMode('adminExportsApi.download');

    const meta = DATASET_ROUTES[dataset];
    const qs = new URLSearchParams();
    if (dataset === 'orders' || dataset === 'audit-events' || dataset === 'all') {
      if (params?.all_time && dataset !== 'audit-events') {
        qs.set('all_time', 'true');
      } else {
        if (params?.start_date) qs.set('start_date', params.start_date);
        if (params?.end_date) qs.set('end_date', params.end_date);
      }
    }
    const query = qs.toString();
    const url = `${API_BASE_URL.replace(/\/+$/, '')}${meta.path}${query ? `?${query}` : ''}`;

    const response = await fetch(url, {
      method: 'GET',
      credentials: 'include',
    });

    if (!response.ok) {
      let serverMsg: string | undefined;
      try {
        const body = (await response.json()) as {
          error?: { message?: string };
          detail?: string;
        };
        serverMsg = body?.error?.message || body?.detail;
      } catch {
        // Ignore non-JSON error bodies
      }
      throw new Error(mapExportErrorMessage(response.status, serverMsg));
    }

    const filename = extractFilenameFromDisposition(
      response.headers.get('Content-Disposition'),
      meta.fallbackFilename
    );
    const blob = await response.blob();
    return { blob, filename };
  },
};
