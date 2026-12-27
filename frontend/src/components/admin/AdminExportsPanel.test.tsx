// @vitest-environment jsdom

import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdminExportsPanel } from './AdminExportsPanel';
import { adminExportsApi, extractFilenameFromDisposition } from '../../lib/api/adminExports';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('AdminExportsPanel & adminExportsApi', () => {
  it('renders all 8 dataset buttons and Export all CSVs button in API mode', () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    render(<AdminExportsPanel />);

    expect(screen.getByRole('button', { name: 'Products CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Inventory CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Customers CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Orders CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Delivery Slots CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Serviceability PINs CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Notifications CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Audit Events CSV' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Export all CSVs' })).toBeInTheDocument();
  });

  it('calls the live export route with credentials: include, extracts filename, shows loading and success state', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    let resolveFetch!: (res: Response) => void;
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(
      () =>
        new Promise<Response>((resolve) => {
          resolveFetch = resolve;
        })
    );

    const createObjectUrlSpy = vi.fn().mockReturnValue('blob:export-1');
    const revokeObjectUrlSpy = vi.fn();
    Object.defineProperty(URL, 'createObjectURL', {
      configurable: true,
      writable: true,
      value: createObjectUrlSpy,
    });
    Object.defineProperty(URL, 'revokeObjectURL', {
      configurable: true,
      writable: true,
      value: revokeObjectUrlSpy,
    });
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => {});

    render(<AdminExportsPanel startDate="2026-12-01" endDate="2026-12-27" />);

    const ordersBtn = screen.getByRole('button', { name: 'Orders CSV' });
    fireEvent.click(ordersBtn);

    // Loading state + prevents duplicate clicks while downloading
    expect(screen.getByRole('button', { name: 'Downloading...' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Export all CSVs' })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Products CSV' }));
    expect(fetchSpy).toHaveBeenCalledTimes(1);

    const [calledUrl, calledInit] = fetchSpy.mock.calls[0];
    expect(String(calledUrl)).toContain('/admin/exports/orders.csv?start_date=2026-12-01&end_date=2026-12-27');
    expect(calledInit?.credentials).toBe('include');

    const csvBlob = new Blob(['\ufefforder_id\n1'], { type: 'text/csv; charset=utf-8' });
    resolveFetch(
      new Response(csvBlob, {
        status: 200,
        headers: {
          'Content-Type': 'text/csv; charset=utf-8',
          'Content-Disposition': 'attachment; filename="orders-2026.csv"',
        },
      })
    );

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Downloaded orders-2026.csv');
    });
    expect(createObjectUrlSpy).toHaveBeenCalledTimes(1);
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(revokeObjectUrlSpy).toHaveBeenCalledWith('blob:export-1');
  });

  it('extracts fallback filename when Content-Disposition header is missing', () => {
    expect(extractFilenameFromDisposition(null, 'products.csv')).toBe('products.csv');
    expect(
      extractFilenameFromDisposition('attachment; filename="custom-products.csv"', 'products.csv')
    ).toBe('custom-products.csv');
  });

  it('handles 401, 403, and 500 errors cleanly', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);

    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(null, { status: 401 }))
      .mockResolvedValueOnce(new Response(null, { status: 403 }))
      .mockResolvedValueOnce(new Response(null, { status: 500 }));

    render(<AdminExportsPanel />);

    fireEvent.click(screen.getByRole('button', { name: 'Products CSV' }));
    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/Authentication required/i);
    });

    fireEvent.click(screen.getByRole('button', { name: 'Customers CSV' }));
    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/Administrator permissions/i);
    });

    fireEvent.click(screen.getByRole('button', { name: 'Export all CSVs' }));
    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/Export failed \(500\)/i);
    });
  });

  it('does not render or allow demo/localStorage fallback in demo mode', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(true);

    const { container } = render(<AdminExportsPanel />);
    expect(container).toBeEmptyDOMElement();

    await expect(adminExportsApi.download('products')).rejects.toThrow(/API-only/i);
  });
});
