// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProductDetailPage } from './ProductDetailPage';
import { catalogueApi } from '../../lib/api/catalogue';

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    activeProducts: [],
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

describe('ProductDetailPage API mode (F05)', () => {
  it('switches real gallery images, renders allowlisted YouTube embed, and loads related products', async () => {
    vi.spyOn(catalogueApi, 'getProductById').mockResolvedValue({
      id: 'prod-1',
      slug: 'shimla-apple',
      name: 'Shimla Apple',
      description: 'Crisp mountain apples',
      category: { id: 'cat-fruits', slug: 'fruits', name: 'Fruits' },
      images: [
        { url: '/images/products/apple.jpg', alt: 'Apple front' },
        { url: '/images/products/apple-basket.jpg', alt: 'Apple basket' },
      ],
      media_video_url: 'https://youtu.be/dQw4w9WgXcQ',
      variants: [
        {
          id: 'var-1',
          label: '1 kg',
          unit: '1 kg',
          price: { amount_minor: 18000, currency: 'INR' },
          available: true,
        },
      ],
    });

    vi.spyOn(catalogueApi, 'getProducts').mockResolvedValue({
      items: [
        {
          id: 'prod-2',
          slug: 'nagpur-orange',
          name: 'Nagpur Orange',
          description: 'Sweet oranges',
          category: { id: 'cat-fruits', slug: 'fruits', name: 'Fruits' },
          images: [{ url: '/images/products/orange.jpg', alt: 'Orange' }],
          variants: [
            {
              id: 'var-2',
              label: '1 kg',
              unit: '1 kg',
              price: { amount_minor: 12000, currency: 'INR' },
              available: true,
            },
          ],
        },
      ],
      next_cursor: null,
    });

    render(
      <MemoryRouter initialEntries={['/product/prod-1']}>
        <Routes>
          <Route path="/product/:productId" element={<ProductDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Shimla Apple' })).toBeInTheDocument();
    });

    // Switch gallery thumbnail
    const secondThumb = screen.getByRole('button', { name: /View Apple basket/i });
    fireEvent.click(secondThumb);
    expect(secondThumb).toHaveAttribute('aria-pressed', 'true');

    // Allowlisted YouTube iframe
    const iframe = screen.getByTitle('Shimla Apple harvest video');
    expect(iframe).toHaveAttribute(
      'src',
      'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0'
    );

    // Related products loaded via API
    await waitFor(() => {
      expect(screen.getByText('Nagpur Orange')).toBeInTheDocument();
    });
  });
});
