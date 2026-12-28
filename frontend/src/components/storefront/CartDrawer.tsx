import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import i18n from '../../i18n';
import { translateApiError } from '../../i18n/formatters';
import { Drawer } from '../ui/Drawer';
import { Button } from '../ui/Button';
import { ErrorState } from '../ui/ErrorState';
import { QuantityStepper } from '../ui/QuantityStepper';
import { useAppStore } from '../../store/AppStoreContext';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi, type CartResponse } from '../../lib/api/orders';
import { resolveCartVariantMeta, type CartVariantMeta } from '../../lib/api/cartDisplay';
import { formatCurrency } from '../../lib/utils';
import { pricingConfig } from '../../config/pricing';
import { ShoppingBag, ArrowRight, Sparkles, AlertCircle } from 'lucide-react';
import { getProductImageUrl } from '../../lib/images';

export interface CartDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const CartDrawer: React.FC<CartDrawerProps> = ({ isOpen, onClose }) => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const {
    detailedCart,
    cartSubtotal,
    cartDeliveryFee,
    cartDiscount,
    cartTotal,
    cartCount,
    updateCartQty,
    removeFromCart,
  } = useAppStore();

  const [apiCart, setApiCart] = useState<CartResponse | null>(null);
  const [variantMeta, setVariantMeta] = useState<Record<string, CartVariantMeta>>({});
  const [apiLoading, setApiLoading] = useState(false);
  const [apiUnauthorized, setApiUnauthorized] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);

  useEffect(() => {
    if (demoMode || !isOpen) return;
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
  }, [demoMode, isOpen, retryTick]);

  const handleApiQtyChange = async (variantId: string, newQty: number) => {
    try {
      setApiError(null);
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
        onClose();
        navigate('/login');
        return;
      }
      setApiError(translateApiError(err, t('cartDrawer.failedToUpdate'), t));
    }
  };

  if (!demoMode) {
    const apiItems = apiCart?.items ?? [];
    const hasUnavailableItems = apiItems.some((item) => item.available === false);
    return (
      <Drawer
        isOpen={isOpen}
        onClose={onClose}
        title={
          <div className="flex items-center gap-2">
            <ShoppingBag className="w-5 h-5 text-primary" />
            <span>{t('cartDrawer.title', { count: apiItems.length })}</span>
          </div>
        }
        subtitle={t('cartDrawer.apiSubtitle')}
        footer={
          apiItems.length > 0 ? (
            <div className="space-y-2 pt-1">
              {hasUnavailableItems && (
                <p className="text-[11px] text-red-700 flex items-center gap-1.5">
                  <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                  <span>{t('cartDrawer.unavailableWarning')}</span>
                </p>
              )}
              <div className="flex items-center gap-2">
                <Button variant="outline" size="md" onClick={() => { onClose(); navigate('/cart'); }} className="flex-1">
                  {t('cartDrawer.viewFullCart')}
                </Button>
                <Button
                  variant="primary-red"
                  size="md"
                  disabled={hasUnavailableItems}
                  onClick={() => { onClose(); navigate('/checkout'); }}
                  className="flex-1"
                  icon={<ArrowRight className="w-4 h-4" />}
                >
                  {t('cartDrawer.checkout')}
                </Button>
              </div>
            </div>
          ) : null
        }
      >
        {apiLoading ? (
          <div className="py-12 text-center text-xs text-muted">{t('cartDrawer.loading')}</div>
        ) : apiUnauthorized ? (
          <div className="py-12 text-center space-y-3">
            <p className="text-xs text-muted">{t('cartDrawer.signInPrompt')}</p>
            <Button variant="primary" size="sm" onClick={() => { onClose(); navigate('/login'); }}>
              {t('cartDrawer.signInBtn')}
            </Button>
          </div>
        ) : apiError ? (
          <ErrorState
            message={apiError === '__FAILED_TO_LOAD__' ? t('cartDrawer.failedToLoad') : apiError}
            onRetry={() => setRetryTick((t) => t + 1)}
          />
        ) : apiItems.length === 0 ? (
          <div className="py-12 text-center text-xs text-muted">{t('cartDrawer.emptyTitle')}</div>
        ) : (
          <div className="divide-y divide-border/60">
            {apiItems.map((item) => {
              const meta = variantMeta[item.variant_id];
              const productName = item.product_name ?? meta?.productName ?? t('cartDrawer.produceFallback');
              const unitText = item.unit || item.variant_label || meta?.unit || t('cartDrawer.detailsUnavailable');
              const imageSrc = item.image_url ?? meta?.image;
              const isAvailable = item.available !== false;
              return (
                <div key={item.variant_id} className="py-3 flex items-center justify-between gap-3">
                  <div className={`flex items-center gap-2.5 min-w-0 ${!isAvailable ? 'opacity-75' : ''}`}>
                    {imageSrc && (
                      <img
                        src={getProductImageUrl(imageSrc)}
                        alt={productName}
                        className="w-10 h-10 rounded-[6px] object-cover border border-line shrink-0"
                      />
                    )}
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-app-text truncate">
                        {productName}
                      </p>
                      <p className="text-[11px] text-muted truncate">
                        {unitText}
                        {item.display_price
                          ? ` • ${formatCurrency(item.display_price.amount_minor / 100)}`
                          : ''}
                      </p>
                      {!isAvailable && (
                        <p className="text-[11px] text-red-700 flex items-center gap-1 mt-0.5">
                          <AlertCircle className="w-3 h-3 shrink-0" />
                          <span>{item.unavailable_reason || t('cartDrawer.currentlyUnavailable')}</span>
                        </p>
                      )}
                    </div>
                  </div>
                  <QuantityStepper
                    quantity={item.quantity}
                    max={99}
                    min={0}
                    showDeleteAtMin={true}
                    onChange={(newQty) => handleApiQtyChange(item.variant_id, newQty)}
                    size="sm"
                  />
                </div>
              );
            })}
          </div>
        )}
      </Drawer>
    );
  }

  const freeDeliveryThreshold = pricingConfig.freeDeliveryThreshold;
  const amountToFree = Math.max(0, freeDeliveryThreshold - cartSubtotal);
  const freeProgress = Math.min(100, Math.round((cartSubtotal / freeDeliveryThreshold) * 100));

  const handleCheckout = () => {
    onClose();
    navigate('/checkout');
  };

  const handleViewCart = () => {
    onClose();
    navigate('/cart');
  };

  return (
    <Drawer
      isOpen={isOpen}
      onClose={onClose}
      title={
        <div className="flex items-center gap-2">
          <ShoppingBag className="w-5 h-5 text-primary" />
          <span>{t('cartDrawer.title', { count: cartCount })}</span>
        </div>
      }
      subtitle={t('cartDrawer.demoSubtitle')}
      footer={
        detailedCart.length > 0 ? (
          <div className="space-y-3">
            {/* Price breakdown summary */}
            <div className="space-y-1.5 text-xs">
              <div className="flex justify-between text-muted">
                <span>{t('cartDrawer.itemsSubtotal')}</span>
                <span className="font-medium text-app-text">{formatCurrency(cartSubtotal)}</span>
              </div>
              <div className="flex justify-between text-muted">
                <span>{t('cartDrawer.deliveryDemo')}</span>
                <span>
                  {cartDeliveryFee === 0 ? (
                    <span className="text-success font-semibold">{t('cartDrawer.free')}</span>
                  ) : (
                    formatCurrency(cartDeliveryFee)
                  )}
                </span>
              </div>
              {cartDiscount > 0 && (
                <div className="flex justify-between text-leaf font-medium">
                  <span>{t('cartDrawer.discountApplied')}</span>
                  <span>-{formatCurrency(cartDiscount)}</span>
                </div>
              )}
              <div className="flex justify-between text-sm font-bold text-app-text pt-2 border-t border-border">
                <span>{t('cartDrawer.estimatedTotal')}</span>
                <span className="text-primary-dark font-heading text-base">
                  {formatCurrency(cartTotal)}
                </span>
              </div>
            </div>

            {/* Buttons */}
            <div className="flex items-center gap-2 pt-1">
              <Button
                variant="outline"
                size="md"
                onClick={handleViewCart}
                className="flex-1"
              >
                {t('cartDrawer.viewFullCart')}
              </Button>
              <Button
                variant="primary-red"
                size="md"
                onClick={handleCheckout}
                className="flex-1"
                icon={<ArrowRight className="w-4 h-4" />}
              >
                {t('cartDrawer.checkout')}
              </Button>
            </div>
          </div>
        ) : null
      }
    >
      {detailedCart.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center">
          <div className="w-16 h-16 rounded-full bg-mint flex items-center justify-center text-primary mb-4">
            <ShoppingBag className="w-8 h-8 opacity-60" />
          </div>
          <h4 className="font-heading text-lg font-bold text-app-text">{t('cartDrawer.emptyTitle')}</h4>
          <p className="text-xs text-muted max-w-xs mt-1">
            {t('cartDrawer.emptyDesc')}
          </p>
          <Button
            variant="primary"
            size="md"
            className="mt-6"
            onClick={() => {
              onClose();
              navigate('/shop');
            }}
          >
            {t('cartDrawer.exploreHarvest')}
          </Button>
        </div>
      ) : (
        <div className="space-y-4">
          {/* Free delivery progress strip */}
          <div className="bg-mint/60 border border-mint-dark/40 rounded-xl p-3">
            <div className="flex items-center justify-between text-xs font-semibold text-primary-dark mb-1.5">
              <span className="flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-lime-dark" />
                {amountToFree === 0
                  ? t('cartDrawer.freeDeliveryUnlocked')
                  : t('cartDrawer.addForFreeDelivery', { amount: formatCurrency(amountToFree) })}
              </span>
              <span>{freeProgress}%</span>
            </div>
            <div className="w-full h-1.5 bg-white/70 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-primary to-lime transition-all duration-300"
                style={{ width: `${freeProgress}%` }}
              />
            </div>
          </div>

          {/* Cart Item List */}
          <div className="divide-y divide-border/60">
            {detailedCart.map((item) => {
              const imgUrl = getProductImageUrl(item.product.id, item.product.image);
              const isOutOfStock = item.product.stockQuantity <= 0;

              return (
                <div key={item.productId} className="py-3 flex items-center gap-3">
                  <img
                    src={imgUrl}
                    alt={item.product.name}
                    className="w-16 h-16 rounded-xl object-cover bg-cream border border-border/60 shrink-0"
                    onError={(e) => {
                      (e.target as HTMLImageElement).src =
                        'https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=300&q=80';
                    }}
                  />
                  <div className="flex-1 min-w-0">
                    <h5 className="font-semibold text-sm text-app-text truncate">
                      {item.product.name}
                    </h5>
                    <p className="text-xs text-muted">{item.product.unitLabel}</p>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-sm font-bold text-primary-dark">
                        {formatCurrency(item.product.price)}
                      </span>
                      {item.product.compareAtPrice && (
                        <span className="text-xs text-muted line-through">
                          {formatCurrency(item.product.compareAtPrice)}
                        </span>
                      )}
                    </div>
                    {isOutOfStock && (
                      <p className="text-[11px] text-brand-red font-semibold flex items-center gap-1 mt-0.5">
                        <AlertCircle className="w-3 h-3" /> {t('cartDrawer.outOfStock')}
                      </p>
                    )}
                  </div>

                  <div className="shrink-0 flex flex-col items-end gap-1">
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
                    <span className="text-xs font-semibold text-app-text tabular-nums">
                      {formatCurrency(item.product.price * item.quantity)}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </Drawer>
  );
};

