import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import i18n from '../../i18n';
import { translateApiError, translateStatus } from '../../i18n/formatters';
import { useAppStore } from '../../store/AppStoreContext';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi, type OrderDetail } from '../../lib/api/orders';
import { OrderDetailSections } from '../../components/orders/OrderDetailSections';
import { UpiPaymentProofPanel } from '../../components/orders/UpiPaymentProofPanel';
import { formatCurrency, formatDateTime } from '../../lib/utils';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Button } from '../../components/ui/Button';
import { Drawer } from '../../components/ui/Drawer';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { Modal } from '../../components/ui/Modal';
import { Skeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/Toast';
import { OrderStatus } from '../../types';
import { getApprovedBusinessInfo, businessInfo } from '../../config/business';
import {
  ChevronRight,
  MapPin,
  CreditCard,
  Check,
  FileText,
  RotateCcw,
  HelpCircle,
  XCircle,
  Phone,
  Mail,
} from 'lucide-react';

const ORDER_STEPS: OrderStatus[] = [
  'Pending',
  'Confirmed',
  'Processing',
  'Out for Delivery',
  'Delivered',
];

const API_CANCELLABLE_STATUSES = new Set(['pending_payment', 'confirmed', 'processing']);

export const OrderDetailPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const { orderId } = useParams<{ orderId: string }>();
  const navigate = useNavigate();
  const { getOrderById, cancelOrder, addToCart } = useAppStore();
  const toast = useToast();

  const [apiOrder, setApiOrder] = useState<OrderDetail | null>(null);
  const [loading, setLoading] = useState(!demoMode);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);
  const [cancelling, setCancelling] = useState(false);
  const [downloadingReceipt, setDownloadingReceipt] = useState(false);
  const [cancelReason, setCancelReason] = useState('');
  const [cancelError, setCancelError] = useState<string | null>(null);

  const [isCancelConfirmOpen, setIsCancelConfirmOpen] = useState(false);
  const [isHelpDrawerOpen, setIsHelpDrawerOpen] = useState(false);

  useEffect(() => {
    if (demoMode) return;
    if (!orderId) {
      setNotFound(true);
      setLoading(false);
      return;
    }
    const targetId = orderId;
    let cancelled = false;
    async function load() {
      setLoading(true);
      setNotFound(false);
      setError(null);
      try {
        const res = await ordersApi.getOrderById(targetId);
        if (!cancelled) {
          setApiOrder(res);
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 401) {
            navigate('/login', { replace: true });
            return;
          }
          if (err instanceof ApiClientError && err.status === 404) {
            setNotFound(true);
          } else {
            setError(translateApiError(err, '__FAILED_TO_LOAD__', i18n.t.bind(i18n)));
          }
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, orderId, navigate, retryTick]);

  const handleDownloadReceipt = async () => {
    if (!apiOrder || downloadingReceipt) return;
    setDownloadingReceipt(true);
    try {
      const { blob, filename } = await ordersApi.downloadOrderReceipt(apiOrder.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename || `receipt-${apiOrder.number}.html`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      toast.success(t('orderDetail.receiptDownloaded'), filename);
    } catch (err) {
      toast.error(
        t('orderDetail.receiptFailedTitle'),
        translateApiError(err, t('orderDetail.receiptFailedDesc'), t)
      );
    } finally {
      setDownloadingReceipt(false);
    }
  };

  const handleApiCancel = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!apiOrder || cancelling) return;
    setCancelling(true);
    setCancelError(null);
    try {
      const updated = await ordersApi.cancelOrder(
        apiOrder.id,
        cancelReason.trim() ? cancelReason.trim() : cancelReason
      );
      setApiOrder(updated);
      setIsCancelConfirmOpen(false);
      setCancelReason('');
      toast.success(
        t('orderDetail.orderCancelledTitle'),
        t('orderDetail.orderCancelledApiDesc', {
          number: updated.number,
          status: translateStatus(updated.status, t),
        })
      );
    } catch (err) {
      const msg = translateApiError(err, t('orderDetail.unableToCancel'), t);
      setCancelError(msg);
      toast.error(t('orderDetail.cancelFailedTitle'), msg);
      if (err instanceof ApiClientError && err.status === 409) {
        try {
          const fresh = await ordersApi.getOrderById(apiOrder.id);
          setApiOrder(fresh);
        } catch {
          // Keep conflict error message visible
        }
      }
    } finally {
      setCancelling(false);
    }
  };

  if (!demoMode) {
    if (loading) {
      return (
        <div className="max-w-4xl mx-auto px-4 py-12">
          <Skeleton className="h-72 w-full rounded-card" />
        </div>
      );
    }
    if (error) {
      return (
        <div className="max-w-4xl mx-auto px-4 py-12">
          <ErrorState
            message={error === '__FAILED_TO_LOAD__' ? t('orderDetail.failedToLoad') : error}
            onRetry={() => setRetryTick((t) => t + 1)}
          />
        </div>
      );
    }
    if (notFound || !apiOrder) {
      return (
        <div className="max-w-[1280px] mx-auto px-4 py-20 text-center">
          <EmptyState
            title={t('orderDetail.notFoundTitle')}
            description={t('orderDetail.notFoundDesc', { id: orderId ?? '' })}
            actionLabel={t('orderDetail.viewAllOrders')}
            onAction={() => navigate('/orders')}
          />
        </div>
      );
    }
    const apiCanCancel = API_CANCELLABLE_STATUSES.has(apiOrder.status);
    const cancelledEventReason = (apiOrder.status_events ?? []).find(
      (ev) => ev.to_status === 'cancelled' && Boolean(ev.reason)
    )?.reason;
    const cancellationReason = apiOrder.cancellation_reason ?? cancelledEventReason ?? null;
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6 pb-20">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="font-heading text-3xl font-medium text-ink font-mono">{apiOrder.number}</h1>
            <p className="text-xs text-muted mt-1">{formatDateTime(apiOrder.created_at)}</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs font-mono px-2.5 py-1 rounded bg-cream border border-line text-ink">
              {translateStatus(apiOrder.status, t)}
            </span>
            <span className="text-xs font-mono px-2.5 py-1 rounded bg-mint/40 text-forest">
              {translateStatus(apiOrder.payment_status, t)}
            </span>
            {apiOrder.payment_method && (
              <span className="text-xs font-mono px-2.5 py-1 rounded bg-cream border border-line text-muted uppercase">
                {i18n.language === 'hi'
                  ? t(`paymentMethods.${apiOrder.payment_method}`, { defaultValue: apiOrder.payment_method })
                  : apiOrder.payment_method}
              </span>
            )}
          </div>
        </div>

        <div className="bg-white rounded-card border border-line p-6 space-y-4">
          <h2 className="font-heading text-lg font-medium text-ink">{t('orderDetail.itemsHeading')}</h2>
          <div className="divide-y divide-line text-xs">
            {apiOrder.items.map((item) => (
              <div key={item.variant_id} className="py-3 flex justify-between gap-4">
                <div>
                  <p className="font-medium text-ink">
                    {item.name}
                    {item.unit ? ` (${item.unit})` : ''}
                  </p>
                  <p className="text-muted">
                    {item.quantity} x {formatCurrency(item.unit_price.amount_minor / 100)}
                    {item.sku ? ` • ${t('orderDetail.skuPrefix', { sku: item.sku })}` : ''}
                  </p>
                </div>
                <span className="font-semibold text-ink tabular-nums">
                  {formatCurrency(item.line_total.amount_minor / 100)}
                </span>
              </div>
            ))}
          </div>
          <div className="flex justify-between text-sm font-semibold text-ink pt-3 border-t border-line">
            <span>{t('orderDetail.total')}</span>
            <span className="tabular-nums">{formatCurrency(apiOrder.total.amount_minor / 100)}</span>
          </div>
        </div>

        {apiOrder.status === 'cancelled' && cancellationReason && (
          <div className="bg-red/5 border border-red/20 rounded-card p-4 text-xs text-ink">
            <span className="font-semibold text-red">{t('orderDetail.cancellationReasonLabel')}</span>{' '}
            <span>{cancellationReason}</span>
          </div>
        )}

        {apiOrder.payment_method === 'upi_qr' && (
          <UpiPaymentProofPanel order={apiOrder} onOrderUpdated={setApiOrder} />
        )}

        <OrderDetailSections order={apiOrder} />

        <div className="flex flex-wrap items-center gap-3">
          <Button
            type="button"
            variant="outline"
            size="md"
            isLoading={downloadingReceipt}
            onClick={handleDownloadReceipt}
            icon={<FileText className="w-4 h-4 text-forest" />}
          >
            {t('orderDetail.downloadReceipt')}
          </Button>
          {apiCanCancel && (
            <Button
              variant="outline"
              size="md"
              onClick={() => {
                setCancelError(null);
                setIsCancelConfirmOpen(true);
              }}
              icon={<XCircle className="w-4 h-4 text-red" />}
            >
              {t('orderDetail.cancelOrder')}
            </Button>
          )}
        </div>

        <Modal
          isOpen={isCancelConfirmOpen}
          onClose={() => {
            if (!cancelling) setIsCancelConfirmOpen(false);
          }}
          title={t('orderDetail.cancelModalTitle')}
        >
          <form onSubmit={handleApiCancel} className="space-y-4 text-xs">
            <p className="text-muted">
              {t('orderDetail.cancelModalPrompt', { number: apiOrder.number })}
            </p>
            <div>
              <label htmlFor="cancel-order-reason" className="block text-[11px] font-medium text-ink mb-1">
                {t('orderDetail.cancelReasonField')}
              </label>
              <textarea
                id="cancel-order-reason"
                rows={3}
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                placeholder={t('orderDetail.cancelReasonPlaceholder')}
                className="w-full rounded-[8px] border border-line px-3 py-2 text-xs text-ink focus:outline-none focus:border-forest"
              />
            </div>
            {cancelError && (
              <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-[8px] px-3 py-2">
                {cancelError}
              </p>
            )}
            <div className="flex items-center justify-end gap-2 pt-2">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={cancelling}
                onClick={() => setIsCancelConfirmOpen(false)}
              >
                {t('orderDetail.keepOrder')}
              </Button>
              <Button type="submit" variant="primary-red" size="sm" isLoading={cancelling}>
                {t('orderDetail.confirmCancel')}
              </Button>
            </div>
          </form>
        </Modal>
      </div>
    );
  }

  const order = getOrderById(orderId || '');

  if (!order) {
    return (
      <div className="max-w-[1280px] mx-auto px-4 py-20 text-center">
        <EmptyState
          title={t('orderDetail.notFoundTitle')}
          description={t('orderDetail.notFoundDesc', { id: orderId ?? '' })}
          actionLabel={t('orderDetail.viewAllOrders')}
          onAction={() => navigate('/orders')}
        />
      </div>
    );
  }

  const currentStepIndex = ORDER_STEPS.indexOf(order.orderStatus);
  const isCancelled = order.orderStatus === 'Cancelled';
  const canCancel = order.orderStatus === 'Pending' || order.orderStatus === 'Confirmed';

  const handleReorder = () => {
    order.items.forEach((item) => {
      addToCart(item.productId, item.quantity);
    });
    toast.success(t('orderDetail.reorderedTitle'), t('orderDetail.reorderedDesc'));
    navigate('/cart');
  };

  const handleDownloadInvoice = () => {
    toast.info(t('orderDetail.invoiceGenerated'), t('orderDetail.invoiceDownloaded', { id: order.id }));
  };

  const handleConfirmCancel = () => {
    cancelOrder(order.id, 'Customer cancelled through customer portal');
    setIsCancelConfirmOpen(false);
    toast.success(t('orderDetail.orderCancelledTitle'), t('orderDetail.cancelDemoSuccessDesc'));
  };

  const paymentMethodLabel =
    order.paymentMethod === 'upi'
      ? t('paymentMethods.upi')
      : order.paymentMethod === 'card_netbanking'
      ? t('paymentMethods.card_netbanking')
      : order.paymentMethod === 'wallet'
      ? t('paymentMethods.wallet')
      : t('paymentMethods.cod');

  return (
    <div className="max-w-[1000px] mx-auto px-4 sm:px-6 py-8 space-y-8 pb-20">
      {/* Breadcrumb */}
      <div>
        <nav className="flex items-center gap-1.5 text-xs text-muted mb-2">
          <Link to="/" className="hover:text-forest transition-colors">
            {t('orderDetail.home')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5" />
          <Link to="/orders" className="hover:text-forest transition-colors">
            {t('orderDetail.orders')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5" />
          <span className="font-semibold text-ink font-mono">{order.id}</span>
        </nav>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
                {t('orderDetail.orderHeading', { id: order.id })}
              </h1>
              <StatusBadge status={order.orderStatus} />
            </div>
            <p className="text-xs text-muted mt-1">
              {t('orderDetail.placedOn', { date: formatDateTime(order.createdAt) })}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleDownloadInvoice}
              icon={<FileText className="w-3.5 h-3.5" />}
            >
              {t('orderDetail.invoice')}
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsHelpDrawerOpen(true)}
              icon={<HelpCircle className="w-3.5 h-3.5" />}
            >
              {t('orderDetail.help')}
            </Button>
          </div>
        </div>
      </div>

      {/* Order Tracking: Horizontal Timeline (Desktop) / Vertical (Mobile) per Section 6 */}
      <section className="bg-white rounded-card border border-line p-6 space-y-4">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-muted">
          {t('orderDetail.timelineHeading')}
        </h2>

        {isCancelled ? (
          <div className="p-4 bg-red/10 rounded-[10px] border border-red/20 text-xs text-red">
            <span className="font-semibold block">{t('orderDetail.orderCancelledBannerTitle')}</span>
            <p className="mt-0.5 text-ink/70">
              {t('orderDetail.orderCancelledBannerDesc')}
            </p>
          </div>
        ) : (
          <div>
            {/* Desktop Horizontal Timeline */}
            <div className="hidden sm:flex items-center justify-between relative pt-3 pb-2">
              {/* Connecting Background Line */}
              <div className="absolute top-6 left-6 right-6 h-0.5 bg-line -translate-y-1/2 z-0" />
              {/* Active Progress Line */}
              <div
                className="absolute top-6 left-6 h-0.5 bg-forest -translate-y-1/2 z-0 transition-all duration-500"
                style={{
                  width: `${(Math.max(0, currentStepIndex) / (ORDER_STEPS.length - 1)) * 100}%`,
                }}
              />

              {ORDER_STEPS.map((step, idx) => {
                const isPassed = idx < currentStepIndex;
                const isCurrent = idx === currentStepIndex;

                return (
                  <div key={step} className="relative z-10 flex flex-col items-center text-center">
                    <div
                      className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-semibold transition-colors ${
                        isCurrent
                          ? 'bg-forest text-white ring-4 ring-forest/15'
                          : isPassed
                          ? 'bg-forest text-white'
                          : 'bg-white border-2 border-line text-muted'
                      }`}
                    >
                      {isPassed ? <Check className="w-3 h-3 stroke-[2.5]" /> : idx + 1}
                    </div>
                    <span
                      className={`text-[11px] mt-2 font-medium ${
                        isCurrent ? 'text-forest font-semibold' : isPassed ? 'text-ink' : 'text-muted'
                      }`}
                    >
                      {translateStatus(step, t)}
                    </span>
                  </div>
                );
              })}
            </div>

            {/* Mobile Vertical Timeline */}
            <div className="sm:hidden space-y-4 pt-2">
              {ORDER_STEPS.map((step, idx) => {
                const isPassed = idx < currentStepIndex;
                const isCurrent = idx === currentStepIndex;

                return (
                  <div key={step} className="flex items-center gap-3">
                    <div
                      className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-semibold shrink-0 ${
                        isCurrent
                          ? 'bg-forest text-white ring-2 ring-forest/20'
                          : isPassed
                          ? 'bg-forest text-white'
                          : 'bg-white border border-line text-muted'
                      }`}
                    >
                      {isPassed ? <Check className="w-3 h-3" /> : idx + 1}
                    </div>
                    <span
                      className={`text-xs ${
                        isCurrent ? 'text-forest font-semibold' : isPassed ? 'text-ink' : 'text-muted'
                      }`}
                    >
                      {translateStatus(step, t)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </section>

      {/* Main Order Details: Left Items + Right Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left: Items List */}
        <div className="lg:col-span-8 space-y-6">
          <div className="bg-white rounded-card border border-line p-6 space-y-4">
            <h3 className="font-heading text-base font-medium text-ink pb-3 border-b border-line">
              {t('orderDetail.itemsInHarvest', { count: order.items.length })}
            </h3>

            <div className="divide-y divide-line">
              {order.items.map((item, idx) => (
                <div key={idx} className="py-3 flex items-center justify-between text-xs gap-4">
                  <div className="flex items-center gap-3 min-w-0">
                    <img
                      src={item.image}
                      alt={item.name}
                      className="w-12 h-14 rounded-[6px] object-cover bg-cream border border-line shrink-0"
                    />
                    <div className="min-w-0">
                      <span className="font-semibold text-ink block truncate">{item.name}</span>
                      <p className="text-muted text-[11px] mt-0.5">{item.unitLabel}</p>
                      <p className="text-muted text-[11px]">
                        {item.quantity} x {formatCurrency(item.price)}
                      </p>
                    </div>
                  </div>
                  <span className="font-semibold text-ink tabular-nums shrink-0">
                    {formatCurrency(item.price * item.quantity)}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Delivery & Payment Info */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div className="bg-white rounded-card border border-line p-5 space-y-2">
              <span className="font-semibold uppercase tracking-wider text-muted text-[11px] flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-forest" /> {t('orderDetail.deliveryDestination')}
              </span>
              <p className="font-semibold text-ink">{order.deliveryAddress.name}</p>
              <p className="text-muted leading-relaxed">
                {order.deliveryAddress.line}, {order.deliveryAddress.locality}
                <br />
                {order.deliveryAddress.city} – {order.deliveryAddress.pinCode}
              </p>
              <p className="text-muted text-[11px] pt-1">
                {t('orderDetail.phonePrefix', { phone: order.deliveryAddress.mobile })}
              </p>
            </div>

            <div className="bg-white rounded-card border border-line p-5 space-y-2">
              <span className="font-semibold uppercase tracking-wider text-muted text-[11px] flex items-center gap-1.5">
                <CreditCard className="w-3.5 h-3.5 text-forest" /> {t('orderDetail.paymentDetails')}
              </span>
              <p className="font-semibold text-ink">{paymentMethodLabel}</p>
              <p className="text-muted">
                {t('orderDetail.paymentStatusLabel', { status: translateStatus(order.paymentStatus, t) })}
              </p>
              <p className="text-muted text-[11px] pt-1">
                {t('orderDetail.scheduledSlotLabel', { slot: order.deliverySlot || t('orderDetail.defaultSlot') })}
              </p>
            </div>
          </div>
        </div>

        {/* Right: Summary Card & Actions */}
        <div className="lg:col-span-4 space-y-4 sticky top-24">
          <div className="bg-white rounded-card border border-line p-5 space-y-4">
            <h3 className="font-heading text-base font-medium text-ink pb-2 border-b border-line">
              {t('orderDetail.priceBreakdown')}
            </h3>

            <div className="space-y-2 text-xs">
              <div className="flex justify-between text-muted">
                <span>{t('orderDetail.itemsSubtotal')}</span>
                <span className="tabular-nums font-semibold text-ink">{formatCurrency(order.subtotal)}</span>
              </div>
              <div className="flex justify-between text-muted">
                <span>{t('orderDetail.deliveryCharge')}</span>
                <span>{order.deliveryCharge === 0 ? t('orderDetail.free') : formatCurrency(order.deliveryCharge)}</span>
              </div>
              {order.discount > 0 && (
                <div className="flex justify-between text-forest font-medium">
                  <span>{t('orderDetail.discount')}</span>
                  <span className="tabular-nums">-{formatCurrency(order.discount)}</span>
                </div>
              )}
              <div className="pt-3 border-t border-line flex justify-between items-baseline font-semibold text-ink">
                <span className="text-sm">{t('orderDetail.totalPaid')}</span>
                <span className="text-base tabular-nums">{formatCurrency(order.total)}</span>
              </div>
            </div>

            {/* Actions */}
            <div className="pt-2 border-t border-line space-y-2">
              <Button
                variant="outline"
                size="md"
                fullWidth
                onClick={handleReorder}
                icon={<RotateCcw className="w-4 h-4" />}
              >
                {t('orderDetail.reorderHarvest')}
              </Button>

              {canCancel && (
                <Button
                  variant="danger"
                  size="md"
                  fullWidth
                  onClick={() => setIsCancelConfirmOpen(true)}
                  icon={<XCircle className="w-4 h-4" />}
                >
                  {t('orderDetail.cancelDemoOrder')}
                </Button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Cancel Confirmation Dialog */}
      <ConfirmDialog
        isOpen={isCancelConfirmOpen}
        onClose={() => setIsCancelConfirmOpen(false)}
        onConfirm={handleConfirmCancel}
        title={t('orderDetail.cancelConfirmTitle')}
        description={t('orderDetail.cancelConfirmDesc')}
        confirmText={t('orderDetail.cancelConfirmBtn')}
        cancelText={t('orderDetail.keepOrderBtn')}
        isDestructive={true}
      />

      {/* Help Drawer */}
      <Drawer
        isOpen={isHelpDrawerOpen}
        onClose={() => setIsHelpDrawerOpen(false)}
        title={t('orderDetail.helpDrawerTitle')}
        subtitle={t('orderDetail.helpDrawerSubtitle', { id: order.id })}
      >
        <div className="space-y-4 text-xs text-ink">
          <div className="p-4 bg-cream rounded-[10px] border border-line space-y-2">
            <p className="font-semibold text-ink">{t('orderDetail.helplineHeading')}</p>
            <p className="text-muted leading-relaxed">
              {t('orderDetail.helplineDesc')}
            </p>
            <div className="pt-2 space-y-1.5">
              {(demoMode ? businessInfo : getApprovedBusinessInfo()) ? (
                <>
                  <div className="flex items-center gap-2">
                    <Phone className="w-3.5 h-3.5 text-forest" />
                    <span>{(demoMode ? businessInfo : getApprovedBusinessInfo())!.supportPhone}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Mail className="w-3.5 h-3.5 text-forest" />
                    <span>{(demoMode ? businessInfo : getApprovedBusinessInfo())!.supportEmail}</span>
                  </div>
                </>
              ) : (
                <p className="text-[11px] text-muted">
                  {t('orderDetail.helplineUnconfigured')}
                </p>
              )}
            </div>
          </div>

          <Button
            variant="outline"
            size="md"
            fullWidth
            onClick={() => {
              setIsHelpDrawerOpen(false);
              toast.info(t('orderDetail.supportOpenedTitle'), t('orderDetail.supportOpenedDesc', { id: order.id }));
            }}
          >
            {t('orderDetail.reportIssueBtn')}
          </Button>
        </div>
      </Drawer>
    </div>
  );
};
export default OrderDetailPage;
