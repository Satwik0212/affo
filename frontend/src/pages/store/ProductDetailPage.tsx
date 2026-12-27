import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { useAppStore } from '../../store/AppStoreContext';
import { catalogueApi } from '../../lib/api/catalogue';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi } from '../../lib/api/orders';
import type { CatalogueProduct } from '../../lib/api/types';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { ProductCard } from '../../components/storefront/ProductCard';
import { QuantityStepper } from '../../components/ui/QuantityStepper';
import { Button } from '../../components/ui/Button';
import { EmptyState } from '../../components/ui/EmptyState';
import { Modal } from '../../components/ui/Modal';
import { useToast } from '../../components/ui/Toast';
import { formatCurrency } from '../../lib/utils';
import { getProductImageUrl } from '../../lib/images';
import { getAllowlistedYouTubeEmbedUrl } from '../../lib/media';
import {
  ChevronRight,
  ShieldCheck,
  Truck,
  RotateCcw,
  Share2,
  ZoomIn,
  Plus,
  ChevronDown,
} from 'lucide-react';

export const ProductDetailPage: React.FC = () => {
  const { t } = useTranslation();
  const { productId } = useParams<{ productId: string }>();
  const navigate = useNavigate();
  const { activeProducts, addToCart } = useAppStore();
  const toast = useToast();

  const [quantity, setQuantity] = useState(1);
  const [activeTab, setActiveTab] = useState<'desc' | 'details' | 'reviews'>('desc');
  const [activeImageIdx, setActiveImageIdx] = useState(0);
  const [isZoomModalOpen, setIsZoomModalOpen] = useState(false);
  const [apiProduct, setApiProduct] = useState<CatalogueProduct | null>(null);
  const [apiRelated, setApiRelated] = useState<CatalogueProduct[]>([]);
  const [selectedVariantId, setSelectedVariantId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);
  const [addingToCart, setAddingToCart] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      if (!productId) {
        setNotFound(true);
        setLoading(false);
        return;
      }
      setLoading(true);
      setNotFound(false);
      setError(null);
      setApiRelated([]);
      try {
        const res = await catalogueApi.getProductById(productId);
        if (!cancelled) {
          setApiProduct(res);
          setActiveImageIdx(0);
          const firstAvail = res.variants.find((v) => v.available) ?? res.variants[0];
          setSelectedVariantId(firstAvail?.id ?? null);
          if (!isDemoMode()) {
            catalogueApi
              .getProducts({ category_id: res.category.id, limit: 5 })
              .then((rel) => {
                if (!cancelled) {
                  setApiRelated(rel.items.filter((item) => item.id !== res.id).slice(0, 4));
                }
              })
              .catch(() => {});
          }
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 404) {
            setNotFound(true);
          } else {
            setError(err instanceof Error ? err.message : '__FAILED_TO_LOAD__');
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
  }, [productId, retryTick]);

  if (loading) {
    return (
      <div className="max-w-[1280px] mx-auto px-4 py-12">
        <Skeleton className="h-96 w-full rounded-2xl" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-[1280px] mx-auto px-4 py-20">
        <ErrorState
          message={error === '__FAILED_TO_LOAD__' ? t('productDetail.failedToLoad') : error}
          onRetry={() => setRetryTick((t) => t + 1)}
        />
      </div>
    );
  }

  if (notFound || !apiProduct) {
    return (
      <div className="max-w-[1280px] mx-auto px-4 py-20 text-center">
        <EmptyState
          title={t('productDetail.notFoundTitle')}
          description={t('productDetail.notFoundDesc', { id: productId ?? '' })}
          actionLabel={t('productDetail.browseCurrentHarvest')}
          onAction={() => navigate('/shop')}
        />
      </div>
    );
  }

  const selectedVariant =
    apiProduct.variants.find((v) => v.id === selectedVariantId) ??
    apiProduct.variants[0];

  const product = {
    id: apiProduct.id,
    name: apiProduct.name,
    slug: apiProduct.slug,
    categoryId: apiProduct.category.id,
    description: apiProduct.description,
    price: (selectedVariant?.price.amount_minor ?? 0) / 100,
    compareAtPrice: selectedVariant?.compare_at_price
      ? selectedVariant.compare_at_price.amount_minor / 100
      : undefined,
    unitLabel: selectedVariant?.unit || selectedVariant?.label || '',
    image: apiProduct.images[0]?.url || '',
    sku: selectedVariant?.sku || apiProduct.id,
    origin: '',
    shelfLife: '',
    storageTip: '',
  };

  const category = {
    id: apiProduct.category.id,
    name: apiProduct.category.name,
    slug: apiProduct.category.slug,
  };
  const isOutOfStock = !selectedVariant?.available;
  const discountPercent =
    product.compareAtPrice && product.compareAtPrice > product.price
      ? Math.round(((product.compareAtPrice - product.price) / product.compareAtPrice) * 100)
      : null;

  const baseImageUrl = getProductImageUrl(product.id, product.image);

  const galleryImages =
    apiProduct.images.length > 0
      ? apiProduct.images.map((img, idx) => ({
          label: img.alt || `${product.name} photo ${idx + 1}`,
          alt: img.alt || `${product.name} photo ${idx + 1}`,
          src: getProductImageUrl(product.id, img.url),
        }))
      : [{ label: product.name, alt: product.name, src: baseImageUrl }];

  const safeImageIdx = activeImageIdx < galleryImages.length ? activeImageIdx : 0;
  const currentImage = galleryImages[safeImageIdx]?.src || baseImageUrl;
  const currentAlt = galleryImages[safeImageIdx]?.alt || product.name;
  const youtubeEmbedUrl = getAllowlistedYouTubeEmbedUrl(apiProduct.media_video_url);

  const relatedProducts = isDemoMode()
    ? activeProducts
        .filter((p) => p.categoryId === product.categoryId && p.id !== product.id)
        .slice(0, 4)
    : apiRelated.map((p) => ({
        id: p.id,
        name: p.name,
        slug: p.slug,
        categoryId: p.category.id,
        description: p.description,
        price:
          p.variants.length === 1
            ? p.variants[0].price.amount_minor / 100
            : undefined,
        compareAtPrice:
          p.variants.length === 1 && p.variants[0].compare_at_price
            ? p.variants[0].compare_at_price.amount_minor / 100
            : undefined,
        unitLabel:
          p.variants.length === 1
            ? p.variants[0].unit || p.variants[0].label
            : `${p.variants.length} options`,
        image: p.images[0]?.url || '',
        isActive: true,
        createdAt: '',
        updatedAt: '',
      }));

  const relatedMetaById = new Map(
    apiRelated.map((p) => [
      p.id,
      {
        isAvailable: p.variants.some((v) => v.available),
        categoryName: p.category.name,
        hasMultipleVariants: p.variants.length > 1,
        singleVariantId: p.variants.length === 1 ? p.variants[0].id : undefined,
        priceLabel:
          p.variants.length === 0
            ? 'Unavailable'
            : p.variants.length > 1
            ? 'View options'
            : undefined,
      },
    ])
  );

  const handleImageError = (e: React.SyntheticEvent<HTMLImageElement>) => {
    const fallback = getProductImageUrl(product.id);
    if (e.currentTarget.src !== fallback && !e.currentTarget.dataset.fallbackApplied) {
      e.currentTarget.dataset.fallbackApplied = 'true';
      e.currentTarget.src = fallback;
    }
  };

  const handleAddToCart = async () => {
    if (isOutOfStock) return;
    if (isDemoMode()) {
      addToCart(product.id, quantity);
      toast.success(t('productDetail.addedToBasket'), `${quantity}x ${product.name} (${product.unitLabel})`);
      return;
    }
    if (!selectedVariant) return;
    setAddingToCart(true);
    try {
      await ordersApi.upsertCartItem(selectedVariant.id, quantity);
      toast.success(t('productDetail.addedToBasket'), `${quantity}x ${product.name} (${product.unitLabel})`);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        toast.info(t('productDetail.signInRequired'), t('productDetail.signInToAdd'));
        navigate('/login');
        return;
      }
      toast.error(t('productDetail.addFailed'), err instanceof Error ? err.message : t('productDetail.tryAgain'));
    } finally {
      setAddingToCart(false);
    }
  };

  const handleBuyNow = async () => {
    if (isOutOfStock) return;
    if (isDemoMode()) {
      addToCart(product.id, quantity);
      navigate('/cart');
      return;
    }
    if (!selectedVariant) return;
    setAddingToCart(true);
    try {
      await ordersApi.upsertCartItem(selectedVariant.id, quantity);
      navigate('/cart');
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        navigate('/login');
        return;
      }
      toast.error(t('productDetail.proceedFailed'), err instanceof Error ? err.message : t('productDetail.tryAgain'));
    } finally {
      setAddingToCart(false);
    }
  };

  const handleShare = () => {
    if (navigator.share) {
      navigator.share({
        title: product.name,
        text: `Fresh ${product.name} from Annapurna Farm Fresh & Organics`,
        url: window.location.href,
      }).catch(() => {});
    } else {
      navigator.clipboard.writeText(window.location.href);
      toast.info(t('productDetail.linkCopiedTitle'), t('productDetail.linkCopiedDesc'));
    }
  };

  return (
    <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-8 space-y-16 pb-24">
      {/* Breadcrumbs */}
      <nav className="flex items-center gap-1.5 text-xs text-muted overflow-x-auto no-scrollbar">
        <Link to="/" className="hover:text-forest transition-colors shrink-0">
          {t('productDetail.home')}
        </Link>
        <ChevronRight className="w-3.5 h-3.5 shrink-0" />
        <Link to="/shop" className="hover:text-forest transition-colors shrink-0">
          {t('productDetail.shop')}
        </Link>
        {category && (
          <>
            <ChevronRight className="w-3.5 h-3.5 shrink-0" />
            <Link
              to={`/category/${category.slug}`}
              className="hover:text-forest transition-colors shrink-0"
            >
              {category.name}
            </Link>
          </>
        )}
        <ChevronRight className="w-3.5 h-3.5 shrink-0" />
        <span className="font-semibold text-ink truncate max-w-[200px]">
          {product.name}
        </span>
      </nav>

      {/* Main 2-Column Product Showcase */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-14 items-start">
        {/* Left Column: Gallery (4:5 image + thumbnails) */}
        <div className="lg:col-span-6 space-y-4">
          <div className="relative aspect-[4/5] w-full rounded-card overflow-hidden bg-cream border border-line group">
            <img
              src={currentImage}
              alt={currentAlt}
              onError={handleImageError}
              className="w-full h-full object-cover transition-transform duration-500 cursor-zoom-in"
              onClick={() => setIsZoomModalOpen(true)}
            />

            {discountPercent && (
              <span className="absolute top-4 left-4 bg-red text-white text-xs font-semibold px-2.5 py-1 rounded-[4px]">
                {t('productDetail.offBadge', { percent: discountPercent })}
              </span>
            )}

            <div className="absolute top-4 right-4 flex items-center gap-2">
              <button
                onClick={() => setIsZoomModalOpen(true)}
                className="p-2.5 rounded-[8px] bg-white text-ink border border-line shadow-xs hover:bg-cream transition-colors"
                title={t('productDetail.enlargeTitle')}
                aria-label={t('productDetail.enlargeAria')}
              >
                <ZoomIn className="w-4 h-4 stroke-[1.5]" />
              </button>
              <button
                onClick={handleShare}
                className="p-2.5 rounded-[8px] bg-white text-ink border border-line shadow-xs hover:bg-cream transition-colors"
                title={t('productDetail.shareTitle')}
                aria-label={t('productDetail.shareAria')}
              >
                <Share2 className="w-4 h-4 stroke-[1.5]" />
              </button>
            </div>
          </div>

          {/* Thumbnails */}
          {galleryImages.length > 1 && (
            <div className="flex gap-3 overflow-x-auto pb-1">
              {galleryImages.map((img, idx) => (
                <button
                  key={`${img.src}-${idx}`}
                  type="button"
                  onClick={() => setActiveImageIdx(idx)}
                  aria-label={`View ${img.label}`}
                  aria-pressed={safeImageIdx === idx}
                  className={`relative w-20 shrink-0 aspect-[4/5] rounded-[8px] overflow-hidden bg-cream transition-all border cursor-pointer ${
                    safeImageIdx === idx
                      ? 'border-forest ring-1 ring-forest'
                      : 'border-line opacity-75 hover:opacity-100'
                  }`}
                >
                  <img
                    src={img.src}
                    alt={img.alt}
                    onError={handleImageError}
                    className="w-full h-full object-cover"
                  />
                </button>
              ))}
            </div>
          )}

          {/* Allowlisted YouTube Harvest Video */}
          {youtubeEmbedUrl && (
            <div className="rounded-card overflow-hidden border border-line bg-cream">
              <div className="px-3.5 py-2 border-b border-line text-xs font-medium text-ink">
                {t('productDetail.harvestVideo')}
              </div>
              <div className="aspect-video w-full bg-black">
                <iframe
                  src={youtubeEmbedUrl}
                  title={`${product.name} harvest video`}
                  className="w-full h-full"
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  referrerPolicy="strict-origin-when-cross-origin"
                  allowFullScreen
                />
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Sticky Buy Box */}
        <div className="lg:col-span-6 lg:sticky lg:top-24 space-y-6">
          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <Link
                to={category ? `/category/${category.slug}` : '/shop'}
                className="text-[12px] font-semibold text-forest uppercase tracking-eyebrow hover:underline"
              >
                {category?.name || t('productDetail.produceFallback')}
              </Link>
              <span className="text-muted">•</span>
              <span className="text-xs text-muted">{product.unitLabel}</span>
            </div>

            <h1 className="font-heading text-3xl sm:text-4xl font-medium text-ink tracking-tight">
              {product.name}
            </h1>

            {/* Price Row */}
            <div className="flex items-baseline gap-3 mt-4">
              <span className="text-3xl font-semibold text-ink tabular-nums">
                {formatCurrency(product.price)}
              </span>
              {product.compareAtPrice !== undefined &&
                product.compareAtPrice > product.price && (
                <span className="text-base text-muted line-through tabular-nums">
                  {formatCurrency(product.compareAtPrice)}
                </span>
              )}
            </div>
          </div>

          {/* Availability Status */}
          <div>
            {isOutOfStock ? (
              <span className="text-xs font-semibold text-red bg-red/10 px-2.5 py-1 rounded-[6px]">
                {t('productDetail.soldOutBatch')}
              </span>
            ) : (
              <span className="text-xs font-semibold text-forest bg-mint px-2.5 py-1 rounded-[6px]">
                {t('productDetail.inStockMorning')}
              </span>
            )}
          </div>

          <p className="text-sm text-muted leading-relaxed">
            {product.description}
          </p>

          {/* Variant selector */}
          {apiProduct.variants.length > 0 && (
            <div className="space-y-2 pt-1">
              <span className="text-xs font-semibold uppercase tracking-wider text-muted block">
                {t('productDetail.packVariant')}
              </span>
              <div className="flex flex-wrap gap-2">
                {apiProduct.variants.map((v) => {
                  const isSelected = v.id === selectedVariant?.id;
                  return (
                    <button
                      key={v.id}
                      type="button"
                      onClick={() => setSelectedVariantId(v.id)}
                      className={`px-3 py-1.5 rounded-lg border text-xs font-medium transition-colors ${
                        isSelected
                          ? 'border-forest bg-forest/10 text-forest'
                          : 'border-border bg-white text-ink hover:border-forest/50'
                      } ${!v.available ? 'opacity-60' : ''}`}
                    >
                      {v.label || v.unit} — {formatCurrency(v.price.amount_minor / 100)}
                      {!v.available ? ` ${t('productDetail.unavailableSuffix')}` : ''}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Stepper + Add / Buy Now */}
          {!isOutOfStock ? (
            <div className="space-y-4 pt-2">
              <div className="flex items-center gap-4">
                <span className="text-xs font-semibold uppercase tracking-wider text-muted">
                  {t('productDetail.quantity')}
                </span>
                <QuantityStepper
                  quantity={quantity}
                  min={1}
                  onChange={(qty) => setQuantity(qty)}
                  size="md"
                />
                <span className="text-xs text-muted tabular-nums">
                  {t('productDetail.subtotal')} <strong className="text-ink font-semibold">{formatCurrency(product.price * quantity)}</strong>
                </span>
              </div>

              <div className="flex items-center gap-3 pt-2">
                <Button
                  variant="primary"
                  size="md"
                  onClick={handleAddToCart}
                  isLoading={addingToCart}
                  disabled={!selectedVariant?.available}
                  icon={<Plus className="w-4 h-4" />}
                  className="flex-1"
                >
                  {t('productDetail.addToBasket')}
                </Button>
                <Button
                  variant="secondary"
                  size="md"
                  onClick={handleBuyNow}
                  isLoading={addingToCart}
                  disabled={!selectedVariant?.available}
                  className="flex-1"
                >
                  {t('productDetail.buyNow')}
                </Button>
              </div>
            </div>
          ) : (
            <div className="p-4 bg-cream rounded-[10px] border border-line text-xs text-muted">
              <p className="font-semibold text-ink">{t('productDetail.currentlyUnavailableTitle')}</p>
              <p className="mt-1">
                {t('productDetail.currentlyUnavailableDesc')}
              </p>
            </div>
          )}

          {/* Compact Info List (Delivery, Freshness, Returns) */}
          <div className="space-y-3 pt-4 border-t border-line text-xs">
            <div className="flex items-start gap-3">
              <Truck className="w-4 h-4 stroke-[1.5] text-forest shrink-0 mt-0.5" />
              <div>
                <span className="font-semibold text-ink">
                  {isDemoMode() ? t('productDetail.sunriseDeliveryTitle') : t('productDetail.scheduledDeliveryTitle')}
                </span>
                <p className="text-muted text-[11px]">
                  {isDemoMode()
                    ? t('productDetail.demoDeliveryDesc')
                    : t('productDetail.apiDeliveryDesc')}
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <ShieldCheck className="w-4 h-4 stroke-[1.5] text-forest shrink-0 mt-0.5" />
              <div>
                <span className="font-semibold text-ink">{t('productDetail.coldChainTitle')}</span>
                <p className="text-muted text-[11px]">{t('productDetail.coldChainDesc')}</p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <RotateCcw className="w-4 h-4 stroke-[1.5] text-forest shrink-0 mt-0.5" />
              <div>
                <span className="font-semibold text-ink">{t('productDetail.qualityPromiseTitle')}</span>
                <p className="text-muted text-[11px]">{t('productDetail.qualityPromiseDesc')}</p>
              </div>
            </div>
          </div>

          {/* Accordions: Description, Details, Reviews */}
          <div className="pt-4 border-t border-line space-y-2">
            {/* Description Tab */}
            <div className="border border-line rounded-[10px] overflow-hidden">
              <button
                onClick={() => setActiveTab(activeTab === 'desc' ? ('' as any) : 'desc')}
                className="w-full p-3.5 flex items-center justify-between text-left text-xs font-semibold text-ink hover:bg-cream transition-colors"
              >
                <span>{t('productDetail.descOriginTab')}</span>
                <ChevronDown className={`w-4 h-4 transition-transform ${activeTab === 'desc' ? 'rotate-180' : ''}`} />
              </button>
              {activeTab === 'desc' && (
                <div className="p-4 pt-0 text-xs text-muted leading-relaxed space-y-2 border-t border-line/60">
                  <p>{product.description}</p>
                  <p className="text-[11px] text-forest">
                    {t('productDetail.originNote')}
                  </p>
                </div>
              )}
            </div>

            {/* Specifications Tab */}
            <div className="border border-line rounded-[10px] overflow-hidden">
              <button
                onClick={() => setActiveTab(activeTab === 'details' ? ('' as any) : 'details')}
                className="w-full p-3.5 flex items-center justify-between text-left text-xs font-semibold text-ink hover:bg-cream transition-colors"
              >
                <span>{t('productDetail.specsTab')}</span>
                <ChevronDown className={`w-4 h-4 transition-transform ${activeTab === 'details' ? 'rotate-180' : ''}`} />
              </button>
              {activeTab === 'details' && (
                <div className="p-4 pt-0 text-xs text-muted space-y-2 border-t border-line/60">
                  <div className="flex justify-between py-1 border-b border-line/40">
                    <span>{t('productDetail.packUnitLabel')}</span>
                    <span className="font-semibold text-ink">{product.unitLabel}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-line/40">
                    <span>{t('productDetail.categoryLabel')}</span>
                    <span className="font-semibold text-ink">{category?.name}</span>
                  </div>
                  <div className="flex justify-between py-1">
                    <span>{t('productDetail.storageLabel')}</span>
                    <span className="font-semibold text-ink">{t('productDetail.storageValue')}</span>
                  </div>
                </div>
              )}
            </div>

            {/* Reviews Tab */}
            <div className="border border-line rounded-[10px] overflow-hidden">
              <button
                onClick={() => setActiveTab(activeTab === 'reviews' ? ('' as any) : 'reviews')}
                className="w-full p-3.5 flex items-center justify-between text-left text-xs font-semibold text-ink hover:bg-cream transition-colors"
              >
                <span>{t('productDetail.reviewsTab')}</span>
                <ChevronDown className={`w-4 h-4 transition-transform ${activeTab === 'reviews' ? 'rotate-180' : ''}`} />
              </button>
              {activeTab === 'reviews' && (
                <div className="p-4 pt-0 text-xs text-muted space-y-2 border-t border-line/60">
                  <p className="pt-3 text-muted leading-relaxed">
                    {t('productDetail.noReviewsYet')}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* "You May Also Like" 4-Column Grid (No carousel) */}
      {relatedProducts.length > 0 && (
        <section className="pt-8 border-t border-line space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="font-heading text-xl sm:text-2xl font-medium text-ink">
              {t('productDetail.youMayAlsoLike')}
            </h3>
            {category && (
              <Link
                to={`/category/${category.slug}`}
                className="text-xs font-semibold text-forest hover:underline"
              >
                {t('productDetail.moreIn', { name: category.name })}
              </Link>
            )}
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 sm:gap-6">
            {relatedProducts.map((p) => {
              const relMeta = relatedMetaById.get(p.id);
              return (
                <ProductCard
                  key={p.id}
                  product={p}
                  layout="grid"
                  priceLabel={relMeta?.priceLabel}
                  isAvailable={relMeta?.isAvailable}
                  categoryName={relMeta?.categoryName}
                  hasMultipleVariants={relMeta?.hasMultipleVariants}
                  singleVariantId={relMeta?.singleVariantId}
                />
              );
            })}
          </div>
        </section>
      )}

      {/* Full-Screen Image Zoom Modal */}
      <Modal
        isOpen={isZoomModalOpen}
        onClose={() => setIsZoomModalOpen(false)}
        maxWidth="lg"
      >
        <div className="space-y-4">
          <div className="aspect-[4/5] rounded-[10px] overflow-hidden bg-cream flex items-center justify-center">
            <img
              src={currentImage}
              alt={currentAlt}
              onError={handleImageError}
              className="w-full h-full object-contain"
            />
          </div>
          <div className="flex items-center justify-between text-xs text-muted">
            <span className="font-semibold text-ink">
              {product.name}
            </span>
            <span>{t('productDetail.pressEsc')}</span>
          </div>
        </div>
      </Modal>
    </div>
  );
};
export default ProductDetailPage;
