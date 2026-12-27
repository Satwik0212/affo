import React, { useState } from 'react';
import { Archive, CheckCircle2, Download, AlertCircle } from 'lucide-react';
import {
  adminExportsApi,
  type AdminExportDataset,
} from '../../lib/api/adminExports';
import { isDemoMode } from '../../lib/api/config';
import { Button } from '../ui/Button';

export interface AdminExportsPanelProps {
  startDate?: string;
  endDate?: string;
  allTime?: boolean;
}

const EXPORT_ITEMS: Array<{ dataset: Exclude<AdminExportDataset, 'all'>; label: string }> = [
  { dataset: 'products', label: 'Products CSV' },
  { dataset: 'inventory', label: 'Inventory CSV' },
  { dataset: 'customers', label: 'Customers CSV' },
  { dataset: 'orders', label: 'Orders CSV' },
  { dataset: 'delivery-slots', label: 'Delivery Slots CSV' },
  { dataset: 'serviceability', label: 'Serviceability PINs CSV' },
  { dataset: 'notifications', label: 'Notifications CSV' },
  { dataset: 'audit-events', label: 'Audit Events CSV' },
];

export const AdminExportsPanel: React.FC<AdminExportsPanelProps> = ({
  startDate,
  endDate,
  allTime,
}) => {
  const demoMode = isDemoMode();
  const [activeDataset, setActiveDataset] = useState<AdminExportDataset | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  if (demoMode) {
    return null;
  }

  const handleDownload = async (dataset: AdminExportDataset) => {
    if (activeDataset !== null) return;
    setActiveDataset(dataset);
    setSuccessMessage(null);
    setErrorMessage(null);

    try {
      const { blob, filename } = await adminExportsApi.download(dataset, {
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        all_time: allTime,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      setSuccessMessage(`Downloaded ${filename}`);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Unable to complete export.');
    } finally {
      setActiveDataset(null);
    }
  };

  const isBusy = activeDataset !== null;

  return (
    <section
      aria-label="Business Data Exports"
      className="bg-white rounded-card border border-line p-5 space-y-4"
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="font-heading text-base font-medium text-ink">
            Business Data Exports
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Download UTF-8 Excel-compatible CSV files for offline reporting. Not a replacement for PostgreSQL backups.
          </p>
        </div>

        <Button
          type="button"
          variant="primary"
          size="sm"
          disabled={isBusy}
          isLoading={activeDataset === 'all'}
          onClick={() => void handleDownload('all')}
          icon={<Archive aria-hidden="true" className="w-3.5 h-3.5" />}
        >
          {activeDataset === 'all' ? 'Exporting all...' : 'Export all CSVs'}
        </Button>
      </div>

      {successMessage && (
        <div
          role="status"
          className="flex items-center gap-2 text-xs text-forest bg-mint/40 border border-forest/20 rounded-lg px-3 py-2"
        >
          <CheckCircle2 aria-hidden="true" className="w-4 h-4 shrink-0" />
          <span>{successMessage}</span>
        </div>
      )}

      {errorMessage && (
        <div
          role="alert"
          className="flex items-center gap-2 text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2"
        >
          <AlertCircle aria-hidden="true" className="w-4 h-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
        {EXPORT_ITEMS.map((item) => {
          const isThisLoading = activeDataset === item.dataset;
          return (
            <Button
              key={item.dataset}
              type="button"
              variant="outline"
              size="sm"
              disabled={isBusy}
              isLoading={isThisLoading}
              onClick={() => void handleDownload(item.dataset)}
              icon={<Download aria-hidden="true" className="w-3.5 h-3.5" />}
              className="justify-start text-xs font-medium"
            >
              {isThisLoading ? 'Downloading...' : item.label}
            </Button>
          );
        })}
      </div>
    </section>
  );
};
