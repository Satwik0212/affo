import { apiClient } from './client';
import { isDemoMode } from './config';
import { ordersApi, type QuoteRequest, type QuoteResponse } from './orders';

export type { QuoteRequest, QuoteResponse };

export interface PublicPaymentConfig {
  upi_qr_enabled: boolean;
  upi_qr_image_url?: string | null;
  upi_id?: string | null;
  upi_payee_name?: string | null;
  reservation_hold_minutes?: number;
}

export const DEFAULT_PUBLIC_PAYMENT_CONFIG: PublicPaymentConfig = {
  upi_qr_enabled: false,
  upi_qr_image_url: null,
  upi_id: null,
  upi_payee_name: null,
  reservation_hold_minutes: 15,
};

export function normalizePublicPaymentConfig(raw: unknown): PublicPaymentConfig {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return { ...DEFAULT_PUBLIC_PAYMENT_CONFIG };
  }
  const obj = raw as Record<string, unknown>;
  const imageUrl =
    typeof obj.upi_qr_image_url === 'string' && obj.upi_qr_image_url.trim().length > 0
      ? obj.upi_qr_image_url.trim()
      : null;
  const enabled = obj.upi_qr_enabled === true && Boolean(imageUrl);
  return {
    upi_qr_enabled: enabled,
    upi_qr_image_url: enabled ? imageUrl : null,
    upi_id: typeof obj.upi_id === 'string' && obj.upi_id.trim() ? obj.upi_id.trim() : null,
    upi_payee_name:
      typeof obj.upi_payee_name === 'string' && obj.upi_payee_name.trim()
        ? obj.upi_payee_name.trim()
        : null,
    reservation_hold_minutes:
      typeof obj.reservation_hold_minutes === 'number' && obj.reservation_hold_minutes > 0
        ? obj.reservation_hold_minutes
        : 15,
  };
}

export const checkoutApi = {
  quote(payload: QuoteRequest, idempotencyKey?: string): Promise<QuoteResponse> {
    return ordersApi.getCheckoutQuote(payload, idempotencyKey);
  },

  async getPaymentConfig(): Promise<PublicPaymentConfig> {
    if (isDemoMode()) {
      return { ...DEFAULT_PUBLIC_PAYMENT_CONFIG };
    }
    try {
      const res = await apiClient.get<unknown>('/checkout/payment-config');
      return normalizePublicPaymentConfig(res);
    } catch {
      return { ...DEFAULT_PUBLIC_PAYMENT_CONFIG };
    }
  },
};
