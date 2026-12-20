// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { StoreHeader } from '../../components/storefront/StoreHeader';
import { HeroSection } from '../../components/storefront/HeroSection';
import { StoreFooter } from '../../components/storefront/StoreFooter';
import { ProductDetailPage } from './ProductDetailPage';
import { catalogueApi } from '../../lib/api/catalogue';
import { serviceabilityApi } from '../../lib/api/serviceability';
import { authApi } from '../../lib/api/auth';
import * as config from '../../lib/api/config';

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    cart: [],
    cartCount: 0,
    cartSubtotal: 0,
    isAuthenticated: false,
    currentCustomer: null,
    currentPincode: '',
    setCurrentPincode: vi.fn(),
    addToCart: vi.fn(),
    updateCartQty: vi.fn(),
    removeFromCart: vi.fn(),
    getProductById: () => undefined,
    getCategoryById: () => undefined,
    getProductsByCategory: () => [],
  }),
}));

vi.mock('../../components/ui/Toast', () => ({
  useToast: () => ({
    success: vi.fn(),
    error: vi.fn(),
    info: vi.fn(),
  }),
}));

if (typeof HTMLMediaElement !== 'undefined') {
  HTMLMediaElement.prototype.play = () => Promise.resolve();
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('API-mode delivery promises & serviceability copy (Scope 2)', () => {
  it('StoreHeader hides fixed ₹499 threshold, shows neutral copy, and displays city/state only from backend serviceability', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(authApi, 'getMe').mockRejectedValue(new Error('unauthenticated'));
    const checkSpy = vi
      .spyOn(serviceabilityApi, 'check')
      .mockResolvedValueOnce({
        pincode: '560038',
        serviceable: true,
        city: 'Bengaluru',
        state: 'Karnataka',
        min_order_minor: 19900,
        delivery_fee_minor: 2500,
        notes: null,
        available_slots: [],
      })
      .mockResolvedValueOnce({
        pincode: '999999',
        serviceable: false,
        city: null,
        state: null,
        min_order_minor: null,
        delivery_fee_minor: null,
        notes: null,
        available_slots: [],
      });

    render(
      <MemoryRouter>
        <StoreHeader />
      </MemoryRouter>
    );

    expect(screen.queryByText(/Free delivery above ₹499/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Delhi NCR/i)).not.toBeInTheDocument();
    expect(
      screen.getAllByText(/Delivery availability and charges are checked at checkout/i).length
    ).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole('button', { name: /Check/i }));
    const pinInput = screen.getByPlaceholderText('e.g. 560038');
    fireEvent.change(pinInput, { target: { value: '560038' } });
    fireEvent.click(screen.getByRole('button', { name: 'Check PIN' }));

    await waitFor(() => {
      expect(checkSpy).toHaveBeenCalledWith('560038');
    });
    expect(await screen.findByText(/Bengaluru, Karnataka/i)).toBeInTheDocument();

    fireEvent.change(pinInput, { target: { value: '999999' } });
    fireEvent.click(screen.getByRole('button', { name: 'Check PIN' }));

    expect(
      await screen.findByText(/Delivery is currently unavailable for PIN 999999\./i)
    ).toBeInTheDocument();
  });

  it('HeroSection and StoreFooter do not render hardcoded Delhi NCR promises in API mode', () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    render(
      <MemoryRouter>
        <HeroSection />
        <StoreFooter />
      </MemoryRouter>
    );

    expect(screen.queryByText(/Delhi NCR/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/₹499/i)).not.toBeInTheDocument();
    expect(
      screen.getAllByText(/Delivery availability and charges are checked at checkout/i).length
    ).toBe(2);
  });

  it('ProductDetailPage hides fixed ₹499/Delhi NCR claims and renders neutral delivery copy in API mode', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(catalogueApi, 'getProductById').mockResolvedValue({
      id: 'prod-1',
      name: 'Organic Tomatoes',
      slug: 'organic-tomatoes',
      description: 'Fresh tomatoes',
      category: { id: 'cat-1', name: 'Vegetables', slug: 'vegetables' },
      images: [],
      variants: [
        {
          id: 'var-1',
          sku: 'TOM-500',
          label: '500 g',
          unit: '500 g',
          price: { amount_minor: 6500, currency: 'INR' },
          available: true,
        },
      ],
    });
    vi.spyOn(catalogueApi, 'getProducts').mockResolvedValue({
      items: [],
      next_cursor: null,
    });

    render(
      <MemoryRouter initialEntries={['/product/prod-1']}>
        <Routes>
          <Route path="/product/:productId" element={<ProductDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText('Scheduled Slot Delivery')).toBeInTheDocument();
    expect(
      screen.getByText('Delivery availability and charges are checked at checkout.')
    ).toBeInTheDocument();
    expect(screen.queryByText(/₹499/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Delhi NCR/i)).not.toBeInTheDocument();
  });
});
