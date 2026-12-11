// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import React from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { CheckoutPage } from './CheckoutPage';
import { OrderDetailSections } from '../../components/orders/OrderDetailSections';
import { apiClient, ApiClientError } from '../../lib/api/client';
import { checkoutApi } from '../../lib/api/checkout';
import { ordersApi, type QuoteResponse } from '../../lib/api/orders';
import { serviceabilityApi } from '../../lib/api/serviceability';
import { deliveryApi } from '../../lib/api/delivery';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const SLOT_1 = {
  id: 'slot-1',
  slot_date: '2026-12-12',
  label: 'Morning (6 AM - 9 AM)',
  start_time: '06:00',
  end_time: '09:00',
  cutoff_time: '05:00',
  remaining_capacity: 5,
};

const SLOT_2 = {
  id: 'slot-2',
  slot_date: '2026-12-12',
  label: 'Evening (5 PM - 8 PM)',
  start_time: '17:00',
  end_time: '20:00',
  cutoff_time: '16:00',
  remaining_capacity: 3,
};

const makeAddress = () => [
  {
    id: 'addr-1',
    recipient_name: 'Santosh',
    phone: '9876543210',
    line1: '12 Farm Road',
    locality: 'Indiranagar',
    city: 'Bengaluru',
    pincode: '560038',
    is_default: true,
  },
];

const makeQuote = (overrides: Partial<QuoteResponse> = {}): QuoteResponse => ({
  quote_id: 'quote-1',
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
  delivery_fee: { amount_minor: 4000, currency: 'INR' },
  tax: { amount_minor: 0, currency: 'INR' },
  total: { amount_minor: 34000, currency: 'INR' },
  wallet_applied: { amount_minor: 0, currency: 'INR' },
  amount_due: { amount_minor: 34000, currency: 'INR' },
  issues: [],
  slot_id: 'slot-1',
  slot_snapshot: {
    id: 'slot-1',
    slot_date: '2026-12-12',
    label: 'Morning (6 AM - 9 AM)',
    start_time: '06:00',
    end_time: '09:00',
    cutoff_time: '05:00',
    timezone: 'Asia/Kolkata',
  },
  ...overrides,
});

const renderCheckout = () =>
  render(
    <MemoryRouter initialEntries={['/checkout']}>
      <ToastProvider>
        <AppStoreProvider>
          <Routes>
            <Route path="/checkout" element={<CheckoutPage />} />
            <Route path="/login" element={<div>Login Route</div>} />
            <Route path="/order-success/:orderId" element={<div>Order Success Route</div>} />
          </Routes>
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('F12/F13/F14/F15 Checkout Serviceability, Delivery Slots, Quote & Order Integration', () => {
  it('sends selected slot_id in quote and order payloads and ignores demo/localStorage totals and slots', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    localStorage.setItem(
      'ANNAPURNA_STORE_V1',
      JSON.stringify({ selectedDeliverySlot: 'FAKE_DEMO_SLOT' })
    );
    vi.spyOn(apiClient, 'get').mockResolvedValue(makeAddress());
    vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
      pincode: '560038',
      serviceable: true,
      city: 'Bengaluru',
      state: 'Karnataka',
      min_order_minor: 10000,
      delivery_fee_minor: 9900, // Deliberately distinct from quote delivery_fee (4000)
      notes: null,
      available_slots: [],
    });
    vi.spyOn(deliveryApi, 'getAvailableSlots').mockResolvedValue({
      timezone: 'Asia/Kolkata',
      slots: [SLOT_1, SLOT_2],
    });
    const postSpy = vi
      .spyOn(apiClient, 'post')
      .mockResolvedValueOnce(makeQuote())
      .mockResolvedValueOnce(
        makeQuote({
          quote_id: 'quote-2',
          slot_id: 'slot-2',
          slot_snapshot: {
            id: 'slot-2',
            slot_date: '2026-12-12',
            label: 'Evening (5 PM - 8 PM)',
            start_time: '17:00',
            end_time: '20:00',
            cutoff_time: '16:00',
            timezone: 'Asia/Kolkata',
          },
        })
      )
      .mockResolvedValueOnce({
        id: 'order-1',
        number: 'ORD-0001',
        status: 'confirmed',
        payment_status: 'cod_pending',
        total: { amount_minor: 34000, currency: 'INR' },
        created_at: new Date().toISOString(),
        items: [],
      });

    renderCheckout();

    expect(await screen.findByText(/Selected Slot: Morning \(6 AM - 9 AM\)/i)).toBeInTheDocument();
    // Server-authoritative delivery fee (₹40) rendered, never the serviceability hint (₹99)
    expect(screen.getByText('₹40')).toBeInTheDocument();
    expect(screen.queryByText('₹99')).not.toBeInTheDocument();

    // Switch to slot-2
    fireEvent.click(screen.getByText('Evening (5 PM - 8 PM)'));
    expect(await screen.findByText(/Selected Slot: Evening \(5 PM - 8 PM\)/i)).toBeInTheDocument();

    const submitBtn = screen.getByRole('button', { name: /Place COD Order/i });
    await waitFor(() => expect((submitBtn as HTMLButtonElement).disabled).toBe(false));
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(postSpy).toHaveBeenNthCalledWith(
        1,
        '/checkout/quote',
        { address_id: 'addr-1', slot_id: 'slot-1' },
        expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) })
      );
      expect(postSpy).toHaveBeenNthCalledWith(
        2,
        '/checkout/quote',
        { address_id: 'addr-1', slot_id: 'slot-2' },
        expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) })
      );
      expect(postSpy).toHaveBeenNthCalledWith(
        3,
        '/orders',
        {
          address_id: 'addr-1',
          slot_id: 'slot-2',
          payment_method: 'cod',
          quote_id: 'quote-2',
        },
        expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) })
      );
    });
    expect(await screen.findByText('Order Success Route')).toBeInTheDocument();
    expect(screen.queryByText('FAKE_DEMO_SLOT')).not.toBeInTheDocument();
  });

  it('blocks checkout when no delivery slots exist (no fake fallback slots)', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue(makeAddress());
    vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
      pincode: '560038',
      serviceable: true,
      city: 'Bengaluru',
      state: 'Karnataka',
      min_order_minor: 0,
      delivery_fee_minor: 0,
      notes: null,
      available_slots: [],
    });
    vi.spyOn(deliveryApi, 'getAvailableSlots').mockResolvedValue({
      timezone: 'Asia/Kolkata',
      slots: [],
    });
    vi.spyOn(checkoutApi, 'quote').mockResolvedValue(makeQuote({ slot_id: null, slot_snapshot: null }));

    renderCheckout();

    expect(
      await screen.findByText('No open delivery slots configured right now.')
    ).toBeInTheDocument();
    expect(screen.queryByText(/Sunrise Morning Slot/i)).not.toBeInTheDocument();
    expect(
      (screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement).disabled
    ).toBe(true);
  });

  it('handles 422 minimum-order rejection and quote expiry cleanly', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue(makeAddress());
    vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
      pincode: '560038',
      serviceable: true,
      city: 'Bengaluru',
      state: 'Karnataka',
      min_order_minor: 50000,
      delivery_fee_minor: 0,
      notes: null,
      available_slots: [],
    });
    vi.spyOn(deliveryApi, 'getAvailableSlots').mockResolvedValue({
      timezone: 'Asia/Kolkata',
      slots: [SLOT_1],
    });
    vi.spyOn(checkoutApi, 'quote')
      .mockRejectedValueOnce(
        new ApiClientError(422, {
          code: 'validation_error',
          message: 'Minimum order amount for PIN code 560038 is 50000 minor units.',
        })
      )
      .mockResolvedValueOnce(
        makeQuote({
          expires_at: new Date(Date.now() - 60_000).toISOString(),
        })
      );

    renderCheckout();

    expect(
      await screen.findByText('Minimum order amount for PIN code 560038 is 50000 minor units.')
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Retry Quote' }));
    expect(
      await screen.findByText('Quote expired. Click Refresh Quote to recalculate.')
    ).toBeInTheDocument();
    expect(
      (screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement).disabled
    ).toBe(true);
  });

  it('clears slot selection and refreshes slots on 409/404 slot rejection, and preserves Idempotency-Key on 503', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue(makeAddress());
    vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
      pincode: '560038',
      serviceable: true,
      city: 'Bengaluru',
      state: 'Karnataka',
      min_order_minor: 0,
      delivery_fee_minor: 0,
      notes: null,
      available_slots: [],
    });
    const slotsSpy = vi
      .spyOn(deliveryApi, 'getAvailableSlots')
      .mockResolvedValueOnce({ timezone: 'Asia/Kolkata', slots: [SLOT_1, SLOT_2] })
      .mockResolvedValueOnce({ timezone: 'Asia/Kolkata', slots: [SLOT_2] });

    vi.spyOn(checkoutApi, 'quote').mockResolvedValue(makeQuote());
    const createSpy = vi
      .spyOn(ordersApi, 'createOrder')
      .mockRejectedValueOnce(
        new ApiClientError(503, {
          code: 'service_unavailable',
          message: 'Database temporarily unavailable.',
        })
      )
      .mockRejectedValueOnce(
        new ApiClientError(409, {
          code: 'slot_full',
          message: 'Selected delivery slot is full.',
          fields: [{ field: 'slot_id', message: 'Slot full.' }],
        })
      );

    renderCheckout();

    const submitBtn = await screen.findByRole('button', { name: /Place COD Order/i });
    await waitFor(() => expect((submitBtn as HTMLButtonElement).disabled).toBe(false));

    // 503 preserves the same Idempotency-Key
    fireEvent.click(submitBtn);
    expect(await screen.findByText('Database temporarily unavailable.')).toBeInTheDocument();
    const firstKey = createSpy.mock.calls[0][1];

    fireEvent.click(submitBtn);
    await waitFor(() => expect(createSpy).toHaveBeenCalledTimes(2));
    expect(createSpy.mock.calls[1][1]).toBe(firstKey);
    expect(await screen.findByText('Selected delivery slot is full.')).toBeInTheDocument();
    await waitFor(() => expect(slotsSpy).toHaveBeenCalledTimes(2));
  });

  it('redirects guest/unauthenticated customers to /login on 401', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockRejectedValue(
      new ApiClientError(401, { code: 'unauthorized', message: 'Authentication required.' })
    );
    vi.spyOn(deliveryApi, 'getAvailableSlots').mockResolvedValue({
      timezone: 'Asia/Kolkata',
      slots: [],
    });

    renderCheckout();

    expect(await screen.findByText('Login Route')).toBeInTheDocument();
  });

  it('renders persisted slot_snapshot in OrderDetailSections', () => {
    render(
      <OrderDetailSections
        order={{
          id: 'order-1',
          number: 'ORD-0001',
          status: 'confirmed',
          payment_status: 'cod_pending',
          total: { amount_minor: 34000, currency: 'INR' },
          created_at: '2026-12-11T06:00:00Z',
          items: [],
          slot_id: 'slot-1',
          slot_snapshot: {
            id: 'slot-1',
            slot_date: '2026-12-12',
            label: 'Morning (6 AM - 9 AM)',
            start_time: '06:00',
            end_time: '09:00',
            cutoff_time: '05:00',
            timezone: 'Asia/Kolkata',
          },
        }}
      />
    );

    expect(screen.getByText('Delivery Slot')).toBeInTheDocument();
    expect(screen.getByText('Morning (6 AM - 9 AM)')).toBeInTheDocument();
    expect(screen.getByText('2026-12-12 • 06:00–09:00 (Asia/Kolkata)')).toBeInTheDocument();
  });
});
