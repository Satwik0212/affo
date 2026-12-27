// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';

vi.hoisted(() => {
  if (typeof window !== 'undefined' && !window.matchMedia) {
    Object.defineProperty(window, 'matchMedia', {
      writable: true,
      value: (query: string) => ({
        matches: false,
        media: query,
        onchange: null,
        addListener: () => {},
        removeListener: () => {},
        addEventListener: () => {},
        removeEventListener: () => {},
        dispatchEvent: () => false,
      }),
    });
  }
  if (typeof globalThis.IntersectionObserver === 'undefined') {
    globalThis.IntersectionObserver = class IntersectionObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    } as unknown as typeof IntersectionObserver;
  }
  if (typeof globalThis.ResizeObserver === 'undefined') {
    globalThis.ResizeObserver = class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    } as unknown as typeof ResizeObserver;
  }
  if (typeof HTMLMediaElement !== 'undefined') {
    HTMLMediaElement.prototype.play = () => Promise.resolve();
  }
});

import { HomePage } from './HomePage';

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

vi.mock('../../lib/api/useCatalogueData', () => ({
  useCatalogueData: () => ({
    products: [],
    categories: [
      { id: 'cat-1', slug: 'fruits', name: 'Fresh Fruits', parent_id: null },
      { id: 'cat-2', slug: 'juices-beverages', name: 'Cold-Pressed Juices', parent_id: null },
    ],
    loading: false,
    error: null,
    retry: vi.fn(),
  }),
}));

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    cart: [],
    addToCart: vi.fn(),
    updateCartQty: vi.fn(),
    removeFromCart: vi.fn(),
    getCategoryById: () => undefined,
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
});

describe('HomePage API mode (F01)', () => {
  it('hides Special offers tab, fake testimonials, Harvest Belt, Seasonal Recipes, Wallet/Referrals cards, and local newsletter signup in API mode', async () => {
    render(
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>
    );

    expect(screen.getByRole('button', { name: 'Best sellers' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'New arrivals' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Special offers' })).not.toBeInTheDocument();
    expect(screen.queryByText(/Fresh Harvest Belt/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Seasonal Recipes/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/View wallet balance/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Get referral link/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Community feedback/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Weekly harvest bulletin/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Under 18h/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Kangra Valley Orchards/i)).not.toBeInTheDocument();

    // USP showcase cards
    const uspRegion = screen.getByRole('region', { name: 'Our Quality Standards' });
    expect(uspRegion).toBeInTheDocument();
    expect(within(uspRegion).getByRole('heading', { name: 'Fresh' })).toBeInTheDocument();
    expect(within(uspRegion).getByRole('heading', { name: 'Ozone Clean' })).toBeInTheDocument();
    expect(within(uspRegion).getByRole('heading', { name: 'Nitrate Tested' })).toBeInTheDocument();
    expect(within(uspRegion).getByRole('heading', { name: 'HACCP' })).toBeInTheDocument();

    // Clicking a USP card opens its detail modal
    fireEvent.click(within(uspRegion).getByRole('button', { name: /Ozone Clean/i }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('Ozone Clean — Triple-Stage Wash')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Close' }));
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    });
  });
});
