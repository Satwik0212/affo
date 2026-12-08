// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdminInventoryPage } from './AdminInventoryPage';
import { adminApi } from '../../lib/api/admin';

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    products: [],
    categories: [],
    adjustStock: vi.fn(),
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

describe('F20 AdminInventoryPage API mode', () => {
  it('loads paginated inventory, toggles low_stock filter, and displays movement history', async () => {
    const getInvSpy = vi
      .spyOn(adminApi, 'getInventory')
      .mockResolvedValueOnce({
        items: [
          {
            variant_id: 'var-1',
            product_id: 'prod-1',
            product_name: 'Shimla Apple',
            sku: 'APL-1KG',
            unit: '1 kg',
            on_hand: 20,
            reserved: 3,
            available: 17,
          },
        ],
        next_cursor: 'offset:1',
      })
      .mockResolvedValueOnce({
        items: [
          {
            variant_id: 'var-2',
            product_id: 'prod-2',
            product_name: 'A2 Cow Ghee',
            sku: 'GHEE-500',
            unit: '500 ml',
            on_hand: 2,
            reserved: 0,
            available: 2,
          },
        ],
        next_cursor: null,
      });

    const getMovementsSpy = vi.spyOn(adminApi, 'getInventoryMovements').mockResolvedValue({
      items: [
        {
          id: 'mv-1',
          variant_id: 'var-1',
          movement_type: 'admin_adjustment',
          delta_on_hand: 10,
          delta_reserved: 0,
          resulting_on_hand: 20,
          resulting_reserved: 3,
          reason: 'Morning harvest',
          reference_type: 'manual',
          created_at: '2026-12-08T08:00:00Z',
        },
      ],
      next_cursor: null,
    });

    render(<AdminInventoryPage />);

    await waitFor(() => {
      expect(screen.getByText(/Shimla Apple \(1 kg\)/)).toBeInTheDocument();
    });
    expect(screen.getByText(/On hand: 20 • Reserved: 3 • Available: 17/)).toBeInTheDocument();

    // Open movement history
    fireEvent.click(screen.getByRole('button', { name: 'History' }));
    await waitFor(() => {
      expect(getMovementsSpy).toHaveBeenCalledWith('var-1');
    });
    expect(screen.getByText(/admin_adjustment \(\+10\)/)).toBeInTheDocument();
    expect(screen.getByText('Morning harvest')).toBeInTheDocument();

    // Close modal and toggle low_stock filter
    fireEvent.click(screen.getByRole('button', { name: 'Close dialog' }));
    fireEvent.click(screen.getByLabelText(/Low stock only/i));

    await waitFor(() => {
      expect(getInvSpy).toHaveBeenLastCalledWith({ low_stock: true });
    });
    expect(screen.getByText(/A2 Cow Ghee \(500 ml\)/)).toBeInTheDocument();
  });
});
