// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProductCard } from './ProductCard';
import { CART_UPDATED_EVENT, ordersApi } from '../../lib/api/orders';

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
    getCategoryById: () => ({ name: 'Fresh Fruits' }),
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

describe('ProductCard API-mode quantity stepper', () => {
  it('replaces + Add with - / + stepper backed by cart APIs and removes item at 0', async () => {
    const upsertSpy = vi
      .spyOn(ordersApi, 'upsertCartItem')
      .mockResolvedValueOnce({ items: [{ variant_id: 'var-1', quantity: 1 }] })
      .mockResolvedValueOnce({ items: [{ variant_id: 'var-1', quantity: 2 }] })
      .mockResolvedValueOnce({ items: [{ variant_id: 'var-1', quantity: 1 }] });
    const removeSpy = vi.spyOn(ordersApi, 'removeCartItem').mockResolvedValue();

    render(
      <MemoryRouter>
        <ProductCard
          product={{
            id: 'prod-1',
            name: 'Fresh Papaya',
            categoryId: 'cat-1',
            description: 'Sweet ripe papaya.',
            price: 65,
            unitLabel: '1 pc',
            image: '',
            isActive: true,
            createdAt: '',
            updatedAt: '',
          }}
          layout="grid"
          isAvailable={true}
          categoryName="Fresh Fruits"
          singleVariantId="var-1"
        />
      </MemoryRouter>
    );

    // Initially shows + Add
    fireEvent.click(screen.getByRole('button', { name: /Add/i }));
    await waitFor(() => {
      expect(upsertSpy).toHaveBeenCalledWith('var-1', 1);
      expect(screen.getByRole('button', { name: 'Increase quantity' })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Decrease quantity' })).toBeInTheDocument();
      expect(screen.getByText('1')).toBeInTheDocument();
    });

    // Click + to increment to 2
    fireEvent.click(screen.getByRole('button', { name: 'Increase quantity' }));
    await waitFor(() => {
      expect(upsertSpy).toHaveBeenCalledWith('var-1', 2);
      expect(screen.getByText('2')).toBeInTheDocument();
    });

    // Click - to decrement back to 1
    fireEvent.click(screen.getByRole('button', { name: 'Decrease quantity' }));
    await waitFor(() => {
      expect(upsertSpy).toHaveBeenCalledWith('var-1', 1);
      expect(screen.getByText('1')).toBeInTheDocument();
    });

    // Click remove at 1 -> deletes item and returns to + Add
    fireEvent.click(screen.getByRole('button', { name: 'Decrease quantity' }));
    await waitFor(() => {
      expect(removeSpy).toHaveBeenCalledWith('var-1');
      expect(screen.getByRole('button', { name: /Add/i })).toBeInTheDocument();
    });
  });

  it('syncs quantity live when cart updated events fire from header/drawer/order completion', async () => {
    render(
      <MemoryRouter>
        <ProductCard
          product={{
            id: 'prod-1',
            name: 'Fresh Papaya',
            categoryId: 'cat-1',
            description: 'Sweet ripe papaya.',
            price: 65,
            unitLabel: '1 pc',
            image: '',
            isActive: true,
            createdAt: '',
            updatedAt: '',
          }}
          layout="list"
          isAvailable={true}
          categoryName="Fresh Fruits"
          singleVariantId="var-1"
        />
      </MemoryRouter>
    );

    window.dispatchEvent(
      new CustomEvent(CART_UPDATED_EVENT, {
        detail: { cart: { items: [{ variant_id: 'var-1', quantity: 3 }] } },
      })
    );
    await waitFor(() => {
      expect(screen.getByText('3')).toBeInTheDocument();
    });

    window.dispatchEvent(
      new CustomEvent(CART_UPDATED_EVENT, {
        detail: { removedVariantId: 'var-1' },
      })
    );
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Add/i })).toBeInTheDocument();
    });
  });

  it('shows strikethrough MRP and discount badge only when compareAtPrice > price', () => {
    const { rerender } = render(
      <MemoryRouter>
        <ProductCard
          product={{
            id: 'prod-mrp',
            name: 'Organic Tomatoes',
            categoryId: 'cat-1',
            description: 'Farm fresh tomatoes.',
            price: 60,
            compareAtPrice: 80,
            unitLabel: '1 kg',
            image: '',
            isActive: true,
            createdAt: '',
            updatedAt: '',
          }}
          layout="grid"
          isAvailable={true}
          categoryName="Vegetables"
          singleVariantId="var-1"
        />
      </MemoryRouter>
    );

    expect(screen.getByText('25% OFF')).toBeInTheDocument();
    expect(screen.getByText(/₹80/)).toBeInTheDocument();

    rerender(
      <MemoryRouter>
        <ProductCard
          product={{
            id: 'prod-no-mrp',
            name: 'Organic Tomatoes',
            categoryId: 'cat-1',
            description: 'Farm fresh tomatoes.',
            price: 60,
            compareAtPrice: 60,
            unitLabel: '1 kg',
            image: '',
            isActive: true,
            createdAt: '',
            updatedAt: '',
          }}
          layout="grid"
          isAvailable={true}
          categoryName="Vegetables"
          singleVariantId="var-1"
        />
      </MemoryRouter>
    );

    expect(screen.queryByText(/% OFF/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Save /i)).not.toBeInTheDocument();
  });
});
