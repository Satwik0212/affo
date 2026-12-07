// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProductForm } from './ProductForm';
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
    categories: [{ id: 'cat-demo', name: 'Demo Category' }],
    cart: [],
    addToCart: vi.fn(),
    updateCartQty: vi.fn(),
    removeFromCart: vi.fn(),
    getCategoryById: () => undefined,
    dispatch: vi.fn(),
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

describe('ProductForm API mode validation', () => {
  it('loads real API categories, marks unsupported fields unavailable, and rejects blob URLs', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [{ id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' }],
      next_cursor: null,
    });
    const createSpy = vi.spyOn(catalogueApi, 'createAdminProduct').mockResolvedValue({
      id: 'prod-new',
      slug: 'organic-spinach',
      name: 'Organic Spinach',
      description: 'Freshly harvested baby spinach leaves.',
      category: { id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' },
      images: [],
      variants: [],
    });

    const { container } = render(
      <MemoryRouter>
        <ProductForm isEditing={false} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('option', { name: 'Fresh Vegetables' })).toHaveValue('cat-uuid-1');
    });

    expect(screen.getByText(/Unavailable in API mode/i)).toBeInTheDocument();
    expect(screen.getByText(/Read-only here in API mode/i)).toBeInTheDocument();

    // Submit too-short name/description to verify Zod validation messages
    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'A' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Too short' },
    });
    fireEvent.submit(container.querySelector('form')!);
    await waitFor(() => {
      expect(screen.getByText(/Produce name must be at least 2 characters/i)).toBeInTheDocument();
      expect(screen.getByText(/Description must be at least 10 characters/i)).toBeInTheDocument();
    });

    // Fill valid fields but enter a blob: URL and confirm submission is blocked
    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'Organic Spinach' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Freshly harvested baby spinach leaves.' },
    });
    fireEvent.change(screen.getByPlaceholderText(/https:\/\/\.\.\. or \/images\//i), {
      target: { value: 'blob:http://localhost:5173/abc-123' },
    });

    fireEvent.submit(container.querySelector('form')!);
    await waitFor(() => {
      expect(screen.getByText(/Temporary blob:.*not supported|cannot be saved/i)).toBeInTheDocument();
    });
    expect(createSpy).not.toHaveBeenCalled();
  });
});
