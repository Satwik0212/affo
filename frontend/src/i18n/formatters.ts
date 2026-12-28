import type { TFunction } from 'i18next';
import i18n from './index';
import { ApiClientError } from '../lib/api/client';

/**
 * Maps known order, payment, stock, and deletion status codes to localized display labels.
 * Unknown status codes are returned verbatim.
 */
export function translateStatus(status: string, t: TFunction): string {
  if (!status || i18n.language !== 'hi') return status;
  return t(`status.${status}`, { defaultValue: status });
}

/**
 * Maps known API error codes to Hindi when Hindi is active.
 * Unknown codes always fall back to the server-provided message.
 * In English mode, returns the server message unchanged to preserve exact API copy.
 */
export function translateApiError(err: unknown, fallback: string, t: TFunction): string {
  if (err instanceof ApiClientError) {
    if (i18n.language === 'hi' && err.code) {
      const translated = t(`apiErrors.${err.code}`, { defaultValue: '' });
      if (translated) {
        return translated;
      }
    }
    return err.message || fallback;
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return fallback;
}
