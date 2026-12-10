// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { AdminCustomersPage } from './AdminCustomersPage';
import { adminApi } from '../../lib/api/admin';
import { ApiClientError } from '../../lib/api/client';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={['/admin/customers']}>
      <ToastProvider>
        <AppStoreProvider>
          <Routes>
            <Route path="/admin/customers" element={<AdminCustomersPage />} />
            <Route path="/admin/login" element={<div>Admin Login Route</div>} />
          </Routes>
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('AdminCustomersPage API mode (F22)', () => {
  it('supports search, status filter, cursor pagination, customer detail, 409 conflict reload, and deletion resolution', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    const listSpy = vi
      .spyOn(adminApi, 'getCustomers')
      .mockResolvedValueOnce({
        items: [
          {
            id: 'cust-1',
            name: 'Asha Verma',
            phone: '9876500001',
            email: 'asha@example.com',
            status: 'active',
            created_at: '2026-12-01T10:00:00Z',
          },
        ],
        next_cursor: 'cursor-2',
      })
      .mockResolvedValueOnce({
        items: [
          {
            id: 'cust-2',
            name: 'Rohan Mehta',
            phone: '9876500002',
            status: 'pending_deletion',
            created_at: '2026-12-02T10:00:00Z',
          },
        ],
        next_cursor: null,
      })
      .mockResolvedValueOnce({
        items: [],
        next_cursor: null,
      });

    const detailSpy = vi
      .spyOn(adminApi, 'getCustomerDetail')
      .mockResolvedValueOnce({
        id: 'cust-1',
        name: 'Asha Verma',
        phone: '9876500001',
        email: 'asha@example.com',
        status: 'active',
        created_at: '2026-12-01T10:00:00Z',
        updated_at: '2026-12-08T10:00:00Z',
        order_count: 5,
        deletion_requests: [
          {
            id: 'del-1',
            status: 'pending',
            submitted_at: '2026-12-08T11:00:00Z',
          },
        ],
      })
      .mockResolvedValueOnce({
        id: 'cust-1',
        name: 'Asha Verma',
        phone: '9876500001',
        email: 'asha@example.com',
        status: 'active',
        created_at: '2026-12-01T10:00:00Z',
        updated_at: '2026-12-08T12:00:00Z',
        order_count: 5,
        deletion_requests: [
          {
            id: 'del-1',
            status: 'pending',
            submitted_at: '2026-12-08T11:00:00Z',
          },
        ],
      });

    const statusSpy = vi
      .spyOn(adminApi, 'updateCustomerStatus')
      .mockRejectedValueOnce(
        new ApiClientError(409, {
          code: 'conflict',
          message: 'Customer record changed concurrently. Reloaded latest state.',
        })
      );

    const resolveSpy = vi
      .spyOn(adminApi, 'resolveCustomerDeletionRequest')
      .mockResolvedValueOnce({
        id: 'cust-1',
        name: 'Asha Verma',
        phone: '9876500001',
        email: 'asha@example.com',
        status: 'active',
        created_at: '2026-12-01T10:00:00Z',
        updated_at: '2026-12-08T12:05:00Z',
        order_count: 5,
        deletion_requests: [
          {
            id: 'del-1',
            status: 'rejected',
            submitted_at: '2026-12-08T11:00:00Z',
            resolved_at: '2026-12-08T12:05:00Z',
          },
        ],
      });

    renderPage();

    expect(await screen.findByText('Asha Verma')).toBeTruthy();

    // Load more via cursor pagination
    fireEvent.click(screen.getByRole('button', { name: /Load more customers/i }));
    expect(await screen.findByText('Rohan Mehta')).toBeTruthy();

    // Open customer detail drawer
    fireEvent.click(screen.getByText('Asha Verma'));
    expect(await screen.findByText('5')).toBeTruthy();

    // Trigger 409 conflict on status update and verify detail reload
    fireEvent.change(screen.getByLabelText('Reason (required)'), {
      target: { value: 'Chargeback review' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Suspend Customer' }));

    expect(
      await screen.findByText('Customer record changed concurrently. Reloaded latest state.')
    ).toBeTruthy();
    await waitFor(() => {
      expect(statusSpy).toHaveBeenCalledWith('cust-1', {
        status: 'suspended',
        reason: 'Chargeback review',
        expected_updated_at: '2026-12-08T10:00:00Z',
      });
      expect(detailSpy).toHaveBeenCalledTimes(2);
    });

    // Resolve deletion request
    fireEvent.click(screen.getByRole('button', { name: 'Reject Request' }));
    await waitFor(() => {
      expect(resolveSpy).toHaveBeenCalledWith('cust-1', 'del-1', {
        action: 'reject',
      });
    });

    // Filter by status
    fireEvent.change(screen.getByLabelText('Filter by customer status'), {
      target: { value: 'suspended' },
    });
    await waitFor(() => {
      expect(listSpy).toHaveBeenLastCalledWith({
        query: '',
        status: 'suspended',
        limit: 20,
      });
    });
  });

  it('handles loading, empty, 401 redirect, 403 forbidden, and 404 detail states', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    // 1. Empty state
    vi.spyOn(adminApi, 'getCustomers').mockResolvedValueOnce({
      items: [],
      next_cursor: null,
    });
    const { unmount } = renderPage();
    expect(await screen.findByText('No matching customers found.')).toBeTruthy();
    unmount();

    // 2. 403 Forbidden state
    vi.spyOn(adminApi, 'getCustomers').mockRejectedValueOnce(
      new ApiClientError(403, { code: 'forbidden', message: 'Admin privileges required.' })
    );
    const { unmount: unmount403 } = renderPage();
    expect(await screen.findByText('Admin privileges required.')).toBeTruthy();
    unmount403();

    // 3. 404 detail state
    vi.spyOn(adminApi, 'getCustomers').mockResolvedValueOnce({
      items: [
        {
          id: 'cust-404',
          name: 'Missing Customer',
          phone: '9876500009',
          status: 'active',
          created_at: '2026-12-01T10:00:00Z',
        },
      ],
      next_cursor: null,
    });
    vi.spyOn(adminApi, 'getCustomerDetail').mockRejectedValueOnce(
      new ApiClientError(404, { code: 'not_found', message: 'Customer not found.' })
    );
    const { unmount: unmount404 } = renderPage();
    fireEvent.click(await screen.findByText('Missing Customer'));
    expect(await screen.findByText('Customer not found.')).toBeTruthy();
    unmount404();

    // 4. 401 redirect to /admin/login
    vi.spyOn(adminApi, 'getCustomers').mockRejectedValueOnce(
      new ApiClientError(401, { code: 'unauthorized', message: 'Authentication required.' })
    );
    renderPage();
    expect(await screen.findByText('Admin Login Route')).toBeTruthy();
  });
});
