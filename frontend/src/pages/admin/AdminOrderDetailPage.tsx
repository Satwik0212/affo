import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useAppStore } from '../../store/AppStoreContext';
import { adminApi, type AdminDeliveryDispatchMessageResponse } from '../../lib/api/admin';
import { isDemoMode } from '../../lib/api/config';
import type { OrderDetail } from '../../lib/api/orders';
import { OrderDetailSections } from '../../components/orders/OrderDetailSections';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { OrderStatus } from '../../types';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Button } from '../../components/ui/Button';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { Modal } from '../../components/ui/Modal';
import { EmptyState } from '../../components/ui/EmptyState';
import { useToast } from '../../components/ui/Toast';
import {
  AdminStatusPill,
  PRIMARY_GREEN_BTN_CLASS,
} from '../../components/admin/AdminPageUI';
import {
  formatAdminStatusLabel,
  getOrderStatusTone,
} from '../../components/admin/adminPageHelpers';
import { formatCurrency, formatDateTime } from '../../lib/utils';
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Copy,
  ExternalLink,
  QrCode,
  Share2,
} from 'lucide-react';

const ORDER_FLOW: OrderStatus[] = [
  'Pending',
  'Confirmed',
  'Processing',
  'Out for Delivery',
  'Delivered',
];

const API_NEXT_STATUS: Record<string, string | undefined> = {
  pending_payment: 'confirmed',
  confirmed: 'processing',
  processing: 'packed',
  packed: 'out_for_delivery',
  out_for_delivery: 'delivered',
};

export const AdminOrderDetailPage: React.FC = () => {
  const demoMode = isDemoMode();
  const { orderId } = useParams<{ orderId: string }>();
  const navigate = useNavigate();
  const { getOrderById, updateOrderStatus, cancelOrder } = useAppStore();
  const toast = useToast();

  const [apiOrder, setApiOrder] = useState<OrderDetail | null>(null);
  const [apiLoading, setApiLoading] = useState(!demoMode);
  const [apiError, setApiError] = useState<string | null>(null);
  const [apiRetryTick, setApiRetryTick] = useState(0);
  const [apiMutating, setApiMutating] = useState(false);
  const [codActionError, setCodActionError] = useState<string | null>(null);
  const [isRefuseModalOpen, setIsRefuseModalOpen] = useState(false);
  const [refuseReason, setRefuseReason] = useState('');
  const [isUpiRejectModalOpen, setIsUpiRejectModalOpen] = useState(false);
  const [upiRejectReason, setUpiRejectReason] = useState('');
  const [dispatchLoading, setDispatchLoading] = useState(false);
  const [dispatchData, setDispatchData] = useState<AdminDeliveryDispatchMessageResponse | null>(null);

  const [isCancelConfirmOpen, setIsCancelConfirmOpen] = useState(false);
  const [internalNoteInput, setInternalNoteInput] = useState('');

  useEffect(() => {
    if (demoMode || !orderId) return;
    let cancelled = false;
    async function load() {
      setApiLoading(true);
      setApiError(null);
      try {
        const res = await adminApi.getOrderById(orderId!);
        if (!cancelled) setApiOrder(res);
      } catch (err) {
        if (!cancelled) setApiError(err instanceof Error ? err.message : 'Failed to load order');
      } finally {
        if (!cancelled) setApiLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, orderId, apiRetryTick]);

  if (!demoMode) {
    if (apiLoading) return <Skeleton className="h-72 w-full rounded-card" />;
    if (apiError) return <ErrorState message={apiError} onRetry={() => setApiRetryTick((t) => t + 1)} />;
    if (!apiOrder) {
      return <EmptyState title="Order Not Found" description={`No order "${orderId}" found.`} actionLabel="Back" onAction={() => navigate('/admin/orders')} />;
    }
    const nextStatus = API_NEXT_STATUS[apiOrder.status];
    const isCodOrder =
      apiOrder.payment_method === 'cod' || apiOrder.payment_status === 'cod_pending';
    const isUpiQrOrder = apiOrder.payment_method === 'upi_qr';
    const canShowCodActions =
      isCodOrder &&
      apiOrder.payment_status !== 'captured' &&
      apiOrder.payment_status !== 'failed' &&
      apiOrder.status !== 'cancelled' &&
      apiOrder.status !== 'failed';
    const canShowUpiActions =
      isUpiQrOrder &&
      apiOrder.status === 'pending_payment' &&
      apiOrder.payment_status !== 'captured';
    const canShareDispatch =
      apiOrder.status !== 'cancelled' && apiOrder.status !== 'failed';
    const codBlocksDelivered =
      isCodOrder && nextStatus === 'delivered' && apiOrder.payment_status !== 'captured';
    const upiBlocksConfirm =
      isUpiQrOrder && nextStatus === 'confirmed' && apiOrder.payment_status !== 'captured';
    const createPaymentKey = (prefix: string) =>
      typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
        ? crypto.randomUUID()
        : `${prefix}-${apiOrder.id}-${Date.now()}`;

    return (
      <div className="space-y-6 pb-16 max-w-4xl">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <h1 className="font-mono text-2xl sm:text-3xl font-semibold text-ink">
              {apiOrder.number}
            </h1>
            <div className="flex flex-wrap items-center gap-2">
              <AdminStatusPill
                label={formatAdminStatusLabel(apiOrder.status)}
                tone={getOrderStatusTone(apiOrder.status)}
              />
              <AdminStatusPill
                label={formatAdminStatusLabel(apiOrder.payment_status)}
                tone={getOrderStatusTone(apiOrder.payment_status)}
              />
              {apiOrder.payment_method ? (
                <AdminStatusPill
                  label={
                    apiOrder.payment_method === 'upi_qr'
                      ? formatAdminStatusLabel(apiOrder.payment_method)
                      : apiOrder.payment_method.toUpperCase()
                  }
                  tone="neutral"
                />
              ) : null}
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            {nextStatus && (
              <button
                type="button"
                className={PRIMARY_GREEN_BTN_CLASS}
                disabled={codBlocksDelivered || upiBlocksConfirm || apiMutating}
                onClick={async () => {
                  setApiMutating(true);
                  setCodActionError(null);
                  try {
                    const updated = await adminApi.updateOrderStatus(apiOrder.id, { status: nextStatus });
                    setApiOrder(updated);
                    toast.success(`Order updated to ${updated.status}`);
                  } catch (err) {
                    const msg = err instanceof Error ? err.message : 'Failed';
                    setCodActionError(msg);
                    toast.error('Update failed', msg);
                  } finally {
                    setApiMutating(false);
                  }
                }}
              >
                Advance to {nextStatus}
              </button>
            )}
            {canShowUpiActions && (
              <>
                <Button
                  variant="primary"
                  size="sm"
                  isLoading={apiMutating}
                  onClick={async () => {
                    setApiMutating(true);
                    setCodActionError(null);
                    try {
                      const updated = await adminApi.confirmUpiPayment(
                        apiOrder.id,
                        undefined,
                        createPaymentKey('upi-confirm')
                      );
                      setApiOrder(updated);
                      toast.success('UPI payment confirmed');
                    } catch (err) {
                      const msg = err instanceof Error ? err.message : 'Confirmation failed';
                      setCodActionError(msg);
                      toast.error('Confirmation failed', msg);
                    } finally {
                      setApiMutating(false);
                    }
                  }}
                >
                  Confirm UPI Payment
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="text-red hover:bg-red/5 hover:border-red"
                  disabled={apiMutating}
                  onClick={() => {
                    setCodActionError(null);
                    setIsUpiRejectModalOpen(true);
                  }}
                >
                  Reject / Cancel Order
                </Button>
              </>
            )}
            {canShowCodActions && (
              <>
                <Button
                  variant="outline"
                  size="sm"
                  isLoading={apiMutating}
                  onClick={async () => {
                    setApiMutating(true);
                    setCodActionError(null);
                    try {
                      const updated = await adminApi.captureCodPayment(
                        apiOrder.id,
                        undefined,
                        createPaymentKey('cod-capture')
                      );
                      setApiOrder(updated);
                      toast.success('COD payment captured');
                    } catch (err) {
                      const msg = err instanceof Error ? err.message : 'Failed';
                      setCodActionError(msg);
                      toast.error('Capture failed', msg);
                    } finally {
                      setApiMutating(false);
                    }
                  }}
                >
                  Capture COD
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={apiMutating}
                  onClick={() => {
                    setCodActionError(null);
                    setIsRefuseModalOpen(true);
                  }}
                >
                  Refuse COD
                </Button>
              </>
            )}
            {canShareDispatch && (
              <Button
                variant="outline"
                size="sm"
                isLoading={dispatchLoading}
                icon={<Share2 className="w-3.5 h-3.5" />}
                onClick={async () => {
                  setDispatchLoading(true);
                  setCodActionError(null);
                  try {
                    const res = await adminApi.generateDispatchMessage(apiOrder.id);
                    setDispatchData(res);
                    toast.success('Dispatch summary ready');
                  } catch (err) {
                    const msg =
                      err instanceof Error ? err.message : 'Unable to generate WhatsApp dispatch';
                    setCodActionError(msg);
                    toast.error('Dispatch failed', msg);
                  } finally {
                    setDispatchLoading(false);
                  }
                }}
              >
                Share WhatsApp Dispatch
              </Button>
            )}
          </div>
        </div>

        {codBlocksDelivered && (
          <div
            role="status"
            className="bg-amber-50 border border-amber-200 rounded-[8px] px-4 py-2.5 text-xs text-amber-900 flex items-center gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>Capture COD payment before marking this order delivered.</span>
          </div>
        )}

        {upiBlocksConfirm && (
          <div
            role="status"
            className="bg-amber-50 border border-amber-200 rounded-[8px] px-4 py-2.5 text-xs text-amber-900 flex items-center gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>Verify customer proof and use Confirm UPI Payment to confirm this order.</span>
          </div>
        )}

        {isUpiQrOrder && (
          <section
            aria-label="UPI Payment Proof"
            className="bg-white rounded-card border border-line p-6 space-y-4 text-xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-line">
              <div className="flex items-center gap-2">
                <QrCode className="w-4 h-4 text-forest" />
                <h2 className="font-heading text-base font-medium text-ink">
                  UPI Payment Proof
                </h2>
              </div>
              <AdminStatusPill
                label={apiOrder.proof_submitted_at ? 'Proof Submitted' : 'Proof Pending'}
                tone={apiOrder.proof_submitted_at ? 'green' : 'amber'}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <span className="text-muted block">Proof Submitted At</span>
                <span className="font-medium text-ink">
                  {apiOrder.proof_submitted_at
                    ? formatDateTime(apiOrder.proof_submitted_at)
                    : 'Proof not submitted yet'}
                </span>
              </div>
              {apiOrder.reservation_expires_at && (
                <div>
                  <span className="text-muted block">Reservation Hold Expires At</span>
                  <span className="font-medium text-ink">
                    {formatDateTime(apiOrder.reservation_expires_at)}
                  </span>
                </div>
              )}
              {apiOrder.upi_utr && (
                <div>
                  <span className="text-muted block">12-Digit UTR Number</span>
                  <span className="font-mono font-semibold text-ink">{apiOrder.upi_utr}</span>
                </div>
              )}
            </div>

            {apiOrder.upi_screenshot_url && (
              <div className="space-y-2 pt-2 border-t border-line">
                <span className="text-muted block">Payment Screenshot</span>
                <div className="flex flex-wrap items-start gap-4">
                  <a
                    href={apiOrder.upi_screenshot_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block rounded-lg border border-line overflow-hidden bg-cream hover:border-forest transition-colors"
                  >
                    <img
                      src={apiOrder.upi_screenshot_url}
                      alt="Customer UPI payment screenshot"
                      className="w-40 h-40 object-contain"
                    />
                  </a>
                  <a
                    href={apiOrder.upi_screenshot_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 text-forest font-semibold hover:underline"
                  >
                    <span>View full-size screenshot</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              </div>
            )}
          </section>
        )}

        {codActionError && (
          <div
            role="alert"
            className="bg-red-50 border border-red-200 rounded-[8px] px-4 py-2.5 text-xs text-red-700 flex items-center gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{codActionError}</span>
          </div>
        )}

        {dispatchData && (
          <div className="bg-white rounded-card border border-forest/30 p-5 space-y-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-heading text-base font-medium text-ink">
                  WhatsApp Dispatch Summary ({dispatchData.order_number})
                </h3>
                <p className="text-[11px] text-muted">
                  Generated from persisted order and address snapshot.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  icon={<Copy className="w-3.5 h-3.5" />}
                  onClick={async () => {
                    try {
                      await navigator.clipboard?.writeText(dispatchData.message_text);
                      toast.success('Copied dispatch message');
                    } catch {
                      toast.error('Copy failed');
                    }
                  }}
                >
                  Copy Message
                </Button>
                <a
                  href={dispatchData.whatsapp_share_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-forest text-white text-xs font-medium hover:opacity-95"
                >
                  <span>Open WhatsApp</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            </div>
            <pre className="whitespace-pre-wrap rounded-[8px] bg-cream/60 border border-line p-3 text-xs text-ink font-sans">
              {dispatchData.message_text}
            </pre>
          </div>
        )}

        <div className="bg-white rounded-card border border-line p-6 divide-y divide-line text-xs">
          {apiOrder.items.map((it) => (
            <div key={it.variant_id} className="py-2 flex justify-between">
              <span>{it.name} x {it.quantity}</span>
              <span className="font-semibold tabular-nums">{formatCurrency(it.line_total.amount_minor / 100)}</span>
            </div>
          ))}
        </div>
        <OrderDetailSections order={apiOrder} />

        <Modal
          isOpen={isRefuseModalOpen}
          onClose={() => {
            if (!apiMutating) setIsRefuseModalOpen(false);
          }}
          title="Refuse COD Payment"
        >
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setApiMutating(true);
              setCodActionError(null);
              try {
                const updated = await adminApi.refuseCodPayment(
                  apiOrder.id,
                  refuseReason.trim() ? { reason: refuseReason.trim() } : undefined,
                  createPaymentKey('cod-refusal')
                );
                setApiOrder(updated);
                setIsRefuseModalOpen(false);
                setRefuseReason('');
                toast.success('COD refusal recorded');
              } catch (err) {
                const msg = err instanceof Error ? err.message : 'Refusal failed';
                setCodActionError(msg);
                toast.error('Refusal failed', msg);
              } finally {
                setApiMutating(false);
              }
            }}
            className="space-y-4 text-xs"
          >
            <p className="text-muted">
              Recording COD refusal for order <span className="font-mono text-ink">{apiOrder.number}</span> will release reserved inventory and mark the order failed.
            </p>
            <div>
              <label htmlFor="cod-refusal-reason" className="block text-[11px] font-medium text-ink mb-1">
                Refusal reason (optional)
              </label>
              <input
                id="cod-refusal-reason"
                type="text"
                value={refuseReason}
                onChange={(e) => setRefuseReason(e.target.value)}
                placeholder="Customer refused COD at doorstep"
                className="w-full px-3 py-1.5 rounded-[8px] border border-line text-xs text-ink"
              />
            </div>
            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={apiMutating}
                onClick={() => setIsRefuseModalOpen(false)}
              >
                Cancel
              </Button>
              <Button type="submit" variant="primary-red" size="sm" isLoading={apiMutating}>
                Confirm COD Refusal
              </Button>
            </div>
          </form>
        </Modal>

        <Modal
          isOpen={isUpiRejectModalOpen}
          onClose={() => {
            if (!apiMutating) setIsUpiRejectModalOpen(false);
          }}
          title="Reject UPI Payment & Cancel Order"
        >
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setApiMutating(true);
              setCodActionError(null);
              try {
                const updated = await adminApi.rejectUpiPayment(
                  apiOrder.id,
                  upiRejectReason.trim() ? { reason: upiRejectReason.trim() } : undefined,
                  createPaymentKey('upi-reject')
                );
                setApiOrder(updated);
                setIsUpiRejectModalOpen(false);
                setUpiRejectReason('');
                toast.success('UPI payment rejected & order cancelled');
              } catch (err) {
                const msg = err instanceof Error ? err.message : 'Rejection failed';
                setCodActionError(msg);
                toast.error('Rejection failed', msg);
              } finally {
                setApiMutating(false);
              }
            }}
            className="space-y-4 text-xs"
          >
            <p className="text-muted">
              Rejecting UPI payment for order{' '}
              <span className="font-mono text-ink">{apiOrder.number}</span> will cancel the order and release reserved inventory and delivery slot capacity.
            </p>
            <div>
              <label htmlFor="upi-reject-reason" className="block text-[11px] font-medium text-ink mb-1">
                Rejection reason (optional)
              </label>
              <input
                id="upi-reject-reason"
                type="text"
                value={upiRejectReason}
                onChange={(e) => setUpiRejectReason(e.target.value)}
                placeholder="UTR not found / payment not received"
                className="w-full px-3 py-1.5 rounded-[8px] border border-line text-xs text-ink"
              />
            </div>
            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={apiMutating}
                onClick={() => setIsUpiRejectModalOpen(false)}
              >
                Cancel
              </Button>
              <Button type="submit" variant="primary-red" size="sm" isLoading={apiMutating}>
                Confirm Rejection &amp; Cancel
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
      <div className="py-12 text-center">
        <EmptyState
          title="Order Not Found"
          description={`No recorded order found with reference "${orderId}".`}
          actionLabel="Return to Orders Queue"
          onAction={() => navigate('/admin/orders')}
        />
      </div>
    );
  }

  const currentFlowIdx = ORDER_FLOW.indexOf(order.orderStatus);
  const isCancelled = order.orderStatus === 'Cancelled';
  const isDelivered = order.orderStatus === 'Delivered';

  const handleAdvanceStatus = (nextStatus: OrderStatus) => {
    updateOrderStatus(order.id, nextStatus, internalNoteInput || order.internalNote);
    toast.success(
      `Status Advanced to "${nextStatus}"`,
      `Customer tracking at /orders/${order.id} is now updated immediately.`
    );
  };

  const handleSaveInternalNote = () => {
    updateOrderStatus(order.id, order.orderStatus, internalNoteInput);
    toast.success('Internal Note Saved');
  };

  const handleConfirmCancel = () => {
    cancelOrder(order.id, 'Cancelled by store owner from admin portal');
    setIsCancelConfirmOpen(false);
    toast.info('Order Cancelled', 'Produce items restocked to inventory.');
  };

  return (
    <div className="space-y-6 pb-20 max-w-6xl mx-auto">
      {/* Header */}
      <div>
        <button
          onClick={() => navigate('/admin/orders')}
          className="text-xs font-mono text-muted hover:text-forest flex items-center gap-1 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Orders
        </button>
      </div>

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-line">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="font-heading text-2xl font-normal text-ink font-mono">
              {order.id}
            </h2>
            <StatusBadge status={order.orderStatus} size="sm" />
          </div>
          <p className="text-xs text-muted font-mono mt-0.5">
            Placed {formatDateTime(order.createdAt)} • Slot: {order.deliverySlot || 'Morning 6–9 AM'}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Link
            to={`/orders/${order.id}`}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-white border border-line text-xs font-mono text-ink hover:bg-cream transition-colors"
            title="Inspect how customer sees this order"
          >
            <span>Customer View</span>
            <ExternalLink className="w-3 h-3 text-muted" />
          </Link>

          {!isCancelled && !isDelivered && (
            <Button
              variant="outline"
              size="sm"
              className="text-red hover:bg-red/5 hover:border-red"
              onClick={() => setIsCancelConfirmOpen(true)}
            >
              Cancel Order
            </Button>
          )}
        </div>
      </div>

      {/* Fulfillment Stage Control */}
      <div className="bg-white rounded-card border border-line p-5 space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-line">
          <h3 className="font-heading text-base font-normal text-ink">
            Fulfillment Stage
          </h3>
          <span className="text-[11px] font-mono text-muted">
            Click any step to update live state
          </span>
        </div>

        {isCancelled ? (
          <div className="p-3.5 bg-red/5 rounded-[8px] border border-red/20 text-xs text-red font-mono">
            Order Status: Cancelled. Produce quantities have been returned to stock.
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-2">
            {ORDER_FLOW.map((statusStep, idx) => {
              const isCompleted = currentFlowIdx >= idx;
              const isCurrent = currentFlowIdx === idx;

              return (
                <button
                  key={statusStep}
                  onClick={() => handleAdvanceStatus(statusStep)}
                  className={`px-3.5 py-2 rounded-[8px] text-xs font-medium transition-colors flex items-center gap-2 ${
                    isCurrent
                      ? 'bg-forest text-white'
                      : isCompleted
                      ? 'bg-cream text-forest border border-line'
                      : 'bg-white text-muted hover:text-ink border border-line/60'
                  }`}
                >
                  {isCompleted ? <CheckCircle2 className="w-3.5 h-3.5" /> : <span className="font-mono">{idx + 1}</span>}
                  <span>{statusStep}</span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Grid: Items + Customer Info */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Items in Order */}
        <div className="lg:col-span-8 bg-white rounded-card border border-line p-6 space-y-4">
          <h3 className="font-heading text-base font-normal text-ink pb-2 border-b border-line">
            Harvest Items ({order.items.length})
          </h3>

          <div className="divide-y divide-line">
            {order.items.map((it, idx) => (
              <div key={idx} className="py-3 flex items-center justify-between gap-4 text-xs">
                <div className="flex items-center gap-3">
                  <img
                    src={it.image}
                    alt={it.name}
                    className="w-10 h-10 rounded-[6px] object-cover bg-cream border border-line"
                  />
                  <div>
                    <h5 className="font-medium text-ink">{it.name}</h5>
                    <p className="text-[11px] text-muted font-mono">{it.productId}</p>
                    <p className="text-muted font-mono text-[11px]">
                      {it.unitLabel} • {it.quantity} × {formatCurrency(it.price)}
                    </p>
                  </div>
                </div>

                <div className="text-right">
                  <span className="font-mono font-medium text-ink">
                    {formatCurrency(it.price * it.quantity)}
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Pricing Totals */}
          <div className="pt-4 border-t border-line space-y-1.5 text-xs text-muted max-w-xs ml-auto font-mono">
            <div className="flex justify-between">
              <span>Subtotal:</span>
              <span className="text-ink">{formatCurrency(order.subtotal)}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery:</span>
              <span>{order.deliveryCharge === 0 ? 'FREE' : formatCurrency(order.deliveryCharge)}</span>
            </div>
            {order.discount > 0 && (
              <div className="flex justify-between text-forest">
                <span>Discount:</span>
                <span>-{formatCurrency(order.discount)}</span>
              </div>
            )}
            <div className="flex justify-between text-sm font-bold text-ink pt-2 border-t border-line">
              <span>Total:</span>
              <span>{formatCurrency(order.total)}</span>
            </div>
            <div className="text-[11px] text-muted pt-1">
              Method: {order.paymentMethod.toUpperCase()} ({order.paymentStatus})
            </div>
          </div>
        </div>

        {/* Right: Customer & Notes */}
        <div className="lg:col-span-4 space-y-6">
          {/* Customer & Address */}
          <div className="bg-white rounded-card border border-line p-5 space-y-3 text-xs">
            <h4 className="font-heading text-sm font-normal text-ink pb-2 border-b border-line">
              Customer &amp; Destination
            </h4>

            <div className="space-y-0.5">
              <p className="font-semibold text-ink">{order.customerName}</p>
              <p className="font-mono text-muted text-[11px]">Ph: {order.customerMobile}</p>
            </div>

            <div className="pt-2 border-t border-line space-y-1 text-muted">
              <span className="text-[11px] font-mono uppercase tracking-wider text-muted block mb-1">
                Delivery Address:
              </span>
              <p className="text-ink">{order.deliveryAddress.line}</p>
              <p>
                {order.deliveryAddress.locality}, {order.deliveryAddress.city} – {order.deliveryAddress.pinCode}
              </p>
              {order.deliveryAddress.deliveryNote && (
                <p className="text-[11px] text-muted italic pt-1">
                  Note: {order.deliveryAddress.deliveryNote}
                </p>
              )}
            </div>
          </div>

          {/* Internal Dispatch Note */}
          <div className="bg-white rounded-card border border-line p-5 space-y-3 text-xs">
            <h4 className="font-heading text-sm font-normal text-ink">
              Internal Dispatch Notes
            </h4>
            {order.internalNote && (
              <div className="p-3 bg-cream/40 rounded-[8px] border border-line text-[11px] text-muted italic">
                Current: &quot;{order.internalNote}&quot;
              </div>
            )}
            <textarea
              rows={2}
              value={internalNoteInput}
              onChange={(e) => setInternalNoteInput(e.target.value)}
              placeholder="Driver name, crate ID, delivery verification..."
              className="w-full bg-cream/40 border border-line rounded-[10px] p-2.5 text-xs text-ink focus:outline-none focus:border-forest"
            />
            <Button
              variant="outline"
              size="sm"
              fullWidth
              onClick={handleSaveInternalNote}
            >
              Save Internal Note
            </Button>
          </div>
        </div>
      </div>

      {/* Cancel Dialog */}
      <ConfirmDialog
        isOpen={isCancelConfirmOpen}
        onClose={() => setIsCancelConfirmOpen(false)}
        onConfirm={handleConfirmCancel}
        title="Cancel This Order?"
        description="Cancelling will immediately return all reserved produce items to inventory and update customer tracking."
        confirmText="Cancel Order"
        isDestructive={true}
      />
    </div>
  );
};
