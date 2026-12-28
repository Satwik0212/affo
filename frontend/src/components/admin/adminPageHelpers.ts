import { useEffect, useState } from 'react';
import type { AdminTone } from './AdminPageUI';

const DESKTOP_MEDIA_QUERY = '(min-width: 768px)';

export function useIsDesktop(query: string = DESKTOP_MEDIA_QUERY): boolean {
  const [isDesktop, setIsDesktop] = useState(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return true;
    }
    return window.matchMedia(query).matches;
  });

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return;
    }
    const mediaQuery = window.matchMedia(query);
    const handleChange = (event: MediaQueryListEvent) => setIsDesktop(event.matches);
    setIsDesktop(mediaQuery.matches);
    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, [query]);

  return isDesktop;
}

export function formatAdminStatusLabel(status: string): string {
  if (status.toLowerCase() === 'upi_qr') {
    return 'UPI QR';
  }
  return status
    .replace(/_/g, ' ')
    .replace(/\b\w/, (ch) => ch.toUpperCase());
}

export function getOrderStatusTone(status: string): AdminTone {
  switch (status.toLowerCase()) {
    case 'delivered':
    case 'captured':
    case 'active':
    case 'paid':
      return 'green';
    case 'out_for_delivery':
    case 'out for delivery':
    case 'packed':
    case 'confirmed':
      return 'blue';
    case 'processing':
      return 'purple';
    case 'pending':
    case 'pending_payment':
    case 'cod_pending':
    case 'pending_deletion':
    case 'draft':
      return 'amber';
    case 'cancelled':
    case 'failed':
    case 'suspended':
    case 'deleted':
      return 'red';
    default:
      return 'neutral';
  }
}
