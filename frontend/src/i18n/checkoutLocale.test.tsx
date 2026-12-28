// @vitest-environment jsdom

import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import i18n, { STOREFRONT_LANG_STORAGE_KEY, setStorefrontLanguage } from './index';
import { AppStoreProvider } from '../store/AppStoreContext';
import { ToastProvider } from '../components/ui/Toast';
import { CheckoutPage } from '../pages/store/CheckoutPage';
import { apiClient } from '../lib/api/client';
import { ordersApi, type QuoteResponse } from '../lib/api/orders';
import { serviceabilityApi } from '../lib/api/serviceability';
import { deliveryApi } from '../lib/api/delivery';
import * as config from '../lib/api/config';

afterEach(async () => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
  window.localStorage.removeItem(STOREFRONT_LANG_STORAGE_KEY);
  await i18n.changeLanguage('en');
});

const makeQuote = (quoteId: string): QuoteResponse => ({
  quote_id: quoteId,
  expires_at: new Date(Date.now() + 600_000).toISOString(),
  items: [
    {
      variant_id: 'var-1',
      name: 'Shimla Apple',
      quantity: 2,
      unit_price: { amount_minor: 15000, currency: 'INR' },
      line_total: { amount_minor: 30000, currency: 'INR' },
    },
  ],
  subtotal: { amount_minor: 30000, currency: 'INR' },
  discount: { amount_minor: 0, currency: 'INR' },
  delivery_fee: { amount_minor: 0, currency: 'INR' },
  tax: { amount_minor: 0, currency: 'INR' },
  total: { amount_minor: 30000, currency: 'INR' },
  wallet_applied: { amount_minor: 0, currency: 'INR' },
  amount_due: { amount_minor: 30000, currency: 'INR' },
  issues: [],
});

const setupCheckoutMocks = () => {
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
  vi.spyOn(ordersApi, 'getCheckoutQuote').mockResolvedValue(makeQuote('quote-1'));
  vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
    pincode: '122001',
    serviceable: true,
    city: 'Gurugram',
    state: 'Haryana',
    min_order_minor: 0,
    delivery_fee_minor: 0,
    notes: null,
    available_slots: [],
  });
  vi.spyOn(deliveryApi, 'getAvailableSlots').mockResolvedValue({
    timezone: 'Asia/Kolkata',
    slots: [
      {
        id: 'slot-1',
        slot_date: '2026-12-12',
        label: 'Morning (6 AM - 9 AM)',
        start_time: '06:00',
        end_time: '09:00',
        cutoff_time: '05:00',
        remaining_capacity: 5,
      },
    ],
  });
  return vi.spyOn(ordersApi, 'createOrder').mockResolvedValue({
    id: 'ord-1',
    number: 'ORD-001',
    status: 'confirmed',
    payment_status: 'cod_pending',
    total: { amount_minor: 30000, currency: 'INR' },
    created_at: '2026-12-27T10:00:00Z',
    items: [],
  });
};

describe('Checkout order payload parity between English and Hindi', () => {
  it('sends the exact same order payload in English and Hindi modes', async () => {
    vi.stubEnv('VITE_ENABLE_HINDI', 'true');

    // 1. Run in English
    await setStorefrontLanguage('en');
    const enSpy = setupCheckoutMocks();

    const { unmount } = render(
      <MemoryRouter initialEntries={['/checkout']}>
        <ToastProvider>
          <AppStoreProvider>
            <Routes>
              <Route path="/checkout" element={<CheckoutPage />} />
              <Route path="/order-success/:orderId" element={<div>Done EN</div>} />
            </Routes>
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    const enPlaceBtn = await screen.findByRole('button', { name: 'Place COD Order' });
    await waitFor(() => expect(enPlaceBtn).toBeEnabled());
    fireEvent.click(enPlaceBtn);
    await waitFor(() => expect(enSpy).toHaveBeenCalledTimes(1));
    const englishPayload = enSpy.mock.calls[0][0];

    unmount();
    vi.restoreAllMocks();

    // 2. Run in Hindi
    await setStorefrontLanguage('hi');
    const hiSpy = setupCheckoutMocks();

    render(
      <MemoryRouter initialEntries={['/checkout']}>
        <ToastProvider>
          <AppStoreProvider>
            <Routes>
              <Route path="/checkout" element={<CheckoutPage />} />
              <Route path="/order-success/:orderId" element={<div>Done HI</div>} />
            </Routes>
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    const hiPlaceBtn = await screen.findByRole('button', { name: 'COD ऑर्डर दें' });
    await waitFor(() => expect(hiPlaceBtn).toBeEnabled());
    fireEvent.click(hiPlaceBtn);
    await waitFor(() => expect(hiSpy).toHaveBeenCalledTimes(1));
    const hindiPayload = hiSpy.mock.calls[0][0];

    expect(hindiPayload).toEqual(englishPayload);
    expect(hindiPayload).toEqual({
      address_id: 'addr-1',
      slot_id: 'slot-1',
      payment_method: 'cod',
      quote_id: 'quote-1',
    });
  });
});
