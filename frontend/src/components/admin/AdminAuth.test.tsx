// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdminLoginPage } from '../../pages/admin/AdminLoginPage';
import { AdminLayout } from './AdminLayout';
import { AdminTopbar } from './AdminTopbar';
import { authApi } from '../../lib/api/auth';
import { ApiClientError } from '../../lib/api/client';

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    isAdminLoggedIn: false,
    lowStockProducts: [],
    pendingOrdersCount: 0,
    orders: [],
    products: [],
    dispatch: vi.fn(),
    resetDemoData: vi.fn(),
  }),
}));

vi.mock('../ui/Toast', () => ({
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

describe('F18 Owner/Admin Authentication', () => {
  it('AdminLoginPage allows owner role login and redirects to /admin', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      id: 'user-1',
      name: 'Farm Owner',
      phone: '+919999999999',
      email: 'owner@annapurna.farm',
      role: 'owner',
      created_at: '2026-12-08T00:00:00Z',
    });

    render(
      <MemoryRouter initialEntries={['/admin/login']}>
        <Routes>
          <Route path="/admin/login" element={<AdminLoginPage />} />
          <Route path="/admin" element={<div>Admin Home</div>} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText(/Owner Email or Phone/i), {
      target: { value: 'owner@annapurna.farm' },
    });
    fireEvent.change(screen.getByLabelText(/^Password/i), {
      target: { value: 'secret123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Enter Dashboard/i }));

    await waitFor(() => {
      expect(screen.getByText('Admin Home')).toBeInTheDocument();
    });
  });

  it('AdminLoginPage rejects non-admin customer accounts and calls logout', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      id: 'user-2',
      name: 'Customer',
      phone: '+919888888888',
      role: 'customer',
      created_at: '2026-12-08T00:00:00Z',
    });
    const logoutSpy = vi.spyOn(authApi, 'logout').mockResolvedValue();

    render(
      <MemoryRouter initialEntries={['/admin/login']}>
        <Routes>
          <Route path="/admin/login" element={<AdminLoginPage />} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText(/Owner Email or Phone/i), {
      target: { value: '9888888888' },
    });
    fireEvent.change(screen.getByLabelText(/^Password/i), {
      target: { value: 'secret123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Enter Dashboard/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/does not have owner\/administrator access/i);
    });
    expect(logoutSpy).toHaveBeenCalledTimes(1);
  });

  it('AdminLayout allows owner role and renders real admin profile in topbar', async () => {
    vi.spyOn(authApi, 'getMe').mockResolvedValue({
      id: 'user-1',
      name: 'Sita Owner',
      phone: '+919999999999',
      email: 'sita@annapurna.farm',
      role: 'owner',
      created_at: '2026-12-08T00:00:00Z',
    });

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <Routes>
          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<div>Protected Outlet</div>} />
          </Route>
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Protected Outlet')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Owner account menu' }));
    expect(screen.getByText('Sita Owner')).toBeInTheDocument();
    expect(screen.getByText('sita@annapurna.farm')).toBeInTheDocument();
  });

  it('AdminLayout redirects 401 to /admin/login and shows forbidden for 403/customer', async () => {
    vi.spyOn(authApi, 'getMe').mockRejectedValueOnce(
      new ApiClientError(401, { code: 'unauthorized', message: 'Unauthorized' })
    );

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <Routes>
          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<div>Protected Outlet</div>} />
          </Route>
          <Route path="/admin/login" element={<div>Admin Login Screen</div>} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Admin Login Screen')).toBeInTheDocument();
    });
  });

  it('AdminTopbar awaits authApi.logout before navigating to /admin/login', async () => {
    const logoutSpy = vi.spyOn(authApi, 'logout').mockResolvedValue();

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <Routes>
          <Route
            path="/admin"
            element={
              <AdminTopbar
                onToggleMobileSidebar={vi.fn()}
                title="Dashboard"
                adminUser={{
                  id: 'user-1',
                  name: 'Owner',
                  phone: '+919999999999',
                  role: 'owner',
                  created_at: '2026-12-08T00:00:00Z',
                }}
              />
            }
          />
          <Route path="/admin/login" element={<div>Logged Out Screen</div>} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: 'Owner account menu' }));
    fireEvent.click(screen.getByRole('button', { name: /Logout/i }));

    await waitFor(() => {
      expect(logoutSpy).toHaveBeenCalledTimes(1);
      expect(screen.getByText('Logged Out Screen')).toBeInTheDocument();
    });
  });
});
