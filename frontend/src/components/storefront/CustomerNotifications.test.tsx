// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../ui/Toast';
import { StoreHeader } from './StoreHeader';
import { authApi } from '../../lib/api/auth';
import { catalogueApi } from '../../lib/api/catalogue';
import { ordersApi } from '../../lib/api/orders';
import { notificationsApi } from '../../lib/api/notifications';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('Customer Website Notifications in StoreHeader (F31)', () => {
  it('renders live unread_count, paginated notifications, mark-read, and mark-all-read', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({ items: [], next_cursor: null });
    vi.spyOn(ordersApi, 'getCart').mockResolvedValue({ items: [] });
    vi.spyOn(authApi, 'getMe').mockResolvedValue({
      id: 'cust-1',
      name: 'Santosh',
      phone: '9876543210',
      created_at: '2026-12-01T10:00:00Z',
    });

    const listSpy = vi
      .spyOn(notificationsApi, 'list')
      .mockResolvedValueOnce({
        items: [
          {
            id: 'n1',
            channel: 'website',
            title: 'Order ORD-1001 Confirmed',
            body: 'Your produce basket is confirmed.',
            is_read: false,
            created_at: '2026-12-10T10:00:00Z',
          },
        ],
        unread_count: 2,
        next_cursor: 'cur-2',
        has_more: true,
      })
      .mockResolvedValueOnce({
        items: [
          {
            id: 'n2',
            channel: 'website',
            title: 'Order ORD-1000 Delivered',
            body: 'Delivered to your doorstep.',
            is_read: false,
            created_at: '2026-12-09T10:00:00Z',
          },
        ],
        unread_count: 2,
        next_cursor: null,
        has_more: false,
      });

    const markReadSpy = vi.spyOn(notificationsApi, 'markRead').mockResolvedValue({
      id: 'n1',
      channel: 'website',
      title: 'Order ORD-1001 Confirmed',
      body: 'Your produce basket is confirmed.',
      is_read: true,
      created_at: '2026-12-10T10:00:00Z',
    });
    const markAllSpy = vi.spyOn(notificationsApi, 'markAllRead').mockResolvedValue({
      marked_count: 1,
      unread_count: 0,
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

    expect(await screen.findByLabelText('2 unread notifications')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Customer notifications' }));
    expect(await screen.findByText('Order ORD-1001 Confirmed')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Load more' }));
    expect(await screen.findByText('Order ORD-1000 Delivered')).toBeTruthy();
    expect(listSpy).toHaveBeenCalledWith({ cursor: 'cur-2', limit: 10 });

    fireEvent.click(screen.getAllByRole('button', { name: 'Mark read' })[0]);
    await waitFor(() => {
      expect(markReadSpy).toHaveBeenCalledWith('n1');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Mark all read' }));
    await waitFor(() => {
      expect(markAllSpy).toHaveBeenCalledTimes(1);
    });
  });

  it('does not call notificationsApi.list for unauthenticated guests and prompts sign in', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({ items: [], next_cursor: null });
    vi.spyOn(ordersApi, 'getCart').mockResolvedValue({ items: [] });
    vi.spyOn(authApi, 'getMe').mockRejectedValue(new Error('Unauthorized'));
    const listSpy = vi.spyOn(notificationsApi, 'list');

    render(
      <MemoryRouter>
        <ToastProvider>
          <AppStoreProvider>
            <StoreHeader />
          </AppStoreProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: 'Customer notifications' }));
    expect(
      await screen.findByText('Sign in to view your order and account notifications.')
    ).toBeTruthy();
    expect(listSpy).not.toHaveBeenCalled();
  });
});
