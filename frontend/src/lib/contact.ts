/**
 * Sanitizes a phone/helpline display string (e.g. "+91 98765 43210 (Demo Helpline)")
 * into a valid `tel:` URI without trailing labels or spaces.
 */
export function formatTelHref(rawPhone: string): string | null {
  const trimmed = rawPhone.trim();
  if (!trimmed) return null;
  const hasLeadingPlus = trimmed.startsWith('+');
  const digits = trimmed.replace(/\D/g, '');
  if (digits.length < 6) return null;
  return `tel:${hasLeadingPlus ? '+' : ''}${digits}`;
}

/**
 * Formats a WhatsApp click-to-chat `https://wa.me/<digits>` URI with optional prefilled text.
 */
export function formatWhatsAppHref(rawPhone: string, message?: string): string | null {
  const digits = rawPhone.replace(/\D/g, '');
  if (digits.length < 8) return null;
  const base = `https://wa.me/${digits}`;
  if (message && message.trim()) {
    return `${base}?text=${encodeURIComponent(message.trim())}`;
  }
  return base;
}

/**
 * Formats a trimmed `mailto:` URI.
 */
export function formatMailtoHref(rawEmail: string): string | null {
  const trimmed = rawEmail.trim();
  if (!trimmed || !trimmed.includes('@')) return null;
  return `mailto:${trimmed}`;
}
