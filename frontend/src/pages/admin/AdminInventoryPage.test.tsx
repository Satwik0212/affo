// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdminInventoryPage } from './AdminInventoryPage';
import { AdminTopbar } from '../../components/admin/AdminTopbar';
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
    orders: [],
    lowStockProducts: [],
    pendingOrdersCount: 0,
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
  it('renders summary strip, table columns, status badges, movement history, and low_stock switch', async () => {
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
      expect(screen.getByText('Shimla Apple (1 kg)')).toBeInTheDocument();
    });

    // Summary strip
    const summary = screen.getByRole('region', { name: 'Inventory summary' });
    expect(within(summary).getByText('Total variants')).toBeInTheDocument();
    expect(within(summary).getByText('Low stock')).toBeInTheDocument();
    expect(within(summary).getByText('Out of stock')).toBeInTheDocument();

    // Table headers and numeric cells
    const table = screen.getByRole('table');
    expect(within(table).getByRole('columnheader', { name: 'Product' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'On hand' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'Reserved' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'Available' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'Status' })).toBeInTheDocument();
    expect(within(table).getByRole('columnheader', { name: 'Actions' })).toBeInTheDocument();

    expect(within(table).getByText('APL-1KG')).toBeInTheDocument();
    expect(within(table).getByText('20')).toBeInTheDocument();
    expect(within(table).getByText('3')).toBeInTheDocument();
    expect(within(table).getByText('17')).toBeInTheDocument();
    expect(within(table).getByText('In stock')).toBeInTheDocument();

    // Open movement history
    fireEvent.click(screen.getByRole('button', { name: 'History' }));
    await waitFor(() => {
      expect(getMovementsSpy).toHaveBeenCalledWith('var-1');
    });
    expect(screen.getByText(/admin_adjustment \(\+10\)/)).toBeInTheDocument();
    expect(screen.getByText('Morning harvest')).toBeInTheDocument();

    // Close modal and toggle low_stock switch
    fireEvent.click(screen.getByRole('button', { name: 'Close dialog' }));
    const toggle = screen.getByRole('switch', { name: /Low stock only/i });
    expect(toggle).toHaveAttribute('aria-checked', 'false');
    fireEvent.click(toggle);

    await waitFor(() => {
      expect(getInvSpy).toHaveBeenLastCalledWith({ low_stock: true, limit: 100 });
    });
    expect(screen.getByText('A2 Cow Ghee (500 ml)')).toBeInTheDocument();
    expect(screen.getByText('Low stock', { selector: 'span' })).toBeInTheDocument();
  });

  it('supports search, sort, empty state, and clear filters', async () => {
    vi.spyOn(adminApi, 'getInventory').mockResolvedValue({
      items: [
        {
          variant_id: 'var-1',
          product_id: 'prod-1',
          product_name: 'Shimla Apple',
          sku: 'APL-1KG',
          unit: '1 kg',
          on_hand: 20,
          reserved: 2,
          available: 18,
        },
        {
          variant_id: 'var-2',
          product_id: 'prod-2',
          product_name: 'Organic Tomatoes',
          sku: 'TOM-500',
          unit: '500 g',
          on_hand: 0,
          reserved: 0,
          available: 0,
        },
      ],
      next_cursor: null,
    });

    render(<AdminInventoryPage />);

    await waitFor(() => {
      expect(screen.getByText('Shimla Apple (1 kg)')).toBeInTheDocument();
    });

    expect(screen.getByText('Out of stock', { selector: 'span' })).toBeInTheDocument();

    // Sort by available ascending puts 0-stock Tomatoes first
    fireEvent.change(screen.getByLabelText('Sort inventory'), {
      target: { value: 'available-asc' },
    });
    const rows = within(screen.getByRole('table')).getAllByRole('row');
    expect(rows[1]).toHaveTextContent('Organic Tomatoes (500 g)');

    // Search SKU returns matching row only
    const searchInput = screen.getByLabelText('Search inventory by product name or SKU');
    fireEvent.change(searchInput, { target: { value: 'APL-1KG' } });
    expect(screen.getByText('Shimla Apple (1 kg)')).toBeInTheDocument();
    expect(screen.queryByText('Organic Tomatoes (500 g)')).not.toBeInTheDocument();

    // Unmatched search shows empty state with Clear filters
    fireEvent.change(searchInput, { target: { value: 'NONEXISTENT-999' } });
    expect(screen.getByText('No variants match your filters')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }));
    await waitFor(() => {
      expect(screen.getByText('Organic Tomatoes (500 g)')).toBeInTheDocument();
    });
    expect(screen.getByText('Shimla Apple (1 kg)')).toBeInTheDocument();
  });

  it('renders breadcrumbs in AdminTopbar instead of duplicate heading', () => {
    vi.spyOn(adminApi, 'getNotifications').mockResolvedValue({
      items: [],
      next_cursor: null,
      has_more: false,
      unread_count: 0,
    });

    render(
      <MemoryRouter initialEntries={['/admin/inventory']}>
        <AdminTopbar
          onToggleMobileSidebar={vi.fn()}
          title="Farm Inventory"
          breadcrumbs={[
            { label: 'Admin', to: '/admin' },
            { label: 'Inventory' },
          ]}
        />
      </MemoryRouter>
    );

    const nav = screen.getByRole('navigation', { name: 'Breadcrumb' });
    expect(within(nav).getByRole('link', { name: 'Admin' })).toHaveAttribute('href', '/admin');
    expect(within(nav).getByText('Inventory')).toHaveAttribute('aria-current', 'page');
    expect(screen.queryByRole('heading', { name: 'Farm Inventory' })).not.toBeInTheDocument();
  });
});
