// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AccountPage } from './AccountPage';
import { ProfilePage } from './ProfilePage';
import { authApi } from '../../lib/api/auth';
import { addressesApi } from '../../lib/api/addresses';

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    currentCustomer: {
      id: 'cust-demo',
      name: 'Demo',
      mobile: '9999999999',
      walletBalance: 0,
      referralCode: 'DEMO',
      addresses: [],
    },
    orders: [],
    resetDemoData: vi.fn(),
    dispatch: vi.fn(),
  }),
}));

vi.mock('../../components/ui/Toast', () => ({
  useToast: () => ({
    success: vi.fn(),
    error: vi.fn(),
    info: vi.fn(),
  }),
}));

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('F10 Saved Addresses & Default Address', () => {
  it('AccountPage displays live saved address count and default delivery address', async () => {
    vi.spyOn(authApi, 'getMe').mockResolvedValue({
      id: 'user-1',
      name: 'Meera',
      phone: '+919876543210',
      email: 'meera@example.com',
      role: 'customer',
      created_at: '2026-12-08T00:00:00Z',
    });
    vi.spyOn(addressesApi, 'list').mockResolvedValue([
      {
        id: 'addr-1',
        recipient_name: 'Meera',
        phone: '9876543210',
        line1: '12 Palm Ave',
        locality: 'DLF Phase 4',
        city: 'Gurugram',
        pincode: '122002',
        is_default: true,
      },
    ]);

    render(
      <MemoryRouter>
        <AccountPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('1 saved address')).toBeInTheDocument();
    });
    expect(screen.getByText('Default Delivery Address')).toBeInTheDocument();
    expect(screen.getByText(/12 Palm Ave/)).toBeInTheDocument();
  });

  it('ProfilePage refreshes addresses after deletion to reflect promoted fallback default', async () => {
    vi.spyOn(authApi, 'getMe').mockResolvedValue({
      id: 'user-1',
      name: 'Meera',
      phone: '+919876543210',
      role: 'customer',
      created_at: '2026-12-08T00:00:00Z',
    });

    const listSpy = vi
      .spyOn(addressesApi, 'list')
      .mockResolvedValueOnce([
        {
          id: 'addr-1',
          recipient_name: 'Meera Home',
          phone: '9876543210',
          line1: '12 Palm Ave',
          locality: 'DLF Phase 4',
          city: 'Gurugram',
          pincode: '122002',
          is_default: true,
        },
        {
          id: 'addr-2',
          recipient_name: 'Meera Office',
          phone: '9876543210',
          line1: '99 Cyber Hub',
          locality: 'Sector 24',
          city: 'Gurugram',
          pincode: '122002',
          is_default: false,
        },
      ])
      .mockResolvedValueOnce([
        {
          id: 'addr-2',
          recipient_name: 'Meera Office',
          phone: '9876543210',
          line1: '99 Cyber Hub',
          locality: 'Sector 24',
          city: 'Gurugram',
          pincode: '122002',
          is_default: true,
        },
      ]);

    const removeSpy = vi.spyOn(addressesApi, 'remove').mockResolvedValue();

    render(
      <MemoryRouter>
        <ProfilePage />
      </MemoryRouter>
    );

    await waitFor(
      () => {
        expect(screen.getByText('Meera Home')).toBeInTheDocument();
      },
      { timeout: 4000 }
    );

    const deleteButtons = screen.getAllByRole('button', { name: 'Delete address' });
    fireEvent.click(deleteButtons[0]);

    const confirmBtn = await screen.findByRole('button', { name: 'Confirm' });
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(removeSpy).toHaveBeenCalledWith('addr-1');
      expect(listSpy).toHaveBeenCalledTimes(2);
    });
    expect(screen.queryByText('Meera Home')).not.toBeInTheDocument();
    expect(screen.getByText('Meera Office')).toBeInTheDocument();
  });
});
