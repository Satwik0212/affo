import React, { useState, useMemo } from 'react';
import { useParams, Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { catalogueApi } from '../../lib/api/catalogue';
import { isDemoMode } from '../../lib/api/config';
import { useCatalogueData } from '../../lib/api/useCatalogueData';
import type { CatalogueProduct } from '../../lib/api/types';
import type { Category } from '../../types';
import { ErrorState } from '../../components/ui/ErrorState';
import { GridSkeleton } from '../../components/ui/Skeleton';
import { ProductCard, type StorefrontCardProduct } from '../../components/storefront/ProductCard';
import { EmptyState } from '../../components/ui/EmptyState';
import { Drawer } from '../../components/ui/Drawer';
import { Button } from '../../components/ui/Button';
import {
  Search,
  SlidersHorizontal,
  LayoutGrid,
  List,
  Grid3X3,
  X,
  ChevronRight,
  ArrowLeft,
  Check,
  ArrowUpDown,
} from 'lucide-react';
import { getCategoryImageUrl } from '../../lib/images';

const LAYOUT_PREF_KEY = 'ANNAPURNA_SHOP_LAYOUT';

export const CategoryPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [resolvedApiCategories, setResolvedApiCategories] = useState<
    Array<{ id: string; name: string; slug: string }>
  >([]);
  const [categoriesChecked, setCategoriesChecked] = useState(demoMode);

  const queryParam = searchParams.get('q') || '';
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

  React.useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    catalogueApi
      .getCategories()
      .then((res) => {
        if (!cancelled) {
          setResolvedApiCategories(res.items);
          setCategoriesChecked(true);
        }
      })
      .catch(() => {
        if (!cancelled) setCategoriesChecked(true);
      });
    return () => {
      cancelled = true;
    };
  }, [demoMode]);

  const targetApiCategory = useMemo(
    () => resolvedApiCategories.find((c) => c.slug === (slug || '')),
    [resolvedApiCategories, slug]
  );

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
          category_id: targetApiCategory?.id,
          available_only: inStockOnlyParam || undefined,
          sort: apiSort,
          limit: 20,
        },
    { skipProducts: !demoMode && !targetApiCategory?.id }
  );

  const categories: Category[] = useMemo(
    () =>
      catalogueCategories.map((c) => ({
        id: c.id,
        name: c.name,
        slug: c.slug,
        description: '',
        image: getCategoryImageUrl(c.slug),
        imageUrl: getCategoryImageUrl(c.slug),
      })),
    [catalogueCategories]
  );

  const category = useMemo(
    () => categories.find((c) => c.slug === (slug || '')),
    [categories, slug]
  );

  const currentCatalogueCategory = useMemo(
    () => catalogueCategories.find((c) => c.slug === (slug || '')),
    [catalogueCategories, slug]
  );

  const parentCategory = useMemo(
    () =>
      currentCatalogueCategory?.parent_id
        ? catalogueCategories.find((c) => c.id === currentCatalogueCategory.parent_id)
        : undefined,
    [catalogueCategories, currentCatalogueCategory]
  );

  const childCategories = useMemo(
    () =>
      currentCatalogueCategory
        ? catalogueCategories.filter((c) => c.parent_id === currentCatalogueCategory.id)
        : [],
    [catalogueCategories, currentCatalogueCategory]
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
        image: p.images[0]?.url || '',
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

  const getPriceLabel = React.useCallback(
    (productId: string): string | undefined => {
      const item = catalogueProducts.find((p) => p.id === productId);
      if (!item || item.variants.length === 0) return 'Unavailable';
      if (item.variants.length > 1) return 'View options';
      return undefined;
    },
    [catalogueProducts]
  );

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
    if (value === null || value === '') {
      next.delete(key);
    } else {
      next.set(key, value);
    }
    setSearchParams(next);
  };

  const clearAllFilters = () => {
    setSearchParams(new URLSearchParams());
  };

  const categoryProducts = useMemo(() => {
    if (!category) return [];
    if (!demoMode) return activeProducts;
    return activeProducts
      .filter((p) => p.categoryId === category.id)
      .filter((p) => {
        if (queryParam) {
          const matchTitle = p.name.toLowerCase().includes(queryParam.toLowerCase());
          const matchDesc = p.description.toLowerCase().includes(queryParam.toLowerCase());
          if (!matchTitle && !matchDesc) return false;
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
    category,
    activeProducts,
    catalogueMetaById,
    queryParam,
    inStockOnlyParam,
    onOfferOnlyParam,
    maxPriceParam,
    sortParam,
  ]);

  const activeFilterCount = demoMode
    ? (queryParam ? 1 : 0) +
      (inStockOnlyParam ? 1 : 0) +
      (onOfferOnlyParam ? 1 : 0) +
      (maxPriceParam < 1000 ? 1 : 0)
    : (queryParam ? 1 : 0) + (inStockOnlyParam ? 1 : 0);

  const hasActiveFilters = activeFilterCount > 0;

  if (!demoMode && (!categoriesChecked || (catalogueLoading && !category))) {
    return (
      <div className="max-w-[1440px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12 py-8">
        <GridSkeleton count={8} />
      </div>
    );
  }

  if (!category) {
    return (
      <div className="max-w-[1440px] mx-auto px-4 py-20 text-center">
        <EmptyState
          title={t('categoryPage.notFoundTitle')}
          description={t('categoryPage.notFoundDesc')}
          actionLabel={t('categoryPage.browseAllProduce')}
          onAction={() => navigate('/shop')}
        />
      </div>
    );
  }

  const catBanner = getCategoryImageUrl(category.slug, category.image);

  return (
    <div className="max-w-[1440px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12 py-6 sm:py-8 space-y-6 pb-24">
      {/* Breadcrumb */}
      <nav className="flex items-center gap-1.5 text-xs text-muted">
        <Link to="/" className="hover:text-forest transition-colors">
          {t('categoryPage.home')}
        </Link>
        <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
        <Link to="/shop" className="hover:text-forest transition-colors">
          {t('categoryPage.farmMarket')}
        </Link>
        {parentCategory && (
          <>
            <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
            <Link
              to={`/category/${encodeURIComponent(parentCategory.slug)}`}
              className="hover:text-forest transition-colors"
            >
              {parentCategory.name}
            </Link>
          </>
        )}
        <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
        <span className="font-semibold text-ink">{category.name}</span>
      </nav>

      {/* Editorial Category Header Banner */}
      <div className="relative rounded-2xl overflow-hidden bg-forest-deep text-white min-h-[160px] sm:min-h-[200px] flex items-center border border-line shadow-card">
        <img
          src={catBanner}
          alt={category.name}
          className="absolute inset-0 w-full h-full object-cover opacity-35"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-forest-deep via-forest-deep/80 to-transparent" />

            <div className="relative z-10 p-6 sm:p-10 max-w-xl space-y-2 text-left">
          <Link
            to="/shop"
            className="inline-flex items-center gap-1.5 text-xs text-lime hover:underline font-semibold font-mono uppercase tracking-wider mb-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>{t('categoryPage.allCategoriesBack')}</span>
          </Link>
          <h1 className="font-heading text-3xl sm:text-4xl lg:text-5xl font-medium tracking-tight">
            {category.name}
          </h1>
          <p className="text-xs sm:text-sm text-white/85 leading-relaxed">
            {category.description || t('categoryPage.defaultDesc')}
          </p>
        </div>
      </div>

      {/* Subcategories navigation when child categories exist */}
      {childCategories.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-mono uppercase tracking-wider text-muted mr-1">
            {t('categoryPage.subcategories')}
          </span>
          {childCategories.map((sub) => (
            <Link
              key={sub.id}
              to={`/category/${encodeURIComponent(sub.slug)}`}
              className="px-3 py-1.5 rounded-full bg-white border border-line text-xs font-medium text-ink hover:border-forest hover:text-forest transition-colors"
            >
              {sub.name}
            </Link>
          ))}
        </div>
      )}

      {/* Browse Toolbar for Category */}
      <div className="bg-white/80 backdrop-blur-xs rounded-2xl border border-line/80 shadow-2xs p-3.5 sm:p-4 space-y-3.5">
        <div className="flex flex-col lg:flex-row items-stretch lg:items-center gap-3">
          {/* Search within Category */}
          <div className="relative w-full lg:max-w-sm shrink-0">
            <Search className="w-4 h-4 text-muted absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={queryParam}
              onChange={(e) => updateParam('q', e.target.value)}
              placeholder={t('categoryPage.searchPlaceholder', { name: category.name })}
              className="w-full bg-[#FAFBF7] border border-line/80 rounded-xl pl-10 pr-9 py-2 text-xs sm:text-sm text-ink placeholder:text-muted focus:outline-none focus:border-forest focus:ring-2 focus:ring-forest/15 transition-all"
            />
            {queryParam && (
              <button
                type="button"
                onClick={() => updateParam('q', null)}
                className="absolute right-3 top-1/2 -translate-y-1/2 p-1 text-muted hover:text-ink transition-colors"
                title={t('categoryPage.clearSearch')}
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Sibling Category Navigation */}
          <div className="flex items-center gap-2 overflow-x-auto no-scrollbar py-0.5">
            <Link
              to="/shop"
              className="px-3.5 py-1.5 rounded-full text-xs font-medium bg-white text-ink border border-line hover:border-forest/50 hover:bg-cream shrink-0 transition-colors"
            >
              {t('categoryPage.allProduce')}
            </Link>
            {categories.map((c) => {
              const isCurrent = c.id === category.id;
              return (
                <Link
                  key={c.id}
                  to={`/category/${c.slug}`}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-medium transition-all shrink-0 select-none ${
                    isCurrent
                      ? 'bg-forest text-white shadow-xs font-semibold'
                      : 'bg-white text-ink border border-line hover:border-forest/50 hover:bg-cream'
                  }`}
                >
                  {c.name}
                </Link>
              );
            })}
          </div>
        </div>

        {/* Lower Level: Filters & Layout */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2.5 border-t border-line/60">
          <div className="flex items-center gap-2.5">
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
              <span>{t('categoryPage.filters')}</span>
              {hasActiveFilters && (
                <span className="w-4 h-4 rounded-full bg-forest text-white text-[10px] font-bold flex items-center justify-center">
                  {activeFilterCount}
                </span>
              )}
            </button>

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
              <span>{t('categoryPage.inStockOnly')}</span>
            </button>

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
                <span>{t('categoryPage.offersOnly')}</span>
              </button>
            )}
          </div>

          <div className="flex items-center gap-3">
            <span
              aria-live="polite"
              className="text-xs font-mono text-muted bg-white/80 border border-line/80 px-3 py-1.5 rounded-full shadow-2xs"
            >
              <strong className="text-forest font-semibold">{categoryProducts.length}</strong>{' '}
              {categoryProducts.length === 1 ? t('categoryPage.itemSingular') : t('categoryPage.itemPlural')}
            </span>
            <div className="relative">
              <select
                value={sortParam}
                onChange={(e) => updateParam('sort', e.target.value)}
                className="appearance-none bg-white border border-line text-xs font-medium rounded-xl pl-3 pr-8 py-2 text-ink focus:outline-none focus:border-forest cursor-pointer shadow-2xs hover:border-forest/40"
              >
                <option value="featured">{t('categoryPage.sortFeatured')}</option>
                <option value="price-asc">{t('categoryPage.sortPriceAsc')}</option>
                <option value="price-desc">{t('categoryPage.sortPriceDesc')}</option>
                {demoMode && <option value="offers">{t('categoryPage.sortOffers')}</option>}
              </select>
              <ArrowUpDown className="w-3.5 h-3.5 text-muted absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            </div>

            <div className="hidden sm:flex items-center gap-1 bg-white border border-line/80 rounded-xl p-1 shadow-2xs">
              <button
                type="button"
                onClick={() => handleLayoutChange('grid')}
                className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
                  layout === 'grid'
                    ? 'bg-mint text-forest font-bold shadow-2xs'
                    : 'text-muted hover:text-ink'
                }`}
                title={t('categoryPage.gridView')}
                aria-label={t('categoryPage.gridView')}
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
                title={t('categoryPage.denseView')}
                aria-label={t('categoryPage.denseView')}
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
                title={t('categoryPage.listView')}
                aria-label={t('categoryPage.listView')}
              >
                <List className="w-4 h-4 stroke-[1.75]" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Product Grid / List */}
      {catalogueLoading ? (
        <GridSkeleton count={8} />
      ) : catalogueError ? (
        <ErrorState message={catalogueError} onRetry={retryCatalogue} />
      ) : categoryProducts.length === 0 ? (
        <div className="py-12 bg-white/70 rounded-2xl border border-line/70">
          <EmptyState
            title={t('categoryPage.emptyTitle')}
            description={t('categoryPage.emptyDesc')}
            actionLabel={t('categoryPage.clearFilters')}
            onAction={clearAllFilters}
          />
        </div>
      ) : layout === 'list' ? (
        <div className="space-y-4">
          {categoryProducts.map((p) => (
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
          {categoryProducts.map((p) => (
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
        <div className="grid grid-cols-2 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-5 lg:gap-6">
          {categoryProducts.map((p) => (
            <ProductCard
              key={p.id}
              product={p}
              layout="grid"
              priceLabel={getPriceLabel(p.id)}
              isAvailable={catalogueMetaById.get(p.id)?.isAvailable}
              categoryName={catalogueMetaById.get(p.id)?.categoryName}
              hasMultipleVariants={catalogueMetaById.get(p.id)?.hasMultipleVariants}
              singleVariantId={catalogueMetaById.get(p.id)?.singleVariantId}
            />
          ))}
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
            {t('categoryPage.loadMoreIn', { name: category.name })}
          </Button>
        </div>
      )}

      {/* Filter Drawer */}
      <Drawer
        isOpen={filterDrawerOpen}
        onClose={() => setFilterDrawerOpen(false)}
        title={t('categoryPage.filterTitle', { name: category.name })}
      >
        <div className="space-y-6 text-xs text-ink text-left">
          <div className="space-y-2">
            <h4 className="font-semibold uppercase tracking-wider text-muted text-[11px] font-mono">
              {t('categoryPage.availability')}
            </h4>
            <label className="flex items-center gap-2.5 cursor-pointer py-1">
              <input
                type="checkbox"
                checked={inStockOnlyParam}
                onChange={(e) => updateParam('inStock', e.target.checked ? 'true' : null)}
                className="w-4 h-4 rounded text-forest accent-forest"
              />
              <span className="font-medium">{t('categoryPage.inStockProduceOnly')}</span>
            </label>
            {demoMode && (
              <label className="flex items-center gap-2.5 cursor-pointer py-1">
                <input
                  type="checkbox"
                  checked={onOfferOnlyParam}
                  onChange={(e) => updateParam('onOffer', e.target.checked ? 'true' : null)}
                  className="w-4 h-4 rounded text-forest accent-forest"
                />
                <span className="font-medium">{t('categoryPage.specialOffersOnly')}</span>
              </label>
            )}
          </div>

          {demoMode && (
            <div className="space-y-3 pt-4 border-t border-line/60">
              <div className="flex items-center justify-between font-semibold">
                <span className="uppercase tracking-wider text-muted text-[11px] font-mono">
                  {t('categoryPage.maxPrice')}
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
              {t('categoryPage.reset')}
            </Button>
            <Button
              variant="primary"
              size="md"
              fullWidth
              onClick={() => setFilterDrawerOpen(false)}
            >
              {t('categoryPage.apply', { count: categoryProducts.length })}
            </Button>
          </div>
        </div>
      </Drawer>
    </div>
  );
};

export default CategoryPage;
