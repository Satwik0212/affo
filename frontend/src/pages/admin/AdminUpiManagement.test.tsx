// @vitest-environment jsdom

import React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { AdminPaymentSettingsPage } from './AdminPaymentSettingsPage';
import { AdminOrderDetailPage } from './AdminOrderDetailPage';
import { adminApi } from '../../lib/api/admin';
import type { OrderDetail } from '../../lib/api/orders';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const renderSettingsPage = () =>
  render(
    <MemoryRouter initialEntries={['/admin/settings']}>
      <ToastProvider>
        <AdminPaymentSettingsPage />
      </ToastProvider>
    </MemoryRouter>
  );

const renderAdminOrderDetail = (orderId = 'ord-upi-10') =>
  render(
    <MemoryRouter initialEntries={[`/admin/orders/${orderId}`]}>
      <ToastProvider>
        <AppStoreProvider>
          <Routes>
            <Route path="/admin/orders/:orderId" element={<AdminOrderDetailPage />} />
          </Routes>
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

function stubImageKitXhr(uploadedUrl: string) {
  const requests: Array<{ url: string; formData: FormData | null }> = [];
  class MockXMLHttpRequest {
    status = 200;
    responseText = JSON.stringify({ url: uploadedUrl });
    upload: { onprogress: ((e: ProgressEvent) => void) | null } = { onprogress: null };
    onload: (() => void) | null = null;
    onerror: (() => void) | null = null;
    private targetUrl = '';

    open(_method: string, url: string) {
      this.targetUrl = url;
    }

    send(body: FormData | null) {
      requests.push({ url: this.targetUrl, formData: body });
      if (this.upload.onprogress) {
        this.upload.onprogress({
          lengthComputable: true,
          loaded: 100,
          total: 100,
        } as ProgressEvent);
      }
      this.onload?.();
    }
  }
  vi.stubGlobal('XMLHttpRequest', MockXMLHttpRequest);
  return requests;
}

function makeAdminUpiOrder(overrides: Partial<OrderDetail> = {}): OrderDetail {
  return {
    id: 'ord-upi-10',
    number: 'ORD-UPI-10',
    status: 'pending_payment',
    payment_status: 'pending',
    payment_method: 'upi_qr',
    total: { amount_minor: 45000, currency: 'INR' },
    created_at: '2026-12-28T10:00:00Z',
    reservation_expires_at: '2026-12-28T10:15:00Z',
    upi_utr: '412345678901',
    upi_screenshot_url:
      'https://ik.imagekit.io/test/annapurna/payment-proofs/ord-upi-10/proof.webp',
    proof_submitted_at: '2026-12-28T10:04:00Z',
    items: [],
    ...overrides,
  };
}

describe('AdminPaymentSettingsPage UPI QR management', () => {
  it('loads config, uploads QR via payment_qr auth, saves, and deletes QR config', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    const uploadedQrUrl = 'https://ik.imagekit.io/test/annapurna/payment-qr/store-qr.png';
    const xhrRequests = stubImageKitXhr(uploadedQrUrl);

    vi.spyOn(adminApi, 'getUpiQrConfig').mockResolvedValue({
      upi_qr_enabled: false,
      upi_qr_image_url: null,
      upi_id: null,
      upi_payee_name: null,
      updated_at: null,
    });
    const authSpy = vi.spyOn(adminApi, 'getImageKitUploadAuth').mockResolvedValue({
      token: 'qr-tok',
      expire: Math.floor(Date.now() / 1000) + 600,
      signature: 'qr-sig',
      public_key: 'pub-key',
      url_endpoint: 'https://ik.imagekit.io/test',
      folder: '/annapurna/payment-qr',
    });
    const saveSpy = vi.spyOn(adminApi, 'saveUpiQrConfig').mockResolvedValue({
      upi_qr_enabled: true,
      upi_qr_image_url: uploadedQrUrl,
      upi_id: 'annapurna@upi',
      upi_payee_name: 'Annapurna Farm Fresh',
      updated_at: '2026-12-28T10:05:00Z',
    });
    const deleteSpy = vi.spyOn(adminApi, 'deleteUpiQrConfig').mockResolvedValue({
      upi_qr_enabled: false,
      upi_qr_image_url: null,
      upi_id: 'annapurna@upi',
      upi_payee_name: 'Annapurna Farm Fresh',
      updated_at: '2026-12-28T10:06:00Z',
    });

    renderSettingsPage();

    expect(await screen.findByText('UPI QR Not Configured')).toBeTruthy();

    const fileInput = document.getElementById('upi-qr-file-upload') as HTMLInputElement;
    const qrFile = new File([new Uint8Array([137, 80, 78, 71])], 'qr.png', {
      type: 'image/png',
    });
    fireEvent.change(fileInput, { target: { files: [qrFile] } });

    await waitFor(() => {
      expect(authSpy).toHaveBeenCalledWith('payment_qr');
      expect(xhrRequests).toHaveLength(1);
    });
    expect(xhrRequests[0].formData?.get('folder')).toBe('/annapurna/payment-qr');

    fireEvent.change(screen.getByLabelText(/UPI ID/i), {
      target: { value: 'annapurna@upi' },
    });
    fireEvent.change(screen.getByLabelText(/Payee Name/i), {
      target: { value: 'Annapurna Farm Fresh' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Save UPI QR Settings/i }));

    await waitFor(() => {
      expect(saveSpy).toHaveBeenCalledWith({
        upi_qr_image_url: uploadedQrUrl,
        upi_id: 'annapurna@upi',
        upi_payee_name: 'Annapurna Farm Fresh',
      });
    });
    expect(await screen.findByText('UPI QR Enabled')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /Remove UPI QR/i }));
    await waitFor(() => {
      expect(deleteSpy).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByText('UPI QR Not Configured')).toBeTruthy();
  });
});

describe('AdminOrderDetailPage UPI proof review & verification', () => {
  it('displays proof, disables Advance to confirmed while pending_payment, and confirms UPI payment', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(adminApi, 'getOrderById').mockResolvedValue(makeAdminUpiOrder());
    const confirmSpy = vi.spyOn(adminApi, 'confirmUpiPayment').mockResolvedValue(
      makeAdminUpiOrder({
        status: 'confirmed',
        payment_status: 'captured',
      })
    );

    renderAdminOrderDetail();

    expect(await screen.findByText('UPI Payment Proof')).toBeTruthy();
    expect(screen.getByText('412345678901')).toBeTruthy();
    expect(screen.getByText('Proof Submitted')).toBeTruthy();
    const screenshotImg = screen.getByAltText(
      'Customer UPI payment screenshot'
    ) as HTMLImageElement;
    expect(screenshotImg.getAttribute('src')).toBe(
      'https://ik.imagekit.io/test/annapurna/payment-proofs/ord-upi-10/proof.webp'
    );

    const advanceBtn = screen.getByRole('button', {
      name: 'Advance to confirmed',
    }) as HTMLButtonElement;
    expect(advanceBtn.disabled).toBe(true);

    fireEvent.click(screen.getByRole('button', { name: 'Confirm UPI Payment' }));

    await waitFor(() => {
      expect(confirmSpy).toHaveBeenCalledWith(
        'ord-upi-10',
        undefined,
        expect.stringMatching(/\S+/)
      );
    });

    await waitFor(() => {
      expect(screen.queryByRole('button', { name: 'Confirm UPI Payment' })).toBeNull();
      expect(screen.getByRole('button', { name: 'Advance to processing' })).toBeTruthy();
    });
  });

  it('rejects and cancels UPI order with optional reason and Idempotency-Key', async () => {
    vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
    vi.spyOn(adminApi, 'getOrderById').mockResolvedValue(makeAdminUpiOrder());
    const rejectSpy = vi.spyOn(adminApi, 'rejectUpiPayment').mockResolvedValue(
      makeAdminUpiOrder({
        status: 'cancelled',
        payment_status: 'failed',
        cancellation_reason: 'UTR not credited in bank statement',
      })
    );

    renderAdminOrderDetail();

    fireEvent.click(await screen.findByRole('button', { name: 'Reject / Cancel Order' }));
    fireEvent.change(screen.getByLabelText('Rejection reason (optional)'), {
      target: { value: 'UTR not credited in bank statement' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Confirm Rejection & Cancel/i }));

    await waitFor(() => {
      expect(rejectSpy).toHaveBeenCalledWith(
        'ord-upi-10',
        { reason: 'UTR not credited in bank statement' },
        expect.stringMatching(/\S+/)
      );
    });

    expect(await screen.findByText('Cancelled')).toBeTruthy();
    expect(screen.getByText('Failed')).toBeTruthy();
  });
});
