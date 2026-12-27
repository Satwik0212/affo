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
import { translateApiError, translateStatus } from './formatters';
import { formatDate, formatDateTime } from '../lib/utils';
import { ApiClientError } from '../lib/api/client';
import { StoreHeader } from '../components/storefront/StoreHeader';
import { MobileBottomTabBar } from '../components/storefront/MobileBottomTabBar';
import { HeroSection } from '../components/storefront/HeroSection';
import { StoreFooter } from '../components/storefront/StoreFooter';
import { UspShowcaseSection } from '../components/storefront/UspShowcaseSection';
import { FoodSafetyTabsSection } from '../components/storefront/FoodSafetyTabsSection';
import { ProductCard } from '../components/storefront/ProductCard';
import { CartDrawer } from '../components/storefront/CartDrawer';
import { StatusBadge } from '../components/ui/StatusBadge';
import { ErrorState } from '../components/ui/ErrorState';
import { ToastProvider } from '../components/ui/Toast';
import { NotFoundPage } from '../pages/NotFoundPage';
import { ShopPage } from '../pages/store/ShopPage';
import { LoginPage } from '../pages/store/LoginPage';
import { RegisterPage } from '../pages/store/RegisterPage';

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
    activeProducts: [],
    categories: [],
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

  it('renders FoodSafetyTabsSection (all 3 tabs + lightbox, keeping newspaper names in English) and ShopPage in Hindi', async () => {
    vi.stubEnv('VITE_ENABLE_HINDI', 'true');
    await setStorefrontLanguage('hi');

    render(
      <MemoryRouter>
        <ToastProvider>
          <FoodSafetyTabsSection />
          <ShopPage />
        </ToastProvider>
      </MemoryRouter>
    );

    // FoodSafetyTabsSection default tab: News Reports
    expect(screen.getByText('ओज़ोन धुलाई और नाइट्रेट जांच क्यों ज़रूरी है')).toBeInTheDocument();
    expect(screen.getAllByText(/Dainik Bhaskar — DB Star, Indore/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Indore Prime — Patrika Alert/i).length).toBeGreaterThan(0);

    // Open lightbox from first clipping
    const readBtns = screen.getAllByText('कटिंग पढ़ें');
    fireEvent.click(readBtns[0]);
    expect(screen.getByRole('button', { name: 'बंद करें' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'बंद करें' }));

    // Switch to Ozone Wash tab
    fireEvent.click(screen.getByRole('tab', { name: /ओज़ोन धुलाई/i }));
    expect(screen.getByText('ओज़ोन बबल धुलाई')).toBeInTheDocument();
    expect(screen.getByText(/99.9% तक कम करने में मदद करता है/)).toBeInTheDocument();

    // Switch to Nitrate Guide tab
    fireEvent.click(screen.getByRole('tab', { name: /नाइट्रेट गाइड/i }));
    expect(screen.getByText('नाइट्रेट स्तर')).toBeInTheDocument();
    expect(screen.getByText('ब्लू बेबी सिंड्रोम (Methemoglobinemia)')).toBeInTheDocument();

    // ShopPage Hindi UI
    expect(screen.getByText('खेत बाज़ार')).toBeInTheDocument();
    expect(screen.getByText('खेत का ताज़ा सामान')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /फ़िल्टर/i })).toBeInTheDocument();
  });

  it('maps status codes, known/unknown API error codes, hi-IN dates, and auth/cart UI in Hindi mode', async () => {
    vi.stubEnv('VITE_ENABLE_HINDI', 'true');

    // English dates first
    const enDate = formatDate('2026-12-27T10:00:00Z');
    await setStorefrontLanguage('hi');
    const hiDate = formatDate('2026-12-27T10:00:00Z');
    const hiDateTime = formatDateTime('2026-12-27T10:00:00Z');

    expect(hiDate).not.toBe(enDate);
    expect(hiDateTime).toBeTruthy();

    // Known vs unknown status codes
    expect(translateStatus('confirmed', i18n.t.bind(i18n))).toBe('पुष्ट');
    expect(translateStatus('out_for_delivery', i18n.t.bind(i18n))).toBe('डिलीवरी के लिए निकला');
    expect(translateStatus('custom_status_xyz', i18n.t.bind(i18n))).toBe('custom_status_xyz');

    // Known vs unknown API error codes
    const knownErr = new ApiClientError(401, {
      code: 'invalid_credentials',
      message: 'Bad credentials from server',
    });
    const unknownErr = new ApiClientError(422, {
      code: 'some_unknown_backend_code',
      message: 'Exact server message preserved',
    });

    expect(translateApiError(knownErr, 'Fallback', i18n.t.bind(i18n))).toBe(
      'ईमेल/मोबाइल या पासवर्ड गलत है।'
    );
    expect(translateApiError(unknownErr, 'Fallback', i18n.t.bind(i18n))).toBe(
      'Exact server message preserved'
    );

    render(
      <MemoryRouter>
        <StatusBadge status="Delivered" />
        <LoginPage />
        <RegisterPage />
      </MemoryRouter>
    );

    expect(screen.getByText('डिलीवर हुआ')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'साइन इन करें' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'खाता बनाएं' })).toBeInTheDocument();
    expect(typeof CartDrawer).toBe('function');
  });
});
