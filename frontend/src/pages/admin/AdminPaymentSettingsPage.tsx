import React, { useEffect, useState } from 'react';
import { QrCode, Trash2, Upload } from 'lucide-react';
import { adminApi, type AdminUpiQrConfig } from '../../lib/api/admin';
import { isDemoMode } from '../../lib/api/config';
import { uploadAdminQrToImageKit } from '../../lib/imagekit';
import { formatDateTime } from '../../lib/utils';
import {
  ADMIN_FIELD_CLASS,
  AdminEmptyState,
  AdminPageHeader,
  AdminStatusPill,
  PRIMARY_GREEN_BTN_CLASS,
} from '../../components/admin/AdminPageUI';
import { Button } from '../../components/ui/Button';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/Toast';

export const AdminPaymentSettingsPage: React.FC = () => {
  const demoMode = isDemoMode();
  const toast = useToast();

  const [config, setConfig] = useState<AdminUpiQrConfig | null>(null);
  const [loading, setLoading] = useState(!demoMode);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);

  const [qrImageUrl, setQrImageUrl] = useState('');
  const [upiId, setUpiId] = useState('');
  const [upiPayeeName, setUpiPayeeName] = useState('');

  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      setLoadError(null);
      try {
        const res = await adminApi.getUpiQrConfig();
        if (!cancelled) {
          setConfig(res);
          setQrImageUrl(res.upi_qr_image_url ?? '');
          setUpiId(res.upi_id ?? '');
          setUpiPayeeName(res.upi_payee_name ?? '');
        }
      } catch (err) {
        if (!cancelled) {
          setLoadError(
            err instanceof Error ? err.message : 'Failed to load payment settings.'
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, retryTick]);

  if (demoMode) {
    return (
      <div className="space-y-6 pb-16 max-w-4xl">
        <AdminPageHeader
          title="Payment & UPI QR Settings"
          subtitle="Upload and manage the static UPI QR code displayed at checkout."
        />
        <AdminEmptyState
          title="Live API Mode Required"
          description="Static UPI QR persistence and ImageKit uploads are available when connected to the backend API."
          icon={QrCode}
        />
      </div>
    );
  }

  if (loading) {
    return (
      <div className="space-y-6 pb-16 max-w-4xl">
        <AdminPageHeader
          title="Payment & UPI QR Settings"
          subtitle="Loading payment configuration…"
        />
        <Skeleton className="h-72 w-full rounded-card" />
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="space-y-6 pb-16 max-w-4xl">
        <AdminPageHeader title="Payment & UPI QR Settings" />
        <ErrorState message={loadError} onRetry={() => setRetryTick((t) => t + 1)} />
      </div>
    );
  }

  const handleQrFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    setUploadError(null);
    setFormError(null);
    setUploading(true);
    setUploadProgress(0);
    try {
      const uploadedUrl = await uploadAdminQrToImageKit(file, (pct) => {
        setUploadProgress(pct);
      });
      setQrImageUrl(uploadedUrl);
      toast.success('QR Image Uploaded', 'Click Save UPI QR Settings to publish at checkout.');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to upload QR image.';
      setUploadError(msg);
      toast.error('QR Upload Failed', msg);
    } finally {
      setUploading(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving || deleting || uploading) return;

    const trimmedUrl = qrImageUrl.trim();
    if (!trimmedUrl || !trimmedUrl.startsWith('https://')) {
      setFormError('Upload a valid UPI QR image or enter an HTTPS image URL before saving.');
      return;
    }

    setSaving(true);
    setFormError(null);
    try {
      const saved = await adminApi.saveUpiQrConfig({
        upi_qr_image_url: trimmedUrl,
        upi_id: upiId.trim() ? upiId.trim() : null,
        upi_payee_name: upiPayeeName.trim() ? upiPayeeName.trim() : null,
      });
      setConfig(saved);
      setQrImageUrl(saved.upi_qr_image_url ?? '');
      setUpiId(saved.upi_id ?? '');
      setUpiPayeeName(saved.upi_payee_name ?? '');
      toast.success('UPI QR Settings Saved', 'Prepay via UPI is now enabled at checkout.');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to save UPI QR settings.';
      setFormError(msg);
      toast.error('Save Failed', msg);
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveQr = async () => {
    if (saving || deleting || uploading) return;
    setDeleting(true);
    setFormError(null);
    try {
      const updated = await adminApi.deleteUpiQrConfig();
      setConfig(updated);
      setQrImageUrl(updated.upi_qr_image_url ?? '');
      setUpiId(updated.upi_id ?? '');
      setUpiPayeeName(updated.upi_payee_name ?? '');
      toast.success('UPI QR Removed', 'Prepay via UPI is now hidden at checkout.');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to remove UPI QR.';
      setFormError(msg);
      toast.error('Remove Failed', msg);
    } finally {
      setDeleting(false);
    }
  };

  const isEnabled = Boolean(config?.upi_qr_enabled && config?.upi_qr_image_url);
  const previewUrl = qrImageUrl.trim();

  return (
    <div className="space-y-6 pb-16 max-w-4xl">
      <AdminPageHeader
        title="Payment & UPI QR Settings"
        subtitle="Manage the static UPI QR code shown when customers select Prepay via UPI at checkout."
        actions={
          <AdminStatusPill
            label={isEnabled ? 'UPI QR Enabled' : 'UPI QR Not Configured'}
            tone={isEnabled ? 'green' : 'amber'}
          />
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <form
          onSubmit={handleSave}
          className="lg:col-span-7 bg-white rounded-card border border-line p-6 space-y-5"
        >
          <div className="space-y-2">
            <label htmlFor="upi-qr-file-upload" className="block font-sans text-xs font-semibold text-ink">
              Upload UPI QR Image (via ImageKit)
            </label>
            <div className="flex flex-wrap items-center gap-3">
              <label
                htmlFor="upi-qr-file-upload"
                className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-[10px] border border-line bg-cream/60 hover:bg-cream text-xs font-medium text-ink cursor-pointer transition-colors ${
                  uploading || saving || deleting ? 'opacity-50 pointer-events-none' : ''
                }`}
              >
                <Upload className="w-4 h-4 text-forest" />
                <span>Choose QR Image</span>
              </label>
              <input
                id="upi-qr-file-upload"
                type="file"
                accept="image/jpeg,image/png,image/webp,image/avif"
                disabled={uploading || saving || deleting}
                onChange={handleQrFileChange}
                className="sr-only"
              />
              {uploading && uploadProgress !== null && (
                <span className="text-xs font-medium text-forest">
                  Uploading… {uploadProgress}%
                </span>
              )}
            </div>
            <p className="text-xs text-muted">
              Accepts JPEG, PNG, WebP, or AVIF (max 5 MB). Stored in ImageKit under{' '}
              <span className="font-mono">/annapurna/payment-qr</span>.
            </p>
            {uploadError && (
              <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2">
                {uploadError}
              </p>
            )}
          </div>

          <div className="space-y-1.5">
            <label htmlFor="upi-qr-image-url" className="block font-sans text-xs font-semibold text-ink">
              UPI QR Image URL (HTTPS)
            </label>
            <input
              id="upi-qr-image-url"
              type="url"
              value={qrImageUrl}
              onChange={(e) => {
                setQrImageUrl(e.target.value);
                setFormError(null);
              }}
              placeholder="https://ik.imagekit.io/..."
              className={ADMIN_FIELD_CLASS}
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="upi-id" className="block font-sans text-xs font-semibold text-ink">
              UPI ID (Optional)
            </label>
            <input
              id="upi-id"
              type="text"
              value={upiId}
              maxLength={120}
              onChange={(e) => {
                setUpiId(e.target.value);
                setFormError(null);
              }}
              placeholder="e.g. annapurna@upi"
              className={ADMIN_FIELD_CLASS}
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="upi-payee-name" className="block font-sans text-xs font-semibold text-ink">
              Payee Name (Optional)
            </label>
            <input
              id="upi-payee-name"
              type="text"
              value={upiPayeeName}
              maxLength={120}
              onChange={(e) => {
                setUpiPayeeName(e.target.value);
                setFormError(null);
              }}
              placeholder="e.g. Annapurna Farm Fresh"
              className={ADMIN_FIELD_CLASS}
            />
          </div>

          {formError && (
            <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2">
              {formError}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="submit"
              disabled={saving || deleting || uploading || !previewUrl}
              className={PRIMARY_GREEN_BTN_CLASS}
            >
              {saving ? 'Saving…' : 'Save UPI QR Settings'}
            </button>

            {(isEnabled || Boolean(config?.upi_qr_image_url)) && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                isLoading={deleting}
                disabled={saving || deleting || uploading}
                icon={<Trash2 className="w-3.5 h-3.5 text-red" />}
                onClick={handleRemoveQr}
              >
                Remove UPI QR
              </Button>
            )}
          </div>
        </form>

        <div className="lg:col-span-5 bg-white rounded-card border border-line p-6 space-y-4">
          <h2 className="font-heading text-lg font-normal text-ink border-b border-line pb-2">
            Checkout Preview
          </h2>
          {previewUrl ? (
            <div className="space-y-3 text-xs">
              <div className="p-4 rounded-xl bg-cream/60 border border-line flex flex-col items-center text-center gap-3">
                <img
                  src={previewUrl}
                  alt="UPI QR Preview"
                  className="w-44 h-44 rounded-lg border border-line bg-white object-contain p-1.5"
                />
                {upiPayeeName.trim() && (
                  <p className="font-semibold text-ink">{upiPayeeName.trim()}</p>
                )}
                {upiId.trim() && (
                  <p className="font-mono text-muted">{upiId.trim()}</p>
                )}
              </div>
              {config?.updated_at && (
                <p className="text-[11px] text-muted">
                  Last updated: {formatDateTime(config.updated_at)}
                </p>
              )}
            </div>
          ) : (
            <div className="p-6 rounded-xl bg-cream/40 border border-dashed border-line text-center text-xs text-muted space-y-2">
              <QrCode className="w-8 h-8 mx-auto text-muted/70" />
              <p>
                No UPI QR image configured. Checkout will only show Cash on Delivery until a QR image is saved.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AdminPaymentSettingsPage;
