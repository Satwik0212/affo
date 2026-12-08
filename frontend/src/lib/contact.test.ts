import { describe, expect, it } from 'vitest';
import { formatMailtoHref, formatTelHref, formatWhatsAppHref } from './contact';

describe('contact URI helpers (F32)', () => {
  it('strips display labels from tel: URIs', () => {
    expect(formatTelHref('+91 98765 43210 (Demo Helpline)')).toBe('tel:+919876543210');
    expect(formatTelHref('9876543210')).toBe('tel:9876543210');
    expect(formatTelHref('invalid')).toBeNull();
  });

  it('builds sanitized wa.me WhatsApp links with optional message', () => {
    expect(formatWhatsAppHref('+91 98765 43210')).toBe('https://wa.me/919876543210');
    expect(formatWhatsAppHref('+91 98765 43210', 'Help with order #101')).toBe(
      'https://wa.me/919876543210?text=Help%20with%20order%20%23101'
    );
    expect(formatWhatsAppHref('123')).toBeNull();
  });

  it('builds valid mailto: URIs', () => {
    expect(formatMailtoHref(' care@annapurnafarmfresh.demo ')).toBe(
      'mailto:care@annapurnafarmfresh.demo'
    );
    expect(formatMailtoHref('')).toBeNull();
  });
});
