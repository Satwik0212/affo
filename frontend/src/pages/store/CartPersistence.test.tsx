// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { CartDrawer } from '../../components/storefront/CartDrawer';
import { CartPage } from './CartPage';
import { catalogueApi } from '../../lib/api/catalogue';
import { ordersApi, type CartResponse } from '../../lib/api/orders';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderWithProviders = (ui: React.ReactElement) =>
  render(
    <MemoryRouter>
      <ToastProvider>
        <AppStoreProvider>{ui}</AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('Persistent Shopping Cart (F11)', () => {
  it('CartDrawer renders server-derived metadata, unavailable_reason, and exact set-quantity updates', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const catalogueSpy = vi.spyOn(catalogueApi, 'getProducts');
    const initialCart: CartResponse = {
      items: [
        {
          variant_id: 'var-1',
          quantity: 2,
          display_price: { amount_minor: 18000, currency: 'INR' },
          product_id: 'prod-1',
          product_name: 'Shimla Apple',
          variant_label: '1 kg',
          unit: '1 kg',
          image_url: '/images/products/apple.jpg',
          available: true,
          unavailable_reason: null,
        },
        {
          variant_id: 'var-2',
          quantity: 3,
          display_price: { amount_minor: 9500, currency: 'INR' },
          product_id: 'prod-2',
          product_name: 'Farm Spinach',
          variant_label: '500 g',
          unit: '500 g',
          available: false,
          unavailable_reason: 'Only 1 units available.',
        },
      ],
    };

    vi.spyOn(ordersApi, 'getCart').mockResolvedValue(initialCart);
    const upsertSpy = vi.spyOn(ordersApi, 'upsertCartItem').mockResolvedValue({
      items: [
        initialCart.items[0],
        { ...initialCart.items[1], quantity: 1, available: true, unavailable_reason: null },
      ],
    });

    renderWithProviders(<CartDrawer isOpen={true} onClose={vi.fn()} />);

    expect(await screen.findByText('Shimla Apple')).toBeTruthy();
    expect(screen.getByText('Farm Spinach')).toBeTruthy();
    expect(screen.getByText('Only 1 units available.')).toBeTruthy();
    expect(catalogueSpy).not.toHaveBeenCalled();

    const checkoutBtn = screen.getByRole('button', { name: /Checkout/i }) as HTMLButtonElement;
    expect(checkoutBtn.disabled).toBe(true);

    const increaseButtons = screen.getAllByRole('button', { name: 'Increase quantity' });
    fireEvent.click(increaseButtons[0]);

    await waitFor(() => {
      expect(upsertSpy).toHaveBeenCalledWith('var-1', 3);
    });
  });

  it('CartPage renders server-derived metadata and re-enables checkout after removing unavailable items', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const catalogueSpy = vi.spyOn(catalogueApi, 'getProducts');
    vi.spyOn(ordersApi, 'getCart').mockResolvedValue({
      items: [
        {
          variant_id: 'var-1',
          quantity: 1,
          display_price: { amount_minor: 18000, currency: 'INR' },
          product_id: 'prod-1',
          product_name: 'Shimla Apple',
          unit: '1 kg',
          sku: 'APP-1KG',
          available: true,
          unavailable_reason: null,
        },
        {
          variant_id: 'var-2',
          quantity: 1,
          display_price: { amount_minor: 6000, currency: 'INR' },
          product_id: 'prod-2',
          product_name: 'Organic Mint',
          unit: '100 g',
          available: false,
          unavailable_reason: 'Out of stock.',
        },
      ],
    });
    const removeSpy = vi.spyOn(ordersApi, 'removeCartItem').mockResolvedValue(undefined);

    renderWithProviders(<CartPage />);

    expect(await screen.findByText('Shimla Apple')).toBeTruthy();
    expect(screen.getByText(/APP-1KG/)).toBeTruthy();
    expect(screen.getByText('Out of stock.')).toBeTruthy();
    expect(catalogueSpy).not.toHaveBeenCalled();

    const checkoutBtn = screen.getByRole('button', { name: /Proceed to Checkout/i }) as HTMLButtonElement;
    expect(checkoutBtn.disabled).toBe(true);

    const decreaseButtons = screen.getAllByRole('button', { name: 'Decrease quantity' });
    fireEvent.click(decreaseButtons[1]);

    await waitFor(() => {
      expect(removeSpy).toHaveBeenCalledWith('var-2');
    });

    await waitFor(() => {
      expect(
        (screen.getByRole('button', { name: /Proceed to Checkout/i }) as HTMLButtonElement).disabled
      ).toBe(false);
    });
  });
});
