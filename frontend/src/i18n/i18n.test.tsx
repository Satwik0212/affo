// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import i18n, { STOREFRONT_LANG_STORAGE_KEY, setStorefrontLanguage } from './index';
import { StoreHeader } from '../components/storefront/StoreHeader';
import { MobileBottomTabBar } from '../components/storefront/MobileBottomTabBar';

vi.mock('../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => true,
  };
});

vi.mock('../store/AppStoreContext', () => ({
  useAppStore: () => ({
    cartCount: 2,
    cartTotal: 150,
    products: [],
    customer: { name: 'Asha', mobile: '9999999999', walletBalance: 50 },
    cart: [],
    addToCart: vi.fn(),
    updateCartQty: vi.fn(),
    removeFromCart: vi.fn(),
    getCategoryById: () => undefined,
  }),
}));

vi.mock('../components/storefront/CartDrawer', () => ({
  CartDrawer: () => null,
}));

afterEach(async () => {
  cleanup();
  window.localStorage.removeItem(STOREFRONT_LANG_STORAGE_KEY);
  vi.unstubAllEnvs();
  await i18n.changeLanguage('en');
});

describe('i18n foundation, StoreHeader & MobileBottomTabBar', () => {
  it('hides the EN | हिं switcher when VITE_ENABLE_HINDI is not true and defaults to English', () => {
    vi.stubEnv('VITE_ENABLE_HINDI', 'false');

    render(
      <MemoryRouter>
        <StoreHeader />
        <MobileBottomTabBar />
      </MemoryRouter>
    );

    expect(screen.queryByRole('group', { name: /Language/i })).not.toBeInTheDocument();
    expect(screen.getByText('Shop All')).toBeInTheDocument();
    expect(screen.getByText('Our Process')).toBeInTheDocument();
    expect(screen.getByText('News Reports')).toBeInTheDocument();
    expect(screen.getByText('Home')).toBeInTheDocument();
  });

  it('shows EN | हिं switcher when VITE_ENABLE_HINDI=true and translates StoreHeader + MobileBottomTabBar to Hindi', async () => {
    vi.stubEnv('VITE_ENABLE_HINDI', 'true');

    render(
      <MemoryRouter>
        <StoreHeader />
        <MobileBottomTabBar />
      </MemoryRouter>
    );

    const hindiBtn = screen.getByRole('button', { name: 'Switch to Hindi' });
    fireEvent.click(hindiBtn);

    await waitFor(() => {
      expect(screen.getByText('सभी उत्पाद')).toBeInTheDocument();
      expect(screen.getByText('हमारी प्रक्रिया')).toBeInTheDocument();
      expect(screen.getByText('समाचार रिपोर्ट')).toBeInTheDocument();
      expect(screen.getByText('होम')).toBeInTheDocument();
      expect(screen.getByText('दुकान')).toBeInTheDocument();
      expect(screen.getByText('कार्ट')).toBeInTheDocument();
      expect(screen.getByText('खाता')).toBeInTheDocument();
      expect(document.documentElement.lang).toBe('hi');
      expect(window.localStorage.getItem(STOREFRONT_LANG_STORAGE_KEY)).toBe('hi');
    });

    const englishBtn = screen.getByRole('button', { name: 'अंग्रेज़ी में बदलें' });
    fireEvent.click(englishBtn);

    await waitFor(() => {
      expect(screen.getByText('Shop All')).toBeInTheDocument();
      expect(screen.getByText('Home')).toBeInTheDocument();
      expect(document.documentElement.lang).toBe('en');
    });
  });

  it('does not switch to Hindi when VITE_ENABLE_HINDI is disabled', async () => {
    vi.stubEnv('VITE_ENABLE_HINDI', 'false');
    await setStorefrontLanguage('hi');
    expect(i18n.language).toBe('en');
  });
});
