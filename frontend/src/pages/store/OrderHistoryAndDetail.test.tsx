// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { OrdersPage } from './OrdersPage';
import { OrderDetailPage } from './OrderDetailPage';
import { ApiClientError } from '../../lib/api/client';
import { ordersApi } from '../../lib/api/orders';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('Customer Order History, Detail & Cancellation (F17)', () => {
  it('OrdersPage loads keyset-paginated orders and appends next cursor page', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const getOrdersSpy = vi
      .spyOn(ordersApi, 'getOrders')
      .mockResolvedValueOnce({
        items: [
          {
            id: 'ord-1',
            number: 'ORD-1001',
            status: 'confirmed',
            payment_status: 'cod_pending',
            total: { amount_minor: 25000, currency: 'INR' },
            created_at: '2026-12-08T10:00:00Z',
          },
        ],
        next_cursor: 'cursor-2',
      })
      .mockResolvedValueOnce({
        items: [
          {
            id: 'ord-2',
            number: 'ORD-1000',
            status: 'delivered',
            payment_status: 'captured',
            total: { amount_minor: 45000, currency: 'INR' },
            created_at: '2026-12-07T10:00:00Z',
          },
        ],
        next_cursor: null,
      });

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <OrdersPage />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText('ORD-1001')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Load more orders/i }));

    expect(await screen.findByText('ORD-1000')).toBeTruthy();
    expect(getOrdersSpy).toHaveBeenNthCalledWith(2, 'cursor-2');
  });

  it('OrderDetailPage renders status_events, surfaces 422 cancel errors, and shows cancellation_reason after cancel', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(ordersApi, 'getOrderById').mockResolvedValue({
      id: 'ord-1',
      number: 'ORD-1001',
      status: 'confirmed',
      payment_status: 'cod_pending',
      payment_method: 'cod',
      total: { amount_minor: 25000, currency: 'INR' },
      created_at: '2026-12-08T10:00:00Z',
      items: [
        {
          variant_id: 'var-1',
          name: 'Shimla Apple',
          quantity: 1,
          unit_price: { amount_minor: 25000, currency: 'INR' },
          line_total: { amount_minor: 25000, currency: 'INR' },
        },
      ],
      status_events: [
        {
          id: 'ev-1',
          from_status: null,
          to_status: 'confirmed',
          reason: 'Order confirmed',
          created_at: '2026-12-08T10:00:00Z',
        },
      ],
    });

    const cancelSpy = vi
      .spyOn(ordersApi, 'cancelOrder')
      .mockRejectedValueOnce(
        new ApiClientError(422, {
          code: 'validation_error',
          message: 'Cancellation reason cannot be blank.',
        })
      )
      .mockResolvedValueOnce({
        id: 'ord-1',
        number: 'ORD-1001',
        status: 'cancelled',
        payment_status: 'cod_pending',
        payment_method: 'cod',
        cancellation_reason: 'Ordered wrong pack size',
        total: { amount_minor: 25000, currency: 'INR' },
        created_at: '2026-12-08T10:00:00Z',
        items: [],
        status_events: [
          {
            id: 'ev-1',
            from_status: null,
            to_status: 'confirmed',
            reason: 'Order confirmed',
            created_at: '2026-12-08T10:00:00Z',
          },
          {
            id: 'ev-2',
            from_status: 'confirmed',
            to_status: 'cancelled',
            reason: 'Ordered wrong pack size',
            created_at: '2026-12-08T10:15:00Z',
          },
        ],
      });

    render(
      <MemoryRouter initialEntries={['/orders/ord-1']}>
        <ToastProvider>
          <AppStoreProvider>
            <Routes>
              <Route path="/orders/:orderId" element={<OrderDetailPage />} />
            </Routes>
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText('ORD-1001')).toBeTruthy();
    expect(screen.getByText('Order confirmed')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /Cancel Order/i }));
    fireEvent.click(screen.getByRole('button', { name: /Confirm Cancel/i }));

    expect(
      (await screen.findAllByText('Cancellation reason cannot be blank.')).length
    ).toBeGreaterThanOrEqual(1);

    fireEvent.change(screen.getByLabelText('Cancellation reason'), {
      target: { value: 'Ordered wrong pack size' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Confirm Cancel/i }));

    await waitFor(() => {
      expect(cancelSpy).toHaveBeenLastCalledWith('ord-1', 'Ordered wrong pack size');
    });
    expect(await screen.findByText('Cancellation reason:')).toBeTruthy();
    expect(screen.getAllByText('Ordered wrong pack size').length).toBeGreaterThanOrEqual(1);
  });

  it('OrderDetailPage downloads Order Receipt with session credentials (F35)', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(ordersApi, 'getOrderById').mockResolvedValue({
      id: 'ord-1',
      number: 'ORD-1001',
      status: 'delivered',
      payment_status: 'captured',
      payment_method: 'cod',
      total: { amount_minor: 25000, currency: 'INR' },
      created_at: '2026-12-08T10:00:00Z',
      items: [],
    });
    const downloadSpy = vi.spyOn(ordersApi, 'downloadOrderReceipt').mockResolvedValue({
      blob: new Blob(['<html><body>Order Receipt</body></html>'], { type: 'text/html' }),
      filename: 'receipt-ORD-1001.html',
    });
    const createObjectUrlSpy = vi.fn(() => 'blob:receipt');
    const revokeObjectUrlSpy = vi.fn();
    Object.defineProperty(URL, 'createObjectURL', { value: createObjectUrlSpy, configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: revokeObjectUrlSpy, configurable: true });

    render(
      <MemoryRouter initialEntries={['/orders/ord-1']}>
        <ToastProvider>
          <AppStoreProvider>
            <Routes>
              <Route path="/orders/:orderId" element={<OrderDetailPage />} />
            </Routes>
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    fireEvent.click(await screen.findByRole('button', { name: /Download Receipt/i }));

    await waitFor(() => {
      expect(downloadSpy).toHaveBeenCalledWith('ord-1');
      expect(createObjectUrlSpy).toHaveBeenCalled();
      expect(revokeObjectUrlSpy).toHaveBeenCalledWith('blob:receipt');
    });
  });
});
