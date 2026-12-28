// @vitest-environment jsdom

import React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AppStoreProvider } from '../../store/AppStoreContext';
import { ToastProvider } from '../../components/ui/Toast';
import { CheckoutPage } from './CheckoutPage';
import { UpiPaymentProofPanel } from '../../components/orders/UpiPaymentProofPanel';
import { apiClient } from '../../lib/api/client';
import { checkoutApi } from '../../lib/api/checkout';
import { deliveryApi } from '../../lib/api/delivery';
import { ordersApi, type OrderDetail, type QuoteResponse } from '../../lib/api/orders';
import { serviceabilityApi } from '../../lib/api/serviceability';
import * as config from '../../lib/api/config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const renderCheckout = () =>
  render(
    <MemoryRouter initialEntries={['/checkout']}>
      <ToastProvider>
        <AppStoreProvider>
          <Routes>
            <Route path="/checkout" element={<CheckoutPage />} />
            <Route path="/order-success/:orderId" element={<div>Order Success Page</div>} />
          </Routes>
        </AppStoreProvider>
      </ToastProvider>
    </MemoryRouter>
  );

const makeQuote = (): QuoteResponse => ({
  quote_id: 'quote-upi-1',
  expires_at: new Date(Date.now() + 600_000).toISOString(),
  items: [
    {
      variant_id: 'var-1',
      name: 'Shimla Apple',
      quantity: 2,
      unit_price: { amount_minor: 15000, currency: 'INR' },
      line_total: { amount_minor: 30000, currency: 'INR' },
    },
  ],
  subtotal: { amount_minor: 30000, currency: 'INR' },
  discount: { amount_minor: 0, currency: 'INR' },
  delivery_fee: { amount_minor: 0, currency: 'INR' },
  tax: { amount_minor: 0, currency: 'INR' },
  total: { amount_minor: 30000, currency: 'INR' },
  wallet_applied: { amount_minor: 0, currency: 'INR' },
  amount_due: { amount_minor: 30000, currency: 'INR' },
  issues: [],
});

function setupCheckoutMocks() {
  vi.spyOn(config, 'isDemoMode').mockReturnValue(false);
  vi.spyOn(apiClient, 'get').mockResolvedValue([
    {
      id: 'addr-1',
      recipient_name: 'Santosh',
      phone: '9876543210',
      line1: '12 Farm Road',
      locality: 'Sector 14',
      city: 'Gurugram',
      pincode: '122001',
      is_default: true,
    },
  ]);
  vi.spyOn(checkoutApi, 'quote').mockResolvedValue(makeQuote());
  vi.spyOn(serviceabilityApi, 'check').mockResolvedValue({
    pincode: '122001',
    serviceable: true,
    city: 'Gurugram',
    state: 'Haryana',
    min_order_minor: 0,
    delivery_fee_minor: 0,
    notes: null,
    available_slots: [],
  });
  vi.spyOn(deliveryApi, 'getAvailableSlots').mockResolvedValue({
    timezone: 'Asia/Kolkata',
    slots: [
      {
        id: 'slot-1',
        slot_date: '2026-12-29',
        label: 'Morning (6 AM - 9 AM)',
        start_time: '06:00',
        end_time: '09:00',
        cutoff_time: '05:00',
        remaining_capacity: 5,
      },
    ],
  });
}

function makePendingUpiOrder(overrides: Partial<OrderDetail> = {}): OrderDetail {
  return {
    id: 'ord-upi-1',
    number: 'ORD-UPI-001',
    status: 'pending_payment',
    payment_status: 'pending',
    payment_method: 'upi_qr',
    total: { amount_minor: 30000, currency: 'INR' },
    amount_due: { amount_minor: 30000, currency: 'INR' },
    created_at: new Date().toISOString(),
    reservation_expires_at: new Date(Date.now() + 14 * 60 * 1000).toISOString(),
    payment_action: {
      upi_qr_image_url: 'https://ik.imagekit.io/test/annapurna/payment-qr/store-qr.png',
      upi_id: 'annapurna@upi',
      upi_payee_name: 'Annapurna Farm Fresh',
    },
    items: [],
    ...overrides,
  };
}

function stubMockImageKitXhr(uploadedUrl: string) {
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

describe('CheckoutPage UPI QR gating & selection', () => {
  it('hides Prepay via UPI when upi_qr_enabled is false while COD works', async () => {
    setupCheckoutMocks();
    vi.spyOn(checkoutApi, 'getPaymentConfig').mockResolvedValue({
      upi_qr_enabled: false,
      upi_qr_image_url: null,
      upi_id: null,
      upi_payee_name: null,
      reservation_hold_minutes: 15,
    });
    const createOrderSpy = vi.spyOn(ordersApi, 'createOrder').mockResolvedValue({
      id: 'ord-cod-9',
      number: 'ORD-0009',
      status: 'confirmed',
      payment_status: 'cod_pending',
      payment_method: 'cod',
      total: { amount_minor: 30000, currency: 'INR' },
      created_at: new Date().toISOString(),
      items: [],
    });

    renderCheckout();

    await screen.findByText(/Serviceable PIN 122001/i);
    expect(screen.queryByText(/Prepay via UPI/i)).toBeNull();
    const codBtn = screen.getByRole('button', { name: /Place COD Order/i }) as HTMLButtonElement;
    await waitFor(() => expect(codBtn.disabled).toBe(false));
    fireEvent.click(codBtn);

    await waitFor(() => {
      expect(createOrderSpy).toHaveBeenCalledWith(
        expect.objectContaining({ payment_method: 'cod' }),
        expect.stringMatching(/\S+/)
      );
    });
    expect(await screen.findByText('Order Success Page')).toBeTruthy();
  });

  it('shows Prepay via UPI and static QR when configured, switches CTA, and submits upi_qr order', async () => {
    setupCheckoutMocks();
    const qrUrl = 'https://ik.imagekit.io/test/annapurna/payment-qr/store-qr.png';
    vi.spyOn(checkoutApi, 'getPaymentConfig').mockResolvedValue({
      upi_qr_enabled: true,
      upi_qr_image_url: qrUrl,
      upi_id: 'annapurna@upi',
      upi_payee_name: 'Annapurna Farm Fresh',
      reservation_hold_minutes: 15,
    });
    const createOrderSpy = vi
      .spyOn(ordersApi, 'createOrder')
      .mockResolvedValue(makePendingUpiOrder());

    renderCheckout();

    const upiOption = await screen.findByRole('radio', { name: /Prepay via UPI/i });
    fireEvent.click(upiOption);

    const qrImg = (await screen.findByAltText('Store UPI Payment QR Code')) as HTMLImageElement;
    expect(qrImg.getAttribute('src')).toBe(qrUrl);
    expect(screen.getByText('annapurna@upi')).toBeTruthy();
    expect(screen.getByText('Annapurna Farm Fresh')).toBeTruthy();

    const upiBtn = screen.getByRole('button', {
      name: /Place UPI Order & Pay/i,
    }) as HTMLButtonElement;
    await waitFor(() => expect(upiBtn.disabled).toBe(false));
    fireEvent.click(upiBtn);

    await waitFor(() => {
      expect(createOrderSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          address_id: 'addr-1',
          slot_id: 'slot-1',
          payment_method: 'upi_qr',
          quote_id: 'quote-upi-1',
        }),
        expect.stringMatching(/\S+/)
      );
    });
    expect(await screen.findByText('Order Success Page')).toBeTruthy();
  });
});

describe('UpiPaymentProofPanel proof validation & submission', () => {
  it('rejects empty submission and invalid UTR, and accepts 12-digit UTR-only submission', async () => {
    const onOrderUpdated = vi.fn();
    const submitSpy = vi.spyOn(ordersApi, 'submitUpiPaymentProof').mockResolvedValue(
      makePendingUpiOrder({
        upi_utr: '412345678901',
        proof_submitted_at: new Date().toISOString(),
      })
    );

    render(
      <ToastProvider>
        <UpiPaymentProofPanel order={makePendingUpiOrder()} onOrderUpdated={onOrderUpdated} />
      </ToastProvider>
    );

    // 1. Empty submit rejected inline
    fireEvent.click(screen.getByRole('button', { name: /Submit Payment Proof/i }));
    expect(
      await screen.findByText(
        /Please upload a payment screenshot or enter a 12-digit UTR number\./i
      )
    ).toBeTruthy();
    expect(submitSpy).not.toHaveBeenCalled();

    // 2. Non-12-digit UTR rejected inline
    const utrInput = screen.getByLabelText(/12-Digit UTR/i);
    fireEvent.change(utrInput, { target: { value: '12345abc' } });
    fireEvent.click(screen.getByRole('button', { name: /Submit Payment Proof/i }));
    expect(await screen.findByText(/UTR must be exactly 12 numeric digits\./i)).toBeTruthy();
    expect(submitSpy).not.toHaveBeenCalled();

    // 3. Valid 12-digit UTR accepted
    fireEvent.change(utrInput, { target: { value: '412345678901' } });
    fireEvent.click(screen.getByRole('button', { name: /Submit Payment Proof/i }));

    await waitFor(() => {
      expect(submitSpy).toHaveBeenCalledWith('ord-upi-1', { upi_utr: '412345678901' });
    });
    expect(onOrderUpdated).toHaveBeenCalledTimes(1);
  });

  it('uploads compressed screenshot via scoped auth and submits proof', async () => {
    const uploadedUrl =
      'https://ik.imagekit.io/test/annapurna/payment-proofs/ord-upi-1/proof.webp';
    const xhrRequests = stubMockImageKitXhr(uploadedUrl);
    const authSpy = vi.spyOn(ordersApi, 'getPaymentProofUploadAuth').mockResolvedValue({
      token: 'tok-123',
      expire: Math.floor(Date.now() / 1000) + 300,
      signature: 'sig-abc',
      public_key: 'pub-key',
      url_endpoint: 'https://ik.imagekit.io/test',
      folder: '/annapurna/payment-proofs/ord-upi-1',
    });
    const submitSpy = vi.spyOn(ordersApi, 'submitUpiPaymentProof').mockResolvedValue(
      makePendingUpiOrder({
        upi_screenshot_url: uploadedUrl,
        proof_submitted_at: new Date().toISOString(),
      })
    );
    const onOrderUpdated = vi.fn();

    render(
      <ToastProvider>
        <UpiPaymentProofPanel order={makePendingUpiOrder()} onOrderUpdated={onOrderUpdated} />
      </ToastProvider>
    );

    const fileInput = document.getElementById('upi-proof-screenshot-ord-upi-1') as HTMLInputElement;
    const file = new File([new Uint8Array([137, 80, 78, 71])], 'payment.png', {
      type: 'image/png',
    });
    fireEvent.change(fileInput, { target: { files: [file] } });

    await waitFor(() => {
      expect(authSpy).toHaveBeenCalledWith('ord-upi-1');
      expect(xhrRequests).toHaveLength(1);
    });
    expect(xhrRequests[0].url).toBe('https://upload.imagekit.io/api/v1/files/upload');
    expect(xhrRequests[0].formData?.get('folder')).toBe('/annapurna/payment-proofs/ord-upi-1');

    const previewImg = (await screen.findByAltText(
      /Uploaded UPI payment screenshot/i
    )) as HTMLImageElement;
    expect(previewImg.getAttribute('src')).toBe(uploadedUrl);

    fireEvent.click(screen.getByRole('button', { name: /Submit Payment Proof/i }));

    await waitFor(() => {
      expect(submitSpy).toHaveBeenCalledWith('ord-upi-1', {
        upi_screenshot_url: uploadedUrl,
      });
    });
    expect(onOrderUpdated).toHaveBeenCalledTimes(1);
  });
});
