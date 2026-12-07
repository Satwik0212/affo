// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { OrderDetailSections } from './OrderDetailSections';

afterEach(() => {
  cleanup();
});

describe('OrderDetailSections', () => {
  it('renders totals breakdown, delivery address snapshot, and status timeline', () => {
    render(
      <OrderDetailSections
        order={{
          id: 'ord-1',
          number: 'AFFO-1001',
          status: 'confirmed',
          payment_status: 'cod_pending',
          total: { amount_minor: 24900, currency: 'INR' },
          created_at: '2026-12-07T10:00:00Z',
          items: [],
          subtotal: { amount_minor: 22000, currency: 'INR' },
          discount: { amount_minor: 1000, currency: 'INR' },
          delivery_fee: { amount_minor: 3900, currency: 'INR' },
          amount_due: { amount_minor: 24900, currency: 'INR' },
          address_snapshot: {
            name: 'Aarav Sharma',
            phone: '9876543210',
            line: '14 Green Park',
            locality: 'Sector 21',
            city: 'Gurugram',
            pincode: '122002',
            delivery_note: 'Leave at gate',
          },
          status_events: [
            {
              id: 'ev-1',
              from_status: null,
              to_status: 'confirmed',
              reason: 'Order placed',
              created_at: '2026-12-07T10:00:00Z',
            },
          ],
        }}
      />
    );

    expect(screen.getByText('Order Summary')).toBeInTheDocument();
    expect(screen.getByText('Delivery Address')).toBeInTheDocument();
    expect(screen.getByText(/Aarav Sharma/)).toBeInTheDocument();
    expect(screen.getByText(/14 Green Park/)).toBeInTheDocument();
    expect(screen.getByText('Status Timeline')).toBeInTheDocument();
    expect(screen.getByText('confirmed')).toBeInTheDocument();
    expect(screen.getByText('Order placed')).toBeInTheDocument();
  });
});
