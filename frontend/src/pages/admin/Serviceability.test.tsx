// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { AdminDeliveryPage } from './AdminDeliveryPage';
import { CheckoutPage } from '../store/CheckoutPage';
import { StoreHeader } from '../../components/storefront/StoreHeader';
import { apiClient, ApiClientError } from '../../lib/api/client';
import { checkoutApi } from '../../lib/api/checkout';
import { serviceabilityApi } from '../../lib/api/serviceability';
import { deliveryApi } from '../../lib/api/delivery';
import { catalogueApi } from '../../lib/api/catalogue';
import { authApi } from '../../lib/api/auth';
import { ordersApi } from '../../lib/api/orders';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const makeAddress = (pincode: string) => [
  {
    id: 'addr-1',
    recipient_name: 'Santosh',
    phone: '9876543210',
    line1: '12 Farm Road',
    locality: 'Indiranagar',
    city: 'Bengaluru',
    pincode,
    is_default: true,
  },
];

const makeQuote = () => ({
  quote_id: 'q-1',
  expires_at: new Date(Date.now() + 600_000).toISOString(),
  items: [],
  subtotal: { amount_minor: 20000, currency: 'INR' },
  discount: { amount_minor: 0, currency: 'INR' },
  delivery_fee: { amount_minor: 0, currency: 'INR' },
  tax: { amount_minor: 0, currency: 'INR' },
  total: { amount_minor: 20000, currency: 'INR' },
  wallet_applied: { amount_minor: 0, currency: 'INR' },
  amount_due: { amount_minor: 20000, currency: 'INR' },
  issues: [],
});

describe('PIN Serviceability Admin, Header & Checkout (F12)', () => {
  it('sends { pincode } payload to POST /serviceability/check and never writes serviceability to localStorage in API mode', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const postSpy = vi.spyOn(apiClient, 'post').mockResolvedValue({
      pincode: '560038',
      serviceable: true,
      city: 'Bengaluru',
      state: 'Karnataka',
      min_order_minor: 0,
      delivery_fee_minor: 0,
      notes: null,
      available_slots: [],
    });
    const setItemSpy = vi.spyOn(Storage.prototype, 'setItem');

    const res = await serviceabilityApi.check(' 560038 ');

    expect(postSpy).toHaveBeenCalledWith('/serviceability/check', { pincode: '560038' });
    expect(res.serviceable).toBe(true);
    expect(setItemSpy).not.toHaveBeenCalled();
  });

  it('AdminDeliveryPage renders loading, empty state, and retry after network failure', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const listSpy = vi
      .spyOn(serviceabilityApi, 'listAdminPincodes')
      .mockRejectedValueOnce(new Error('Network offline'))
      .mockResolvedValueOnce({ items: [], next_cursor: null });

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <AdminDeliveryPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(screen.queryByText('No serviceable PIN codes configured yet.')).toBeNull();
    expect(await screen.findByText('Network offline')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /Try Again|Retry/i }));
    expect(await screen.findByText('No serviceable PIN codes configured yet.')).toBeTruthy();
    expect(listSpy).toHaveBeenCalledTimes(2);
  });

  it('AdminDeliveryPage creates, edits, toggles, confirms delete, and displays 409 conflict errors', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(serviceabilityApi, 'listAdminPincodes').mockResolvedValue({
      items: [
        {
          id: 'pin-1',
          pincode: '560038',
          city: 'Bengaluru',
          state: 'Karnataka',
          is_active: true,
          min_order_minor: 20000,
          delivery_fee_minor: 2500,
          notes: null,
          created_at: '2026-12-10T10:00:00Z',
          updated_at: '2026-12-10T10:00:00Z',
        },
      ],
      next_cursor: null,
    });
    const createSpy = vi
      .spyOn(serviceabilityApi, 'createAdminPincode')
      .mockRejectedValueOnce(
        new ApiClientError(409, {
          code: 'conflict',
          message: 'PIN code 560038 already exists.',
        })
      )
      .mockResolvedValueOnce({
        id: 'pin-2',
        pincode: '110001',
        city: 'New Delhi',
        state: 'Delhi',
        is_active: true,
        min_order_minor: 50000,
        delivery_fee_minor: 0,
        notes: null,
        created_at: '2026-12-10T10:05:00Z',
        updated_at: '2026-12-10T10:05:00Z',
      });
    const updateSpy = vi
      .spyOn(serviceabilityApi, 'updateAdminPincode')
      .mockResolvedValueOnce({
        id: 'pin-1',
        pincode: '560038',
        city: 'Bengaluru East',
        state: 'Karnataka',
        is_active: true,
        min_order_minor: 30000,
        delivery_fee_minor: 1500,
        notes: 'Morning hub',
        created_at: '2026-12-10T10:00:00Z',
        updated_at: '2026-12-10T10:08:00Z',
      })
      .mockResolvedValueOnce({
        id: 'pin-1',
        pincode: '560038',
        city: 'Bengaluru East',
        state: 'Karnataka',
        is_active: false,
        min_order_minor: 30000,
        delivery_fee_minor: 1500,
        notes: 'Morning hub',
        created_at: '2026-12-10T10:00:00Z',
        updated_at: '2026-12-10T10:10:00Z',
      });
    const deleteSpy = vi.spyOn(serviceabilityApi, 'deleteAdminPincode').mockResolvedValue(undefined);

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <AdminDeliveryPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText('560038')).toBeTruthy();

    // 409 conflict on duplicate PIN
    fireEvent.change(screen.getByLabelText('PIN code'), { target: { value: '560038' } });
    fireEvent.change(screen.getByLabelText('City'), { target: { value: 'Bengaluru' } });
    fireEvent.change(screen.getByLabelText('State'), { target: { value: 'Karnataka' } });
    fireEvent.click(screen.getByRole('button', { name: 'Add PIN Code' }));
    expect((await screen.findAllByText('PIN code 560038 already exists.')).length).toBeGreaterThan(0);

    // Create new PIN
    fireEvent.change(screen.getByLabelText('PIN code'), { target: { value: '110001' } });
    fireEvent.change(screen.getByLabelText('City'), { target: { value: 'New Delhi' } });
    fireEvent.change(screen.getByLabelText('State'), { target: { value: 'Delhi' } });
    fireEvent.change(screen.getByLabelText('Min order (INR)'), { target: { value: '500' } });
    fireEvent.click(screen.getByRole('button', { name: 'Add PIN Code' }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenLastCalledWith({
        pincode: '110001',
        city: 'New Delhi',
        state: 'Delhi',
        is_active: true,
        min_order_minor: 50000,
        delivery_fee_minor: 0,
      });
    });
    expect(await screen.findByText('110001')).toBeTruthy();

    // Edit existing PIN
    fireEvent.click(screen.getByRole('button', { name: 'Edit 560038' }));
    fireEvent.change(screen.getByLabelText('Edit city for 560038'), {
      target: { value: 'Bengaluru East' },
    });
    fireEvent.change(screen.getByLabelText('Edit min order for 560038'), {
      target: { value: '300' },
    });
    fireEvent.change(screen.getByLabelText('Edit delivery fee for 560038'), {
      target: { value: '15' },
    });
    fireEvent.change(screen.getByLabelText('Edit notes for 560038'), {
      target: { value: 'Morning hub' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Save Changes' }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith('pin-1', {
        city: 'Bengaluru East',
        state: 'Karnataka',
        min_order_minor: 30000,
        delivery_fee_minor: 1500,
        notes: 'Morning hub',
      });
    });

    // Toggle active
    fireEvent.click(screen.getAllByRole('button', { name: 'Deactivate' })[1]);
    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith('pin-1', { is_active: false });
    });

    // Delete with confirmation
    fireEvent.click(screen.getByRole('button', { name: 'Delete 560038' }));
    expect(deleteSpy).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Confirm delete 560038' }));
    await waitFor(() => {
      expect(deleteSpy).toHaveBeenCalledWith('pin-1');
    });
  });

  it('CheckoutPage renders serviceable city/state/fees and enables checkout when serviceable', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue(makeAddress('560038'));
    vi.spyOn(checkoutApi, 'quote').mockResolvedValue(makeQuote());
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
    vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
      pincode: '560038',
      serviceable: true,
      city: 'Bengaluru',
      state: 'Karnataka',
      min_order_minor: 20000,
      delivery_fee_minor: 2500,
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

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <CheckoutPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(
      await screen.findByText(/Serviceable PIN 560038 \(Bengaluru, Karnataka\)/i)
    ).toBeTruthy();
    expect(screen.getByText(/Min order: ₹200/i)).toBeTruthy();
    await waitFor(() => {
      expect(
        (screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement).disabled
      ).toBe(false);
    });
  });

  it('CheckoutPage blocks order placement when unconfigured PIN returns serviceable=false with null metadata', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue(makeAddress('999999'));
    vi.spyOn(checkoutApi, 'quote').mockResolvedValue(makeQuote());
    vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
      pincode: '999999',
      serviceable: false,
      city: null,
      state: null,
      min_order_minor: null,
      delivery_fee_minor: null,
      notes: null,
      available_slots: [],
    });

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <CheckoutPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(
      await screen.findByText(/Delivery is not currently available for PIN 999999/i)
    ).toBeTruthy();
    expect(
      (screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement).disabled
    ).toBe(true);
  });

  it('CheckoutPage blocks checkout on network failure and 422 invalid PIN, and allows retry', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(apiClient, 'get').mockResolvedValue(makeAddress('560038'));
    vi.spyOn(checkoutApi, 'quote').mockResolvedValue(makeQuote());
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
    const checkSpy = vi
      .spyOn(serviceabilityApi, 'check')
      .mockRejectedValueOnce(new Error('Serviceability check timed out'))
      .mockRejectedValueOnce(
        new ApiClientError(422, {
          code: 'validation_error',
          message: 'PIN code must be a 6-digit numeric string.',
        })
      )
      .mockResolvedValueOnce({
        pincode: '560038',
        serviceable: true,
        city: 'Bengaluru',
        state: 'Karnataka',
        min_order_minor: 0,
        delivery_fee_minor: 0,
        notes: null,
        available_slots: [],
      });

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <CheckoutPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    // Network failure blocks checkout
    expect(await screen.findByText('Serviceability check timed out')).toBeTruthy();
    expect(
      (screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement).disabled
    ).toBe(true);

    // Retry -> 422 invalid PIN still blocks checkout
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(
      await screen.findByText('PIN code must be a 6-digit numeric string.')
    ).toBeTruthy();
    expect(
      (screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement).disabled
    ).toBe(true);

    // Retry -> serviceable succeeds and unblocks checkout
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(
      await screen.findByText(/Serviceable PIN 560038 \(Bengaluru, Karnataka\)/i)
    ).toBeTruthy();
    expect(checkSpy).toHaveBeenCalledTimes(3);
    await waitFor(() => {
      expect(
        (screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement).disabled
      ).toBe(false);
    });
  });

  it('StoreHeader pincode modal uses live serviceabilityApi without Delhi NCR fake promise in API mode', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({ items: [], next_cursor: null });
    vi.spyOn(authApi, 'getMe').mockRejectedValue(new Error('anon'));
    vi.spyOn(ordersApi, 'getCart').mockResolvedValue({ items: [] });
    const checkSpy = vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
      pincode: '560038',
      serviceable: true,
      city: 'Bengaluru',
      state: 'Karnataka',
      min_order_minor: 15000,
      delivery_fee_minor: 2000,
      notes: null,
      available_slots: [],
    });

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <StoreHeader />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(screen.queryByText(/Delhi NCR/i)).toBeNull();

    fireEvent.change(screen.getByPlaceholderText('e.g. 560038'), {
      target: { value: '560038' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Check PIN' }));

    await waitFor(() => {
      expect(checkSpy).toHaveBeenCalledWith('560038');
    });
    expect(
      await screen.findByText(/Serviceable: 560038 — Bengaluru, Karnataka/i)
    ).toBeTruthy();
  });
});
