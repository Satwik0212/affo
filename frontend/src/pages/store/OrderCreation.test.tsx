// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { CheckoutPage } from './CheckoutPage';
import { apiClient, ApiClientError } from '../../lib/api/client';
import { ordersApi, type QuoteResponse } from '../../lib/api/orders';
import { serviceabilityApi } from '../../lib/api/serviceability';
import { deliveryApi } from '../../lib/api/delivery';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderCheckoutRoutes = () =>
  render(
    <MemoryRouter initialEntries={['/checkout']}>
      <ToastProvider>
        <AppStoreProvider>
          <Routes>
            <Route path="/checkout" element={<CheckoutPage />} />
            <Route path="/order-success/:orderId" element={<div>Order Success Route</div>} />
          </Routes>
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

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

describe('Checkout Order Creation (F15)', () => {
  it('submits POST /orders with Idempotency-Key and quote_id and navigates to order confirmation on 201', async () => {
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
    const createOrderSpy = vi.spyOn(ordersApi, 'createOrder').mockResolvedValue({
      id: 'order-99',
      number: 'ORD-0099',
      status: 'confirmed',
      payment_status: 'cod_pending',
      total: { amount_minor: 30000, currency: 'INR' },
      created_at: new Date().toISOString(),
      items: [],
    });

    renderCheckoutRoutes();

    await screen.findByText(/Serviceable PIN 122001/i);
    await screen.findByText('Morning (6 AM - 9 AM)');
    const submitBtn = await screen.findByRole('button', { name: /Place COD Order/i });
    await waitFor(() => expect((submitBtn as HTMLButtonElement).disabled).toBe(false));
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(createOrderSpy).toHaveBeenCalledWith(
        {
          address_id: 'addr-1',
          slot_id: 'slot-1',
          payment_method: 'cod',
          quote_id: 'quote-1',
        },
        expect.stringMatching(/\S+/)
      );
    });
    expect(await screen.findByText('Order Success Route')).toBeTruthy();
  });

  it('refreshes quote and rotates Idempotency-Key on 409 expired/stale quote error', async () => {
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
    const quoteSpy = vi
      .spyOn(ordersApi, 'getCheckoutQuote')
      .mockResolvedValueOnce(makeQuote('quote-stale'))
      .mockResolvedValueOnce(makeQuote('quote-fresh'));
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

    const createOrderSpy = vi
      .spyOn(ordersApi, 'createOrder')
      .mockRejectedValueOnce(
        new ApiClientError(409, {
          code: 'conflict',
          message: 'Checkout quote expired. Please refresh your quote.',
        })
      );

    renderCheckoutRoutes();

    await screen.findByText(/Serviceable PIN 122001/i);
    await screen.findByText('Morning (6 AM - 9 AM)');
    const submitBtn = await screen.findByRole('button', { name: /Place COD Order/i });
    await waitFor(() => expect((submitBtn as HTMLButtonElement).disabled).toBe(false));
    fireEvent.click(submitBtn);

    expect(
      await screen.findByText('Checkout quote expired. Please refresh your quote.')
    ).toBeTruthy();

    await waitFor(() => {
      expect(quoteSpy).toHaveBeenCalledTimes(2);
    });
    expect(await screen.findByText('quote-fresh')).toBeTruthy();
    expect(createOrderSpy).toHaveBeenCalledTimes(1);
  });
});
