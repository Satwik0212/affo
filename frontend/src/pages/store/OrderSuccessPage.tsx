import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import i18n from '../../i18n';
import { translateApiError, translateStatus } from '../../i18n/formatters';
import confetti from 'canvas-confetti';
import { useAppStore } from '../../store/AppStoreContext';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi, type OrderDetail } from '../../lib/api/orders';
import { OrderDetailSections } from '../../components/orders/OrderDetailSections';
import { UpiPaymentProofPanel } from '../../components/orders/UpiPaymentProofPanel';
import { Button } from '../../components/ui/Button';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { formatCurrency, formatDateTime } from '../../lib/utils';
import {
  Check,
  Clock,
  MapPin,
  CreditCard,
} from 'lucide-react';

export const OrderSuccessPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const { orderId } = useParams<{ orderId: string }>();
  const navigate = useNavigate();
  const { getOrderById } = useAppStore();

  const [apiOrder, setApiOrder] = useState<OrderDetail | null>(null);
  const [loading, setLoading] = useState(!demoMode);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);

  const order = demoMode ? getOrderById(orderId || '') : undefined;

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

  useEffect(() => {
    if ((demoMode && order) || (!demoMode && apiOrder)) {
      // Light, restrained celebration per Section 6
      confetti({
        particleCount: 35,
        spread: 60,
        origin: { y: 0.6 },
        colors: ['#14612A', '#4FA52A', '#A6CE39'],
      });
    }
  }, [demoMode, order, apiOrder]);

  if (!demoMode) {
    if (loading) {
      return (
        <div className="max-w-2xl mx-auto px-4 py-16">
          <Skeleton className="h-72 w-full rounded-card" />
        </div>
      );
    }
    if (error) {
      return (
        <div className="max-w-2xl mx-auto px-4 py-16">
          <ErrorState
            message={error === '__FAILED_TO_LOAD__' ? t('orderSuccess.failedToLoad') : error}
            onRetry={() => setRetryTick((t) => t + 1)}
          />
        </div>
      );
    }
    if (notFound || !apiOrder) {
      return (
        <div className="max-w-[1280px] mx-auto px-4 py-20 text-center">
          <EmptyState
            title={t('orderSuccess.notFoundTitle')}
            description={t('orderSuccess.notFoundDesc', { id: orderId ?? '' })}
            actionLabel={t('orderSuccess.viewAllOrders')}
            onAction={() => navigate('/orders')}
          />
        </div>
      );
    }
    return (
      <div className="max-w-2xl mx-auto px-4 sm:px-6 py-16 space-y-8 pb-24">
        <div className="text-center space-y-3">
          <div className="w-12 h-12 rounded-[10px] bg-forest text-white mx-auto flex items-center justify-center">
            <Check className="w-6 h-6 stroke-[2]" />
          </div>
          <h1 className="font-heading text-3xl font-medium text-ink">
            {t('orderSuccess.heading')}
          </h1>
          <p className="text-sm text-muted max-w-sm mx-auto">
            {i18n.language === 'hi' ? (
              <>
                ऑर्डर <span className="font-mono font-semibold text-ink">{apiOrder.number}</span> की स्थिति{' '}
                <span className="font-semibold text-ink">{translateStatus(apiOrder.status, t)}</span> है।
              </>
            ) : (
              <>
                Order <span className="font-mono font-semibold text-ink">{apiOrder.number}</span> is{' '}
                <span className="font-semibold text-ink">{translateStatus(apiOrder.status, t)}</span>.
              </>
            )}
          </p>
        </div>

        <div className="bg-white rounded-card border border-line p-6 sm:p-8 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs border-b border-line pb-3">
            <div>
              <span className="text-muted">{t('orderSuccess.paymentStatus')} </span>
              <span className="font-mono font-semibold text-ink">
                {translateStatus(apiOrder.payment_status, t)}
              </span>
            </div>
            {apiOrder.payment_method && (
              <div>
                <span className="text-muted">{t('orderSuccess.method')} </span>
                <span className="font-mono font-semibold text-ink uppercase">
                  {apiOrder.payment_method === 'cod'
                    ? t('orderSuccess.codLabel')
                    : t(`paymentMethods.${apiOrder.payment_method}`, { defaultValue: apiOrder.payment_method })}
                </span>
              </div>
            )}
          </div>
          <div className="divide-y divide-line text-xs">
            {apiOrder.items.map((item) => (
              <div key={item.variant_id} className="py-2 flex justify-between gap-4">
                <div>
                  <p className="font-medium text-ink">
                    {item.name}
                    {item.unit ? ` (${item.unit})` : ''} x {item.quantity}
                  </p>
                  {item.sku && (
                    <p className="text-[11px] text-muted font-mono">
                      {t('orderSuccess.skuPrefix', { sku: item.sku })}
                    </p>
                  )}
                </div>
                <span className="font-medium tabular-nums shrink-0">
                  {formatCurrency(item.line_total.amount_minor / 100)}
                </span>
              </div>
            ))}
          </div>
          <div className="flex justify-between text-sm font-semibold text-ink pt-3 border-t border-line">
            <span>{t('orderSuccess.total')}</span>
            <span className="tabular-nums">{formatCurrency(apiOrder.total.amount_minor / 100)}</span>
          </div>
          <div className="pt-2 flex gap-3">
            <Button variant="primary" size="md" fullWidth onClick={() => navigate(`/orders/${apiOrder.id}`)}>
              {t('orderSuccess.viewOrderDetails')}
            </Button>
            <Button variant="outline" size="md" fullWidth onClick={() => navigate('/shop')}>
              {t('orderSuccess.continueShopping')}
            </Button>
          </div>
        </div>

        {apiOrder.payment_method === 'upi_qr' && (
          <UpiPaymentProofPanel order={apiOrder} onOrderUpdated={setApiOrder} />
        )}

        <OrderDetailSections order={apiOrder} />
      </div>
    );
  }

  if (!order) {
    return (
      <div className="max-w-[1280px] mx-auto px-4 py-20 text-center">
        <EmptyState
          title={t('orderSuccess.notFoundTitle')}
          description={t('orderSuccess.notFoundDesc', { id: orderId ?? '' })}
          actionLabel={t('orderSuccess.viewAllOrders')}
          onAction={() => navigate('/orders')}
        />
      </div>
    );
  }

  const paymentMethodLabel =
    order.paymentMethod === 'upi'
      ? t('paymentMethods.upi')
      : order.paymentMethod === 'card_netbanking'
      ? t('paymentMethods.card_netbanking')
      : order.paymentMethod === 'wallet'
      ? t('paymentMethods.wallet')
      : t('paymentMethods.cod');

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-16 space-y-8 pb-24">
      {/* Calm, Minimal Header per Section 6 */}
      <div className="text-center space-y-3">
        <div className="w-12 h-12 rounded-[10px] bg-forest text-white mx-auto flex items-center justify-center">
          <Check className="w-6 h-6 stroke-[2]" />
        </div>
        <h1 className="font-heading text-3xl font-medium text-ink">
          {t('orderSuccess.heading')}
        </h1>
        <p className="text-sm text-muted max-w-sm mx-auto">
          {t('orderSuccess.demoSummary')}
        </p>
      </div>

      {/* Order Info Card */}
      <div className="bg-white rounded-card border border-line p-6 sm:p-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-line gap-2">
          <div>
            <span className="text-xs text-muted block">{t('orderSuccess.orderId')}</span>
            <div className="font-mono text-base font-semibold text-ink mt-0.5">
              {order.id}
            </div>
          </div>
          <div className="text-left sm:text-right">
            <span className="text-xs text-muted block">{t('orderSuccess.placedOn')}</span>
            <div className="text-xs font-medium text-ink mt-0.5">
              {formatDateTime(order.createdAt)}
            </div>
          </div>
        </div>

        {/* 3 Detail Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3 bg-cream rounded-[8px] border border-line space-y-1">
            <div className="flex items-center gap-1.5 text-muted font-medium">
              <Clock className="w-3.5 h-3.5 text-forest" />
              <span>{t('orderSuccess.deliverySlot')}</span>
            </div>
            <div className="font-semibold text-ink">
              {order.deliverySlot || t('orderSuccess.defaultSlot')}
            </div>
          </div>

          <div className="p-3 bg-cream rounded-[8px] border border-line space-y-1">
            <div className="flex items-center gap-1.5 text-muted font-medium">
              <MapPin className="w-3.5 h-3.5 text-forest" />
              <span>{t('orderSuccess.deliveryAddress')}</span>
            </div>
            <div className="font-semibold text-ink truncate">
              {order.deliveryAddress.locality}, {order.deliveryAddress.city}
            </div>
          </div>

          <div className="p-3 bg-cream rounded-[8px] border border-line space-y-1">
            <div className="flex items-center gap-1.5 text-muted font-medium">
              <CreditCard className="w-3.5 h-3.5 text-forest" />
              <span>{t('orderSuccess.payment')}</span>
            </div>
            <div className="font-semibold text-ink truncate">
              {paymentMethodLabel}
            </div>
          </div>
        </div>

        {/* Items List Summary */}
        <div className="pt-2 border-t border-line space-y-2">
          <span className="text-xs font-semibold text-muted uppercase tracking-wider block">
            {t('orderSuccess.itemsOrdered', { count: order.items.length })}
          </span>
          <div className="divide-y divide-line">
            {order.items.map((item, idx) => (
              <div key={idx} className="py-2.5 flex items-center justify-between text-xs">
                <div>
                  <span className="font-medium text-ink">{item.name}</span>
                  <span className="text-muted ml-2">{item.quantity} x {item.unitLabel}</span>
                </div>
                <span className="font-semibold text-ink tabular-nums">
                  {formatCurrency(item.price * item.quantity)}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Price Breakdown */}
        <div className="pt-3 border-t border-line space-y-1.5 text-xs">
          <div className="flex justify-between text-muted">
            <span>{t('orderSuccess.subtotal')}</span>
            <span className="tabular-nums">{formatCurrency(order.subtotal)}</span>
          </div>
          <div className="flex justify-between text-muted">
            <span>{t('orderSuccess.delivery')}</span>
            <span>{order.deliveryCharge === 0 ? t('orderSuccess.free') : formatCurrency(order.deliveryCharge)}</span>
          </div>
          {order.discount > 0 && (
            <div className="flex justify-between text-forest font-medium">
              <span>{t('orderSuccess.discount')}</span>
              <span className="tabular-nums">-{formatCurrency(order.discount)}</span>
            </div>
          )}
          <div className="pt-2 border-t border-line flex justify-between items-baseline font-semibold text-ink">
            <span className="text-sm">{t('orderSuccess.total')}</span>
            <span className="text-base tabular-nums">{formatCurrency(order.total)}</span>
          </div>
        </div>

        {/* Two Buttons per Section 6 */}
        <div className="pt-4 border-t border-line flex flex-col sm:flex-row items-center gap-3">
          <Button
            variant="primary"
            size="md"
            fullWidth
            onClick={() => navigate(`/orders/${order.id}`)}
          >
            {t('orderSuccess.trackOrder')}
          </Button>
          <Button
            variant="outline"
            size="md"
            fullWidth
            onClick={() => navigate('/shop')}
          >
            {t('orderSuccess.continueShopping')}
          </Button>
        </div>
      </div>
    </div>
  );
};
export default OrderSuccessPage;
