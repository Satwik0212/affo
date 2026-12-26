import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAppStore } from '../../store/AppStoreContext';
import { adminApi } from '../../lib/api/admin';
import { isDemoMode } from '../../lib/api/config';
import type { OrderSummary } from '../../lib/api/orders';
import { ErrorState } from '../../components/ui/ErrorState';
import { OrderStatus } from '../../types';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Button } from '../../components/ui/Button';
import { useToast } from '../../components/ui/Toast';
import {
  AdminEmptyState,
  AdminPageHeader,
  AdminStatusPill,
  AdminSummaryStrip,
  AdminTableSkeleton,
  ADMIN_FIELD_CLASS,
  ADMIN_SELECT_CLASS,
  PRIMARY_GREEN_BTN_CLASS,
} from '../../components/admin/AdminPageUI';
import {
  formatAdminStatusLabel,
  getOrderStatusTone,
  useIsDesktop,
} from '../../components/admin/adminPageHelpers';
import { cn, formatCurrency, formatDateTime } from '../../lib/utils';
import {
  CheckCircle2,
  Clock,
  Search,
  ShoppingBag,
  X,
} from 'lucide-react';

type ApiOrderSort = 'newest' | 'oldest' | 'total-desc' | 'total-asc';

export const AdminOrdersPage: React.FC = () => {
  const demoMode = isDemoMode();
  const isDesktop = useIsDesktop();
  const navigate = useNavigate();
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const { orders } = useAppStore();

  const [apiOrders, setApiOrders] = useState<OrderSummary[]>([]);
  const [apiNextCursor, setApiNextCursor] = useState<string | null>(null);
  const [apiLoading, setApiLoading] = useState(!demoMode);
  const [apiLoadingMore, setApiLoadingMore] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [apiRetryTick, setApiRetryTick] = useState(0);
  const [apiSearchQuery, setApiSearchQuery] = useState('');
  const [apiStatusFilter, setApiStatusFilter] = useState('all');
  const [apiSortBy, setApiSortBy] = useState<ApiOrderSort>('newest');

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setApiLoading(true);
      setApiError(null);
      try {
        const res = await adminApi.getOrders();
        if (!cancelled) {
          setApiOrders(res.items);
          setApiNextCursor(res.next_cursor);
        }
      } catch (err) {
        if (!cancelled) setApiError(err instanceof Error ? err.message : 'Failed to load orders');
      } finally {
        if (!cancelled) setApiLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, apiRetryTick]);

  const urlStatus = (searchParams.get('status') as any) || 'all';
  const [selectedStatus, setSelectedStatus] = useState<'all' | OrderStatus>(urlStatus);
  const [searchQuery, setSearchQuery] = useState('');

  const statusList: Array<'all' | OrderStatus> = [
    'all',
    'Pending',
    'Confirmed',
    'Processing',
    'Out for Delivery',
    'Delivered',
    'Cancelled',
  ];

  const filteredOrders = useMemo(() => {
    return orders.filter((o) => {
      if (selectedStatus !== 'all' && o.orderStatus !== selectedStatus) {
        return false;
      }
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchId = o.id.toLowerCase().includes(q);
        const matchName = o.customerName?.toLowerCase().includes(q);
        const matchMobile = o.customerMobile?.toLowerCase().includes(q);
        if (!matchId && !matchName && !matchMobile) return false;
      }
      return true;
    });
  }, [orders, selectedStatus, searchQuery]);

  const apiSummaryItems = useMemo(() => {
    const delivered = apiOrders.filter((o) => o.status === 'delivered').length;
    const active = apiOrders.filter(
      (o) => !['delivered', 'cancelled', 'failed'].includes(o.status)
    ).length;
    return [
      {
        label: 'Total orders',
        value: apiOrders.length,
        hint: 'Across loaded orders',
        icon: ShoppingBag,
        tone: 'green' as const,
      },
      {
        label: 'In progress',
        value: active,
        hint: 'Pending or in fulfillment',
        icon: Clock,
        tone: active > 0 ? ('amber' as const) : ('neutral' as const),
      },
      {
        label: 'Delivered',
        value: delivered,
        hint: 'Completed orders',
        icon: CheckCircle2,
        tone: 'green' as const,
      },
    ];
  }, [apiOrders]);

  const apiStatusOptions = useMemo(() => {
    const unique = new Set(apiOrders.map((o) => o.status));
    return Array.from(unique).sort();
  }, [apiOrders]);

  const filteredApiOrders = useMemo(() => {
    const q = apiSearchQuery.trim().toLowerCase();
    const list = apiOrders.filter((o) => {
      if (apiStatusFilter !== 'all' && o.status !== apiStatusFilter) return false;
      if (q && !o.number.toLowerCase().includes(q) && !o.id.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });

    return [...list].sort((a, b) => {
      switch (apiSortBy) {
        case 'oldest':
          return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
        case 'total-desc':
          return b.total.amount_minor - a.total.amount_minor;
        case 'total-asc':
          return a.total.amount_minor - b.total.amount_minor;
        case 'newest':
        default:
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      }
    });
  }, [apiOrders, apiSearchQuery, apiStatusFilter, apiSortBy]);

  if (!demoMode) {
    const handleClearApiFilters = () => {
      setApiSearchQuery('');
      setApiStatusFilter('all');
      setApiSortBy('newest');
    };

    return (
      <div className="space-y-6 pb-16">
        <AdminPageHeader
          title="Orders Queue"
          subtitle={
            apiLoading
              ? 'Loading orders…'
              : `${filteredApiOrders.length} of ${apiOrders.length} ${
                  apiOrders.length === 1 ? 'order' : 'orders'
                } shown`
          }
        />

        <AdminSummaryStrip
          ariaLabel="Orders summary"
          items={apiSummaryItems}
          loading={apiLoading}
        />

        <div className="bg-white rounded-card border border-line p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="relative flex-1 max-w-md">
            <label htmlFor="api-orders-search" className="sr-only">
              Search orders by order number
            </label>
            <Search
              aria-hidden="true"
              className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
            />
            <input
              id="api-orders-search"
              type="search"
              value={apiSearchQuery}
              onChange={(e) => setApiSearchQuery(e.target.value)}
              placeholder="Search by order number..."
              className={cn(ADMIN_FIELD_CLASS, 'pl-10 pr-9 h-10 py-0')}
            />
            {apiSearchQuery && (
              <button
                type="button"
                onClick={() => setApiSearchQuery('')}
                aria-label="Clear search"
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded text-muted hover:text-ink hover:bg-cream focus:outline-none focus-visible:ring-2 focus-visible:ring-forest"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <select
              aria-label="Filter orders by status"
              value={apiStatusFilter}
              onChange={(e) => setApiStatusFilter(e.target.value)}
              className={ADMIN_SELECT_CLASS}
            >
              <option value="all">All statuses</option>
              {apiStatusOptions.map((st) => (
                <option key={st} value={st}>
                  {formatAdminStatusLabel(st)}
                </option>
              ))}
            </select>

            <select
              aria-label="Sort orders"
              value={apiSortBy}
              onChange={(e) => setApiSortBy(e.target.value as ApiOrderSort)}
              className={ADMIN_SELECT_CLASS}
            >
              <option value="newest">Sort: Newest first</option>
              <option value="oldest">Sort: Oldest first</option>
              <option value="total-desc">Sort: Total (High to low)</option>
              <option value="total-asc">Sort: Total (Low to high)</option>
            </select>
          </div>
        </div>

        {apiLoading ? (
          <AdminTableSkeleton
            isDesktop={isDesktop}
            headers={['Order', 'Created', 'Payment', 'Status', 'Total', 'Actions']}
            label="Loading orders"
          />
        ) : apiError ? (
          <ErrorState message={apiError} onRetry={() => setApiRetryTick((t) => t + 1)} />
        ) : filteredApiOrders.length === 0 ? (
          <AdminEmptyState
            title="No orders match your filters"
            description="Try adjusting your search query or status filter."
            actionLabel="Clear filters"
            onAction={handleClearApiFilters}
            icon={ShoppingBag}
          />
        ) : isDesktop ? (
          <div className="bg-white rounded-card border border-line overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left font-sans text-sm border-collapse">
                <thead className="bg-cream border-b border-line">
                  <tr>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Order
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Created
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Payment
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Status
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80 text-right">
                      Total
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80 text-right">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {filteredApiOrders.map((ord) => (
                    <tr key={ord.id} className="hover:bg-cream/80 transition-colors">
                      <td className="px-4 py-4">
                        <span className="font-mono text-xs font-semibold text-ink">
                          {ord.number}
                        </span>
                      </td>
                      <td className="px-4 py-4 font-sans text-xs text-muted tabular-nums whitespace-nowrap">
                        {formatDateTime(ord.created_at)}
                      </td>
                      <td className="px-4 py-4">
                        <AdminStatusPill
                          label={formatAdminStatusLabel(ord.payment_status)}
                          tone={getOrderStatusTone(ord.payment_status)}
                        />
                      </td>
                      <td className="px-4 py-4">
                        <AdminStatusPill
                          label={formatAdminStatusLabel(ord.status)}
                          tone={getOrderStatusTone(ord.status)}
                        />
                      </td>
                      <td className="px-4 py-4 text-right font-sans font-semibold text-ink tabular-nums whitespace-nowrap">
                        {formatCurrency(ord.total.amount_minor / 100)}
                      </td>
                      <td className="px-4 py-4 text-right">
                        <button
                          type="button"
                          onClick={() => navigate(`/admin/orders/${encodeURIComponent(ord.id)}`)}
                          className={PRIMARY_GREEN_BTN_CLASS}
                        >
                          Manage
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredApiOrders.map((ord) => (
              <article
                key={ord.id}
                className="bg-white rounded-card border border-line p-4 space-y-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-mono text-sm font-semibold text-ink truncate">
                      {ord.number}
                    </p>
                    <p className="font-sans text-xs text-muted mt-0.5 tabular-nums">
                      {formatDateTime(ord.created_at)}
                    </p>
                  </div>
                  <p className="font-sans text-sm font-semibold text-ink tabular-nums shrink-0">
                    {formatCurrency(ord.total.amount_minor / 100)}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2 pt-3 border-t border-line">
                  <AdminStatusPill
                    label={formatAdminStatusLabel(ord.status)}
                    tone={getOrderStatusTone(ord.status)}
                  />
                  <AdminStatusPill
                    label={formatAdminStatusLabel(ord.payment_status)}
                    tone={getOrderStatusTone(ord.payment_status)}
                  />
                </div>
                <button
                  type="button"
                  onClick={() => navigate(`/admin/orders/${encodeURIComponent(ord.id)}`)}
                  className={cn(PRIMARY_GREEN_BTN_CLASS, 'w-full')}
                >
                  Manage
                </button>
              </article>
            ))}
          </div>
        )}

        {apiNextCursor && !apiLoading && (
          <div className="flex justify-center sm:justify-start">
            <Button
              variant="outline"
              size="sm"
              type="button"
              isLoading={apiLoadingMore}
              onClick={async () => {
                setApiLoadingMore(true);
                try {
                  const more = await adminApi.getOrders({ cursor: apiNextCursor });
                  setApiOrders((prev) => [...prev, ...more.items]);
                  setApiNextCursor(more.next_cursor);
                } catch (err) {
                  toast.error(
                    'Load failed',
                    err instanceof Error ? err.message : 'Unable to load more orders.'
                  );
                } finally {
                  setApiLoadingMore(false);
                }
              }}
              className="font-sans"
            >
              Load more
            </Button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-20">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-line">
        <div>
          <h1 className="font-heading text-2xl sm:text-3xl font-normal text-ink">
            Orders Queue
          </h1>
          <p className="font-sans text-sm text-muted mt-1 tabular-nums">
            {orders.length} total orders recorded • Real-time fulfillment queue
          </p>
        </div>
      </div>

      {/* Filter Tabs & Search */}
      <div className="bg-white rounded-card border border-line p-3 sm:p-4 flex flex-col md:flex-row items-center justify-between gap-3">
        {/* Status Tabs */}
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar w-full md:w-auto py-0.5">
          {statusList.map((st) => {
            const count =
              st === 'all'
                ? orders.length
                : orders.filter((o) => o.orderStatus === st).length;

            return (
              <button
                key={st}
                onClick={() => {
                  setSelectedStatus(st);
                  if (st === 'all') {
                    searchParams.delete('status');
                  } else {
                    searchParams.set('status', st);
                  }
                  setSearchParams(searchParams);
                }}
                className={`px-3 py-1.5 rounded-[8px] text-xs capitalize shrink-0 transition-colors flex items-center gap-1.5 ${
                  selectedStatus === st
                    ? 'bg-forest text-white font-medium'
                    : 'bg-cream/50 text-muted hover:text-ink border border-line'
                }`}
              >
                <span>{st}</span>
                <span className={`text-[10px] font-mono px-1.5 rounded-full ${
                  selectedStatus === st ? 'bg-white/20 text-white' : 'bg-white text-muted border border-line/60'
                }`}>
                  {count}
                </span>
              </button>
            );
          })}
        </div>

        {/* Search */}
        <div className="relative w-full md:w-64">
          <Search className="w-3.5 h-3.5 text-muted absolute left-3.5 top-3 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search order ID or phone..."
            className="w-full bg-cream/50 border border-line rounded-[10px] pl-9 pr-3 py-1.5 text-xs text-ink placeholder:text-muted focus:outline-none focus:border-forest"
          />
        </div>
      </div>

      {/* Orders Table */}
      <div className="bg-white rounded-card border border-line overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#FAFBF8] border-b border-line text-muted font-mono uppercase text-[10px] tracking-wider select-none">
              <tr>
                <th className="p-3.5 font-normal">Order</th>
                <th className="p-3.5 font-normal">Customer</th>
                <th className="p-3.5 font-normal">Items</th>
                <th className="p-3.5 font-normal">Slot</th>
                <th className="p-3.5 font-normal">Total</th>
                <th className="p-3.5 font-normal">Payment</th>
                <th className="p-3.5 font-normal">Status</th>
                <th className="p-3.5 text-right font-normal">Action</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-line">
              {filteredOrders.length === 0 ? (
                <tr>
                  <td colSpan={8} className="p-12 text-center text-muted">
                    No orders matching selected status or query.
                  </td>
                </tr>
              ) : (
                filteredOrders.map((o) => (
                  <tr
                    key={o.id}
                    onClick={() => navigate(`/admin/orders/${o.id}`)}
                    className="hover:bg-[#FBFBF9] cursor-pointer transition-colors h-[52px]"
                  >
                    <td className="p-3.5">
                      <span className="font-mono font-medium text-ink block">{o.id}</span>
                      <span className="text-[11px] text-muted font-mono">{formatDateTime(o.createdAt)}</span>
                    </td>

                    <td className="p-3.5">
                      <div className="font-medium text-ink">{o.customerName}</div>
                      <div className="text-[11px] text-muted font-mono">{o.customerMobile}</div>
                    </td>

                    <td className="p-3.5 text-muted">
                      <span className="font-mono text-ink">{o.items.length} items</span>
                      <span className="text-[11px] text-muted block truncate max-w-[150px]">
                        {o.items.map((i) => i.name).join(', ')}
                      </span>
                    </td>

                    <td className="p-3.5 text-[11px] text-muted font-mono">
                      {o.deliverySlot || 'Morning 6–9 AM'}
                    </td>

                    <td className="p-3.5 font-mono font-medium text-ink tabular-nums">
                      {formatCurrency(o.total)}
                    </td>

                    <td className="p-3.5">
                      <div className="text-ink font-mono uppercase text-[11px]">
                        {o.paymentMethod}
                      </div>
                      <div className="text-[10px] text-muted font-mono">{o.paymentStatus}</div>
                    </td>

                    <td className="p-3.5">
                      <StatusBadge status={o.orderStatus} size="sm" />
                    </td>

                    <td className="p-3.5 text-right">
                      <span className="text-forest hover:underline text-xs font-mono">
                        Manage →
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
