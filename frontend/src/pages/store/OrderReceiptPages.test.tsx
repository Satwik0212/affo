// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OrderSuccessPage } from './OrderSuccessPage';
import { OrderDetailPage } from './OrderDetailPage';
import { ordersApi } from '../../lib/api/orders';

vi.mock('canvas-confetti', () => ({
  default: vi.fn(),
}));

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    getOrderById: () => undefined,
    cancelOrder: vi.fn(),
    addToCart: vi.fn(),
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

const SAMPLE_ORDER = {
  id: 'ord-1',
  number: 'AFFO-2026-0001',
  status: 'confirmed',
  payment_status: 'cod_pending',
  payment_method: 'cod',
  total: { amount_minor: 24900, currency: 'INR' },
  created_at: '2026-12-08T10:00:00Z',
  items: [
    {
      variant_id: 'var-1',
      name: 'Shimla Apple',
      unit: '1 kg',
      sku: 'APL-1KG',
      quantity: 1,
      unit_price: { amount_minor: 21000, currency: 'INR' },
      line_total: { amount_minor: 21000, currency: 'INR' },
    },
  ],
  subtotal: { amount_minor: 21000, currency: 'INR' },
  delivery_fee: { amount_minor: 3900, currency: 'INR' },
  amount_due: { amount_minor: 24900, currency: 'INR' },
  address_snapshot: {
    recipient_name: 'Aarav',
    phone: '9876543210',
    line1: '14 Green Park',
    city: 'Gurugram',
    pincode: '122002',
  },
  status_events: [
    {
      id: 'ev-1',
      from_status: null,
      to_status: 'confirmed',
      reason: 'Order placed',
      created_at: '2026-12-08T10:00:00Z',
    },
  ],
};

describe('F16 Order Confirmation and Receipt', () => {
  it('OrderSuccessPage renders payment_method, item unit/sku, totals, address, and timeline', async () => {
    vi.spyOn(ordersApi, 'getOrderById').mockResolvedValue(SAMPLE_ORDER);

    render(
      <MemoryRouter initialEntries={['/order-success/ord-1']}>
        <Routes>
          <Route path="/order-success/:orderId" element={<OrderSuccessPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AFFO-2026-0001')).toBeInTheDocument();
    });

    expect(screen.getByText(/Cash on Delivery \(COD\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Shimla Apple \(1 kg\) x 1/i)).toBeInTheDocument();
    expect(screen.getByText(/SKU: APL-1KG/i)).toBeInTheDocument();
    expect(screen.getByText('Order Summary')).toBeInTheDocument();
    expect(screen.getByText('Delivery Address')).toBeInTheDocument();
    expect(screen.getByText('Status Timeline')).toBeInTheDocument();
  });

  it('OrderDetailPage renders payment_method and item unit/sku', async () => {
    vi.spyOn(ordersApi, 'getOrderById').mockResolvedValue(SAMPLE_ORDER);

    render(
      <MemoryRouter initialEntries={['/orders/ord-1']}>
        <Routes>
          <Route path="/orders/:orderId" element={<OrderDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AFFO-2026-0001')).toBeInTheDocument();
    });

    expect(screen.getByText('cod')).toBeInTheDocument();
    expect(screen.getByText(/Shimla Apple \(1 kg\)/i)).toBeInTheDocument();
    expect(screen.getByText(/SKU: APL-1KG/i)).toBeInTheDocument();
  });
});
