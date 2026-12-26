import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '../../store/AppStoreContext';
import {
  adminApi,
  type AdminCustomerDetail,
  type AdminCustomerStatusFilter,
  type AdminCustomerSummary,
} from '../../lib/api/admin';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { Customer } from '../../types';
import { Button } from '../../components/ui/Button';
import { Drawer } from '../../components/ui/Drawer';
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
import { cn, formatCurrency, formatDate, formatDateTime } from '../../lib/utils';
import {
  AlertCircle,
  Search,
  MapPin,
  ShoppingBag,
  Users,
  UserCheck,
  UserX,
  X,
} from 'lucide-react';

export const AdminCustomersPage: React.FC = () => {
  const demoMode = isDemoMode();
  const isDesktop = useIsDesktop();
  const navigate = useNavigate();
  const { customers, orders } = useAppStore();
  const toast = useToast();

  const [apiCustomers, setApiCustomers] = useState<AdminCustomerSummary[]>([]);
  const [apiSearchQuery, setApiSearchQuery] = useState('');
  const [apiStatusFilter, setApiStatusFilter] = useState<AdminCustomerStatusFilter | 'all'>('all');
  const [apiNextCursor, setApiNextCursor] = useState<string | null>(null);
  const [apiLoadingMore, setApiLoadingMore] = useState(false);
  const [apiLoading, setApiLoading] = useState(!demoMode);
  const [apiError, setApiError] = useState<string | null>(null);
  const [apiRetryTick, setApiRetryTick] = useState(0);

  const [selectedApiDetail, setSelectedApiDetail] = useState<AdminCustomerDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [statusReason, setStatusReason] = useState('');
  const [statusSubmitting, setStatusSubmitting] = useState(false);
  const [statusActionError, setStatusActionError] = useState<string | null>(null);
  const [deletionReason, setDeletionReason] = useState('');
  const [resolvingRequestId, setResolvingRequestId] = useState<string | null>(null);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setApiLoading(true);
      setApiError(null);
      try {
        const res = await adminApi.getCustomers({
          query: apiSearchQuery,
          status: apiStatusFilter,
          limit: 20,
        });
        if (!cancelled) {
          setApiCustomers(res.items);
          setApiNextCursor(res.next_cursor ?? null);
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 401) {
            navigate('/admin/login', { replace: true });
            return;
          }
          setApiError(err instanceof Error ? err.message : 'Failed to load customers');
        }
      } finally {
        if (!cancelled) setApiLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, apiSearchQuery, apiStatusFilter, apiRetryTick, navigate]);

  const handleLoadMoreApiCustomers = async () => {
    if (!apiNextCursor || apiLoadingMore) return;
    setApiLoadingMore(true);
    try {
      const res = await adminApi.getCustomers({
        query: apiSearchQuery,
        status: apiStatusFilter,
        cursor: apiNextCursor,
        limit: 20,
      });
      setApiCustomers((prev) => [...prev, ...res.items]);
      setApiNextCursor(res.next_cursor ?? null);
    } catch (err) {
      toast.error('Failed to load more customers', err instanceof Error ? err.message : 'Please try again.');
    } finally {
      setApiLoadingMore(false);
    }
  };

  const openApiCustomerDetail = async (customerId: string) => {
    setDetailLoading(true);
    setDetailError(null);
    setStatusActionError(null);
    setStatusReason('');
    setDeletionReason('');
    try {
      const detail = await adminApi.getCustomerDetail(customerId);
      setSelectedApiDetail(detail);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        navigate('/admin/login', { replace: true });
        return;
      }
      setDetailError(err instanceof Error ? err.message : 'Failed to load customer details');
    } finally {
      setDetailLoading(false);
    }
  };

  const handleToggleCustomerStatus = async () => {
    if (!selectedApiDetail) return;
    const trimmedReason = statusReason.trim();
    if (!trimmedReason) {
      setStatusActionError('A reason is required to update customer status.');
      return;
    }
    const targetStatus = selectedApiDetail.status === 'active' ? 'suspended' : 'active';
    setStatusSubmitting(true);
    setStatusActionError(null);
    try {
      const updated = await adminApi.updateCustomerStatus(selectedApiDetail.id, {
        status: targetStatus,
        reason: trimmedReason,
        expected_updated_at: selectedApiDetail.updated_at,
      });
      setSelectedApiDetail(updated);
      setApiCustomers((prev) =>
        prev.map((c) => (c.id === updated.id ? { ...c, status: updated.status } : c))
      );
      setStatusReason('');
      toast.success('Customer status updated', `${updated.name} is now ${updated.status}.`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to update customer status';
      setStatusActionError(msg);
      if (err instanceof ApiClientError && err.status === 409) {
        // Reload fresh detail after optimistic concurrency conflict
        try {
          const fresh = await adminApi.getCustomerDetail(selectedApiDetail.id);
          setSelectedApiDetail(fresh);
          setApiCustomers((prev) =>
            prev.map((c) => (c.id === fresh.id ? { ...c, status: fresh.status } : c))
          );
        } catch {
          // Keep conflict error message visible
        }
      }
    } finally {
      setStatusSubmitting(false);
    }
  };

  const handleResolveDeletion = async (requestId: string, action: 'approve' | 'reject') => {
    if (!selectedApiDetail) return;
    setResolvingRequestId(requestId);
    setStatusActionError(null);
    try {
      const updated = await adminApi.resolveCustomerDeletionRequest(
        selectedApiDetail.id,
        requestId,
        {
          action,
          ...(deletionReason.trim() ? { reason: deletionReason.trim() } : {}),
        }
      );
      setSelectedApiDetail(updated);
      setApiCustomers((prev) =>
        prev.map((c) => (c.id === updated.id ? { ...c, status: updated.status } : c))
      );
      setDeletionReason('');
      toast.success(
        action === 'approve' ? 'Deletion approved' : 'Deletion rejected',
        `Updated request for ${updated.name}.`
      );
    } catch (err) {
      setStatusActionError(
        err instanceof Error ? err.message : 'Failed to resolve deletion request'
      );
    } finally {
      setResolvingRequestId(null);
    }
  };

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null);

  // Compute orders & total spend per customer
  const customerStats = useMemo(() => {
    const stats = new Map<string, { count: number; spend: number }>();
    orders.forEach((o) => {
      if (o.orderStatus !== 'Cancelled') {
        const cur = stats.get(o.customerId) || { count: 0, spend: 0 };
        cur.count += 1;
        cur.spend += o.total;
        stats.set(o.customerId, cur);
      }
    });
    return stats;
  }, [orders]);

  const filteredCustomers = useMemo(() => {
    return customers.filter((c) => {
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        return c.name.toLowerCase().includes(q) || c.mobile.includes(q);
      }
      return true;
    });
  }, [customers, searchQuery]);

  const apiSummaryItems = useMemo(() => {
    const activeCount = apiCustomers.filter((c) => c.status === 'active').length;
    const attentionCount = apiCustomers.filter((c) =>
      ['suspended', 'pending_deletion'].includes(c.status)
    ).length;
    return [
      {
        label: 'Loaded customers',
        value: apiCustomers.length,
        hint: 'Current result set',
        icon: Users,
        tone: 'green' as const,
      },
      {
        label: 'Active',
        value: activeCount,
        hint: 'In good standing',
        icon: UserCheck,
        tone: 'green' as const,
      },
      {
        label: 'Needs review',
        value: attentionCount,
        hint: 'Suspended or pending deletion',
        icon: UserX,
        tone: attentionCount > 0 ? ('amber' as const) : ('neutral' as const),
      },
    ];
  }, [apiCustomers]);

  if (!demoMode) {
    const handleClearCustomerFilters = () => {
      setApiSearchQuery('');
      setApiStatusFilter('all');
    };

    return (
      <div className="space-y-6 pb-16">
        <AdminPageHeader
          title="Customer Directory"
          subtitle="Search customers, inspect order counts, toggle status, or resolve deletion requests."
        />

        <AdminSummaryStrip
          ariaLabel="Customer summary"
          items={apiSummaryItems}
          loading={apiLoading}
        />

        <div className="bg-white rounded-card border border-line p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="relative flex-1 max-w-md">
            <Search
              aria-hidden="true"
              className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
            />
            <input
              type="text"
              aria-label="Search customers"
              value={apiSearchQuery}
              onChange={(e) => setApiSearchQuery(e.target.value)}
              placeholder="Search name, phone, or email..."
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
          <select
            aria-label="Filter by customer status"
            value={apiStatusFilter}
            onChange={(e) =>
              setApiStatusFilter(e.target.value as AdminCustomerStatusFilter | 'all')
            }
            className={ADMIN_SELECT_CLASS}
          >
            <option value="all">All statuses</option>
            <option value="active">Active</option>
            <option value="suspended">Suspended</option>
            <option value="pending_deletion">Pending deletion</option>
            <option value="deleted">Deleted</option>
          </select>
        </div>

        {apiLoading ? (
          <AdminTableSkeleton
            isDesktop={isDesktop}
            headers={['Customer', 'Phone', 'Email', 'Status', 'Actions']}
            label="Loading customers"
          />
        ) : apiError ? (
          <ErrorState message={apiError} onRetry={() => setApiRetryTick((t) => t + 1)} />
        ) : apiCustomers.length === 0 ? (
          <AdminEmptyState
            title="No matching customers found."
            description="Try adjusting your search query or status filter."
            actionLabel="Clear filters"
            onAction={handleClearCustomerFilters}
            icon={Users}
          />
        ) : isDesktop ? (
          <div className="bg-white rounded-card border border-line overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left font-sans text-sm border-collapse">
                <thead className="bg-cream border-b border-line">
                  <tr>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Customer
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Phone
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Email
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80">
                      Status
                    </th>
                    <th scope="col" className="px-4 py-3 text-xs font-semibold text-ink/80 text-right">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {apiCustomers.map((c) => (
                    <tr
                      key={c.id}
                      onClick={() => openApiCustomerDetail(c.id)}
                      className="hover:bg-cream/80 transition-colors cursor-pointer"
                    >
                      <td className="px-4 py-4 font-sans font-medium text-ink">{c.name}</td>
                      <td className="px-4 py-4 font-sans text-xs text-ink tabular-nums whitespace-nowrap">
                        {c.phone}
                      </td>
                      <td className="px-4 py-4 font-sans text-xs text-muted">
                        {c.email || '—'}
                      </td>
                      <td className="px-4 py-4">
                        <AdminStatusPill
                          label={formatAdminStatusLabel(c.status)}
                          tone={getOrderStatusTone(c.status)}
                        />
                      </td>
                      <td className="px-4 py-4 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            openApiCustomerDetail(c.id);
                          }}
                          className={PRIMARY_GREEN_BTN_CLASS}
                        >
                          View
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
            {apiCustomers.map((c) => (
              <article
                key={c.id}
                className="bg-white rounded-card border border-line p-4 space-y-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <button
                      type="button"
                      onClick={() => openApiCustomerDetail(c.id)}
                      className="font-sans text-sm font-semibold text-ink text-left hover:text-forest focus:outline-none focus-visible:ring-2 focus-visible:ring-forest rounded"
                    >
                      {c.name}
                    </button>
                    <p className="font-sans text-xs text-muted mt-0.5 tabular-nums">{c.phone}</p>
                    {c.email ? (
                      <p className="font-sans text-xs text-muted mt-0.5 truncate">{c.email}</p>
                    ) : null}
                  </div>
                  <AdminStatusPill
                    label={formatAdminStatusLabel(c.status)}
                    tone={getOrderStatusTone(c.status)}
                  />
                </div>
                <button
                  type="button"
                  onClick={() => openApiCustomerDetail(c.id)}
                  className={cn(PRIMARY_GREEN_BTN_CLASS, 'w-full')}
                >
                  View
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
              onClick={handleLoadMoreApiCustomers}
              isLoading={apiLoadingMore}
              className="font-sans"
            >
              Load more customers
            </Button>
          </div>
        )}

        <Drawer
          isOpen={Boolean(selectedApiDetail) || detailLoading || Boolean(detailError)}
          onClose={() => {
            setSelectedApiDetail(null);
            setDetailError(null);
            setStatusActionError(null);
          }}
          title={selectedApiDetail ? selectedApiDetail.name : 'Customer Details'}
          subtitle={selectedApiDetail ? `Status: ${selectedApiDetail.status}` : undefined}
        >
          {detailLoading ? (
            <Skeleton className="h-48 w-full rounded-card" />
          ) : detailError ? (
            <ErrorState message={detailError} />
          ) : selectedApiDetail ? (
            <div className="space-y-6 text-xs">
              <div className="bg-cream/50 rounded-xl border border-line p-4 space-y-1.5">
                <p>
                  <span className="text-muted">Phone:</span>{' '}
                  <span className="font-medium text-ink">{selectedApiDetail.phone}</span>
                </p>
                {selectedApiDetail.email && (
                  <p>
                    <span className="text-muted">Email:</span>{' '}
                    <span className="font-medium text-ink">{selectedApiDetail.email}</span>
                  </p>
                )}
                <p>
                  <span className="text-muted">Orders placed:</span>{' '}
                  <span className="font-semibold text-ink">{selectedApiDetail.order_count}</span>
                </p>
                <p>
                  <span className="text-muted">Joined:</span>{' '}
                  <span>{formatDateTime(selectedApiDetail.created_at)}</span>
                </p>
              </div>

              {statusActionError && (
                <div
                  role="alert"
                  className="bg-red-50 border border-red-200 rounded-[8px] px-3 py-2 text-red-700 flex items-center gap-2"
                >
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{statusActionError}</span>
                </div>
              )}

              {(selectedApiDetail.status === 'active' ||
                selectedApiDetail.status === 'suspended') && (
                <div className="border border-line rounded-xl p-4 space-y-3">
                  <h3 className="font-medium text-ink text-sm">Account Status Control</h3>
                  <div>
                    <label htmlFor="customer-status-reason" className="block text-[11px] text-muted mb-1">
                      Reason (required)
                    </label>
                    <input
                      id="customer-status-reason"
                      type="text"
                      value={statusReason}
                      onChange={(e) => setStatusReason(e.target.value)}
                      placeholder="Explain status change..."
                      className="w-full px-3 py-1.5 rounded-[8px] border border-line text-xs text-ink"
                    />
                  </div>
                  <Button
                    variant={selectedApiDetail.status === 'active' ? 'outline' : 'primary'}
                    size="sm"
                    onClick={handleToggleCustomerStatus}
                    isLoading={statusSubmitting}
                  >
                    {selectedApiDetail.status === 'active'
                      ? 'Suspend Customer'
                      : 'Reactivate Customer'}
                  </Button>
                </div>
              )}

              <div className="border border-line rounded-xl p-4 space-y-3">
                <h3 className="font-medium text-ink text-sm">
                  Deletion Requests ({selectedApiDetail.deletion_requests.length})
                </h3>
                {selectedApiDetail.deletion_requests.length === 0 ? (
                  <p className="text-muted">No deletion requests submitted.</p>
                ) : (
                  <div className="space-y-3">
                    <div>
                      <label htmlFor="deletion-resolve-reason" className="block text-[11px] text-muted mb-1">
                        Resolution note (optional)
                      </label>
                      <input
                        id="deletion-resolve-reason"
                        type="text"
                        value={deletionReason}
                        onChange={(e) => setDeletionReason(e.target.value)}
                        placeholder="Optional resolution note..."
                        className="w-full px-3 py-1.5 rounded-[8px] border border-line text-xs text-ink"
                      />
                    </div>
                    {selectedApiDetail.deletion_requests.map((req) => (
                      <div key={req.id} className="p-3 rounded-lg bg-cream/40 border border-line space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="font-mono capitalize text-ink">{req.status}</span>
                          <span className="text-muted">{formatDateTime(req.submitted_at)}</span>
                        </div>
                        {req.status === 'pending' && (
                          <div className="flex items-center gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={resolvingRequestId === req.id}
                              onClick={() => handleResolveDeletion(req.id, 'approve')}
                            >
                              Approve Deletion
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              disabled={resolvingRequestId === req.id}
                              onClick={() => handleResolveDeletion(req.id, 'reject')}
                            >
                              Reject Request
                            </Button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : null}
        </Drawer>
      </div>
    );
  }

  const customerOrders = selectedCustomer
    ? orders.filter((o) => o.customerId === selectedCustomer.id)
    : [];

  return (
    <div className="space-y-6 pb-20">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-line">
        <div>
          <h2 className="font-heading text-2xl font-normal text-ink">
            Customer Directory
          </h2>
          <p className="text-xs text-muted font-mono mt-0.5">
            {customers.length} registered households across Delhi NCR
          </p>
        </div>
      </div>

      {/* Search */}
      <div className="bg-white rounded-card border border-line p-3 sm:p-4 flex items-center justify-between">
        <div className="relative max-w-sm w-full">
          <Search className="w-3.5 h-3.5 text-muted absolute left-3.5 top-3 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search name or mobile..."
            className="w-full bg-cream/50 border border-line rounded-[10px] pl-9 pr-3 py-1.5 text-xs text-ink focus:outline-none focus:border-forest"
          />
        </div>
      </div>

      {/* Customer Table */}
      <div className="bg-white rounded-card border border-line overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#FAFBF8] border-b border-line text-muted font-mono uppercase text-[10px] tracking-wider select-none">
              <tr>
                <th className="p-3.5 font-normal">Customer</th>
                <th className="p-3.5 font-normal">Mobile</th>
                <th className="p-3.5 font-normal">Email</th>
                <th className="p-3.5 font-normal">Orders</th>
                <th className="p-3.5 font-normal">Total Spend</th>
                <th className="p-3.5 font-normal">Wallet Balance</th>
                <th className="p-3.5 font-normal">Joined</th>
                <th className="p-3.5 text-right font-normal">Action</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-line">
              {filteredCustomers.map((c) => {
                const stat = customerStats.get(c.id) || { count: 0, spend: 0 };

                return (
                  <tr
                    key={c.id}
                    onClick={() => setSelectedCustomer(c)}
                    className="hover:bg-[#FBFBF9] cursor-pointer transition-colors h-[52px]"
                  >
                    <td className="p-3.5">
                      <div className="flex items-center gap-2.5">
                        <div className="w-7 h-7 rounded-full bg-cream text-forest font-mono font-medium text-xs flex items-center justify-center shrink-0 border border-line">
                          {c.name.charAt(0)}
                        </div>
                        <div>
                          <span className="font-medium text-ink block">{c.name}</span>
                          <span className="text-[10px] text-muted font-mono">{c.id}</span>
                        </div>
                      </div>
                    </td>

                    <td className="p-3.5 font-mono text-muted text-[11px]">{c.mobile}</td>
                    <td className="p-3.5 text-muted">{c.email || '—'}</td>

                    <td className="p-3.5 font-mono text-ink tabular-nums">
                      {stat.count}
                    </td>

                    <td className="p-3.5 font-mono font-medium text-ink tabular-nums">
                      {formatCurrency(stat.spend)}
                    </td>

                    <td className="p-3.5">
                      <span className="font-mono text-ink tabular-nums">
                        {formatCurrency(c.walletBalance)}
                      </span>
                    </td>

                    <td className="p-3.5 text-muted text-[11px] font-mono">
                      {c.joinedAt ? formatDate(c.joinedAt) : 'Recent'}
                    </td>

                    <td className="p-3.5 text-right">
                      <span className="text-forest hover:underline text-xs font-mono">
                        View →
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Customer Detail Drawer */}
      <Drawer
        isOpen={Boolean(selectedCustomer)}
        onClose={() => setSelectedCustomer(null)}
        title={selectedCustomer?.name}
        subtitle={`Account ID: ${selectedCustomer?.id}`}
        widthClass="max-w-md w-full"
      >
        {selectedCustomer && (
          <div className="space-y-6 text-xs text-ink">
            {/* Contact info */}
            <div className="bg-cream/40 p-4 rounded-card border border-line space-y-2 font-mono">
              <p>
                <span className="text-muted">Mobile:</span> {selectedCustomer.mobile}
              </p>
              <p>
                <span className="text-muted">Email:</span> {selectedCustomer.email || 'Not specified'}
              </p>
              <p>
                <span className="text-muted">Referral Code:</span>{' '}
                <span className="font-bold text-forest">{selectedCustomer.referralCode}</span>
              </p>
              <p>
                <span className="text-muted">Wallet Balance:</span>{' '}
                <span className="font-bold text-ink">{formatCurrency(selectedCustomer.walletBalance)}</span>
              </p>
            </div>

            {/* Addresses */}
            <div className="space-y-3">
              <h4 className="font-heading text-sm font-normal text-ink flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-forest" /> Saved Addresses ({selectedCustomer.addresses.length})
              </h4>
              <div className="space-y-2">
                {selectedCustomer.addresses.map((addr) => (
                  <div key={addr.id} className="p-3 bg-white rounded-[8px] border border-line">
                    <p className="font-semibold">{addr.name} {addr.isDefault && <span className="text-[10px] text-forest font-mono">(Default)</span>}</p>
                    <p className="text-muted mt-0.5">{addr.line}, {addr.locality}, {addr.city} – {addr.pinCode}</p>
                    <p className="text-muted font-mono text-[11px] mt-0.5">Ph: {addr.mobile}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Orders by this customer */}
            <div className="space-y-3">
              <h4 className="font-heading text-sm font-normal text-ink flex items-center gap-1.5">
                <ShoppingBag className="w-3.5 h-3.5 text-forest" /> Order History ({customerOrders.length})
              </h4>
              <div className="space-y-2">
                {customerOrders.map((o) => (
                  <div key={o.id} className="p-3 bg-white rounded-[8px] border border-line flex items-center justify-between">
                    <div>
                      <p className="font-mono font-medium">{o.id}</p>
                      <p className="text-[11px] text-muted font-mono">{formatDate(o.createdAt)} • {o.orderStatus}</p>
                    </div>
                    <span className="font-mono font-medium text-ink">{formatCurrency(o.total)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Drawer>
    </div>
  );
};
