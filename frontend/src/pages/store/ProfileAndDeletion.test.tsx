// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { ProfilePage } from './ProfilePage';
import { addressesApi } from '../../lib/api/addresses';
import { profileApi } from '../../lib/api/profile';
import { ApiClientError } from '../../lib/api/client';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderPage = () =>
  render(
    <MemoryRouter>
      <ToastProvider>
        <AppStoreProvider>
          <ProfilePage />
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('ProfilePage Customer Profile & Deletion Requests (F09)', () => {
  it('handles 409 duplicate phone/email on profile update and renders deletion request list/detail with resolved_at', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(profileApi, 'getMe').mockResolvedValue({
      id: 'user-1',
      name: 'Santosh Kumar',
      phone: '9876543210',
      email: 'santosh@example.com',
      created_at: '2026-12-01T10:00:00Z',
    });
    vi.spyOn(addressesApi, 'list').mockResolvedValue([]);
    vi.spyOn(profileApi, 'listDeletionRequests').mockResolvedValue([
      {
        request_id: 'del-old',
        status: 'rejected',
        submitted_at: '2026-12-02T10:00:00Z',
        resolved_at: '2026-12-03T12:00:00Z',
      },
    ]);
    const detailSpy = vi.spyOn(profileApi, 'getDeletionRequest').mockResolvedValue({
      request_id: 'del-old',
      status: 'rejected',
      submitted_at: '2026-12-02T10:00:00Z',
      resolved_at: '2026-12-03T12:00:00Z',
    });
    const updateSpy = vi
      .spyOn(profileApi, 'updateMe')
      .mockRejectedValueOnce(
        new ApiClientError(409, {
          code: 'conflict',
          message: 'Phone number is already registered to another account.',
        })
      );

    renderPage();

    expect(await screen.findByText('Deletion Request History')).toBeTruthy();
    expect(screen.getByText('Status: rejected')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'View details' }));
    await waitFor(() => {
      expect(detailSpy).toHaveBeenCalledWith('del-old');
    });
    expect(await screen.findByText('del-old')).toBeTruthy();

    // Edit mobile and submit -> triggers 409 inline error
    fireEvent.change(screen.getByDisplayValue('9876543210'), {
      target: { value: '9999988888' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Save Profile/i }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith({
        name: 'Santosh Kumar',
        phone: '9999988888',
        email: 'santosh@example.com',
      });
    });
    expect(
      (await screen.findAllByText('Phone number is already registered to another account.')).length
    ).toBeGreaterThanOrEqual(1);
  });
});
