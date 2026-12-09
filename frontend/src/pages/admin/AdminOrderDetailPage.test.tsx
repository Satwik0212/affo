// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { AdminOrderDetailPage } from './AdminOrderDetailPage';
import { adminApi } from '../../lib/api/admin';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderOrderDetail = () =>
  render(
    <MemoryRouter initialEntries={['/admin/orders/ord-cod-1']}>
      <ToastProvider>
        <AppStoreProvider>
          <Routes>
            <Route path="/admin/orders/:orderId" element={<AdminOrderDetailPage />} />
          </Routes>
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('AdminOrderDetailPage COD handling (F26)', () => {
  it('blocks Advance to delivered until COD payment is captured, then captures with Idempotency-Key', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(adminApi, 'getOrderById').mockResolvedValue({
      id: 'ord-cod-1',
      number: 'ORD-5001',
      status: 'out_for_delivery',
      payment_status: 'cod_pending',
      payment_method: 'cod',
      total: { amount_minor: 35000, currency: 'INR' },
      created_at: '2026-12-09T10:00:00Z',
      items: [],
    });
    const captureSpy = vi.spyOn(adminApi, 'captureCodPayment').mockResolvedValue({
      id: 'ord-cod-1',
      number: 'ORD-5001',
      status: 'out_for_delivery',
      payment_status: 'captured',
      payment_method: 'cod',
      total: { amount_minor: 35000, currency: 'INR' },
      created_at: '2026-12-09T10:00:00Z',
      items: [],
    });

    renderOrderDetail();

    expect(
      await screen.findByText('Capture COD payment before marking this order delivered.')
    ).toBeTruthy();

    const advanceBtn = screen.getByRole('button', {
      name: 'Advance to delivered',
    }) as HTMLButtonElement;
    expect(advanceBtn.disabled).toBe(true);

    fireEvent.click(screen.getByRole('button', { name: 'Capture COD' }));

    await waitFor(() => {
      expect(captureSpy).toHaveBeenCalledWith(
        'ord-cod-1',
        undefined,
        expect.stringMatching(/\S+/)
      );
    });
    await waitFor(() => {
      expect(
        (screen.getByRole('button', { name: 'Advance to delivered' }) as HTMLButtonElement).disabled
      ).toBe(false);
    });
    expect(screen.queryByRole('button', { name: 'Capture COD' })).toBeNull();
  });

  it('records COD refusal with optional reason and Idempotency-Key', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(adminApi, 'getOrderById').mockResolvedValue({
      id: 'ord-cod-1',
      number: 'ORD-5001',
      status: 'out_for_delivery',
      payment_status: 'cod_pending',
      payment_method: 'cod',
      total: { amount_minor: 35000, currency: 'INR' },
      created_at: '2026-12-09T10:00:00Z',
      items: [],
    });
    const refuseSpy = vi.spyOn(adminApi, 'refuseCodPayment').mockResolvedValue({
      id: 'ord-cod-1',
      number: 'ORD-5001',
      status: 'failed',
      payment_status: 'failed',
      payment_method: 'cod',
      total: { amount_minor: 35000, currency: 'INR' },
      created_at: '2026-12-09T10:00:00Z',
      items: [],
    });

    renderOrderDetail();

    fireEvent.click(await screen.findByRole('button', { name: 'Refuse COD' }));
    fireEvent.change(screen.getByLabelText('Refusal reason (optional)'), {
      target: { value: 'Customer unavailable' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Confirm COD Refusal' }));

    await waitFor(() => {
      expect(refuseSpy).toHaveBeenCalledWith(
        'ord-cod-1',
        { reason: 'Customer unavailable' },
        expect.stringMatching(/\S+/)
      );
    });
    expect(await screen.findByText(/failed • failed/)).toBeTruthy();
  });
});
