// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CategoryPage } from './CategoryPage';
import { catalogueApi } from '../../lib/api/catalogue';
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

describe('CategoryPage API mode (F03)', () => {
  it('renders subcategories, passes category_id, and hides unbacked offer/price filters', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [
        { id: 'cat-fruits', slug: 'fruits', name: 'Fresh Fruits', parent_id: null },
        { id: 'cat-citrus', slug: 'citrus', name: 'Citrus & Melons', parent_id: 'cat-fruits' },
      ],
      next_cursor: null,
    });

    const useCatalogueSpy = vi.spyOn(useCatalogueDataModule, 'useCatalogueData').mockReturnValue({
      products: [],
      categories: [
        { id: 'cat-fruits', slug: 'fruits', name: 'Fresh Fruits', parent_id: null },
        { id: 'cat-citrus', slug: 'citrus', name: 'Citrus & Melons', parent_id: 'cat-fruits' },
      ],
      nextCursor: null,
      loading: false,
      loadingMore: false,
      error: null,
      retry: vi.fn(),
      loadMore: vi.fn(),
    });

    render(
      <MemoryRouter initialEntries={['/category/fruits']}>
        <Routes>
          <Route path="/category/:slug" element={<CategoryPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Fresh Fruits' })).toBeInTheDocument();
    });

    // Never flashes "Category not found" when category resolves
    expect(screen.queryByText(/Category not found/i)).not.toBeInTheDocument();

    // Renders subcategory pill using parent_id
    expect(screen.getByText('Subcategories:')).toBeInTheDocument();
    const citrusLinks = screen.getAllByRole('link', { name: 'Citrus & Melons' });
    expect(citrusLinks.length).toBeGreaterThanOrEqual(1);
    expect(citrusLinks[0]).toHaveAttribute('href', '/category/citrus');

    // Passes resolved category_id into useCatalogueData
    expect(useCatalogueSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({ category_id: 'cat-fruits' }),
      { skipProducts: false }
    );

    // Hides demo-only offers / discount sort in API mode
    expect(screen.queryByRole('button', { name: /Offers only/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('option', { name: /Biggest Discount/i })).not.toBeInTheDocument();
  });
});
