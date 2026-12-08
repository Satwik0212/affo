// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ShopPage } from './ShopPage';
import * as useCatalogueDataModule from '../../lib/api/useCatalogueData';

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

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
  vi.restoreAllMocks();
});

describe('ShopPage API mode (F04)', () => {
  it('forwards URL filter/sort params to useCatalogueData, exposes loadMore, and hides unbacked offer filters', () => {
    const loadMore = vi.fn();
    const useCatalogueSpy = vi.spyOn(useCatalogueDataModule, 'useCatalogueData').mockReturnValue({
      products: [
        {
          id: 'prod-1',
          slug: 'shimla-apple',
          name: 'Shimla Apple',
          description: 'Crisp apples',
          category: { id: 'cat-fruits', slug: 'fruits', name: 'Fruits' },
          images: [{ url: '/images/products/apple.jpg', alt: 'Shimla Apple' }],
          variants: [
            {
              id: 'var-1',
              label: '1 kg',
              unit: '1 kg',
              price: { amount_minor: 18000, currency: 'INR' },
              available: true,
            },
          ],
        },
      ],
      categories: [{ id: 'cat-fruits', slug: 'fruits', name: 'Fruits', parent_id: null }],
      nextCursor: 'offset:20',
      loading: false,
      loadingMore: false,
      error: null,
      retry: vi.fn(),
      loadMore,
    });

    render(
      <MemoryRouter initialEntries={['/shop?q=apple&category=cat-fruits&inStock=true&sort=price-asc']}>
        <ShopPage />
      </MemoryRouter>
    );

    expect(useCatalogueSpy).toHaveBeenCalledWith({
      q: 'apple',
      category_id: 'cat-fruits',
      available_only: true,
      sort: 'price_asc',
      limit: 20,
    });

    // Accessible live result count
    expect(screen.getByText(/items? available/i).closest('[aria-live="polite"]')).toBeInTheDocument();

    // Hides demo-only offers / discount sort in API mode
    expect(screen.queryByRole('button', { name: /Harvest Offers/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('option', { name: /Biggest Discount/i })).not.toBeInTheDocument();

    // Pagination load more button triggers loadMore()
    const loadMoreBtn = screen.getByRole('button', { name: /Load more/i });
    fireEvent.click(loadMoreBtn);
    expect(loadMore).toHaveBeenCalledTimes(1);
  });
});
