// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { AdminTopbar } from '../../components/admin/AdminTopbar';
import { AdminAuditPage } from './AdminAuditPage';
import { adminApi } from '../../lib/api/admin';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderWithProviders = (ui: React.ReactElement) =>
  render(
    <MemoryRouter>
      <ToastProvider>
        <AppStoreProvider>{ui}</AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('Audit Log & Internal Admin Notifications (F24)', () => {
  it('AdminTopbar displays unread_count and supports mark-read & mark-all-read', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(adminApi, 'getNotifications').mockResolvedValue({
      items: [
        {
          id: 'notif-1',
          user_id: 'admin-1',
          channel: 'in_app',
          title: 'Low stock alert',
          body: 'Shimla Apple below threshold.',
          is_read: false,
          created_at: '2026-12-09T01:00:00Z',
        },
        {
          id: 'notif-2',
          user_id: 'admin-1',
          channel: 'in_app',
          title: 'Daily summary ready',
          body: 'Yesterday report generated.',
          is_read: false,
          created_at: '2026-12-09T00:00:00Z',
        },
      ],
      unread_count: 2,
      next_cursor: null,
      has_more: false,
    });
    const markReadSpy = vi.spyOn(adminApi, 'markNotificationRead').mockResolvedValue({
      id: 'notif-1',
      user_id: 'admin-1',
      channel: 'in_app',
      title: 'Low stock alert',
      body: 'Shimla Apple below threshold.',
      is_read: true,
      created_at: '2026-12-09T01:00:00Z',
    });
    const markAllSpy = vi.spyOn(adminApi, 'markAllNotificationsRead').mockResolvedValue({
      marked_count: 1,
      unread_count: 0,
    });

    renderWithProviders(<AdminTopbar onToggleMobileSidebar={vi.fn()} />);

    expect(await screen.findByLabelText('2 unread notifications')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Owner notifications' }));
    expect(await screen.findByText('Low stock alert')).toBeTruthy();

    fireEvent.click(screen.getAllByRole('button', { name: 'Mark read' })[0]);
    await waitFor(() => {
      expect(markReadSpy).toHaveBeenCalledWith('notif-1');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Mark all read' }));
    await waitFor(() => {
      expect(markAllSpy).toHaveBeenCalledTimes(1);
    });
  });

  it('AdminAuditPage filters and paginates audit events and loads detail drawer', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(adminApi, 'getNotifications').mockResolvedValue({
      items: [],
      unread_count: 0,
      next_cursor: null,
      has_more: false,
    });
    const auditSpy = vi
      .spyOn(adminApi, 'getAuditEvents')
      .mockResolvedValueOnce({
        items: [
          {
            id: 'ev-1',
            actor_user_id: 'admin-1',
            action: 'customer.status.updated',
            entity_type: 'customer',
            entity_id: 'cust-1',
            request_id: 'req-1',
            payload: { status: 'suspended', secret: '[REDACTED]' },
            created_at: '2026-12-09T01:10:00Z',
          },
        ],
        next_cursor: 'cur-2',
      })
      .mockResolvedValueOnce({
        items: [
          {
            id: 'ev-2',
            action: 'inventory.adjusted',
            entity_type: 'variant',
            entity_id: 'var-1',
            payload: { delta: 10 },
            created_at: '2026-12-09T01:05:00Z',
          },
        ],
        next_cursor: null,
      });

    const detailSpy = vi.spyOn(adminApi, 'getAuditEvent').mockResolvedValue({
      id: 'ev-1',
      actor_user_id: 'admin-1',
      action: 'customer.status.updated',
      entity_type: 'customer',
      entity_id: 'cust-1',
      request_id: 'req-1',
      payload: { status: 'suspended', secret: '[REDACTED]' },
      created_at: '2026-12-09T01:10:00Z',
    });

    renderWithProviders(<AdminAuditPage />);

    expect(await screen.findByText('customer.status.updated')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /Load more events/i }));
    expect(await screen.findByText('inventory.adjusted')).toBeTruthy();
    expect(auditSpy).toHaveBeenCalledTimes(2);

    fireEvent.click(screen.getByText('customer.status.updated'));
    await waitFor(() => {
      expect(detailSpy).toHaveBeenCalledWith('ev-1');
    });
    expect(await screen.findByText(/\[REDACTED\]/)).toBeTruthy();
  });
});
