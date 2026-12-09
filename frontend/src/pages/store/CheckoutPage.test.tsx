// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { CheckoutPage } from './CheckoutPage';
import { apiClient, ApiClientError } from '../../lib/api/client';
import { checkoutApi } from '../../lib/api/checkout';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderPage = () =>
  render(
    <MemoryRouter>
      <ToastProvider>
        <AppStoreProvider>
          <CheckoutPage />
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('CheckoutPage quote integration (F14)', () => {
  it('sends Idempotency-Key on quote request, renders server totals, and blocks order when item issue exists', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue([
      {
        id: 'addr-1',
        recipient_name: 'Santosh',
        phone: '9876543210',
        line1: '12 Farm Road',
        locality: 'Sector 14',
        city: 'Gurugram',
        pincode: '122001',
        is_default: true,
      },
    ]);

    const quoteSpy = vi.spyOn(checkoutApi, 'quote').mockResolvedValue({
      quote_id: 'quote-123',
      expires_at: new Date(Date.now() + 600_000).toISOString(),
      items: [
        {
          variant_id: 'var-1',
          name: 'Shimla Apple',
          quantity: 2,
          unit_price: { amount_minor: 15000, currency: 'INR' },
          line_total: { amount_minor: 30000, currency: 'INR' },
          available: false,
          issue: 'Only 1 units available.',
        },
      ],
      subtotal: { amount_minor: 30000, currency: 'INR' },
      discount: { amount_minor: 0, currency: 'INR' },
      delivery_fee: { amount_minor: 0, currency: 'INR' },
      tax: { amount_minor: 0, currency: 'INR' },
      total: { amount_minor: 30000, currency: 'INR' },
      wallet_applied: { amount_minor: 0, currency: 'INR' },
      amount_due: { amount_minor: 30000, currency: 'INR' },
      issues: ['Insufficient stock for Shimla Apple.'],
    });

    renderPage();

    expect(await screen.findByText('Server Quote Summary')).toBeTruthy();
    await waitFor(() => {
      expect(quoteSpy).toHaveBeenCalledWith(
        { address_id: 'addr-1' },
        expect.stringMatching(/\S+/)
      );
    });
    expect(screen.getByText('Insufficient stock for Shimla Apple.')).toBeTruthy();
    expect(screen.getByText('Only 1 units available.')).toBeTruthy();
    expect(screen.getByText('quote-123')).toBeTruthy();

    const placeOrderBtn = screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement;
    expect(placeOrderBtn.disabled).toBe(true);
  });

  it('surfaces 422 quote validation errors cleanly inside the quote summary', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue([
      {
        id: 'addr-1',
        recipient_name: 'Santosh',
        phone: '9876543210',
        line1: '12 Farm Road',
        locality: 'Sector 14',
        city: 'Gurugram',
        pincode: '122001',
        is_default: true,
      },
    ]);
    vi.spyOn(checkoutApi, 'quote').mockRejectedValue(
      new ApiClientError(422, {
        code: 'validation_error',
        message: 'Coupon codes are not yet enabled.',
      })
    );

    renderPage();

    expect(await screen.findByText('Coupon codes are not yet enabled.')).toBeTruthy();
    expect(screen.getByText('Delivery Address')).toBeTruthy();
  });
});
