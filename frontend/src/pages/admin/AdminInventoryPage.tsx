import React, { useEffect, useState, useMemo } from 'react';
import { useAppStore } from '../../store/AppStoreContext';
import {
  adminApi,
  type AdminInventoryItem,
  type AdminInventoryMovementItem,
} from '../../lib/api/admin';
import { isDemoMode } from '../../lib/api/config';
import { cn, formatDateTime } from '../../lib/utils';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton, TableRowSkeleton } from '../../components/ui/Skeleton';
import { Product, LOW_STOCK_THRESHOLD, getStockStatus } from '../../types';
import { Button } from '../../components/ui/Button';
import { Modal } from '../../components/ui/Modal';
import { useToast } from '../../components/ui/Toast';
import { getProductImageUrl } from '../../lib/images';
import {
  AlertTriangle,
  Boxes,
  History,
  PackageOpen,
  PackageX,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react';

type SortOption = 'name-asc' | 'name-desc' | 'available-asc' | 'available-desc';

const DESKTOP_MEDIA_QUERY = '(min-width: 768px)';

function useIsDesktop(): boolean {
  const [isDesktop, setIsDesktop] = useState(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return true;
    }
    return window.matchMedia(DESKTOP_MEDIA_QUERY).matches;
  });

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return;
    }
    const mediaQuery = window.matchMedia(DESKTOP_MEDIA_QUERY);
    const handleChange = (event: MediaQueryListEvent) => setIsDesktop(event.matches);
    setIsDesktop(mediaQuery.matches);
    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, []);

  return isDesktop;
}

const InventoryStatusBadge: React.FC<{ available: number }> = ({ available }) => {
  const status = getStockStatus(available);

  const config =
    status === 'Out of Stock'
      ? {
          label: 'Out of stock',
          className: 'bg-red-light text-red-hover border-red/20',
        }
      : status === 'Low Stock'
      ? {
          label: 'Low stock',
          className: 'bg-amber-50 text-amber-800 border-amber-200',
        }
      : {
          label: 'In stock',
          className: 'bg-mint text-forest-deep border-forest/20',
        };

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-sans text-xs font-medium leading-none whitespace-nowrap select-none',
        config.className
      )}
    >
      <span aria-hidden="true" className="w-1.5 h-1.5 rounded-full bg-current" />
      {config.label}
    </span>
  );
};

const SummaryStrip: React.FC<{
  totalVariants: number;
  lowStockCount: number;
  outOfStockCount: number;
  loading?: boolean;
}> = ({ totalVariants, lowStockCount, outOfStockCount, loading = false }) => {
  const cards = [
    {
      label: 'Total variants',
      value: totalVariants,
      hint: 'Across loaded inventory',
      icon: Boxes,
      iconWrap: 'bg-mint text-forest border border-forest/15',
    },
    {
      label: 'Low stock',
      value: lowStockCount,
      hint: `${LOW_STOCK_THRESHOLD} or fewer available`,
      icon: AlertTriangle,
      iconWrap: 'bg-amber-50 text-amber-800 border border-amber-200',
    },
    {
      label: 'Out of stock',
      value: outOfStockCount,
      hint: '0 available to order',
      icon: PackageX,
      iconWrap: 'bg-red-light text-red-hover border border-red/20',
    },
  ];

  return (
    <section
      aria-label="Inventory summary"
      className="grid grid-cols-1 sm:grid-cols-3 gap-4"
    >
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            className="bg-white rounded-card border border-line p-4 flex items-center justify-between gap-4"
          >
            <div className="min-w-0 space-y-1">
              <p className="font-sans text-xs font-medium text-muted">{card.label}</p>
              {loading ? (
                <Skeleton className="h-8 w-16 rounded-md" />
              ) : (
                <p className="font-sans text-2xl font-semibold text-ink tabular-nums leading-tight">
                  {card.value}
                </p>
              )}
              <p className="font-sans text-xs text-muted">{card.hint}</p>
            </div>
            <div
              className={cn(
                'w-10 h-10 rounded-[10px] flex items-center justify-center shrink-0',
                card.iconWrap
              )}
            >
              <Icon aria-hidden="true" className="w-5 h-5 stroke-[1.75]" />
            </div>
          </div>
        );
      })}
    </section>
  );
};

const LowStockToggle: React.FC<{
  id: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}> = ({ id, checked, onChange }) => (
  <div className="inline-flex items-center gap-2 shrink-0">
    <button
      id={id}
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={cn(
        'relative inline-flex h-6 w-10 shrink-0 cursor-pointer items-center rounded-full p-0.5 transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2',
        checked ? 'bg-forest' : 'bg-line hover:bg-muted-light/60'
      )}
    >
      <span
        aria-hidden="true"
        className={cn(
          'pointer-events-none block h-5 w-5 rounded-full bg-white shadow-sm transition-transform duration-150',
          checked ? 'translate-x-4' : 'translate-x-0'
        )}
      />
    </button>
    <label
      htmlFor={id}
      className="font-sans text-sm font-medium text-ink cursor-pointer select-none whitespace-nowrap"
    >
      Low stock only
    </label>
  </div>
);

const InventoryLoadingView: React.FC<{ isDesktop: boolean }> = ({ isDesktop }) => (
  <div
    role="status"
    aria-busy="true"
    aria-label="Loading inventory"
    className="space-y-4"
  >
    {isDesktop ? (
      <div className="bg-white rounded-card border border-line overflow-hidden">
        <table className="w-full text-left font-sans text-sm">
          <thead className="bg-cream border-b border-line">
            <tr>
              <th className="px-4 py-3 text-xs font-semibold text-ink/80">Product</th>
              <th className="px-4 py-3 text-xs font-semibold text-ink/80 text-right">On hand</th>
              <th className="px-4 py-3 text-xs font-semibold text-ink/80 text-right">Reserved</th>
              <th className="px-4 py-3 text-xs font-semibold text-ink/80 text-right">Available</th>
              <th className="px-4 py-3 text-xs font-semibold text-ink/80">Status</th>
              <th className="px-4 py-3 text-xs font-semibold text-ink/80 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: 5 }).map((_, idx) => (
              <TableRowSkeleton key={idx} columns={6} />
            ))}
          </tbody>
        </table>
      </div>
    ) : (
      <div className="space-y-4">
        {Array.from({ length: 3 }).map((_, idx) => (
          <div
            key={idx}
            className="bg-white rounded-card border border-line p-4 space-y-4"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="space-y-2 flex-1">
                <Skeleton className="h-4 w-2/3 rounded-md" />
                <Skeleton className="h-3 w-1/3 rounded-md" />
              </div>
              <Skeleton className="h-6 w-20 rounded-full" />
            </div>
            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-line">
              <Skeleton className="h-9 w-full rounded-md" />
              <Skeleton className="h-9 w-full rounded-md" />
              <Skeleton className="h-9 w-full rounded-md" />
            </div>
            <div className="flex gap-2">
              <Skeleton className="h-9 flex-1 rounded-[10px]" />
              <Skeleton className="h-9 flex-1 rounded-[10px]" />
            </div>
          </div>
        ))}
      </div>
    )}
  </div>
);

const InventoryEmptyState: React.FC<{ onClearFilters: () => void }> = ({
  onClearFilters,
}) => (
  <div className="bg-white rounded-card border border-line px-6 py-12 text-center flex flex-col items-center gap-4">
    <div className="w-12 h-12 rounded-full bg-mint text-forest flex items-center justify-center">
      <PackageOpen aria-hidden="true" className="w-6 h-6 stroke-[1.75]" />
    </div>
    <div className="space-y-1 max-w-sm">
      <h2 className="font-heading text-lg font-normal text-ink">
        No variants match your filters
      </h2>
      <p className="font-sans text-sm text-muted">
        Try adjusting your search query or clearing your active filters.
      </p>
    </div>
    <Button
      variant="outline"
      size="sm"
      type="button"
      onClick={onClearFilters}
      className="font-sans"
    >
      Clear filters
    </Button>
  </div>
);

const PRIMARY_GREEN_BTN_CLASS =
  'inline-flex items-center justify-center gap-1.5 h-9 px-3.5 rounded-[10px] bg-forest text-white font-sans text-xs font-semibold hover:bg-primary-hover active:scale-[0.99] transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2 whitespace-nowrap disabled:opacity-50 disabled:pointer-events-none';

const FIELD_CLASS =
  'w-full bg-white border border-line rounded-[10px] px-3 py-2 font-sans text-sm text-ink placeholder:text-muted focus:outline-none focus:border-forest focus-visible:ring-2 focus-visible:ring-forest/30 transition-colors';

export const AdminInventoryPage: React.FC = () => {
  const demoMode = isDemoMode();
  const isDesktop = useIsDesktop();
  const { products, categories, adjustStock } = useAppStore();
  const toast = useToast();

  const [apiInventory, setApiInventory] = useState<AdminInventoryItem[]>([]);
  const [apiNextCursor, setApiNextCursor] = useState<string | null>(null);
  const [apiLowStockOnly, setApiLowStockOnly] = useState(false);
  const [apiLoading, setApiLoading] = useState(!demoMode);
  const [apiLoadingMore, setApiLoadingMore] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [apiRetryTick, setApiRetryTick] = useState(0);
  const [apiTarget, setApiTarget] = useState<AdminInventoryItem | null>(null);
  const [apiDelta, setApiDelta] = useState(0);
  const [apiReason, setApiReason] = useState('Manual adjustment');
  const [apiSaving, setApiSaving] = useState(false);

  const [historyItem, setHistoryItem] = useState<AdminInventoryItem | null>(null);
  const [movements, setMovements] = useState<AdminInventoryMovementItem[]>([]);
  const [movementsCursor, setMovementsCursor] = useState<string | null>(null);
  const [movementsLoading, setMovementsLoading] = useState(false);
  const [movementsLoadingMore, setMovementsLoadingMore] = useState(false);
  const [movementsError, setMovementsError] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<SortOption>('name-asc');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [stockStatusFilter, setStockStatusFilter] = useState<
    'all' | 'in-stock' | 'low-stock' | 'out-of-stock'
  >('all');

  // Adjustment Modal state (demo mode)
  const [targetProduct, setTargetProduct] = useState<Product | null>(null);
  const [adjustMode, setAdjustMode] = useState<'set' | 'delta'>('delta');
  const [adjustValue, setAdjustValue] = useState<number>(10);
  const [adjustReason, setAdjustReason] = useState('Morning harvest received');

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setApiLoading(true);
      setApiError(null);
      try {
        const res = await adminApi.getInventory({ low_stock: apiLowStockOnly, limit: 100 });
        if (!cancelled) {
          setApiInventory(res.items);
          setApiNextCursor(res.next_cursor);
        }
      } catch (err) {
        if (!cancelled) setApiError(err instanceof Error ? err.message : 'Failed to load inventory');
      } finally {
        if (!cancelled) setApiLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, apiLowStockOnly, apiRetryTick]);

  const handleLoadMoreInventory = async () => {
    if (!apiNextCursor || apiLoadingMore) return;
    setApiLoadingMore(true);
    try {
      const more = await adminApi.getInventory({
        low_stock: apiLowStockOnly,
        cursor: apiNextCursor,
        limit: 100,
      });
      setApiInventory((prev) => [...prev, ...more.items]);
      setApiNextCursor(more.next_cursor);
    } catch (err) {
      toast.error('Load failed', err instanceof Error ? err.message : 'Unable to load more inventory.');
    } finally {
      setApiLoadingMore(false);
    }
  };

  const handleOpenMovements = async (item: AdminInventoryItem) => {
    setHistoryItem(item);
    setMovements([]);
    setMovementsCursor(null);
    setMovementsError(null);
    setMovementsLoading(true);
    try {
      const res = await adminApi.getInventoryMovements(item.variant_id);
      setMovements(res.items);
      setMovementsCursor(res.next_cursor);
    } catch (err) {
      setMovementsError(err instanceof Error ? err.message : 'Failed to load movements');
    } finally {
      setMovementsLoading(false);
    }
  };

  const handleLoadMoreMovements = async () => {
    if (!historyItem || !movementsCursor || movementsLoadingMore) return;
    setMovementsLoadingMore(true);
    try {
      const more = await adminApi.getInventoryMovements(historyItem.variant_id, {
        cursor: movementsCursor,
      });
      setMovements((prev) => [...prev, ...more.items]);
      setMovementsCursor(more.next_cursor);
    } catch (err) {
      toast.error('Load failed', err instanceof Error ? err.message : 'Unable to load more movements.');
    } finally {
      setMovementsLoadingMore(false);
    }
  };

  const handleApiAdjust = async () => {
    if (!apiTarget || !apiReason.trim() || apiDelta === 0) return;
    setApiSaving(true);
    try {
      const updated = await adminApi.adjustInventory({
        variant_id: apiTarget.variant_id,
        delta: apiDelta,
        reason: apiReason.trim(),
      });
      setApiInventory((prev) =>
        prev.map((item) =>
          item.variant_id === updated.variant_id
            ? {
                ...item,
                on_hand: updated.on_hand,
                reserved: updated.reserved,
                available: updated.available ?? Math.max(0, updated.on_hand - updated.reserved),
              }
            : item
        )
      );
      setApiTarget(null);
      toast.success('Inventory updated');
    } catch (err) {
      toast.error('Adjustment failed', err instanceof Error ? err.message : 'Please try again.');
    } finally {
      setApiSaving(false);
    }
  };

  const apiSummary = useMemo(() => {
    let lowStockCount = 0;
    let outOfStockCount = 0;
    for (const item of apiInventory) {
      const available = item.available ?? Math.max(0, item.on_hand - item.reserved);
      const status = getStockStatus(available);
      if (status === 'Out of Stock') outOfStockCount += 1;
      else if (status === 'Low Stock') lowStockCount += 1;
    }
    return {
      totalVariants: apiInventory.length,
      lowStockCount,
      outOfStockCount,
    };
  }, [apiInventory]);

  const filteredApiInventory = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    const list = apiInventory.filter((item) => {
      if (!query) return true;
      const matchesName = item.product_name.toLowerCase().includes(query);
      const matchesSku = item.sku ? item.sku.toLowerCase().includes(query) : false;
      return matchesName || matchesSku;
    });

    return [...list].sort((a, b) => {
      const aAvailable = a.available ?? Math.max(0, a.on_hand - a.reserved);
      const bAvailable = b.available ?? Math.max(0, b.on_hand - b.reserved);
      switch (sortBy) {
        case 'name-desc':
          return b.product_name.localeCompare(a.product_name);
        case 'available-asc':
          return aAvailable - bAvailable || a.product_name.localeCompare(b.product_name);
        case 'available-desc':
          return bAvailable - aAvailable || a.product_name.localeCompare(b.product_name);
        case 'name-asc':
        default:
          return a.product_name.localeCompare(b.product_name);
      }
    });
  }, [apiInventory, searchQuery, sortBy]);

  const demoSummary = useMemo(() => {
    let lowStockCount = 0;
    let outOfStockCount = 0;
    for (const product of products) {
      const status = getStockStatus(product.stockQuantity);
      if (status === 'Out of Stock') outOfStockCount += 1;
      else if (status === 'Low Stock') lowStockCount += 1;
    }
    return {
      totalVariants: products.length,
      lowStockCount,
      outOfStockCount,
    };
  }, [products]);

  const filteredProducts = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    const list = products.filter((p) => {
      if (query) {
        if (!p.name.toLowerCase().includes(query) && !p.id.toLowerCase().includes(query)) {
          return false;
        }
      }

      if (categoryFilter !== 'all' && p.categoryId !== categoryFilter) {
        return false;
      }

      const status = getStockStatus(p.stockQuantity);
      if (stockStatusFilter === 'in-stock' && status !== 'In Stock') return false;
      if (stockStatusFilter === 'low-stock' && status !== 'Low Stock') return false;
      if (stockStatusFilter === 'out-of-stock' && status !== 'Out of Stock') return false;

      return true;
    });

    return [...list].sort((a, b) => {
      switch (sortBy) {
        case 'name-desc':
          return b.name.localeCompare(a.name);
        case 'available-asc':
          return a.stockQuantity - b.stockQuantity || a.name.localeCompare(b.name);
        case 'available-desc':
          return b.stockQuantity - a.stockQuantity || a.name.localeCompare(b.name);
        case 'name-asc':
        default:
          return a.name.localeCompare(b.name);
      }
    });
  }, [products, searchQuery, categoryFilter, stockStatusFilter, sortBy]);

  const openApiAdjust = (item: AdminInventoryItem) => {
    setApiTarget(item);
    setApiDelta(10);
    setApiReason('Morning stock arrival');
  };

  const clearApiFilters = () => {
    setSearchQuery('');
    setApiLowStockOnly(false);
    setSortBy('name-asc');
  };

  const clearDemoFilters = () => {
    setSearchQuery('');
    setCategoryFilter('all');
    setStockStatusFilter('all');
    setSortBy('name-asc');
  };

  if (!demoMode) {
    return (
      <div className="space-y-6 pb-16">
        <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
          <div>
            <h1 className="font-heading text-2xl sm:text-3xl font-normal text-ink">
              Farm Inventory
            </h1>
            <p className="font-sans text-sm text-muted mt-2 tabular-nums">
              {apiLoading
                ? 'Loading variant balances…'
                : `${filteredApiInventory.length} of ${apiInventory.length} ${
                    apiInventory.length === 1 ? 'variant' : 'variants'
                  } shown`}
            </p>
          </div>
        </header>

        <SummaryStrip
          totalVariants={apiSummary.totalVariants}
          lowStockCount={apiSummary.lowStockCount}
          outOfStockCount={apiSummary.outOfStockCount}
          loading={apiLoading}
        />

        <div className="bg-white rounded-card border border-line p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="relative flex-1 max-w-md">
            <label htmlFor="inventory-search" className="sr-only">
              Search inventory by product name or SKU
            </label>
            <Search
              aria-hidden="true"
              className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
            />
            <input
              id="inventory-search"
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by product name or SKU..."
              className={cn(FIELD_CLASS, 'pl-10 pr-9 h-10 py-0')}
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery('')}
                aria-label="Clear search"
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded text-muted hover:text-ink hover:bg-cream focus:outline-none focus-visible:ring-2 focus-visible:ring-forest"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-2">
              <label htmlFor="inventory-sort" className="sr-only">
                Sort inventory
              </label>
              <select
                id="inventory-sort"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as SortOption)}
                className="h-10 bg-white border border-line rounded-[10px] px-3 font-sans text-sm text-ink focus:outline-none focus:border-forest focus-visible:ring-2 focus-visible:ring-forest/30 cursor-pointer"
              >
                <option value="name-asc">Sort: Name (A–Z)</option>
                <option value="name-desc">Sort: Name (Z–A)</option>
                <option value="available-asc">Sort: Available (Low to high)</option>
                <option value="available-desc">Sort: Available (High to low)</option>
              </select>
            </div>

            <LowStockToggle
              id="api-low-stock-toggle"
              checked={apiLowStockOnly}
              onChange={setApiLowStockOnly}
            />
          </div>
        </div>

        {apiLoading ? (
          <InventoryLoadingView isDesktop={isDesktop} />
        ) : apiError ? (
          <ErrorState message={apiError} onRetry={() => setApiRetryTick((t) => t + 1)} />
        ) : filteredApiInventory.length === 0 ? (
          <InventoryEmptyState onClearFilters={clearApiFilters} />
        ) : isDesktop ? (
          <div className="bg-white rounded-card border border-line overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left font-sans text-sm border-collapse">
                <thead className="bg-cream border-b border-line">
                  <tr>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Product
                    </th>
                    <th
                      scope="col"
                      className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                    >
                      On hand
                    </th>
                    <th
                      scope="col"
                      className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                    >
                      Reserved
                    </th>
                    <th
                      scope="col"
                      className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                    >
                      Available
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Status
                    </th>
                    <th
                      scope="col"
                      className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                    >
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {filteredApiInventory.map((item) => {
                    const available = item.available ?? Math.max(0, item.on_hand - item.reserved);
                    return (
                      <tr
                        key={item.variant_id}
                        className="hover:bg-cream/80 transition-colors"
                      >
                        <td className="px-4 py-4">
                          <div className="min-w-0">
                            <p className="font-sans font-medium text-ink leading-snug">
                              {item.product_name} ({item.unit})
                            </p>
                            {item.sku ? (
                              <p className="font-mono text-xs text-muted mt-0.5">{item.sku}</p>
                            ) : null}
                          </div>
                        </td>
                        <td className="px-4 py-4 text-right font-sans text-ink tabular-nums">
                          {item.on_hand}
                        </td>
                        <td className="px-4 py-4 text-right font-sans text-muted tabular-nums">
                          {item.reserved}
                        </td>
                        <td className="px-4 py-4 text-right font-sans font-semibold text-ink tabular-nums">
                          {available}
                        </td>
                        <td className="px-4 py-4">
                          <InventoryStatusBadge available={available} />
                        </td>
                        <td className="px-4 py-4 text-right">
                          <div className="inline-flex items-center justify-end gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              type="button"
                              onClick={() => handleOpenMovements(item)}
                              icon={<History aria-hidden="true" className="w-3.5 h-3.5" />}
                              className="font-sans whitespace-nowrap"
                            >
                              History
                            </Button>
                            <button
                              type="button"
                              onClick={() => openApiAdjust(item)}
                              className={PRIMARY_GREEN_BTN_CLASS}
                            >
                              <SlidersHorizontal aria-hidden="true" className="w-3.5 h-3.5" />
                              <span>Adjust</span>
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredApiInventory.map((item) => {
              const available = item.available ?? Math.max(0, item.on_hand - item.reserved);
              return (
                <article
                  key={item.variant_id}
                  className="bg-white rounded-card border border-line p-4 space-y-4"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <h2 className="font-sans text-sm font-semibold text-ink leading-snug">
                        {item.product_name} ({item.unit})
                      </h2>
                      {item.sku ? (
                        <p className="font-mono text-xs text-muted mt-0.5">{item.sku}</p>
                      ) : null}
                    </div>
                    <InventoryStatusBadge available={available} />
                  </div>

                  <dl className="grid grid-cols-3 gap-2 pt-3 border-t border-line font-sans">
                    <div className="text-right">
                      <dt className="text-xs text-muted">On hand</dt>
                      <dd className="text-sm font-medium text-ink tabular-nums mt-0.5">
                        {item.on_hand}
                      </dd>
                    </div>
                    <div className="text-right">
                      <dt className="text-xs text-muted">Reserved</dt>
                      <dd className="text-sm font-medium text-muted tabular-nums mt-0.5">
                        {item.reserved}
                      </dd>
                    </div>
                    <div className="text-right">
                      <dt className="text-xs text-muted">Available</dt>
                      <dd className="text-sm font-semibold text-ink tabular-nums mt-0.5">
                        {available}
                      </dd>
                    </div>
                  </dl>

                  <div className="flex items-center gap-2 pt-1">
                    <Button
                      variant="outline"
                      size="sm"
                      type="button"
                      onClick={() => handleOpenMovements(item)}
                      icon={<History aria-hidden="true" className="w-3.5 h-3.5" />}
                      className="flex-1 font-sans"
                    >
                      History
                    </Button>
                    <button
                      type="button"
                      onClick={() => openApiAdjust(item)}
                      className={cn(PRIMARY_GREEN_BTN_CLASS, 'flex-1')}
                    >
                      <SlidersHorizontal aria-hidden="true" className="w-3.5 h-3.5" />
                      <span>Adjust</span>
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}

        {apiNextCursor && !apiLoading && (
          <div className="flex justify-center sm:justify-start">
            <Button
              variant="outline"
              size="sm"
              type="button"
              isLoading={apiLoadingMore}
              onClick={handleLoadMoreInventory}
              className="font-sans"
            >
              Load more
            </Button>
          </div>
        )}

        {apiTarget && (
          <Modal
            isOpen={true}
            onClose={() => setApiTarget(null)}
            title={`Adjust ${apiTarget.product_name}`}
          >
            <div className="space-y-4 font-sans">
              <div className="grid grid-cols-3 gap-2 p-4 bg-cream rounded-[10px] border border-line">
                <div className="text-right">
                  <p className="text-xs text-muted">On hand</p>
                  <p className="text-sm font-semibold text-ink tabular-nums mt-0.5">
                    {apiTarget.on_hand}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-muted">Reserved</p>
                  <p className="text-sm font-medium text-muted tabular-nums mt-0.5">
                    {apiTarget.reserved}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-muted">Available</p>
                  <p className="text-sm font-semibold text-ink tabular-nums mt-0.5">
                    {apiTarget.available ?? Math.max(0, apiTarget.on_hand - apiTarget.reserved)}
                  </p>
                </div>
              </div>

              <label className="block text-xs font-medium text-ink">
                Delta (+/-)
                <input
                  type="number"
                  value={apiDelta}
                  onChange={(e) => setApiDelta(Number(e.target.value))}
                  className={cn(FIELD_CLASS, 'mt-1 tabular-nums')}
                />
              </label>

              <label className="block text-xs font-medium text-ink">
                Reason
                <input
                  type="text"
                  value={apiReason}
                  onChange={(e) => setApiReason(e.target.value)}
                  className={cn(FIELD_CLASS, 'mt-1')}
                />
              </label>

              <div className="flex items-center justify-end gap-2 pt-2">
                <Button
                  variant="outline"
                  size="sm"
                  type="button"
                  onClick={() => setApiTarget(null)}
                  className="font-sans"
                >
                  Cancel
                </Button>
                <button
                  type="button"
                  disabled={apiSaving || !apiReason.trim() || apiDelta === 0}
                  onClick={handleApiAdjust}
                  className={PRIMARY_GREEN_BTN_CLASS}
                >
                  {apiSaving ? 'Saving…' : 'Save Adjustment'}
                </button>
              </div>
            </div>
          </Modal>
        )}

        {historyItem && (
          <Modal
            isOpen={true}
            onClose={() => setHistoryItem(null)}
            title={`Movement History • ${historyItem.product_name} (${historyItem.unit})`}
            maxWidth="lg"
          >
            <div className="space-y-4 font-sans text-xs">
              {movementsLoading ? (
                <div role="status" aria-busy="true" aria-label="Loading movement history" className="space-y-2">
                  <Skeleton className="h-14 w-full rounded-[10px]" />
                  <Skeleton className="h-14 w-full rounded-[10px]" />
                  <Skeleton className="h-14 w-full rounded-[10px]" />
                </div>
              ) : movementsError ? (
                <ErrorState message={movementsError} onRetry={() => handleOpenMovements(historyItem)} />
              ) : movements.length === 0 ? (
                <p className="text-muted py-6 text-center text-sm">
                  No inventory movements recorded yet.
                </p>
              ) : (
                <div className="divide-y divide-line border border-line rounded-[10px] overflow-hidden">
                  {movements.map((mv) => (
                    <div key={mv.id} className="p-4 flex items-start justify-between gap-4 bg-white">
                      <div className="space-y-1 min-w-0">
                        <p className="font-semibold text-ink tabular-nums">
                          {mv.movement_type} ({mv.delta_on_hand >= 0 ? `+${mv.delta_on_hand}` : mv.delta_on_hand})
                        </p>
                        <p className="text-ink text-sm">{mv.reason}</p>
                        {mv.reference_type && (
                          <p className="text-xs text-muted">
                            Ref: {mv.reference_type}
                            {mv.reference_id ? ` (${mv.reference_id})` : ''}
                          </p>
                        )}
                      </div>
                      <div className="text-right text-xs text-muted shrink-0 space-y-1">
                        <p className="font-medium text-ink tabular-nums">
                          On hand: {mv.resulting_on_hand}
                        </p>
                        <p className="tabular-nums">{formatDateTime(mv.created_at)}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {movementsCursor && (
                <Button
                  variant="outline"
                  size="sm"
                  type="button"
                  isLoading={movementsLoadingMore}
                  onClick={handleLoadMoreMovements}
                  className="font-sans"
                >
                  Load more movements
                </Button>
              )}
            </div>
          </Modal>
        )}
      </div>
    );
  }

  const handleOpenAdjust = (p: Product) => {
    setTargetProduct(p);
    setAdjustMode('delta');
    setAdjustValue(10);
    setAdjustReason('Morning harvest arrival');
  };

  const handleSaveAdjustment = () => {
    if (!targetProduct) return;

    let newStock = targetProduct.stockQuantity;
    if (adjustMode === 'set') {
      newStock = Math.max(0, adjustValue);
    } else {
      newStock = Math.max(0, targetProduct.stockQuantity + adjustValue);
    }

    adjustStock(targetProduct.id, newStock, adjustReason);
    toast.success(
      'Inventory Updated',
      `${targetProduct.name} stock changed to ${newStock} units.`
    );
    setTargetProduct(null);
  };

  return (
    <div className="space-y-6 pb-16">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
        <div>
          <h1 className="font-heading text-2xl sm:text-3xl font-normal text-ink">
            Farm Inventory
          </h1>
          <p className="font-sans text-sm text-muted mt-2 tabular-nums">
            {filteredProducts.length} of {products.length}{' '}
            {products.length === 1 ? 'variant' : 'variants'} shown
          </p>
        </div>
      </header>

      <SummaryStrip
        totalVariants={demoSummary.totalVariants}
        lowStockCount={demoSummary.lowStockCount}
        outOfStockCount={demoSummary.outOfStockCount}
      />

      <div className="bg-white rounded-card border border-line p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="relative flex-1 max-w-md">
          <label htmlFor="demo-inventory-search" className="sr-only">
            Search inventory by product name or SKU
          </label>
          <Search
            aria-hidden="true"
            className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
          />
          <input
            id="demo-inventory-search"
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by product name or SKU..."
            className={cn(FIELD_CLASS, 'pl-10 pr-9 h-10 py-0')}
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => setSearchQuery('')}
              aria-label="Clear search"
              className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded text-muted hover:text-ink hover:bg-cream focus:outline-none focus-visible:ring-2 focus-visible:ring-forest"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <label htmlFor="demo-category-filter" className="sr-only">
              Filter by category
            </label>
            <select
              id="demo-category-filter"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="h-10 bg-white border border-line rounded-[10px] px-3 font-sans text-sm text-ink focus:outline-none focus:border-forest focus-visible:ring-2 focus-visible:ring-forest/30 cursor-pointer"
            >
              <option value="all">All Categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="demo-inventory-sort" className="sr-only">
              Sort inventory
            </label>
            <select
              id="demo-inventory-sort"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortOption)}
              className="h-10 bg-white border border-line rounded-[10px] px-3 font-sans text-sm text-ink focus:outline-none focus:border-forest focus-visible:ring-2 focus-visible:ring-forest/30 cursor-pointer"
            >
              <option value="name-asc">Sort: Name (A–Z)</option>
              <option value="name-desc">Sort: Name (Z–A)</option>
              <option value="available-asc">Sort: Available (Low to high)</option>
              <option value="available-desc">Sort: Available (High to low)</option>
            </select>
          </div>

          <LowStockToggle
            id="demo-low-stock-toggle"
            checked={stockStatusFilter === 'low-stock'}
            onChange={(checked) => setStockStatusFilter(checked ? 'low-stock' : 'all')}
          />
        </div>
      </div>

      {filteredProducts.length === 0 ? (
        <InventoryEmptyState onClearFilters={clearDemoFilters} />
      ) : isDesktop ? (
        <div className="bg-white rounded-card border border-line overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left font-sans text-sm border-collapse">
              <thead className="bg-cream border-b border-line">
                <tr>
                  <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                    Product
                  </th>
                  <th
                    scope="col"
                    className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                  >
                    On hand
                  </th>
                  <th
                    scope="col"
                    className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                  >
                    Reserved
                  </th>
                  <th
                    scope="col"
                    className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                  >
                    Available
                  </th>
                  <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                    Status
                  </th>
                  <th
                    scope="col"
                    className="px-4 py-3 text-xs font-semibold text-ink/80 text-right whitespace-nowrap"
                  >
                    Actions
                  </th>
                </tr>
              </thead>

              <tbody className="divide-y divide-line">
                {filteredProducts.map((p) => {
                  const img = getProductImageUrl(p.id, p.image);
                  return (
                    <tr key={p.id} className="hover:bg-cream/80 transition-colors">
                      <td className="px-4 py-4">
                        <div className="flex items-center gap-3 min-w-0">
                          <img
                            src={img}
                            alt={p.name}
                            className="w-10 h-10 rounded-[8px] object-cover bg-cream border border-line shrink-0"
                          />
                          <div className="min-w-0">
                            <p className="font-sans font-medium text-ink truncate">
                              {p.name} ({p.unitLabel})
                            </p>
                            <p className="font-mono text-xs text-muted mt-0.5">{p.id}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-4 text-right font-sans text-ink tabular-nums">
                        {p.stockQuantity}
                      </td>
                      <td className="px-4 py-4 text-right font-sans text-muted tabular-nums">
                        —
                      </td>
                      <td className="px-4 py-4 text-right font-sans font-semibold text-ink tabular-nums">
                        {p.stockQuantity}
                      </td>
                      <td className="px-4 py-4">
                        <InventoryStatusBadge available={p.stockQuantity} />
                      </td>
                      <td className="px-4 py-4 text-right">
                        <button
                          type="button"
                          onClick={() => handleOpenAdjust(p)}
                          className={PRIMARY_GREEN_BTN_CLASS}
                        >
                          <SlidersHorizontal aria-hidden="true" className="w-3.5 h-3.5" />
                          <span>Adjust</span>
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredProducts.map((p) => {
            const img = getProductImageUrl(p.id, p.image);
            return (
              <article
                key={p.id}
                className="bg-white rounded-card border border-line p-4 space-y-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3 min-w-0">
                    <img
                      src={img}
                      alt={p.name}
                      className="w-10 h-10 rounded-[8px] object-cover bg-cream border border-line shrink-0"
                    />
                    <div className="min-w-0">
                      <h2 className="font-sans text-sm font-semibold text-ink leading-snug">
                        {p.name} ({p.unitLabel})
                      </h2>
                      <p className="font-mono text-xs text-muted mt-0.5">{p.id}</p>
                    </div>
                  </div>
                  <InventoryStatusBadge available={p.stockQuantity} />
                </div>

                <dl className="grid grid-cols-3 gap-2 pt-3 border-t border-line font-sans">
                  <div className="text-right">
                    <dt className="text-xs text-muted">On hand</dt>
                    <dd className="text-sm font-medium text-ink tabular-nums mt-0.5">
                      {p.stockQuantity}
                    </dd>
                  </div>
                  <div className="text-right">
                    <dt className="text-xs text-muted">Reserved</dt>
                    <dd className="text-sm font-medium text-muted tabular-nums mt-0.5">
                      —
                    </dd>
                  </div>
                  <div className="text-right">
                    <dt className="text-xs text-muted">Available</dt>
                    <dd className="text-sm font-semibold text-ink tabular-nums mt-0.5">
                      {p.stockQuantity}
                    </dd>
                  </div>
                </dl>

                <button
                  type="button"
                  onClick={() => handleOpenAdjust(p)}
                  className={cn(PRIMARY_GREEN_BTN_CLASS, 'w-full')}
                >
                  <SlidersHorizontal aria-hidden="true" className="w-3.5 h-3.5" />
                  <span>Adjust</span>
                </button>
              </article>
            );
          })}
        </div>
      )}

      {/* Stock Adjustment Modal */}
      <Modal
        isOpen={Boolean(targetProduct)}
        onClose={() => setTargetProduct(null)}
        title={targetProduct ? `Adjust Stock: ${targetProduct.name}` : 'Adjust Stock'}
        maxWidth="md"
      >
        {targetProduct && (
          <div className="space-y-4 font-sans text-xs">
            <div className="p-4 bg-cream rounded-[10px] border border-line flex justify-between">
              <div>
                <span className="text-muted block text-xs">Current Stock</span>
                <span className="font-semibold text-sm text-ink tabular-nums">
                  {targetProduct.stockQuantity} units
                </span>
              </div>
              <div className="text-right">
                <span className="text-muted block text-xs">Unit</span>
                <span className="text-sm text-ink">{targetProduct.unitLabel}</span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="font-medium text-ink block mb-1">Mode</label>
                <select
                  value={adjustMode}
                  onChange={(e) => setAdjustMode(e.target.value as 'set' | 'delta')}
                  className={FIELD_CLASS}
                >
                  <option value="delta">Add or Deduct (+/-)</option>
                  <option value="set">Set Exact Count</option>
                </select>
              </div>

              <div>
                <label className="font-medium text-ink block mb-1">
                  {adjustMode === 'set' ? 'New Quantity' : 'Delta (+/-)'}
                </label>
                <input
                  type="number"
                  value={adjustValue}
                  onChange={(e) => setAdjustValue(Number(e.target.value))}
                  className={cn(FIELD_CLASS, 'tabular-nums')}
                />
              </div>
            </div>

            <div>
              <label className="font-medium text-ink block mb-1">Adjustment Reason</label>
              <input
                type="text"
                value={adjustReason}
                onChange={(e) => setAdjustReason(e.target.value)}
                placeholder="e.g. Morning orchard harvest, damaged crates..."
                className={FIELD_CLASS}
              />
            </div>

            <div className="p-4 bg-mint/40 rounded-[10px] border border-line text-ink text-xs tabular-nums">
              Result: {targetProduct.stockQuantity} →{' '}
              <strong>
                {adjustMode === 'set'
                  ? Math.max(0, adjustValue)
                  : Math.max(0, targetProduct.stockQuantity + adjustValue)}{' '}
                units
              </strong>
            </div>

            <div className="flex gap-2 justify-end pt-2">
              <Button
                variant="outline"
                size="sm"
                type="button"
                onClick={() => setTargetProduct(null)}
                className="font-sans"
              >
                Cancel
              </Button>
              <button
                type="button"
                onClick={handleSaveAdjustment}
                className={PRIMARY_GREEN_BTN_CLASS}
              >
                Save Stock
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};
