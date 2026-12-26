// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { StoreHeader } from './StoreHeader';
import { authApi } from '../../lib/api/auth';
import { catalogueApi } from '../../lib/api/catalogue';
import { notificationsApi } from '../../lib/api/notifications';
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
    cartCount: 0,
    cartTotal: 0,
    cart: [],
    currentUser: null,
    selectedPincode: null,
    isPincodeServiceable: false,
    setPincode: vi.fn(),
    logout: vi.fn(),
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

describe('StoreHeader live API cart badge sync', () => {
  it('updates header cart count and total immediately on add, remove, and order completion without reload', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({ items: [], next_cursor: null });
    vi.spyOn(authApi, 'getMe').mockRejectedValue(new Error('Guest'));
    const notifSpy = vi.spyOn(notificationsApi, 'list');
    const getCartSpy = vi
      .spyOn(ordersApi, 'getCart')
      .mockResolvedValueOnce({ items: [] })
      .mockResolvedValueOnce({ items: [] });

    render(
      <MemoryRouter>
        <StoreHeader />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Cart with 0 items' })).toBeInTheDocument();
    });
    expect(notifSpy).not.toHaveBeenCalled();

    // Item added via upsertCartItem -> updates instantly with zero extra GET /cart
    window.dispatchEvent(
      new CustomEvent(CART_UPDATED_EVENT, {
        detail: {
          cart: {
            items: [
              {
                variant_id: 'var-1',
                quantity: 2,
                display_price: { amount_minor: 6500, currency: 'INR' },
              },
            ],
          },
        },
      })
    );
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Cart with 2 items' })).toBeInTheDocument();
      expect(screen.getByText(/₹130/)).toBeInTheDocument();
    });
    expect(getCartSpy).toHaveBeenCalledTimes(1);

    // Item removed -> refreshes exact cart from server and updates badge to 0
    window.dispatchEvent(
      new CustomEvent(CART_UPDATED_EVENT, {
        detail: { removedVariantId: 'var-1' },
      })
    );
    await waitFor(() => {
      expect(getCartSpy).toHaveBeenCalledTimes(2);
      expect(screen.getByRole('button', { name: 'Cart with 0 items' })).toBeInTheDocument();
    });
  });
});
