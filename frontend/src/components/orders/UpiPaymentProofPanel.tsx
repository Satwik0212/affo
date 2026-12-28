import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { translateApiError, translateStatus } from '../../i18n/formatters';
import { ApiClientError } from '../../lib/api/client';
import { ordersApi, type OrderDetail } from '../../lib/api/orders';
import { uploadCustomerProofToImageKit } from '../../lib/imagekit';
import { formatCurrency, formatDateTime } from '../../lib/utils';
import { Button } from '../ui/Button';
import { useToast } from '../ui/Toast';
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  ExternalLink,
  QrCode,
  Trash2,
  Upload,
} from 'lucide-react';

export interface UpiPaymentProofPanelProps {
  order: OrderDetail;
  onOrderUpdated: (updated: OrderDetail) => void;
}

function asString(value: unknown): string {
  return typeof value === 'string' && value.trim() ? value.trim() : '';
}

function formatCountdown(totalSeconds: number): string {
  const mins = Math.floor(totalSeconds / 60);
  const secs = totalSeconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export const UpiPaymentProofPanel: React.FC<UpiPaymentProofPanelProps> = ({
  order,
  onOrderUpdated,
}) => {
  const { t } = useTranslation();
  const toast = useToast();

  const [nowMs, setNowMs] = useState(() => Date.now());
  const [screenshotUrl, setScreenshotUrl] = useState(order.upi_screenshot_url ?? '');
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [utrInput, setUtrInput] = useState(order.upi_utr ?? '');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const isPendingUnproven = order.status === 'pending_payment' && !order.proof_submitted_at;

  useEffect(() => {
    setScreenshotUrl(order.upi_screenshot_url ?? '');
    setUtrInput(order.upi_utr ?? '');
    setUploadError(null);
    setSubmitError(null);
    setUploadProgress(null);
  }, [order.id, order.upi_screenshot_url, order.upi_utr]);

  useEffect(() => {
    if (!isPendingUnproven || !order.reservation_expires_at) return;
    setNowMs(Date.now());
    const timer = window.setInterval(() => {
      setNowMs(Date.now());
    }, 1000);
    return () => window.clearInterval(timer);
  }, [isPendingUnproven, order.reservation_expires_at]);

  if (order.payment_method !== 'upi_qr') {
    return null;
  }

  const upiQrImageUrl = asString(order.payment_action?.upi_qr_image_url);
  const upiId = asString(order.payment_action?.upi_id);
  const upiPayeeName = asString(order.payment_action?.upi_payee_name);
  const payableMoney = order.amount_due ?? order.total;

  if (order.proof_submitted_at) {
    const isVerified =
      order.payment_status === 'captured' ||
      ['confirmed', 'processing', 'packed', 'out_for_delivery', 'delivered'].includes(
        order.status
      );
    const isClosed = order.status === 'cancelled' || order.status === 'failed';

    return (
      <section
        aria-label={t('upiProof.heading')}
        className="bg-white rounded-card border border-line p-6 space-y-4 text-xs"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-3">
          <div className="flex items-center gap-2">
            <CheckCircle2
              className={`w-4 h-4 ${
                isVerified ? 'text-forest' : isClosed ? 'text-red' : 'text-amber-600'
              }`}
            />
            <span
              className={`inline-flex items-center px-2.5 py-1 rounded-full font-medium border ${
                isVerified
                  ? 'bg-mint text-forest-deep border-forest/20'
                  : isClosed
                    ? 'bg-red/10 text-red border-red/20'
                    : 'bg-amber-50 text-amber-800 border-amber-200'
              }`}
            >
              {isVerified
                ? t('upiProof.statusVerified')
                : isClosed
                  ? t('upiProof.statusOrderClosed', { status: translateStatus(order.status, t) })
                  : t('upiProof.statusAwaitingVerification')}
            </span>
          </div>
          <span className="text-[11px] text-muted">
            {t('upiProof.submittedAtLabel')} {formatDateTime(order.proof_submitted_at)}
          </span>
        </div>

        <div className="space-y-3">
          {order.upi_utr && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-muted">{t('upiProof.submittedUtrLabel')}</span>
              <span className="font-mono font-semibold text-ink bg-cream px-2 py-0.5 rounded border border-line">
                {order.upi_utr}
              </span>
            </div>
          )}

          {order.upi_screenshot_url && (
            <div className="space-y-2">
              <span className="text-muted block">{t('upiProof.submittedScreenshotLabel')}</span>
              <div className="flex flex-wrap items-start gap-4">
                <a
                  href={order.upi_screenshot_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block rounded-lg border border-line overflow-hidden bg-cream hover:border-forest transition-colors"
                >
                  <img
                    src={order.upi_screenshot_url}
                    alt={t('upiProof.screenshotPreviewAlt')}
                    className="w-36 h-36 object-contain"
                  />
                </a>
                <a
                  href={order.upi_screenshot_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-forest font-semibold hover:underline"
                >
                  <span>{t('upiProof.viewFullScreenshot')}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            </div>
          )}
        </div>
      </section>
    );
  }

  if (order.status !== 'pending_payment') {
    return (
      <section className="bg-white rounded-card border border-line p-6 text-xs text-muted">
        {t('upiProof.noProofOrderClosed', { status: translateStatus(order.status, t) })}
      </section>
    );
  }

  const expiresMs = order.reservation_expires_at
    ? new Date(order.reservation_expires_at).getTime()
    : null;
  const hasValidExpiry = expiresMs !== null && Number.isFinite(expiresMs);
  const remainingSeconds = hasValidExpiry
    ? Math.max(0, Math.floor((expiresMs - nowMs) / 1000))
    : null;
  const isExpired = remainingSeconds !== null && remainingSeconds <= 0;

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    setUploadError(null);
    setSubmitError(null);
    setUploading(true);
    setUploadProgress(0);
    try {
      const url = await uploadCustomerProofToImageKit(order.id, file, (pct) => {
        setUploadProgress(pct);
      });
      setScreenshotUrl(url);
    } catch (err) {
      const msg =
        err instanceof Error && err.message
          ? err.message
          : t('upiProof.submitFailedTitle');
      setUploadError(msg);
      if (err instanceof ApiClientError && err.status === 409) {
        try {
          const fresh = await ordersApi.getOrderById(order.id);
          onOrderUpdated(fresh);
        } catch {
          // Keep inline error visible
        }
      }
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting || uploading || isExpired) return;

    const trimmedUtr = utrInput.trim();
    const trimmedScreenshot = screenshotUrl.trim();

    if (!trimmedUtr && !trimmedScreenshot) {
      setSubmitError(t('upiProof.validation.requireProof'));
      return;
    }
    if (trimmedUtr && !/^\d{12}$/.test(trimmedUtr)) {
      setSubmitError(t('upiProof.validation.utrInvalid'));
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    try {
      const updated = await ordersApi.submitUpiPaymentProof(order.id, {
        ...(trimmedUtr ? { upi_utr: trimmedUtr } : {}),
        ...(trimmedScreenshot ? { upi_screenshot_url: trimmedScreenshot } : {}),
      });
      onOrderUpdated(updated);
      toast.success(t('upiProof.submitSuccessTitle'), t('upiProof.submitSuccessDesc'));
    } catch (err) {
      const msg = translateApiError(err, t('upiProof.submitFailedTitle'), t);
      setSubmitError(msg);
      toast.error(t('upiProof.submitFailedTitle'), msg);
      if (err instanceof ApiClientError && err.status === 409) {
        try {
          const fresh = await ordersApi.getOrderById(order.id);
          onOrderUpdated(fresh);
        } catch {
          // Keep conflict error message visible
        }
      }
    } finally {
      setSubmitting(false);
    }
  };

  const fileInputId = `upi-proof-screenshot-${order.id}`;
  const utrInputId = `upi-proof-utr-${order.id}`;

  return (
    <section
      aria-label={t('upiProof.heading')}
      className="bg-white rounded-card border border-line p-6 space-y-5 text-xs"
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-4">
        <div className="space-y-1">
          <h2 className="font-heading text-lg font-medium text-ink flex items-center gap-2">
            <QrCode className="w-4 h-4 text-forest" />
            <span>{t('upiProof.heading')}</span>
          </h2>
          <p className="text-muted leading-relaxed">{t('upiProof.subheading')}</p>
        </div>

        {remainingSeconds !== null && (
          <div
            role="status"
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border font-mono text-xs font-semibold shrink-0 ${
              isExpired
                ? 'bg-red/10 text-red border-red/20'
                : 'bg-amber-50 text-amber-900 border-amber-200'
            }`}
          >
            <Clock className="w-3.5 h-3.5" />
            <span>
              {t('upiProof.countdownLabel')} {formatCountdown(remainingSeconds)}
            </span>
          </div>
        )}
      </div>

      <div className="flex flex-col sm:flex-row items-center gap-4 p-4 rounded-xl bg-cream/60 border border-line">
        {upiQrImageUrl && (
          <img
            src={upiQrImageUrl}
            alt={t('upiProof.qrAlt')}
            className="w-40 h-40 rounded-lg border border-line bg-white object-contain p-1.5 shrink-0"
          />
        )}
        <div className="space-y-1.5 min-w-0 text-center sm:text-left">
          <div>
            <span className="text-[11px] text-muted block">{t('upiProof.amountDueLabel')}</span>
            <span className="text-lg font-semibold text-ink tabular-nums">
              {formatCurrency(payableMoney.amount_minor / 100)}
            </span>
          </div>
          {upiPayeeName && (
            <div>
              <span className="text-[11px] text-muted block">{t('upiProof.payeeLabel')}</span>
              <span className="font-medium text-ink">{upiPayeeName}</span>
            </div>
          )}
          {upiId && (
            <div>
              <span className="text-[11px] text-muted block">{t('upiProof.upiIdLabel')}</span>
              <span className="font-mono font-semibold text-ink">{upiId}</span>
            </div>
          )}
        </div>
      </div>

      {isExpired ? (
        <div
          role="alert"
          className="p-3.5 rounded-lg bg-red/10 border border-red/20 text-red flex items-start gap-2"
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{t('upiProof.reservationExpired')}</span>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <label htmlFor={fileInputId} className="block font-semibold text-ink">
              {t('upiProof.screenshotLabel')}
            </label>
            <div className="flex flex-wrap items-center gap-3">
              <label
                htmlFor={fileInputId}
                className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-[10px] border border-line bg-cream/40 hover:bg-cream text-ink font-medium cursor-pointer transition-colors ${
                  uploading || submitting ? 'opacity-50 pointer-events-none' : ''
                }`}
              >
                <Upload className="w-3.5 h-3.5 text-forest" />
                <span>{t('upiProof.screenshotLabel')}</span>
              </label>
              <input
                id={fileInputId}
                type="file"
                accept="image/jpeg,image/png,image/webp,image/avif"
                disabled={uploading || submitting}
                onChange={handleFileChange}
                className="sr-only"
              />
            </div>
            <p className="text-[11px] text-muted">{t('upiProof.screenshotHint')}</p>

            {uploading && uploadProgress !== null && (
              <p className="text-[11px] font-medium text-forest">
                {t('upiProof.uploadingProgress', { percent: uploadProgress })}
              </p>
            )}

            {uploadError && (
              <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2">
                {uploadError}
              </p>
            )}

            {screenshotUrl && (
              <div className="flex flex-wrap items-center gap-3 p-3 rounded-lg border border-line bg-cream/30">
                <img
                  src={screenshotUrl}
                  alt={t('upiProof.screenshotPreviewAlt')}
                  className="w-20 h-20 rounded border border-line bg-white object-contain"
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={uploading || submitting}
                  icon={<Trash2 className="w-3.5 h-3.5 text-red" />}
                  onClick={() => {
                    setScreenshotUrl('');
                    setUploadError(null);
                  }}
                >
                  {t('upiProof.removeScreenshot')}
                </Button>
              </div>
            )}
          </div>

          <div className="space-y-1.5">
            <label htmlFor={utrInputId} className="block font-semibold text-ink">
              {t('upiProof.utrLabel')}
            </label>
            <input
              id={utrInputId}
              type="text"
              inputMode="numeric"
              maxLength={12}
              value={utrInput}
              disabled={submitting}
              onChange={(e) => {
                setUtrInput(e.target.value);
                setSubmitError(null);
              }}
              placeholder={t('upiProof.utrPlaceholder')}
              className="w-full rounded-[8px] border border-line px-3 py-2 text-xs font-mono text-ink placeholder:font-sans placeholder:text-muted focus:outline-none focus:border-forest"
            />
            <p className="text-[11px] text-muted">{t('upiProof.utrHint')}</p>
          </div>

          {submitError && (
            <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2">
              {submitError}
            </p>
          )}

          <Button
            type="submit"
            variant="primary"
            size="md"
            fullWidth
            isLoading={submitting}
            disabled={uploading || submitting}
          >
            {submitting ? t('upiProof.submittingBtn') : t('upiProof.submitBtn')}
          </Button>
        </form>
      )}
    </section>
  );
};
