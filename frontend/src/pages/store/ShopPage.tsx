import React, { useState, useMemo } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { isDemoMode } from '../../lib/api/config';
import { useCatalogueData } from '../../lib/api/useCatalogueData';
import type { CatalogueProduct } from '../../lib/api/types';
import type { Category } from '../../types';
import { getCategoryImageUrl, getProductImageUrl } from '../../lib/images';
import { pricingConfig } from '../../config/pricing';
import { ProductCard, type StorefrontCardProduct } from '../../components/storefront/ProductCard';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { GridSkeleton } from '../../components/ui/Skeleton';
import { Drawer } from '../../components/ui/Drawer';
import { Button } from '../../components/ui/Button';
import {
  Search,
  SlidersHorizontal,
  LayoutGrid,
  List,
  Grid3X3,
  X,
  RotateCcw,
  ChevronRight,
  Check,
  ArrowUpDown,
} from 'lucide-react';

const LAYOUT_PREF_KEY = 'ANNAPURNA_SHOP_LAYOUT';

export const ShopPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const [searchParams, setSearchParams] = useSearchParams();

  const queryParam = searchParams.get('q') || '';
  const categoryParam = searchParams.get('category') || 'all';
  const sortParam = searchParams.get('sort') || 'featured';
  const inStockOnlyParam = searchParams.get('inStock') === 'true';
  const onOfferOnlyParam = searchParams.get('onOffer') === 'true';
  const maxPriceParam = Number(searchParams.get('maxPrice')) || 1000;

  const apiSort: 'featured' | 'price_asc' | 'price_desc' =
    sortParam === 'price-asc' || sortParam === 'price_asc'
      ? 'price_asc'
      : sortParam === 'price-desc' || sortParam === 'price_desc'
      ? 'price_desc'
      : 'featured';

  const {
    products: catalogueProducts,
    categories: catalogueCategories,
    nextCursor,
    loading: catalogueLoading,
    loadingMore,
    error: catalogueError,
    retry: retryCatalogue,
    loadMore,
  } = useCatalogueData(
    demoMode
      ? undefined
      : {
          q: queryParam.trim() || undefined,
          category_id: categoryParam !== 'all' ? categoryParam : undefined,
          available_only: inStockOnlyParam || undefined,
          sort: apiSort,
          limit: 20,
        }
  );

  const getPriceLabel = React.useCallback(
    (productId: string): string | undefined => {
      const item = catalogueProducts.find((p) => p.id === productId);
      if (!item || item.variants.length === 0) return 'Unavailable';
      if (item.variants.length > 1) return 'View options';
      return undefined;
    },
    [catalogueProducts]
  );

  const categories: Category[] = useMemo(
    () =>
      catalogueCategories.map((c) => ({
        id: c.id,
        name: c.name,
        slug: c.slug,
        description: '',
        imageUrl: getCategoryImageUrl(c.slug),
      })),
    [catalogueCategories]
  );

  const activeProducts: StorefrontCardProduct[] = useMemo(
    () =>
      catalogueProducts.map((p: CatalogueProduct) => ({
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
        unitLabel: p.variants.length === 1 ? (p.variants[0].unit || p.variants[0].label) : `${p.variants.length} options`,
        image: p.images[0]?.url || getProductImageUrl(p.id),
        isActive: true,
        createdAt: '',
        updatedAt: '',
      })),
    [catalogueProducts]
  );

  const catalogueMetaById = useMemo(() => {
    const map = new Map<
      string,
      { isAvailable: boolean; categoryName: string; hasMultipleVariants: boolean; singleVariantId?: string }
    >();
    for (const p of catalogueProducts) {
      map.set(p.id, {
        isAvailable: p.variants.some((v) => v.available),
        categoryName: p.category.name,
        hasMultipleVariants: p.variants.length > 1,
        singleVariantId: p.variants.length === 1 ? p.variants[0].id : undefined,
      });
    }
    return map;
  }, [catalogueProducts]);

  const [layout, setLayout] = useState<'grid' | 'list' | 'compact'>(() => {
    const saved = localStorage.getItem(LAYOUT_PREF_KEY);
    if (saved === 'list' || saved === 'compact' || saved === 'grid') return saved;
    return 'grid';
  });

  const [filterDrawerOpen, setFilterDrawerOpen] = useState(false);

  const handleLayoutChange = (newLayout: 'grid' | 'list' | 'compact') => {
    setLayout(newLayout);
    localStorage.setItem(LAYOUT_PREF_KEY, newLayout);
  };

  const updateParam = (key: string, value: string | null) => {
    const next = new URLSearchParams(searchParams);
    if (value === null || value === '' || (key === 'category' && value === 'all')) {
      next.delete(key);
    } else {
      next.set(key, value);
    }
    setSearchParams(next);
  };

  const clearAllFilters = () => {
    setSearchParams(new URLSearchParams());
  };

  const filteredProducts = useMemo(() => {
    if (!demoMode) {
      return activeProducts;
    }
    return activeProducts
      .filter((p) => {
        if (queryParam) {
          const matchTitle = p.name.toLowerCase().includes(queryParam.toLowerCase());
          const matchDesc = p.description.toLowerCase().includes(queryParam.toLowerCase());
          if (!matchTitle && !matchDesc) return false;
        }

        if (categoryParam !== 'all' && p.categoryId !== categoryParam) {
          return false;
        }

        if (inStockOnlyParam && !catalogueMetaById.get(p.id)?.isAvailable) {
          return false;
        }

        if (onOfferOnlyParam) {
          const hasDiscount =
            p.compareAtPrice && p.price !== undefined && p.compareAtPrice > p.price;
          if (!hasDiscount) return false;
        }

        if (p.price !== undefined && p.price > maxPriceParam) {
          return false;
        }

        return true;
      })
      .sort((a, b) => {
        if (sortParam === 'price-asc') {
          if (a.price === undefined || b.price === undefined) return 0;
          return a.price - b.price;
        }
        if (sortParam === 'price-desc') {
          if (a.price === undefined || b.price === undefined) return 0;
          return b.price - a.price;
        }
        if (sortParam === 'offers') {
          const discA =
            a.compareAtPrice && a.price !== undefined ? a.compareAtPrice - a.price : 0;
          const discB =
            b.compareAtPrice && b.price !== undefined ? b.compareAtPrice - b.price : 0;
          return discB - discA;
        }
        return 0;
      });
  }, [
    demoMode,
    activeProducts,
    catalogueMetaById,
    queryParam,
    categoryParam,
    inStockOnlyParam,
    onOfferOnlyParam,
    maxPriceParam,
    sortParam,
  ]);

  const activeFilterCount = demoMode
    ? (queryParam ? 1 : 0) +
      (categoryParam !== 'all' ? 1 : 0) +
      (inStockOnlyParam ? 1 : 0) +
      (onOfferOnlyParam ? 1 : 0) +
      (maxPriceParam < 1000 ? 1 : 0)
    : (queryParam ? 1 : 0) + (categoryParam !== 'all' ? 1 : 0) + (inStockOnlyParam ? 1 : 0);

  const hasActiveFilters = activeFilterCount > 0;
  const activeCategoryObj = categories.find((c) => c.id === categoryParam);

  return (
    <div className="max-w-[1440px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12 py-6 sm:py-8 space-y-6 pb-24">
      {/* ============================================================ */}
      {/* 1. QUIET BREADCRUMBS & SECTION TITLE                         */}
      {/* ============================================================ */}
      <div className="space-y-1.5">
        <nav className="flex items-center gap-1.5 text-xs text-muted">
          <Link to="/" className="hover:text-forest transition-colors">
            {t('shop.home')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
          <span className="text-ink font-medium">{t('shop.farmMarket')}</span>
          {activeCategoryObj && (
            <>
              <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
              <span className="text-forest font-semibold">{activeCategoryObj.name}</span>
            </>
          )}
        </nav>

        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 pt-1">
          <div>
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-forest animate-pulse" />
              <span className="text-[11.5px] font-mono uppercase tracking-wider text-forest font-semibold">
                {t('shop.directDailyHarvest')}
              </span>
            </div>
            <h1 className="font-heading text-3xl sm:text-4xl lg:text-[42px] font-medium text-ink mt-1 tracking-tight">
              {activeCategoryObj ? activeCategoryObj.name : t('shop.defaultHeading')}
            </h1>
            <p className="text-xs sm:text-sm text-muted mt-1 max-w-xl leading-relaxed">
              {activeCategoryObj?.description || t('shop.defaultSubheading')}
            </p>
          </div>

          <div className="flex items-center gap-3 self-start md:self-end">
            <span
              aria-live="polite"
              className="text-xs font-mono text-muted bg-white/80 border border-line/80 px-3 py-1.5 rounded-full shadow-2xs"
            >
              <strong className="text-forest font-semibold">{filteredProducts.length}</strong>{' '}
              {filteredProducts.length === 1 ? t('shop.itemAvailable') : t('shop.itemsAvailable')}
            </span>
          </div>
        </div>
      </div>

      {/* ============================================================ */}
      {/* 2. COMPOSED BROWSE TOOLBAR                                   */}
      {/* Unified search, category chips, filter drawer, & sort        */}
      {/* ============================================================ */}
      <div className="bg-white/80 backdrop-blur-xs rounded-2xl border border-line/80 shadow-2xs p-3.5 sm:p-4 space-y-3.5">
        {/* Upper Level: Search & Primary Category Navigation */}
        <div className="flex flex-col lg:flex-row items-stretch lg:items-center gap-3">
          {/* Search Box */}
          <div className="relative w-full lg:max-w-sm shrink-0">
            <Search className="w-4 h-4 text-muted absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={queryParam}
              onChange={(e) => updateParam('q', e.target.value)}
              placeholder={t('shop.searchPlaceholder')}
              className="w-full bg-[#FAFBF7] border border-line/80 rounded-xl pl-10 pr-9 py-2 text-xs sm:text-sm text-ink placeholder:text-muted focus:outline-none focus:border-forest focus:ring-2 focus:ring-forest/15 transition-all"
            />
            {queryParam && (
              <button
                type="button"
                onClick={() => updateParam('q', null)}
                className="absolute right-3 top-1/2 -translate-y-1/2 p-1 text-muted hover:text-ink transition-colors"
                title={t('shop.clearSearch')}
                aria-label={t('shop.clearSearch')}
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Category Chips Bar: Scrollable with Subtle Indication */}
          <div className="flex items-center gap-2 overflow-x-auto no-scrollbar py-0.5">
            <button
              type="button"
              onClick={() => updateParam('category', 'all')}
              className={`px-3.5 py-1.5 rounded-full text-xs font-medium transition-all shrink-0 cursor-pointer select-none ${
                categoryParam === 'all'
                  ? 'bg-forest text-white shadow-xs font-semibold'
                  : 'bg-white text-ink border border-line hover:border-forest/50 hover:bg-cream'
              }`}
            >
              {t('shop.allProduce', { count: activeProducts.length })}
            </button>
            {categories.map((cat) => {
              const count = activeProducts.filter((p) => p.categoryId === cat.id).length;
              const isSelected = categoryParam === cat.id;
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => updateParam('category', cat.id)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-medium transition-all shrink-0 cursor-pointer select-none ${
                    isSelected
                      ? 'bg-forest text-white shadow-xs font-semibold'
                      : 'bg-white text-ink border border-line hover:border-forest/50 hover:bg-cream'
                  }`}
                >
                  {cat.name} ({count})
                </button>
              );
            })}
          </div>
        </div>

        {/* Lower Level: Filter Actions, Sort, & Layout Switcher */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2.5 border-t border-line/60">
          <div className="flex items-center gap-2.5">
            {/* Filter Toggle Button */}
            <button
              type="button"
              onClick={() => setFilterDrawerOpen(true)}
              className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold border transition-all cursor-pointer ${
                hasActiveFilters
                  ? 'bg-mint text-forest border-forest/40 shadow-xs'
                  : 'bg-white text-ink border-line hover:border-forest/50 hover:bg-cream'
              }`}
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              <span>{t('shop.filters')}</span>
              {hasActiveFilters && (
                <span className="w-4 h-4 rounded-full bg-forest text-white text-[10px] font-bold flex items-center justify-center">
                  {activeFilterCount}
                </span>
              )}
            </button>

            {/* Quick In-Stock Switch */}
            <button
              type="button"
              onClick={() => updateParam('inStock', inStockOnlyParam ? null : 'true')}
              className={`hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
                inStockOnlyParam
                  ? 'bg-forest/10 border-forest text-forest font-semibold'
                  : 'bg-white border-line text-muted hover:text-ink'
              }`}
            >
              {inStockOnlyParam && <Check className="w-3 h-3 text-forest" />}
              <span>{t('shop.inStockOnly')}</span>
            </button>

            {/* Quick Offers Switch (demo mode only) */}
            {demoMode && (
              <button
                type="button"
                onClick={() => updateParam('onOffer', onOfferOnlyParam ? null : 'true')}
                className={`hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
                  onOfferOnlyParam
                    ? 'bg-red/10 border-red text-red font-semibold'
                    : 'bg-white border-line text-muted hover:text-ink'
                }`}
              >
                {onOfferOnlyParam && <Check className="w-3 h-3 text-red" />}
                <span>{t('shop.harvestOffers')}</span>
              </button>
            )}
          </div>

          <div className="flex items-center gap-3">
            {/* Sort Control */}
            <div className="relative">
              <select
                value={sortParam}
                onChange={(e) => updateParam('sort', e.target.value)}
                className="appearance-none bg-white border border-line text-xs font-medium rounded-xl pl-3 pr-8 py-2 text-ink focus:outline-none focus:border-forest cursor-pointer shadow-2xs hover:border-forest/40"
              >
                <option value="featured">{t('shop.sortFeatured')}</option>
                <option value="price-asc">{t('shop.sortPriceAsc')}</option>
                <option value="price-desc">{t('shop.sortPriceDesc')}</option>
                {demoMode && <option value="offers">{t('shop.sortOffers')}</option>}
              </select>
              <ArrowUpDown className="w-3.5 h-3.5 text-muted absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            </div>

            {/* Layout Switcher (Grid, Dense, List) */}
            <div className="hidden sm:flex items-center gap-1 bg-white border border-line/80 rounded-xl p-1 shadow-2xs">
              <button
                type="button"
                onClick={() => handleLayoutChange('grid')}
                className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
                  layout === 'grid'
                    ? 'bg-mint text-forest font-bold shadow-2xs'
                    : 'text-muted hover:text-ink'
                }`}
                title={t('shop.gridViewTitle')}
                aria-label={t('shop.gridViewAria')}
              >
                <LayoutGrid className="w-4 h-4 stroke-[1.75]" />
              </button>
              <button
                type="button"
                onClick={() => handleLayoutChange('compact')}
                className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
                  layout === 'compact'
                    ? 'bg-mint text-forest font-bold shadow-2xs'
                    : 'text-muted hover:text-ink'
                }`}
                title={t('shop.denseViewTitle')}
                aria-label={t('shop.denseViewAria')}
              >
                <Grid3X3 className="w-4 h-4 stroke-[1.75]" />
              </button>
              <button
                type="button"
                onClick={() => handleLayoutChange('list')}
                className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
                  layout === 'list'
                    ? 'bg-mint text-forest font-bold shadow-2xs'
                    : 'text-muted hover:text-ink'
                }`}
                title={t('shop.listViewTitle')}
                aria-label={t('shop.listViewAria')}
              >
                <List className="w-4 h-4 stroke-[1.75]" />
              </button>
            </div>
          </div>
        </div>

        {/* Active Filter Badges Strip (when filters are applied) */}
        {hasActiveFilters && (
          <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-line/50">
            <span className="text-[11px] font-mono uppercase tracking-wider text-muted font-semibold">
              {t('shop.activeFilters')}
            </span>
            {queryParam && (
              <span className="inline-flex items-center gap-1 text-xs bg-cream border border-line px-2.5 py-1 rounded-full text-ink">
                <span>{t('shop.keywordChip', { query: queryParam })}</span>
                <button
                  type="button"
                  onClick={() => updateParam('q', null)}
                  className="hover:text-red transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
            {categoryParam !== 'all' && activeCategoryObj && (
              <span className="inline-flex items-center gap-1 text-xs bg-cream border border-line px-2.5 py-1 rounded-full text-ink">
                <span>{t('shop.categoryChip', { name: activeCategoryObj.name })}</span>
                <button
                  type="button"
                  onClick={() => updateParam('category', 'all')}
                  className="hover:text-red transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
            {inStockOnlyParam && (
              <span className="inline-flex items-center gap-1 text-xs bg-cream border border-line px-2.5 py-1 rounded-full text-ink">
                <span>{t('shop.inStockChip')}</span>
                <button
                  type="button"
                  onClick={() => updateParam('inStock', null)}
                  className="hover:text-red transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
            {demoMode && onOfferOnlyParam && (
              <span className="inline-flex items-center gap-1 text-xs bg-cream border border-line px-2.5 py-1 rounded-full text-ink">
                <span>{t('shop.specialOffersChip')}</span>
                <button
                  type="button"
                  onClick={() => updateParam('onOffer', null)}
                  className="hover:text-red transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
            {demoMode && maxPriceParam < 1000 && (
              <span className="inline-flex items-center gap-1 text-xs bg-cream border border-line px-2.5 py-1 rounded-full text-ink">
                <span>{t('shop.underPriceChip', { price: maxPriceParam })}</span>
                <button
                  type="button"
                  onClick={() => updateParam('maxPrice', null)}
                  className="hover:text-red transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
            <button
              type="button"
              onClick={clearAllFilters}
              className="text-xs text-forest hover:underline font-semibold ml-1 flex items-center gap-1 cursor-pointer"
            >
              <RotateCcw className="w-3 h-3" /> {t('shop.clearAll')}
            </button>
          </div>
        )}
      </div>

      {/* ============================================================ */}
      {/* 3. PRODUCT COLLECTION                                        */}
      {/* 3-4 products per row desktop, 2-column mobile                */}
      {/* ============================================================ */}
      {catalogueLoading ? (
        <GridSkeleton count={8} />
      ) : catalogueError ? (
        <ErrorState message={catalogueError} onRetry={retryCatalogue} />
      ) : filteredProducts.length === 0 ? (
        <div className="py-12 bg-white/70 rounded-2xl border border-line/70">
          <EmptyState
            title={t('shop.emptyTitle')}
            description={t('shop.emptyDesc')}
            actionLabel={t('shop.emptyAction')}
            onAction={clearAllFilters}
          />
        </div>
      ) : layout === 'list' ? (
        <div className="space-y-4">
          {filteredProducts.map((p) => (
            <ProductCard
              key={p.id}
              product={p}
              layout="list"
              priceLabel={getPriceLabel(p.id)}
              isAvailable={catalogueMetaById.get(p.id)?.isAvailable}
              categoryName={catalogueMetaById.get(p.id)?.categoryName}
              hasMultipleVariants={catalogueMetaById.get(p.id)?.hasMultipleVariants}
              singleVariantId={catalogueMetaById.get(p.id)?.singleVariantId}
            />
          ))}
        </div>
      ) : layout === 'compact' ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-3 sm:gap-4">
          {filteredProducts.map((p) => (
            <ProductCard
              key={p.id}
              product={p}
              layout="compact"
              priceLabel={getPriceLabel(p.id)}
              isAvailable={catalogueMetaById.get(p.id)?.isAvailable}
              categoryName={catalogueMetaById.get(p.id)?.categoryName}
              hasMultipleVariants={catalogueMetaById.get(p.id)?.hasMultipleVariants}
              singleVariantId={catalogueMetaById.get(p.id)?.singleVariantId}
            />
          ))}
        </div>
      ) : (
        /* Standard 3-4 columns on desktop, 2-column on mobile */
        <div className="grid grid-cols-2 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-5 lg:gap-6">
          {filteredProducts.map((p, index) => {
            // Subtle promo card after every 8 products
            const showPromo = index > 0 && index % 8 === 0;

            return (
              <React.Fragment key={p.id}>
                {demoMode && showPromo && (
                  <div className="col-span-2 sm:col-span-2 md:col-span-3 xl:col-span-4 rounded-2xl bg-gradient-to-r from-mint/70 via-cream to-mint/40 border border-line p-5 sm:p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 my-2">
                    <div className="space-y-1 text-left">
                      <div className="flex items-center gap-2">
                        <span className="w-2 h-2 rounded-full bg-forest" />
                        <span className="text-[11px] font-mono uppercase tracking-wider text-forest font-semibold">
                          {t('shop.promoEyebrow')}
                        </span>
                      </div>
                      <h3 className="font-heading text-lg sm:text-xl font-medium text-ink">
                        {t('shop.promoHeading')}
                      </h3>
                      <p className="text-xs text-muted">
                        {t('shop.promoDesc', { threshold: pricingConfig.freeDeliveryThreshold })}
                      </p>
                    </div>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
                      className="shrink-0"
                    >
                      {t('shop.promoCta')}
                    </Button>
                  </div>
                )}
                <ProductCard
                  product={p}
                  layout="grid"
                  priceLabel={getPriceLabel(p.id)}
                  isAvailable={catalogueMetaById.get(p.id)?.isAvailable}
                  categoryName={catalogueMetaById.get(p.id)?.categoryName}
                  hasMultipleVariants={catalogueMetaById.get(p.id)?.hasMultipleVariants}
                  singleVariantId={catalogueMetaById.get(p.id)?.singleVariantId}
                />
              </React.Fragment>
            );
          })}
        </div>
      )}

      {!demoMode && nextCursor && !catalogueLoading && !catalogueError && (
        <div className="flex justify-center pt-4">
          <Button
            variant="outline"
            size="md"
            isLoading={loadingMore}
            onClick={() => void loadMore()}
          >
            {t('shop.loadMore')}
          </Button>
        </div>
      )}

      {/* ============================================================ */}
      {/* 4. FILTER SLIDE-OVER DRAWER (Desktop & Mobile)               */}
      {/* ============================================================ */}
      <Drawer
        isOpen={filterDrawerOpen}
        onClose={() => setFilterDrawerOpen(false)}
        title={t('shop.drawerTitle')}
      >
        <div className="space-y-6 text-xs text-ink text-left">
          {/* Group 1: Category Filter */}
          <div className="space-y-2.5">
            <h4 className="font-semibold uppercase tracking-wider text-muted text-[11px] font-mono">
              {t('shop.harvestCategory')}
            </h4>
            <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
              <label className="flex items-center justify-between p-2 rounded-lg hover:bg-cream cursor-pointer">
                <span className="flex items-center gap-2">
                  <input
                    type="radio"
                    name="drawerCategory"
                    checked={categoryParam === 'all'}
                    onChange={() => updateParam('category', 'all')}
                    className="accent-forest"
                  />
                  <span>{t('shop.allCategories')}</span>
                </span>
                <span className="text-muted font-mono text-[11px]">{activeProducts.length}</span>
              </label>
              {categories.map((c) => {
                const count = activeProducts.filter((p) => p.categoryId === c.id).length;
                return (
                  <label
                    key={c.id}
                    className="flex items-center justify-between p-2 rounded-lg hover:bg-cream cursor-pointer"
                  >
                    <span className="flex items-center gap-2">
                      <input
                        type="radio"
                        name="drawerCategory"
                        checked={categoryParam === c.id}
                        onChange={() => updateParam('category', c.id)}
                        className="accent-forest"
                      />
                      <span>{c.name}</span>
                    </span>
                    <span className="text-muted font-mono text-[11px]">{count}</span>
                  </label>
                );
              })}
            </div>
          </div>

          {/* Group 2: Availability */}
          <div className="space-y-2.5 pt-4 border-t border-line/60">
            <h4 className="font-semibold uppercase tracking-wider text-muted text-[11px] font-mono">
              {t('shop.availabilityOffers')}
            </h4>
            <div className="space-y-2">
              <label className="flex items-center gap-2.5 cursor-pointer py-1">
                <input
                  type="checkbox"
                  checked={inStockOnlyParam}
                  onChange={(e) => updateParam('inStock', e.target.checked ? 'true' : null)}
                  className="w-4 h-4 rounded text-forest accent-forest"
                />
                <span className="font-medium">{t('shop.inStockProduceOnly')}</span>
              </label>
              {demoMode && (
                <label className="flex items-center gap-2.5 cursor-pointer py-1">
                  <input
                    type="checkbox"
                    checked={onOfferOnlyParam}
                    onChange={(e) => updateParam('onOffer', e.target.checked ? 'true' : null)}
                    className="w-4 h-4 rounded text-forest accent-forest"
                  />
                  <span className="font-medium">{t('shop.offersProduceOnly')}</span>
                </label>
              )}
            </div>
          </div>

          {/* Group 3: Price Range (demo mode only) */}
          {demoMode && (
            <div className="space-y-3 pt-4 border-t border-line/60">
              <div className="flex items-center justify-between font-semibold">
                <span className="uppercase tracking-wider text-muted text-[11px] font-mono">
                  {t('shop.maxPrice')}
                </span>
                <span className="font-mono text-forest font-bold text-sm">₹{maxPriceParam}</span>
              </div>
              <input
                type="range"
                min="30"
                max="1000"
                step="20"
                value={maxPriceParam}
                onChange={(e) => updateParam('maxPrice', e.target.value)}
                className="w-full accent-forest cursor-pointer"
              />
              <div className="flex justify-between text-[11px] text-muted font-mono">
                <span>₹30</span>
                <span>₹1,000</span>
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="pt-6 border-t border-line/80 flex items-center gap-3">
            <Button
              variant="outline"
              size="md"
              fullWidth
              onClick={() => {
                clearAllFilters();
                setFilterDrawerOpen(false);
              }}
            >
              {t('shop.resetAll')}
            </Button>
            <Button
              variant="primary"
              size="md"
              fullWidth
              onClick={() => setFilterDrawerOpen(false)}
            >
              {t('shop.applyFilters', { count: filteredProducts.length })}
            </Button>
          </div>
        </div>
      </Drawer>
    </div>
  );
};

export default ShopPage;
