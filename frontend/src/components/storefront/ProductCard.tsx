import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { Product } from '../../types';
import { useAppStore } from '../../store/AppStoreContext';
import { isDemoMode } from '../../lib/api/config';
import { ApiClientError } from '../../lib/api/client';
import { ordersApi, subscribeCartUpdated } from '../../lib/api/orders';
import { formatCurrency } from '../../lib/utils';
import { QuantityStepper } from '../ui/QuantityStepper';
import { Button } from '../ui/Button';
import { Modal } from '../ui/Modal';
import { useToast } from '../ui/Toast';
import { Eye, Plus, ShieldCheck } from 'lucide-react';
import { getProductImageUrl } from '../../lib/images';

export type StorefrontCardProduct = Omit<Product, 'stockQuantity' | 'price'> & {
  price?: number;
  stockQuantity?: number;
};

export interface ProductCardProps {
  product: StorefrontCardProduct;
  layout?: 'grid' | 'list' | 'compact';
  isSelected?: boolean;
  onSelect?: (product: StorefrontCardProduct) => void;
  priceLabel?: string;
  isAvailable?: boolean;
  categoryName?: string;
  hasMultipleVariants?: boolean;
  singleVariantId?: string;
}

export const ProductCard: React.FC<ProductCardProps> = ({
  product,
  layout = 'grid',
  isSelected = false,
  onSelect,
  priceLabel,
  isAvailable,
  categoryName,
  hasMultipleVariants,
  singleVariantId,
}) => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { cart, addToCart, updateCartQty, removeFromCart, getCategoryById } = useAppStore();
  const toast = useToast();

  const [isQuickViewOpen, setIsQuickViewOpen] = useState(false);
  const [apiCartQty, setApiCartQty] = useState(0);
  const [apiBusy, setApiBusy] = useState(false);

  const requiresVariantSelection =
    Boolean(hasMultipleVariants) || priceLabel === 'View options';
  const demoMode = isDemoMode();
  const canQuickAdd =
    !requiresVariantSelection && (demoMode || Boolean(singleVariantId));

  const cartItem = cart.find((i) => i.productId === product.id);
  const cartQty = demoMode
    ? canQuickAdd
      ? cartItem?.quantity || 0
      : 0
    : canQuickAdd
      ? apiCartQty
      : 0;

  useEffect(() => {
    if (demoMode || !singleVariantId) return;
    return subscribeCartUpdated(({ cart: nextCart, removedVariantId }) => {
      if (removedVariantId === singleVariantId) {
        setApiCartQty(0);
        return;
      }
      if (nextCart) {
        const line = nextCart.items.find((item) => item.variant_id === singleVariantId);
        setApiCartQty(line?.quantity ?? 0);
      }
    });
  }, [demoMode, singleVariantId]);

  const isOutOfStock =
    isAvailable !== undefined ? !isAvailable : (product.stockQuantity ?? 0) <= 0;
  const isLowStock =
    isAvailable !== undefined
      ? false
      : !isOutOfStock && (product.stockQuantity ?? 0) <= 10;
  const category =
    categoryName !== undefined
      ? { name: categoryName }
      : getCategoryById(product.categoryId);

  const hasDiscount =
    product.compareAtPrice !== undefined &&
    product.price !== undefined &&
    product.compareAtPrice > product.price;

  const discountPercent = hasDiscount
    ? Math.floor(((product.compareAtPrice! - product.price!) / product.compareAtPrice!) * 100)
    : null;

  const trimmedDescription = product.description?.trim() ?? '';

  const displayPrice =
    priceLabel === 'View options'
      ? t('common.viewOptions')
      : priceLabel ??
        (product.price !== undefined ? formatCurrency(product.price) : t('common.viewOptions'));

  const imageUrl = getProductImageUrl(product.id, product.image);

  const handleAddToCart = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (isOutOfStock) return;
    if (requiresVariantSelection) {
      navigate(`/product/${product.id}`);
      return;
    }
    if (demoMode) {
      addToCart(product.id, 1);
      toast.success(t('productCard.addedTitle'), `${product.name} (${product.unitLabel})`);
      return;
    }
    if (!singleVariantId || apiBusy) return;
    setApiBusy(true);
    try {
      const res = await ordersApi.upsertCartItem(singleVariantId, 1);
      const line = res.items?.find((item) => item.variant_id === singleVariantId);
      setApiCartQty(line?.quantity ?? 1);
      toast.success(t('productCard.addedTitle'), `${product.name} (${product.unitLabel})`);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        toast.info(t('productCard.signInRequired'), t('productCard.signInToAdd'));
        navigate('/login');
        return;
      }
      toast.error(t('productCard.addFailed'), err instanceof Error ? err.message : t('productCard.tryAgain'));
    } finally {
      setApiBusy(false);
    }
  };

  const handleQtyChange = async (newQty: number) => {
    if (demoMode) {
      if (newQty <= 0) {
        removeFromCart(product.id);
      } else {
        updateCartQty(product.id, newQty);
      }
      return;
    }
    if (!singleVariantId || apiBusy) return;
    setApiBusy(true);
    try {
      if (newQty <= 0) {
        await ordersApi.removeCartItem(singleVariantId);
        setApiCartQty(0);
      } else {
        const clamped = Math.min(99, newQty);
        const res = await ordersApi.upsertCartItem(singleVariantId, clamped);
        const line = res.items?.find((item) => item.variant_id === singleVariantId);
        setApiCartQty(line?.quantity ?? clamped);
      }
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        toast.info(t('productCard.signInRequired'), t('productCard.signInToUpdate'));
        navigate('/login');
        return;
      }
      toast.error(t('productCard.updateFailed'), err instanceof Error ? err.message : t('productCard.tryAgain'));
    } finally {
      setApiBusy(false);
    }
  };

  const handleCardClick = () => {
    if (onSelect) {
      onSelect(product);
      return;
    }
    navigate(`/product/${product.id}`);
  };

  const renderAddOrStepper = (compactBtn = false) => {
    if (isOutOfStock) {
      return (
        <span className="px-2.5 py-1 text-[11px] text-muted bg-cream rounded-[8px] border border-line select-none font-medium whitespace-nowrap">
          {t('common.soldOut')}
        </span>
      );
    }
    if (requiresVariantSelection) {
      return (
        <Link
          to={`/product/${product.id}`}
          className="h-9 sm:h-8 px-2.5 sm:px-3 bg-white hover:bg-mint/40 text-forest border border-forest rounded-[8px] text-xs font-bold transition-colors inline-flex items-center justify-center whitespace-nowrap"
        >
          {t('common.options')}
        </Link>
      );
    }
    if (!demoMode && !singleVariantId) {
      return (
        <span
          className="px-2.5 py-1 text-[11px] text-muted bg-cream rounded-[8px] border border-line select-none font-medium whitespace-nowrap"
          title={t('productCard.cartUnavailableApi')}
        >
          {t('common.unavailable')}
        </span>
      );
    }
    if (cartQty > 0) {
      return (
        <QuantityStepper
          quantity={cartQty}
          max={product.stockQuantity ?? 99}
          min={1}
          variant="filled"
          showDeleteAtMin={false}
          disabled={apiBusy}
          onChange={handleQtyChange}
          size="sm"
        />
      );
    }
    return (
      <button
        type="button"
        disabled={apiBusy}
        onClick={handleAddToCart}
        className={`border border-forest text-forest bg-white hover:bg-forest hover:text-white rounded-[8px] text-xs font-bold uppercase tracking-wide transition-colors active:scale-95 cursor-pointer disabled:opacity-60 whitespace-nowrap inline-flex items-center justify-center ${
          compactBtn ? 'h-9 sm:h-8 px-2.5' : 'h-9 sm:h-8 px-3 sm:px-4'
        }`}
      >
        {t('common.add')}
      </button>
    );
  };

  // =========================================================================
  // 1. LIST LAYOUT: Horizontal produce row
  // =========================================================================
  if (layout === 'list') {
    return (
      <>
        <div
          onClick={handleCardClick}
          className={`group relative rounded-2xl bg-white hover:bg-white border transition-colors duration-200 p-4 sm:p-5 flex flex-col sm:flex-row items-center gap-5 cursor-pointer ${isSelected
            ? 'border-forest ring-2 ring-forest/20 bg-mint/30 shadow-soft'
            : 'border-line/80 hover:border-forest/45 hover:shadow-soft'
            } ${isOutOfStock ? 'opacity-85' : ''}`}
        >
          {/* Produce Photography */}
          <div className="relative w-full sm:w-36 aspect-square sm:aspect-auto sm:h-36 shrink-0 rounded-xl overflow-hidden bg-cream flex items-center justify-center">
            <img
              src={imageUrl}
              alt={product.name}
              className={`w-full h-full object-cover transition-transform duration-500 ease-out group-hover:scale-105 ${isOutOfStock ? 'grayscale opacity-75' : ''}`}
              loading="lazy"
            />

            {/* Top-left discount / stock badge */}
            <div className="absolute top-2 left-2 flex flex-col gap-1 z-10">
              {discountPercent !== null && discountPercent > 0 && !isOutOfStock && (
                <span className="bg-red text-white text-[11px] font-bold px-2 py-0.5 rounded-[6px] shadow-2xs tracking-tight">
                  {t('common.offBadge', { percent: discountPercent })}
                </span>
              )}
              {isOutOfStock && (
                <span className="bg-ink/80 backdrop-blur-xs text-white text-[11px] font-medium px-2 py-0.5 rounded-[6px] shadow-2xs">
                  {t('common.soldOut')}
                </span>
              )}
              {isLowStock && (
                <span className="bg-marigold text-white text-[11px] font-medium px-2 py-0.5 rounded-[6px] shadow-2xs">
                  {t('common.lowStock')}
                </span>
              )}
            </div>

            {trimmedDescription && (
              <div className="product-hover-desc pointer-events-none absolute inset-x-0 bottom-0 z-10 bg-gradient-to-t from-black/85 via-black/60 to-transparent px-2.5 pb-2 pt-5">
                <p className="text-[11px] leading-snug text-white line-clamp-2">
                  {trimmedDescription}
                </p>
              </div>
            )}

            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setIsQuickViewOpen(true);
              }}
              className="hidden [@media(hover:hover)]:flex absolute top-2 right-2 z-10 w-7 h-7 rounded-lg bg-white/95 text-ink border border-line items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity shadow-xs"
              title={t('common.quickPreview')}
              aria-label={t('common.quickPreview')}
            >
              <Eye className="w-3.5 h-3.5 stroke-[1.5]" />
            </button>
          </div>

          {/* Info: Pack size, Name (max 2 lines) */}
          <div className="flex-1 min-w-0 w-full text-left">
            <div className="text-xs font-mono font-medium text-muted mb-1">
              {product.unitLabel}
            </div>

            <Link
              to={`/product/${product.id}`}
              onClick={(e) => e.stopPropagation()}
              className="text-base sm:text-lg font-heading font-semibold text-ink hover:text-forest transition-colors line-clamp-2 leading-snug block"
            >
              {product.name}
            </Link>
          </div>

          {/* Pricing & Cart Action */}
          <div
            className="flex items-center justify-between w-full sm:w-auto gap-4 pt-3 sm:pt-0 border-t sm:border-t-0 border-line/80 shrink-0"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-baseline gap-2 flex-wrap">
              <span className="text-lg sm:text-xl font-bold text-ink tabular-nums leading-none">
                {displayPrice}
              </span>
              {hasDiscount && (
                <span className="text-xs text-muted line-through tabular-nums leading-none">
                  {formatCurrency(product.compareAtPrice!)}
                </span>
              )}
            </div>

            <div className="flex items-center">
              {renderAddOrStepper(false)}
            </div>
          </div>
        </div>

        {isQuickViewOpen && renderQuickViewModal()}
      </>
    );
  }

  // =========================================================================
  // 2. COMPACT DENSE LAYOUT: Structured for fast scanning
  // =========================================================================
  if (layout === 'compact') {
    return (
      <>
        <div
          onClick={handleCardClick}
          className={`group relative h-full rounded-xl bg-white border transition-colors duration-200 p-2.5 flex flex-col cursor-pointer ${isSelected
            ? 'border-forest ring-2 ring-forest/20 bg-mint/30 shadow-soft'
            : 'border-line/80 hover:border-forest/45 hover:shadow-soft'
            } ${isOutOfStock ? 'opacity-85' : ''}`}
        >
          {/* Image */}
          <div className="relative aspect-square sm:aspect-[4/5] w-full rounded-lg overflow-hidden bg-cream mb-2 shrink-0">
            <img
              src={imageUrl}
              alt={product.name}
              className={`w-full h-full object-cover transition-transform duration-500 group-hover:scale-105 ${isOutOfStock ? 'grayscale opacity-75' : ''}`}
              loading="lazy"
            />

            <div className="absolute top-1.5 left-1.5 flex flex-col gap-1 z-10">
              {discountPercent !== null && discountPercent > 0 && !isOutOfStock && (
                <span className="bg-red text-white text-[10px] font-bold px-1.5 py-0.5 rounded-[5px] shadow-2xs">
                  {t('common.offBadge', { percent: discountPercent })}
                </span>
              )}
              {isOutOfStock && (
                <span className="bg-ink/80 text-white text-[10px] font-medium px-1.5 py-0.5 rounded-[5px] shadow-2xs">
                  {t('common.soldOut')}
                </span>
              )}
            </div>

            {trimmedDescription && (
              <div className="product-hover-desc pointer-events-none absolute inset-x-0 bottom-0 z-10 bg-gradient-to-t from-black/85 via-black/60 to-transparent px-2 pb-2 pt-5">
                <p className="text-[11px] leading-snug text-white line-clamp-2">
                  {trimmedDescription}
                </p>
              </div>
            )}
          </div>

          {/* Pack size + Name (max 2 lines) */}
          <p className="text-[11px] text-muted truncate font-mono mb-0.5">
            {product.unitLabel}
          </p>
          <Link
            to={`/product/${product.id}`}
            onClick={(e) => e.stopPropagation()}
            className="text-xs sm:text-[13px] font-heading font-semibold text-ink hover:text-forest transition-colors line-clamp-2 min-h-[2.25rem] leading-snug block"
            title={product.name}
          >
            {product.name}
          </Link>

          {/* Price Row */}
          <div
            className="mt-auto pt-2.5 flex items-center justify-between gap-1.5 min-h-[2.5rem]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex flex-col sm:flex-row sm:items-baseline sm:gap-1.5 min-w-0">
              <span className="text-sm font-bold text-ink tabular-nums leading-tight">
                {displayPrice}
              </span>
              {hasDiscount && (
                <span className="text-[11px] text-muted line-through tabular-nums leading-tight mt-0.5 sm:mt-0">
                  {formatCurrency(product.compareAtPrice!)}
                </span>
              )}
            </div>

            <div className="shrink-0">
              {renderAddOrStepper(true)}
            </div>
          </div>
        </div>

        {isQuickViewOpen && renderQuickViewModal()}
      </>
    );
  }

  // =========================================================================
  // 3. GRID LAYOUT: Quick-commerce equal-height product card
  // =========================================================================
  return (
    <>
      <div
        tabIndex={0}
        onClick={handleCardClick}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            handleCardClick();
          }
        }}
        className={`group relative h-full rounded-2xl bg-white border transition-colors duration-200 p-2.5 sm:p-4 flex flex-col text-left cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:border-forest ${isSelected
          ? 'border-forest ring-2 ring-forest/25 bg-mint/25 shadow-soft'
          : 'border-line/80 hover:border-forest/45 hover:shadow-soft'
          } ${isOutOfStock ? 'opacity-85' : ''}`}
      >
        {/* 1. Image Container */}
        <div className="relative aspect-square sm:aspect-[4/5] w-full rounded-xl overflow-hidden bg-cream mb-2 sm:mb-2.5 shrink-0">
          <img
            src={imageUrl}
            alt={product.name}
            className={`w-full h-full object-cover transition-transform duration-500 ease-out group-hover:scale-105 ${isOutOfStock ? 'grayscale opacity-75' : ''}`}
            loading="lazy"
          />

          {/* Discount / Stock Badges Top-Left */}
          <div className="absolute top-2 left-2 flex flex-col items-start gap-1 z-10">
            {discountPercent !== null && discountPercent > 0 && !isOutOfStock && (
              <span className="bg-red text-white text-[11px] font-bold px-2 py-0.5 rounded-[6px] shadow-2xs tracking-tight">
                {t('common.offBadge', { percent: discountPercent })}
              </span>
            )}
            {isOutOfStock && (
              <span className="bg-ink/80 backdrop-blur-xs text-white text-[11px] font-medium px-2 py-0.5 rounded-[6px] shadow-2xs">
                {t('common.soldOut')}
              </span>
            )}
            {isLowStock && (
              <span className="bg-marigold text-white text-[11px] font-semibold px-2 py-0.5 rounded-[6px] shadow-2xs">
                {t('common.onlyLeft', { count: product.stockQuantity })}
              </span>
            )}
          </div>

          {/* Quick View Button Top-Right (Pointer/hover devices only) */}
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              setIsQuickViewOpen(true);
            }}
            className="hidden [@media(hover:hover)]:flex absolute top-2 right-2 z-10 w-7 h-7 rounded-lg bg-white/95 text-ink border border-line items-center justify-center opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100 transition-opacity shadow-xs hover:bg-forest hover:text-white hover:border-forest"
            title={t('common.quickPreview')}
            aria-label={t('common.quickPreview')}
          >
            <Eye className="w-3.5 h-3.5 stroke-[1.5]" />
          </button>

          {/* Description Overlay at bottom of image (hover-only, max 2 lines, never shown on touch devices) */}
          {trimmedDescription && (
            <div className="product-hover-desc pointer-events-none absolute inset-x-0 bottom-0 z-10 bg-gradient-to-t from-black/85 via-black/60 to-transparent px-2.5 pb-2.5 pt-6">
              <p className="text-[12px] leading-snug text-white line-clamp-2">
                {trimmedDescription}
              </p>
            </div>
          )}
        </div>

        {/* 2. Pack Size */}
        <div className="text-[11px] sm:text-[12px] font-mono text-muted truncate mb-0.5 sm:mb-1">
          {product.unitLabel}
        </div>

        {/* 3. Product Name (max 2 lines, equal vertical height across cards) */}
        <Link
          to={`/product/${product.id}`}
          onClick={(e) => e.stopPropagation()}
          className="text-[13px] sm:text-[15px] font-heading font-semibold text-ink hover:text-forest transition-colors line-clamp-2 min-h-[2.25rem] sm:min-h-[2.6rem] leading-snug block"
          title={product.name}
        >
          {product.name}
        </Link>

        {/* 4. Aligned Price & ADD / Stepper Row */}
        <div
          className="mt-auto pt-2 sm:pt-3 flex items-center justify-between gap-1.5 sm:gap-2 min-h-[2.75rem]"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="flex flex-col sm:flex-row sm:items-baseline sm:gap-1.5 min-w-0">
            <span className="text-[15px] sm:text-lg font-bold text-ink tabular-nums leading-tight">
              {displayPrice}
            </span>
            {hasDiscount && (
              <span className="text-[11px] sm:text-xs text-muted line-through tabular-nums leading-tight mt-0.5 sm:mt-0">
                {formatCurrency(product.compareAtPrice!)}
              </span>
            )}
          </div>

          <div className="shrink-0">
            {renderAddOrStepper(false)}
          </div>
        </div>
      </div>

      {/* Quick View Modal */}
      {isQuickViewOpen && renderQuickViewModal()}
    </>
  );

  // Helper: Quick View Modal
  function renderQuickViewModal() {
    return (
      <Modal
        isOpen={isQuickViewOpen}
        onClose={() => setIsQuickViewOpen(false)}
        title={product.name}
        maxWidth="md"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 items-center">
          <div className="aspect-square rounded-xl overflow-hidden bg-cream border border-line/80 relative">
            <img
              src={imageUrl}
              alt={product.name}
              className="w-full h-full object-cover"
            />
            {discountPercent !== null && discountPercent > 0 && (
              <span className="absolute top-2.5 left-2.5 bg-red text-white text-xs font-bold px-2 py-0.5 rounded-[6px] shadow-2xs">
                {t('common.offBadge', { percent: discountPercent })}
              </span>
            )}
          </div>

          <div className="space-y-4 text-left">
            <div>
              <span className="text-[12px] font-mono uppercase tracking-wider text-leaf font-semibold">
                {category?.name || t('productCard.farmProduceFallback')}
              </span>
              <h3 className="font-heading text-xl sm:text-2xl font-medium text-ink mt-1">
                {product.name}
              </h3>
              <p className="text-xs font-mono text-muted mt-0.5">{product.unitLabel}</p>
            </div>

            {trimmedDescription && (
              <p className="text-xs sm:text-sm text-muted leading-relaxed">
                {trimmedDescription}
              </p>
            )}

            <div className="p-3 bg-cream/80 rounded-xl border border-line/60 space-y-1">
              <div className="text-[12px] font-semibold uppercase text-forest flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5" /> {t('productCard.directHarvestStandard')}
              </div>
              <p className="text-[12px] text-muted leading-tight">
                {t('productCard.directHarvestDesc')}
              </p>
            </div>

            <div className="flex items-baseline gap-2 pt-1">
              <span className="text-2xl font-bold text-ink tabular-nums">
                {displayPrice}
              </span>
              {hasDiscount && (
                <span className="text-sm text-muted line-through tabular-nums">
                  {formatCurrency(product.compareAtPrice!)}
                </span>
              )}
            </div>

            <div className="pt-2">
              {isOutOfStock ? (
                <span className="text-xs text-muted font-medium bg-cream px-4 py-2 rounded-lg border border-line inline-block">
                  {t('productCard.currentlyOutOfStock')}
                </span>
              ) : requiresVariantSelection ? (
                <Button
                  variant="primary"
                  size="md"
                  fullWidth
                  onClick={() => {
                    setIsQuickViewOpen(false);
                    navigate(`/product/${product.id}`);
                  }}
                >
                  {t('common.viewOptions')}
                </Button>
              ) : !demoMode && !singleVariantId ? (
                <Button
                  variant="primary"
                  size="md"
                  fullWidth
                  disabled
                >
                  {t('productCard.cartUnavailableApi')}
                </Button>
              ) : cartQty > 0 ? (
                <div className="flex items-center gap-3">
                  <QuantityStepper
                    quantity={cartQty}
                    max={product.stockQuantity ?? 99}
                    min={1}
                    variant="filled"
                    showDeleteAtMin={false}
                    disabled={apiBusy}
                    onChange={handleQtyChange}
                    size="md"
                  />
                  <span className="text-xs text-forest font-medium">{t('productCard.inYourBasket')}</span>
                </div>
              ) : (
                <Button
                  variant="primary"
                  size="md"
                  fullWidth
                  disabled={apiBusy}
                  onClick={handleAddToCart}
                  icon={<Plus className="w-4 h-4 stroke-[2.5]" />}
                >
                  {t('productCard.addToBasket', { price: displayPrice })}
                </Button>
              )}
            </div>
          </div>
        </div>
      </Modal>
    );
  }
};

export default ProductCard;
