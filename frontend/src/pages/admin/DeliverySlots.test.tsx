// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { AdminDeliveryPage } from './AdminDeliveryPage';
import { CheckoutPage } from '../store/CheckoutPage';
import { apiClient } from '../../lib/api/client';
import { checkoutApi } from '../../lib/api/checkout';
import { deliveryApi } from '../../lib/api/delivery';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('Configurable Delivery Slots & Capacity (F13)', () => {
  it('AdminDeliveryPage lists, creates, toggles, and deletes delivery slots', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(deliveryApi, 'listAdminSlots').mockResolvedValue({
      items: [
        {
          id: 'slot-1',
          slot_date: '2026-12-12',
          label: 'Morning Window',
          start_time: '06:00:00',
          end_time: '09:00:00',
          cutoff_time: '05:30:00',
          capacity: 20,
          reserved_count: 5,
          remaining_capacity: 15,
          is_active: true,
          created_at: '2026-12-10T10:00:00Z',
          updated_at: '2026-12-10T10:00:00Z',
        },
      ],
      next_cursor: null,
    });
    const createSpy = vi.spyOn(deliveryApi, 'createAdminSlot').mockResolvedValue({
      id: 'slot-2',
      slot_date: '2026-12-13',
      label: 'Evening Window',
      start_time: '16:00:00',
      end_time: '19:00:00',
      cutoff_time: '15:00:00',
      capacity: 15,
      reserved_count: 0,
      remaining_capacity: 15,
      is_active: true,
      created_at: '2026-12-10T10:05:00Z',
      updated_at: '2026-12-10T10:05:00Z',
    });
    const updateSpy = vi.spyOn(deliveryApi, 'updateAdminSlot').mockResolvedValue({
      id: 'slot-1',
      slot_date: '2026-12-12',
      label: 'Morning Window',
      start_time: '06:00:00',
      end_time: '09:00:00',
      cutoff_time: '05:30:00',
      capacity: 20,
      reserved_count: 5,
      remaining_capacity: 15,
      is_active: false,
      created_at: '2026-12-10T10:00:00Z',
      updated_at: '2026-12-10T10:10:00Z',
    });
    const deleteSpy = vi.spyOn(deliveryApi, 'deleteAdminSlot').mockResolvedValue(undefined);

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <AdminDeliveryPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText('Morning Window')).toBeTruthy();

    fireEvent.change(screen.getByLabelText('Slot date'), { target: { value: '2026-12-13' } });
    fireEvent.change(screen.getByLabelText('Slot label'), { target: { value: 'Evening Window' } });
    fireEvent.change(screen.getByLabelText('Capacity'), { target: { value: '15' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create Slot' }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith({
        slot_date: '2026-12-13',
        label: 'Evening Window',
        start_time: '06:00',
        end_time: '09:00',
        cutoff_time: '05:30',
        capacity: 15,
        is_active: true,
      });
    });
    expect((await screen.findAllByText('Evening Window')).length).toBeGreaterThanOrEqual(1);

    fireEvent.click(screen.getAllByRole('button', { name: 'Deactivate' })[1]);
    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith('slot-1', { is_active: false });
    });

    fireEvent.click(screen.getByRole('button', { name: 'Delete Morning Window' }));
    await waitFor(() => {
      expect(deleteSpy).toHaveBeenCalledWith('slot-1');
    });
  });

  it('CheckoutPage renders only API-returned open slots and never fabricates slots when empty', async () => {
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
    vi.spyOn(checkoutApi, 'quote').mockResolvedValue({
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
    vi.spyOn(deliveryApi, 'getAvailableSlots').mockResolvedValue({
      timezone: 'Asia/Kolkata',
      slots: [],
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
      await screen.findByText('No open delivery slots configured right now.')
    ).toBeTruthy();
  });

  it('AdminDeliveryPage supports creating and editing optional slot notes', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(deliveryApi, 'listAdminSlots').mockResolvedValue({
      items: [],
      next_cursor: null,
    });
    const createSpy = vi.spyOn(deliveryApi, 'createAdminSlot').mockResolvedValue({
      id: 'slot-notes-1',
      slot_date: '2026-12-14',
      label: 'Afternoon Window',
      start_time: '12:00:00',
      end_time: '15:00:00',
      cutoff_time: '11:00:00',
      capacity: 10,
      reserved_count: 0,
      remaining_capacity: 10,
      is_active: true,
      notes: 'Dispatch chilled vans only',
      created_at: '2026-12-10T10:00:00Z',
      updated_at: '2026-12-10T10:00:00Z',
    });
    const updateSpy = vi.spyOn(deliveryApi, 'updateAdminSlot').mockResolvedValue({
      id: 'slot-notes-1',
      slot_date: '2026-12-14',
      label: 'Afternoon Window',
      start_time: '12:00:00',
      end_time: '15:00:00',
      cutoff_time: '11:00:00',
      capacity: 10,
      reserved_count: 0,
      remaining_capacity: 10,
      is_active: true,
      notes: null,
      created_at: '2026-12-10T10:00:00Z',
      updated_at: '2026-12-10T10:05:00Z',
    });

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <AdminDeliveryPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText('Slot date'), { target: { value: '2026-12-14' } });
    fireEvent.change(screen.getByLabelText('Slot label'), { target: { value: 'Afternoon Window' } });
    fireEvent.change(screen.getByLabelText('Capacity'), { target: { value: '10' } });
    fireEvent.change(screen.getByLabelText('Slot notes (optional)'), {
      target: { value: '  Dispatch chilled vans only  ' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Create Slot' }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith({
        slot_date: '2026-12-14',
        label: 'Afternoon Window',
        start_time: '06:00',
        end_time: '09:00',
        cutoff_time: '05:30',
        capacity: 10,
        is_active: true,
        notes: 'Dispatch chilled vans only',
      });
    });
    expect(await screen.findByText('Dispatch chilled vans only')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Edit notes for Afternoon Window' }));
    fireEvent.change(screen.getByRole('textbox', { name: 'Edit notes for Afternoon Window' }), {
      target: { value: '   ' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith('slot-notes-1', { notes: null });
    });
  });
});
