import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import i18n from '../../i18n';
import { translateApiError } from '../../i18n/formatters';
import { useAppStore } from '../../store/AppStoreContext';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi, type CartResponse } from '../../lib/api/orders';
import { resolveCartVariantMeta, type CartVariantMeta } from '../../lib/api/cartDisplay';
import { QuantityStepper } from '../../components/ui/QuantityStepper';
import { Button } from '../../components/ui/Button';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { ProductCard } from '../../components/storefront/ProductCard';
import { formatCurrency } from '../../lib/utils';
import { pricingConfig } from '../../config/pricing';
import { useToast } from '../../components/ui/Toast';
import { getProductImageUrl } from '../../lib/images';
import {
  Trash2,
  ArrowRight,
  ChevronRight,
  AlertCircle,
  Tag,
  ChevronDown,
} from 'lucide-react';

export const CartPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const {
    detailedCart,
    cartSubtotal,
    cartDeliveryFee,
    cartDiscount,
    cartTotal,
    appliedCoupon,
    activeProducts,
    updateCartQty,
    removeFromCart,
    clearCart,
    applyCoupon,
    removeCoupon,
  } = useAppStore();
  const toast = useToast();

  const [apiCart, setApiCart] = useState<CartResponse | null>(null);
  const [variantMeta, setVariantMeta] = useState<Record<string, CartVariantMeta>>({});
  const [apiLoading, setApiLoading] = useState(!demoMode);
  const [apiUnauthorized, setApiUnauthorized] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);

  const [isCouponOpen, setIsCouponOpen] = useState(false);
  const [couponInput, setCouponInput] = useState('');
  const [couponError, setCouponError] = useState<string | null>(null);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setApiLoading(true);
      setApiUnauthorized(false);
      setApiError(null);
      try {
        const res = await ordersApi.getCart();
        const missingMetaItems = res.items.filter((item) => !item.product_name);
        const meta =
          missingMetaItems.length > 0 ? await resolveCartVariantMeta(missingMetaItems) : {};
        if (!cancelled) {
          setApiCart(res);
          setVariantMeta(meta);
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 401) {
            setApiUnauthorized(true);
          } else {
            setApiError(translateApiError(err, '__FAILED_TO_LOAD__', i18n.t.bind(i18n)));
          }
        }
      } finally {
        if (!cancelled) {
          setApiLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, retryTick]);

  const handleApiQtyChange = async (variantId: string, newQty: number) => {
    try {
      if (newQty <= 0) {
        await ordersApi.removeCartItem(variantId);
        setApiCart((prev) =>
          prev ? { items: prev.items.filter((i) => i.variant_id !== variantId) } : prev
        );
      } else {
        const updated = await ordersApi.upsertCartItem(variantId, Math.min(99, newQty));
        setApiCart(updated);
      }
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        navigate('/login');
        return;
      }
      toast.error(t('cartPage.updateFailed'), translateApiError(err, t('cartPage.tryAgain'), t));
    }
  };

  if (!demoMode) {
    if (apiLoading) {
      return (
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-8">
          <Skeleton className="h-64 w-full rounded-card" />
        </div>
      );
    }
    if (apiUnauthorized) {
      return (
        <div className="max-w-md mx-auto px-4 py-16 text-center">
          <EmptyState
            title={t('cartPage.signInTitle')}
            description={t('cartPage.signInDesc')}
            actionLabel={t('cartPage.signInBtn')}
            onAction={() => navigate('/login')}
          />
        </div>
      );
    }
    if (apiError) {
      return (
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-12">
          <ErrorState
            message={apiError === '__FAILED_TO_LOAD__' ? t('cartPage.failedToLoad') : apiError}
            onRetry={() => setRetryTick((t) => t + 1)}
          />
        </div>
      );
    }
    const items = apiCart?.items ?? [];
    const hasUnavailableItems = items.some((item) => item.available === false);
    if (items.length === 0) {
      return (
        <div className="max-w-md mx-auto px-4 py-16 text-center">
          <EmptyState
            title={t('cartPage.emptyTitle')}
            description={t('cartPage.emptyDesc')}
            actionLabel={t('cartPage.startShopping')}
            onAction={() => navigate('/shop')}
          />
        </div>
      );
    }
    return (
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-8 space-y-8 pb-20">
        <div>
          <h1 className="font-heading text-3xl font-medium text-ink">
            {items.length === 1
              ? t('cartPage.titleSingular', { count: items.length })
              : t('cartPage.titlePlural', { count: items.length })}
          </h1>
          <p className="text-xs text-muted mt-1">
            {t('cartPage.apiSubtitle')}
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-8 bg-white rounded-card border border-line divide-y divide-line">
            {items.map((item) => {
              const meta = variantMeta[item.variant_id];
              const productName = item.product_name ?? meta?.productName ?? t('cartPage.produceFallback');
              const unitText = item.unit || item.variant_label || meta?.unit || t('cartPage.detailsUnavailable');
              const imageSrc = item.image_url ?? meta?.image;
              const isAvailable = item.available !== false;
              return (
                <div key={item.variant_id} className="p-4 flex items-center justify-between gap-4">
                  <div className={`flex items-center gap-3 min-w-0 ${!isAvailable ? 'opacity-75' : ''}`}>
                    {imageSrc && (
                      <img
                        src={getProductImageUrl(imageSrc)}
                        alt={productName}
                        className="w-12 h-12 rounded-[8px] object-cover border border-line shrink-0"
                      />
                    )}
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-ink truncate">
                        {productName}
                      </p>
                      <p className="text-xs text-muted mt-0.5">
                        {unitText}
                        {item.sku ? ` • SKU: ${item.sku}` : ''}
                        {item.display_price
                          ? ` • ${formatCurrency(item.display_price.amount_minor / 100)}`
                          : ''}
                      </p>
                      {!isAvailable && (
                        <p className="text-xs text-red-700 flex items-center gap-1 mt-1">
                          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                          <span>{item.unavailable_reason || t('cartPage.currentlyUnavailable')}</span>
                        </p>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <QuantityStepper
                      quantity={item.quantity}
                      max={99}
                      min={0}
                      showDeleteAtMin={true}
                      onChange={(newQty) => handleApiQtyChange(item.variant_id, newQty)}
                      size="sm"
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="lg:col-span-4 bg-white rounded-card border border-line p-6 space-y-4">
            <h2 className="font-heading text-lg font-medium text-ink">{t('cartPage.orderSummaryApi')}</h2>
            <p className="text-xs text-muted">
              {t('cartPage.apiSummaryNote')}
            </p>
            {hasUnavailableItems && (
              <p className="text-xs text-red-700 flex items-center gap-1.5 bg-red-50 border border-red-200 rounded-[8px] px-3 py-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{t('cartPage.unavailableWarning')}</span>
              </p>
            )}
            <Button
              variant="primary"
              size="lg"
              fullWidth
              disabled={hasUnavailableItems}
              onClick={() => navigate('/checkout')}
              icon={<ArrowRight className="w-4 h-4" />}
            >
              {t('cartPage.proceedToCheckoutApi')}
            </Button>
          </div>
        </div>
      </div>
    );
  }

  const freeDeliveryThreshold = pricingConfig.freeDeliveryThreshold;
  const amountToFree = Math.max(0, freeDeliveryThreshold - cartSubtotal);
  const freeProgress = Math.min(100, Math.round((cartSubtotal / freeDeliveryThreshold) * 100));

  const suggestedProducts = activeProducts.slice(0, 4);

  const handleApplyCoupon = (e: React.FormEvent) => {
    e.preventDefault();
    setCouponError(null);
    const code = couponInput.trim().toUpperCase();

    if (!code) return;

    const validCoupon = pricingConfig.sampleCoupons.find((c) => c.code === code);
    if (validCoupon) {
      if (cartSubtotal < validCoupon.minOrderAmount) {
        setCouponError(t('cartPage.couponMinOrder', { amount: validCoupon.minOrderAmount, code }));
        return;
      }
      applyCoupon(code);
      setCouponInput('');
      toast.success(t('cartPage.couponApplied'), validCoupon.description);
    } else {
      setCouponError(t('cartPage.couponInvalid'));
    }
  };

  const handleRemoveCoupon = () => {
    removeCoupon();
    toast.info(t('cartPage.couponRemoved'));
  };

  if (detailedCart.length === 0) {
    return (
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-16 space-y-16">
        <div className="max-w-md mx-auto text-center">
          <EmptyState
            title={t('cartPage.emptyTitle')}
            description={t('cartPage.emptyDesc')}
            actionLabel={t('cartPage.startShopping')}
            onAction={() => navigate('/shop')}
          />
        </div>

        {/* Suggested Produce */}
        <div className="space-y-6 pt-8 border-t border-line">
          <div className="flex items-center justify-between">
            <h3 className="font-heading text-xl font-medium text-ink">
              {t('cartPage.freshSeasonalArrivals')}
            </h3>
            <Link
              to="/shop"
              className="text-xs font-semibold text-forest hover:underline flex items-center gap-1"
            >
              <span>{t('cartPage.exploreAll')}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 sm:gap-6">
            {suggestedProducts.map((p) => (
              <ProductCard key={p.id} product={p} layout="grid" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-8 space-y-8 pb-20">
      {/* Header */}
      <div>
        <nav className="flex items-center gap-1.5 text-xs text-muted mb-2">
          <Link to="/" className="hover:text-forest transition-colors">
            {t('cartPage.home')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5" />
          <span className="font-semibold text-ink">{t('cartPage.breadcrumb')}</span>
        </nav>
        <div className="flex items-center justify-between">
          <h1 className="font-heading text-3xl font-medium text-ink">
            {detailedCart.length === 1
              ? t('cartPage.titleSingular', { count: detailedCart.length })
              : t('cartPage.titlePlural', { count: detailedCart.length })}
          </h1>
          <button
            onClick={() => {
              clearCart();
              toast.info(t('cartPage.basketCleared'));
            }}
            className="text-xs text-muted hover:text-red flex items-center gap-1 transition-colors"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span>{t('cartPage.clearBasket')}</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Column: Cart Items List */}
        <div className="lg:col-span-8 space-y-4">
          {/* Free Delivery Slim Progress Bar */}
          <div className="bg-cream border border-line rounded-[10px] p-4 space-y-2">
            <div className="flex items-center justify-between text-xs font-medium text-ink">
              <span>
                {amountToFree === 0
                  ? t('cartPage.freeDeliveryUnlocked')
                  : t('cartPage.addForFreeDelivery', {
                      amount: formatCurrency(amountToFree),
                      threshold: freeDeliveryThreshold,
                    })}
              </span>
              <span className="tabular-nums font-semibold text-forest">{freeProgress}%</span>
            </div>
            <div className="w-full h-1.5 bg-line rounded-full overflow-hidden">
              <div
                className="h-full bg-forest transition-all duration-300 rounded-full"
                style={{ width: `${freeProgress}%` }}
              />
            </div>
          </div>

          {/* Line items with hairline dividers */}
          <div className="bg-white rounded-card border border-line divide-y divide-line overflow-hidden">
            {detailedCart.map((item) => {
              const imgUrl = getProductImageUrl(item.product.id, item.product.image);
              const isOutOfStock = item.product.stockQuantity <= 0;

              return (
                <div
                  key={item.productId}
                  className="p-4 sm:p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
                >
                  <div className="flex items-center gap-4 min-w-0">
                    <img
                      src={imgUrl}
                      alt={item.product.name}
                      className="w-16 h-20 rounded-[8px] object-cover bg-cream border border-line shrink-0"
                    />
                    <div className="min-w-0">
                      <Link
                        to={`/product/${item.product.id}`}
                        className="text-sm font-semibold text-ink hover:text-forest transition-colors block truncate"
                      >
                        {item.product.name}
                      </Link>
                      <p className="text-xs text-muted mt-0.5">{item.product.unitLabel}</p>
                      <div className="flex items-baseline gap-2 mt-1">
                        <span className="text-sm font-semibold text-ink tabular-nums">
                          {formatCurrency(item.product.price)}
                        </span>
                        {item.product.compareAtPrice && (
                          <span className="text-xs text-muted line-through tabular-nums">
                            {formatCurrency(item.product.compareAtPrice)}
                          </span>
                        )}
                      </div>
                      {isOutOfStock && (
                        <p className="text-xs text-red font-medium flex items-center gap-1 mt-1">
                          <AlertCircle className="w-3.5 h-3.5" /> {t('cartPage.outOfStockRemove')}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center justify-between sm:justify-end gap-6 w-full sm:w-auto pt-2 sm:pt-0 border-t sm:border-t-0 border-line">
                    <QuantityStepper
                      quantity={item.quantity}
                      max={Math.min(99, item.product.stockQuantity)}
                      min={0}
                      showDeleteAtMin={true}
                      onChange={(newQty) => {
                        if (newQty <= 0) {
                          removeFromCart(item.productId);
                        } else {
                          updateCartQty(item.productId, newQty);
                        }
                      }}
                      size="sm"
                    />
                    <div className="text-right min-w-[70px]">
                      <div className="text-sm font-semibold text-ink tabular-nums">
                        {formatCurrency(item.product.price * item.quantity)}
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="flex justify-between items-center pt-2">
            <Link
              to="/shop"
              className="text-xs font-semibold text-forest hover:underline"
            >
              &larr; {t('cartPage.continueShopping')}
            </Link>
          </div>
        </div>

        {/* Right Column: Sticky Summary Card */}
        <div className="lg:col-span-4 space-y-4 sticky top-24">
          {/* Order Summary Card */}
          <div className="bg-white rounded-card border border-line p-5 space-y-4">
            <h4 className="font-heading text-base font-medium text-ink pb-2 border-b border-line">
              {t('cartPage.orderSummaryDemo')}
            </h4>

            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between text-muted">
                <span>{t('cartPage.itemsSubtotal')}</span>
                <span className="font-semibold text-ink tabular-nums">
                  {formatCurrency(cartSubtotal)}
                </span>
              </div>

              <div className="flex justify-between text-muted">
                <span>{t('cartPage.delivery')}</span>
                <span className="tabular-nums">
                  {cartDeliveryFee === 0 ? (
                    <span className="text-forest font-semibold">{t('cartPage.free')}</span>
                  ) : (
                    formatCurrency(cartDeliveryFee)
                  )}
                </span>
              </div>

              {cartDiscount > 0 && (
                <div className="flex justify-between text-forest font-medium">
                  <span>{t('cartPage.discountWithCode', { code: appliedCoupon })}</span>
                  <span className="tabular-nums">-{formatCurrency(cartDiscount)}</span>
                </div>
              )}

              {/* Coupon Collapsed Behind "Have a code?" */}
              <div className="pt-2 border-t border-line">
                {appliedCoupon ? (
                  <div className="flex items-center justify-between text-xs bg-cream p-2.5 rounded-[8px] border border-line">
                    <div>
                      <span className="font-semibold text-ink">{appliedCoupon}</span>
                      <span className="text-[11px] text-forest block">{t('cartPage.discountApplied10')}</span>
                    </div>
                    <button
                      onClick={handleRemoveCoupon}
                      className="text-xs text-red hover:underline"
                    >
                      {t('cartPage.removeCoupon')}
                    </button>
                  </div>
                ) : (
                  <div>
                    <button
                      type="button"
                      onClick={() => setIsCouponOpen(!isCouponOpen)}
                      className="flex items-center justify-between w-full text-xs font-medium text-forest hover:underline"
                    >
                      <span className="flex items-center gap-1.5">
                        <Tag className="w-3.5 h-3.5 stroke-[1.5]" />
                        <span>{t('cartPage.haveCouponCode')}</span>
                      </span>
                      <ChevronDown
                        className={`w-3.5 h-3.5 transition-transform ${
                          isCouponOpen ? 'rotate-180' : ''
                        }`}
                      />
                    </button>

                    {isCouponOpen && (
                      <form onSubmit={handleApplyCoupon} className="mt-2 space-y-2">
                        <div className="flex gap-2">
                          <input
                            type="text"
                            value={couponInput}
                            onChange={(e) => setCouponInput(e.target.value)}
                            placeholder={t('cartPage.couponPlaceholder')}
                            className="flex-1 bg-cream rounded-[8px] border border-line px-3 py-1.5 text-xs uppercase font-mono tracking-wider focus:outline-none focus:border-forest"
                          />
                          <Button type="submit" variant="secondary" size="sm">
                            {t('cartPage.apply')}
                          </Button>
                        </div>
                        {couponError && <p className="text-xs text-red">{couponError}</p>}
                        <p className="text-[11px] text-muted">
                          {t('cartPage.tryCodePrefix')}{' '}
                          <button type="button" onClick={() => setCouponInput('ANNA10')} className="font-mono text-forest underline font-semibold">ANNA10</button>{' '}
                          {t('cartPage.tryCodeSuffix')}
                        </p>
                      </form>
                    )}
                  </div>
                )}
              </div>

              <div className="pt-3 border-t border-line flex justify-between items-baseline">
                <span className="font-heading text-sm font-medium text-ink">{t('cartPage.total')}</span>
                <span className="font-heading text-xl font-semibold text-ink tabular-nums">
                  {formatCurrency(cartTotal)}
                </span>
              </div>
            </div>

            <Button
              variant="primary"
              size="md"
              fullWidth
              onClick={() => navigate('/checkout')}
              icon={<ArrowRight className="w-4 h-4" />}
            >
              {t('cartPage.proceedToCheckoutDemo')}
            </Button>

            {/* Discreet Footnote per Section 9 */}
            <p className="text-[11px] text-muted text-center pt-1">
              {t('cartPage.demoFootnote')}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
export default CartPage;
