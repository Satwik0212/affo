// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';

vi.hoisted(() => {
  if (typeof HTMLMediaElement !== 'undefined') {
    HTMLMediaElement.prototype.play = () => Promise.resolve();
  }
});
import i18n, { STOREFRONT_LANG_STORAGE_KEY, setStorefrontLanguage } from './index';
import { StoreHeader } from '../components/storefront/StoreHeader';
import { MobileBottomTabBar } from '../components/storefront/MobileBottomTabBar';
import { HeroSection } from '../components/storefront/HeroSection';
import { StoreFooter } from '../components/storefront/StoreFooter';
import { UspShowcaseSection } from '../components/storefront/UspShowcaseSection';
import { ProductCard } from '../components/storefront/ProductCard';
import { ErrorState } from '../components/ui/ErrorState';
import { ToastProvider } from '../components/ui/Toast';
import { NotFoundPage } from '../pages/NotFoundPage';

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
      expect(screen.getByText('सभी सामान')).toBeInTheDocument();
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

  it('renders HeroSection, UspShowcaseSection (with modal), ProductCard, StoreFooter, ErrorState, and NotFoundPage in Hindi', async () => {
    vi.stubEnv('VITE_ENABLE_HINDI', 'true');
    await setStorefrontLanguage('hi');

    render(
      <MemoryRouter>
        <ToastProvider>
          <HeroSection />
          <UspShowcaseSection />
          <ProductCard
            product={{
              id: 'p1',
              name: 'Fresh Papaya',
              categoryId: 'cat-1',
              description: 'Sweet papaya',
              price: 60,
              compareAtPrice: 80,
              unitLabel: '1 pc',
              image: '',
              isActive: true,
              createdAt: '',
              updatedAt: '',
            }}
            layout="grid"
            isAvailable={true}
            singleVariantId="v1"
          />
          <ErrorState onRetry={() => {}} />
          <NotFoundPage />
          <StoreFooter />
        </ToastProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('सीधे खेत से ताज़ा।')).toBeInTheDocument();
    expect(screen.getByText('खरीदारी करें')).toBeInTheDocument();
    expect(screen.getByText('हमारी गुणवत्ता का वादा')).toBeInTheDocument();
    expect(screen.getByText('25% छूट')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'जोड़ें' })).toBeInTheDocument();
    expect(screen.getByText('कुछ गड़बड़ हो गई')).toBeInTheDocument();
    expect(screen.getByText('पेज नहीं मिला (404)')).toBeInTheDocument();
    // Brand name remains unchanged in footer copyright
    expect(screen.getByText(/Annapurna Farm Fresh & Organics\. सभी अधिकार सुरक्षित।/i)).toBeInTheDocument();

    // Open USP modal in Hindi
    fireEvent.click(screen.getByRole('button', { name: /ओज़ोन क्लीन/i }));
    expect(screen.getByText('ओज़ोन क्लीन — तीन-चरणीय धुलाई')).toBeInTheDocument();
  });
});
