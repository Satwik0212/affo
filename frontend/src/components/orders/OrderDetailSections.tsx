import React from 'react';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { translateStatus } from '../../i18n/formatters';
import type { OrderDetail } from '../../lib/api/orders';
import { formatCurrency, formatDateTime } from '../../lib/utils';
import { Calendar, Clock, MapPin } from 'lucide-react';

interface OrderDetailSectionsProps {
  order: OrderDetail;
}

function asString(value: unknown): string | null {
  return typeof value === 'string' && value.trim() ? value.trim() : null;
}

export const OrderDetailSections: React.FC<OrderDetailSectionsProps> = ({ order }) => {
  const { t } = useTranslation();
  const hasBreakdown =
    order.subtotal != null ||
    order.discount != null ||
    order.delivery_fee != null ||
    order.tax != null ||
    order.wallet_applied != null ||
    order.amount_due != null;

  const addr = order.address_snapshot;
  const recipientName = addr ? asString(addr.name) ?? asString(addr.recipient_name) : null;
  const phone = addr ? asString(addr.phone) ?? asString(addr.mobile) : null;
  const line = addr ? asString(addr.line1) ?? asString(addr.line) ?? asString(addr.address_line) : null;
  const locality = addr ? asString(addr.locality) : null;
  const city = addr ? asString(addr.city) : null;
  const pinCode = addr ? asString(addr.pincode) ?? asString(addr.pin_code) : null;
  const deliveryNote = addr ? asString(addr.delivery_note) : null;
  const hasAddress = Boolean(recipientName || phone || line || locality || city || pinCode);

  const statusEvents = order.status_events ?? [];
  const slot = order.slot_snapshot;
  const slotLabel = slot ? asString(slot.label) : null;
  const slotDate = slot ? asString(slot.slot_date) : null;
  const slotStart = slot ? asString(slot.start_time) : null;
  const slotEnd = slot ? asString(slot.end_time) : null;
  const slotTimezone = slot ? asString(slot.timezone) : null;
  const hasSlot = Boolean(slotLabel || slotDate || (slotStart && slotEnd));

  return (
    <div className="space-y-6">
      {hasBreakdown && (
        <div className="bg-white rounded-card border border-line p-6 space-y-2.5 text-xs">
          <h2 className="font-heading text-base font-medium text-ink pb-2 border-b border-line">
            {t('orderDetail.sections.orderSummary')}
          </h2>
          {order.subtotal && (
            <div className="flex justify-between text-muted">
              <span>{t('orderDetail.sections.subtotal')}</span>
              <span className="tabular-nums text-ink">{formatCurrency(order.subtotal.amount_minor / 100)}</span>
            </div>
          )}
          {order.discount && order.discount.amount_minor > 0 && (
            <div className="flex justify-between text-forest">
              <span>{t('orderDetail.sections.discount')}</span>
              <span className="tabular-nums">-{formatCurrency(order.discount.amount_minor / 100)}</span>
            </div>
          )}
          {order.delivery_fee && (
            <div className="flex justify-between text-muted">
              <span>{t('orderDetail.sections.deliveryFee')}</span>
              <span className="tabular-nums text-ink">
                {order.delivery_fee.amount_minor === 0
                  ? t('orderDetail.sections.free')
                  : formatCurrency(order.delivery_fee.amount_minor / 100)}
              </span>
            </div>
          )}
          {order.tax && order.tax.amount_minor > 0 && (
            <div className="flex justify-between text-muted">
              <span>{t('orderDetail.sections.tax')}</span>
              <span className="tabular-nums text-ink">{formatCurrency(order.tax.amount_minor / 100)}</span>
            </div>
          )}
          {order.wallet_applied && order.wallet_applied.amount_minor > 0 && (
            <div className="flex justify-between text-forest">
              <span>{t('orderDetail.sections.walletApplied')}</span>
              <span className="tabular-nums">-{formatCurrency(order.wallet_applied.amount_minor / 100)}</span>
            </div>
          )}
          <div className="flex justify-between font-semibold text-sm text-ink pt-2 border-t border-line">
            <span>{t('orderDetail.sections.total')}</span>
            <span className="tabular-nums">{formatCurrency(order.total.amount_minor / 100)}</span>
          </div>
          {order.amount_due && (
            <div className="flex justify-between font-medium text-ink">
              <span>{t('orderDetail.sections.amountDue')}</span>
              <span className="tabular-nums">{formatCurrency(order.amount_due.amount_minor / 100)}</span>
            </div>
          )}
        </div>
      )}

      {hasAddress && (
        <div className="bg-white rounded-card border border-line p-6 space-y-2 text-xs">
          <h2 className="font-heading text-base font-medium text-ink flex items-center gap-2 pb-2 border-b border-line">
            <MapPin className="w-4 h-4 text-forest" />
            <span>{t('orderDetail.sections.deliveryAddress')}</span>
          </h2>
          {recipientName && (
            <p className="font-medium text-ink">
              {recipientName}
              {phone ? ` • ${phone}` : ''}
            </p>
          )}
          {line && <p className="text-muted">{line}</p>}
          {(locality || city || pinCode) && (
            <p className="text-muted">
              {[locality, city, pinCode].filter(Boolean).join(', ')}
            </p>
          )}
          {deliveryNote && (
            <p className="text-[11px] text-muted italic">
              {t('orderDetail.sections.notePrefix', { note: deliveryNote })}
            </p>
          )}
        </div>
      )}

      {hasSlot && (
        <div className="bg-white rounded-card border border-line p-6 space-y-1.5 text-xs">
          <h2 className="font-heading text-base font-medium text-ink flex items-center gap-2 pb-2 border-b border-line">
            <Calendar className="w-4 h-4 text-forest" />
            <span>{t('orderDetail.sections.deliverySlot')}</span>
          </h2>
          {slotLabel && <p className="font-medium text-ink">{slotLabel}</p>}
          {(slotDate || (slotStart && slotEnd)) && (
            <p className="text-muted">
              {[slotDate, slotStart && slotEnd ? `${slotStart}–${slotEnd}` : null]
                .filter(Boolean)
                .join(' • ')}
              {slotTimezone ? ` (${slotTimezone})` : ''}
            </p>
          )}
        </div>
      )}

      {statusEvents.length > 0 && (
        <div className="bg-white rounded-card border border-line p-6 space-y-3 text-xs">
          <h2 className="font-heading text-base font-medium text-ink flex items-center gap-2 pb-2 border-b border-line">
            <Clock className="w-4 h-4 text-forest" />
            <span>{t('orderDetail.sections.statusTimeline')}</span>
          </h2>
          <ol className="space-y-2.5">
            {statusEvents.map((ev) => (
              <li key={ev.id} className="flex items-start justify-between gap-4">
                <div>
                  <p className="font-mono font-medium text-ink">
                    {ev.from_status
                      ? `${translateStatus(ev.from_status, t)} -> ${translateStatus(ev.to_status, t)}`
                      : translateStatus(ev.to_status, t)}
                  </p>
                  {ev.reason && <p className="text-muted mt-0.5">{ev.reason}</p>}
                </div>
                <span className="text-[11px] text-muted shrink-0">
                  {formatDateTime(ev.created_at)}
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
};
