// @vitest-environment jsdom

import React from 'react';
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { AdminAnalyticsPage } from './AdminAnalyticsPage';
import { adminApi } from '../../lib/api/admin';
import * as config from '../../lib/api/config';

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
globalThis.ResizeObserver = ResizeObserverStub as unknown as typeof ResizeObserver;

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const renderPage = () =>
  render(
    <MemoryRouter>
      <ToastProvider>
        <AppStoreProvider>
          <AdminAnalyticsPage />
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

describe('AdminAnalyticsPage API mode (F21)', () => {
  it('renders gross/collected/net revenue, refunds notice, breakdowns, filters, and handles 422 CSV export errors', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    const summarySpy = vi.spyOn(adminApi, 'getSummary').mockResolvedValue({
      total_orders: 12,
      total_revenue: { amount_minor: 500000, currency: 'INR' },
      gross_revenue: { amount_minor: 620000, currency: 'INR' },
      collected_revenue: { amount_minor: 500000, currency: 'INR' },
      net_revenue: { amount_minor: 500000, currency: 'INR' },
      refunds_represented: false,
      pending_orders: 3,
      active_products: 18,
      total_customers: 9,
      timezone: 'Asia/Kolkata',
      start_date: '2026-11-10',
      end_date: '2026-12-09',
      all_time: false,
    });

    const trendsSpy = vi.spyOn(adminApi, 'getTrends').mockResolvedValue({
      granularity: 'daily',
      timezone: 'Asia/Kolkata',
      start_date: '2026-11-10',
      end_date: '2026-12-09',
      all_time: false,
      refunds_represented: false,
      points: [
        {
          bucket_start: '2026-12-08',
          label: '08 Dec',
          order_count: 4,
          gross_revenue: { amount_minor: 200000, currency: 'INR' },
          collected_revenue: { amount_minor: 180000, currency: 'INR' },
          net_revenue: { amount_minor: 180000, currency: 'INR' },
        },
      ],
    });

    const breakdownsSpy = vi.spyOn(adminApi, 'getBreakdowns').mockResolvedValue({
      timezone: 'Asia/Kolkata',
      start_date: '2026-11-10',
      end_date: '2026-12-09',
      all_time: false,
      top_products: [
        {
          product_id: 'p1',
          product_name: 'Shimla Apple',
          units_sold: 25,
          gross_revenue: { amount_minor: 300000, currency: 'INR' },
          collected_revenue: { amount_minor: 260000, currency: 'INR' },
        },
      ],
      categories: [
        {
          category_id: 'c1',
          category_name: 'Fresh Fruits',
          units_sold: 40,
          gross_revenue: { amount_minor: 450000, currency: 'INR' },
          collected_revenue: { amount_minor: 400000, currency: 'INR' },
        },
      ],
      order_statuses: [
        {
          status: 'delivered',
          order_count: 8,
          gross_revenue: { amount_minor: 420000, currency: 'INR' },
        },
      ],
    });

    const csvSpy = vi
      .spyOn(adminApi, 'exportOrdersCsv')
      .mockRejectedValue(new Error('CSV export exceeds the 5000 row limit'));

    renderPage();

    expect(await screen.findByText('Gross Revenue')).toBeTruthy();
    expect(screen.getByText('₹6,200')).toBeTruthy();
    expect(screen.getAllByText('₹5,000').length).toBe(2);
    expect(screen.getByText(/Refunds are not yet represented in the ledger/i)).toBeTruthy();
    expect(screen.getByText('Shimla Apple')).toBeTruthy();
    expect(screen.getByText('Fresh Fruits')).toBeTruthy();
    expect(screen.getByText('delivered')).toBeTruthy();
    expect(trendsSpy).toHaveBeenCalledWith({ granularity: 'daily' });
    expect(breakdownsSpy).toHaveBeenCalledWith({ limit: 10 });

    // Switch granularity to weekly
    fireEvent.change(screen.getByLabelText('Granularity'), {
      target: { value: 'weekly' },
    });
    await waitFor(() => {
      expect(trendsSpy).toHaveBeenCalledWith({ granularity: 'weekly' });
    });

    // Toggle All time
    fireEvent.click(screen.getByLabelText('All time'));
    await waitFor(() => {
      expect(summarySpy).toHaveBeenCalledWith({ all_time: true });
    });

    // Trigger CSV export and verify 422 row-limit error is surfaced cleanly
    fireEvent.click(screen.getByRole('button', { name: /Export Orders CSV/i }));
    await waitFor(() => {
      expect(csvSpy).toHaveBeenCalledWith({ all_time: true });
    });
    expect((await screen.findAllByText('CSV export exceeds the 5000 row limit')).length).toBeGreaterThanOrEqual(1);
  });
});
