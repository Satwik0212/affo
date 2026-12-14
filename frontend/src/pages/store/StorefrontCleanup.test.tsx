// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { WalletPage } from './WalletPage';
import { ReferralsPage } from './ReferralsPage';
import { StoreFooter } from '../../components/storefront/StoreFooter';
import { HelpDrawer } from '../../components/storefront/HelpDrawer';
import { MobileBottomTabBar } from '../../components/storefront/MobileBottomTabBar';
import { AdminSidebar } from '../../components/admin/AdminSidebar';
import { AdminWalletPage } from '../admin/AdminWalletPage';
import { AdminReferralsPage } from '../admin/AdminReferralsPage';
import { getApprovedBrandClaims } from '../../config/brandClaims';
import { getApprovedBusinessInfo, isBusinessInfoApproved } from '../../config/business';
import { engagementApi } from '../../lib/api/engagement';
import { ordersApi } from '../../lib/api/orders';
import { ToastProvider } from '../../components/ui/Toast';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('WS-FE-Storefront API-mode demo-leakage gating', () => {
  it('gates unapproved brandClaims and placeholder businessInfo in production config helpers', () => {
    expect(getApprovedBrandClaims()).toEqual([]);
    expect(isBusinessInfoApproved()).toBe(false);
    expect(getApprovedBusinessInfo()).toBeNull();
  });

  it('WalletPage and ReferralsPage render deferred empty states without calling unmounted endpoints', () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const walletSpy = vi.spyOn(engagementApi, 'getWallet');
    const txSpy = vi.spyOn(engagementApi, 'getWalletTransactions');
    const refSpy = vi.spyOn(engagementApi, 'getReferrals');

    render(
      <MemoryRouter>
        <WalletPage />
        <ReferralsPage />
      </MemoryRouter>
    );

    expect(screen.getByText('Annapurna Wallet is currently unavailable')).toBeInTheDocument();
    expect(screen.getByText('Referral programme is currently unavailable')).toBeInTheDocument();
    expect(walletSpy).not.toHaveBeenCalled();
    expect(txSpy).not.toHaveBeenCalled();
    expect(refSpy).not.toHaveBeenCalled();
  });

  it('StoreFooter and HelpDrawer hide .demo contacts, placeholder FSSAI, and deferred links in API mode', () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const contactSpy = vi.spyOn(engagementApi, 'submitContactRequest');

    render(
      <MemoryRouter>
        <ToastProvider>
          <HelpDrawer />
          <StoreFooter />
        </ToastProvider>
      </MemoryRouter>
    );

    expect(screen.queryByText(/care@annapurnafarmfresh\.demo/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/10023000000000/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Annapurna Wallet/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Refer Friends/i })).not.toBeInTheDocument();
    expect(screen.getByText(/Support contact details and registered business credentials/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Open support drawer' }));
    expect(screen.queryByText(/care@annapurnafarmfresh\.demo/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Send Message/i })).not.toBeInTheDocument();
    expect(contactSpy).not.toHaveBeenCalled();
  });

  it('MobileBottomTabBar omits Wallet tab in API mode and never invokes AppStoreContext', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(ordersApi, 'getCart').mockResolvedValue({ items: [] });

    render(
      <MemoryRouter>
        <MobileBottomTabBar />
      </MemoryRouter>
    );

    expect(screen.getByRole('link', { name: 'Home' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Shop' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Cart' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Account' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Wallet' })).not.toBeInTheDocument();
  });

  it('AdminSidebar, AdminWalletPage, and AdminReferralsPage hide and disable wallet/referrals in API mode', () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    render(
      <MemoryRouter>
        <ToastProvider>
          <AdminSidebar />
          <AdminWalletPage />
          <AdminReferralsPage />
        </ToastProvider>
      </MemoryRouter>
    );

    expect(screen.queryByRole('link', { name: /Wallet Ledger/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Referrals/i })).not.toBeInTheDocument();
    expect(screen.getByText('Wallet ledger is currently unavailable')).toBeInTheDocument();
    expect(screen.getByText('Referrals management is currently unavailable')).toBeInTheDocument();
  });
});
