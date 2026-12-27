import React, { useEffect, useState, useMemo } from 'react';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { useAppStore } from '../../store/AppStoreContext';
import {
  adminApi,
  type AdminAnalyticsBreakdownsResponse,
  type AdminReportSummary,
  type AdminRevenueTrendsResponse,
} from '../../lib/api/admin';
import { isDemoMode } from '../../lib/api/config';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { OrderStatus } from '../../types';
import { formatCurrency } from '../../lib/utils';
import { Button } from '../../components/ui/Button';
import { useToast } from '../../components/ui/Toast';
import {
  AdminPageHeader,
  AdminSummaryStrip,
  AdminToggleSwitch,
  ADMIN_FIELD_CLASS,
  ADMIN_SELECT_CLASS,
} from '../../components/admin/AdminPageUI';
import { AdminExportsPanel } from '../../components/admin/AdminExportsPanel';
import {
  AlertCircle,
  Download,
  IndianRupee,
  ShoppingBag,
  Users,
  Wallet,
  TrendingUp,
} from 'lucide-react';

const CHART_PALETTE = ['#14612A', '#3A7D44', '#6B9E5A', '#9BBF72', '#C6E08D', '#4B6B40'];

export const AdminAnalyticsPage: React.FC = () => {
  const demoMode = isDemoMode();
  const { orders, categories, totalRevenue } = useAppStore();
  const toast = useToast();

  const [apiSummary, setApiSummary] = useState<AdminReportSummary | null>(null);
  const [apiTrends, setApiTrends] = useState<AdminRevenueTrendsResponse | null>(null);
  const [apiBreakdowns, setApiBreakdowns] = useState<AdminAnalyticsBreakdownsResponse | null>(null);
  const [apiLoading, setApiLoading] = useState(!demoMode);
  const [apiError, setApiError] = useState<string | null>(null);
  const [apiRetryTick, setApiRetryTick] = useState(0);

  const [apiAllTime, setApiAllTime] = useState(false);
  const [apiStartDate, setApiStartDate] = useState('');
  const [apiEndDate, setApiEndDate] = useState('');
  const [apiGranularity, setApiGranularity] = useState<'daily' | 'weekly' | 'monthly'>('daily');
  const [csvExporting, setCsvExporting] = useState(false);
  const [csvError, setCsvError] = useState<string | null>(null);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setApiLoading(true);
      setApiError(null);
      const rangeParams = apiAllTime
        ? { all_time: true }
        : {
            ...(apiStartDate ? { start_date: apiStartDate } : {}),
            ...(apiEndDate ? { end_date: apiEndDate } : {}),
          };
      try {
        const [summaryRes, trendsRes, breakdownsRes] = await Promise.all([
          adminApi.getSummary(rangeParams),
          adminApi.getTrends({ ...rangeParams, granularity: apiGranularity }),
          adminApi.getBreakdowns({ ...rangeParams, limit: 10 }),
        ]);
        if (!cancelled) {
          setApiSummary(summaryRes);
          setApiTrends(trendsRes);
          setApiBreakdowns(breakdownsRes);
        }
      } catch (err) {
        if (!cancelled) setApiError(err instanceof Error ? err.message : 'Failed to load analytics');
      } finally {
        if (!cancelled) setApiLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, apiAllTime, apiStartDate, apiEndDate, apiGranularity, apiRetryTick]);

  const handleApiExportCsv = async () => {
    setCsvExporting(true);
    setCsvError(null);
    const rangeParams = apiAllTime
      ? { all_time: true }
      : {
          ...(apiStartDate ? { start_date: apiStartDate } : {}),
          ...(apiEndDate ? { end_date: apiEndDate } : {}),
        };
    try {
      const blob = await adminApi.exportOrdersCsv(rangeParams);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'orders.csv';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      toast.success('Export ready', 'Orders CSV downloaded.');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to export orders CSV';
      setCsvError(msg);
      toast.error('CSV export failed', msg);
    } finally {
      setCsvExporting(false);
    }
  };

  const [dateRange, setDateRange] = useState<'7' | '30' | 'all'>('7');

  const multiplier = dateRange === '7' ? 1 : dateRange === '30' ? 2.8 : 4.5;

  const revenueTrendData = useMemo(() => {
    return [
      { name: 'Mon', revenue: Math.round(1800 * multiplier), orders: Math.round(5 * (multiplier * 0.7)) },
      { name: 'Tue', revenue: Math.round(2300 * multiplier), orders: Math.round(6 * (multiplier * 0.7)) },
      { name: 'Wed', revenue: Math.round(1950 * multiplier), orders: Math.round(4 * (multiplier * 0.7)) },
      { name: 'Thu', revenue: Math.round(3100 * multiplier), orders: Math.round(8 * (multiplier * 0.7)) },
      { name: 'Fri', revenue: Math.round(4200 * multiplier), orders: Math.round(11 * (multiplier * 0.7)) },
      { name: 'Sat', revenue: Math.round(5400 * multiplier), orders: Math.round(14 * (multiplier * 0.7)) },
      { name: 'Sun', revenue: Math.round(totalRevenue * multiplier), orders: Math.round(orders.length * (multiplier * 0.8)) },
    ];
  }, [totalRevenue, orders.length, multiplier]);

  // Category sales breakdown
  const categoryChartData = useMemo(() => {
    return categories.map((c, idx) => ({
      name: c.name,
      value: Math.round((1200 + idx * 450) * multiplier),
    }));
  }, [categories, multiplier]);

  // Top products by volume
  const topProductsBarData = useMemo(() => {
    return [
      { name: 'Shimla Apple', units: Math.round(24 * multiplier) },
      { name: 'Tomatoes', units: Math.round(38 * multiplier) },
      { name: 'A2 Cow Ghee', units: Math.round(12 * multiplier) },
      { name: 'Bananas', units: Math.round(45 * multiplier) },
      { name: 'Salad Greens', units: Math.round(18 * multiplier) },
    ];
  }, [multiplier]);

  // Order status breakdown
  const statusCounts = useMemo(() => {
    const counts: Record<OrderStatus, number> = {
      Pending: 0,
      Confirmed: 0,
      Processing: 0,
      'Out for Delivery': 0,
      Delivered: 0,
      Cancelled: 0,
    };
    orders.forEach((o) => {
      if (counts[o.orderStatus] !== undefined) {
        counts[o.orderStatus]++;
      }
    });
    return [
      { name: 'Delivered', count: counts.Delivered },
      { name: 'Out for Delivery', count: counts['Out for Delivery'] },
      { name: 'Processing', count: counts.Processing },
      { name: 'Confirmed', count: counts.Confirmed },
      { name: 'Pending', count: counts.Pending },
      { name: 'Cancelled', count: counts.Cancelled },
    ];
  }, [orders]);

  if (!demoMode) {
    if (apiLoading) {
      return (
        <div role="status" aria-busy="true" aria-label="Loading analytics" className="space-y-6 pb-16">
          <div className="space-y-2">
            <Skeleton className="h-8 w-56 rounded-md" />
            <Skeleton className="h-4 w-72 rounded-md" />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {Array.from({ length: 5 }).map((_, idx) => (
              <Skeleton key={idx} className="h-24 w-full rounded-card" />
            ))}
          </div>
          <Skeleton className="h-72 w-full rounded-card" />
        </div>
      );
    }
    if (apiError) return <ErrorState message={apiError} onRetry={() => setApiRetryTick((t) => t + 1)} />;
    if (!apiSummary) return null;

    const trendPoints = (apiTrends?.points ?? []).map((p) => ({
      label: p.label,
      gross: p.gross_revenue.amount_minor / 100,
      collected: p.collected_revenue.amount_minor / 100,
      net: p.net_revenue.amount_minor / 100,
      orders: p.order_count,
    }));
    const topProducts = apiBreakdowns?.top_products ?? [];
    const categoryItems = apiBreakdowns?.categories ?? [];
    const statusItems = apiBreakdowns?.order_statuses ?? [];

    const kpiItems = [
      {
        label: 'Gross Revenue',
        value: formatCurrency(apiSummary.gross_revenue.amount_minor / 100),
        icon: IndianRupee,
        tone: 'green' as const,
      },
      {
        label: 'Collected Revenue',
        value: formatCurrency(apiSummary.collected_revenue.amount_minor / 100),
        icon: Wallet,
        tone: 'green' as const,
      },
      {
        label: 'Net Revenue',
        value: formatCurrency(apiSummary.net_revenue.amount_minor / 100),
        icon: TrendingUp,
        tone: 'green' as const,
      },
      {
        label: 'Total Orders',
        value: apiSummary.total_orders,
        hint: `Pending: ${apiSummary.pending_orders}`,
        icon: ShoppingBag,
        tone: 'blue' as const,
      },
      {
        label: 'Customers',
        value: apiSummary.total_customers,
        hint: `Active products: ${apiSummary.active_products}`,
        icon: Users,
        tone: 'neutral' as const,
      },
    ];

    return (
      <div className="space-y-6 pb-16">
        <AdminPageHeader
          title="Analytics & Reports"
          subtitle={`Timezone: ${apiSummary.timezone || 'Asia/Kolkata'} • ${
            apiSummary.all_time
              ? 'All-time window'
              : apiSummary.start_date && apiSummary.end_date
              ? `${apiSummary.start_date} to ${apiSummary.end_date}`
              : 'Last 30 days'
          }`}
          actions={
            <Button
              variant="outline"
              size="sm"
              type="button"
              onClick={handleApiExportCsv}
              disabled={csvExporting}
              icon={<Download aria-hidden="true" className="w-3.5 h-3.5" />}
              className="font-sans"
            >
              {csvExporting ? 'Exporting...' : 'Export Orders CSV'}
            </Button>
          }
        />

        {/* Date range & granularity filters */}
        <div className="bg-white rounded-card border border-line p-4 flex flex-wrap items-end gap-4">
          <div className="pb-2">
            <AdminToggleSwitch
              id="analytics-all-time"
              label="All time"
              checked={apiAllTime}
              onChange={(checked) => {
                setApiAllTime(checked);
                if (checked) {
                  setApiStartDate('');
                  setApiEndDate('');
                }
              }}
            />
          </div>
          <div>
            <label htmlFor="analytics-start-date" className="block font-sans text-xs font-medium text-muted mb-1">
              Start date (IST)
            </label>
            <input
              id="analytics-start-date"
              type="date"
              value={apiStartDate}
              disabled={apiAllTime}
              onChange={(e) => {
                setApiAllTime(false);
                setApiStartDate(e.target.value);
              }}
              className={`${ADMIN_FIELD_CLASS} h-10 py-0 w-auto`}
            />
          </div>
          <div>
            <label htmlFor="analytics-end-date" className="block font-sans text-xs font-medium text-muted mb-1">
              End date (IST)
            </label>
            <input
              id="analytics-end-date"
              type="date"
              value={apiEndDate}
              disabled={apiAllTime}
              onChange={(e) => {
                setApiAllTime(false);
                setApiEndDate(e.target.value);
              }}
              className={`${ADMIN_FIELD_CLASS} h-10 py-0 w-auto`}
            />
          </div>
          <div>
            <label htmlFor="analytics-granularity" className="block font-sans text-xs font-medium text-muted mb-1">
              Granularity
            </label>
            <select
              id="analytics-granularity"
              value={apiGranularity}
              onChange={(e) =>
                setApiGranularity(e.target.value as 'daily' | 'weekly' | 'monthly')
              }
              className={ADMIN_SELECT_CLASS}
            >
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>
          {(apiStartDate || apiEndDate || apiAllTime) && (
            <Button
              variant="outline"
              size="sm"
              type="button"
              onClick={() => {
                setApiAllTime(false);
                setApiStartDate('');
                setApiEndDate('');
              }}
              className="font-sans h-10"
            >
              Reset (30d)
            </Button>
          )}
        </div>

        {csvError && (
          <div
            role="alert"
            className="bg-red-light border border-red/20 rounded-[10px] px-4 py-3 font-sans text-xs text-red-hover flex items-center gap-2"
          >
            <AlertCircle aria-hidden="true" className="w-4 h-4 shrink-0" />
            <span>{csvError}</span>
          </div>
        )}

        {!apiSummary.refunds_represented && (
          <div className="bg-amber-50 border border-amber-200 rounded-[10px] px-4 py-3 font-sans text-xs text-amber-900 flex items-center gap-2">
            <AlertCircle aria-hidden="true" className="w-4 h-4 shrink-0" />
            <span>
              Refunds are not yet represented in the ledger; Net Revenue currently equals Collected Revenue.
            </span>
          </div>
        )}

        {/* KPI Cards */}
        <AdminSummaryStrip ariaLabel="Analytics KPIs" items={kpiItems} />

        {/* Revenue Trends Chart */}
        <div className="bg-white rounded-card border border-line p-5">
          <h3 className="font-heading text-base font-medium text-ink mb-4">
            Revenue Trends ({apiTrends?.granularity || apiGranularity})
          </h3>
          {trendPoints.length === 0 ? (
            <p className="text-xs text-muted py-8 text-center">No orders in selected date range.</p>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trendPoints}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Area type="monotone" dataKey="gross" name="Gross (INR)" stroke="#14612A" fill="#C6E08D" fillOpacity={0.35} />
                  <Area type="monotone" dataKey="collected" name="Collected (INR)" stroke="#3A7D44" fill="#6B9E5A" fillOpacity={0.25} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Breakdowns Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Top Products */}
          <div className="bg-white rounded-card border border-line p-5">
            <h3 className="font-heading text-base font-medium text-ink mb-3">Top Products</h3>
            {topProducts.length === 0 ? (
              <p className="text-xs text-muted">No product sales in selected range.</p>
            ) : (
              <div className="space-y-2.5">
                {topProducts.map((prod) => (
                  <div key={prod.product_id} className="flex items-center justify-between text-xs border-b border-line/60 pb-2 last:border-0">
                    <div>
                      <p className="font-medium text-ink">{prod.product_name}</p>
                      <p className="text-[11px] text-muted">{prod.units_sold} units</p>
                    </div>
                    <span className="font-medium text-ink tabular-nums">
                      {formatCurrency(prod.gross_revenue.amount_minor / 100)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Categories */}
          <div className="bg-white rounded-card border border-line p-5">
            <h3 className="font-heading text-base font-medium text-ink mb-3">Category Breakdown</h3>
            {categoryItems.length === 0 ? (
              <p className="text-xs text-muted">No category sales in selected range.</p>
            ) : (
              <div className="space-y-2.5">
                {categoryItems.map((cat, idx) => (
                  <div key={cat.category_id} className="flex items-center justify-between text-xs border-b border-line/60 pb-2 last:border-0">
                    <div className="flex items-center gap-2">
                      <span
                        className="w-2.5 h-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: CHART_PALETTE[idx % CHART_PALETTE.length] }}
                      />
                      <div>
                        <p className="font-medium text-ink">{cat.category_name}</p>
                        <p className="text-[11px] text-muted">{cat.units_sold} units</p>
                      </div>
                    </div>
                    <span className="font-medium text-ink tabular-nums">
                      {formatCurrency(cat.gross_revenue.amount_minor / 100)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Order Statuses */}
          <div className="bg-white rounded-card border border-line p-5">
            <h3 className="font-heading text-base font-medium text-ink mb-3">Order Statuses</h3>
            {statusItems.length === 0 ? (
              <p className="text-xs text-muted">No orders in selected range.</p>
            ) : (
              <div className="space-y-2.5">
                {statusItems.map((st) => (
                  <div key={st.status} className="flex items-center justify-between text-xs border-b border-line/60 pb-2 last:border-0">
                    <div>
                      <p className="font-medium text-ink capitalize">{st.status}</p>
                      <p className="text-[11px] text-muted">{st.order_count} orders</p>
                    </div>
                    <span className="font-medium text-ink tabular-nums">
                      {formatCurrency(st.gross_revenue.amount_minor / 100)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <AdminExportsPanel
          startDate={apiStartDate}
          endDate={apiEndDate}
          allTime={apiAllTime}
        />
      </div>
    );
  }

  const FOREST_PALETTE = ['#14612A', '#3A7D44', '#6B9E5A', '#9BBF72', '#C6E08D', '#4B6B40'];

  // Export CSV of orders
  const handleExportCSV = () => {
    const headers = ['Order ID', 'Customer', 'Mobile', 'Amount', 'Status', 'Date'];
    const rows = orders.map((o) => [
      o.id,
      `"${o.customerName}"`,
      o.customerMobile,
      o.total,
      o.orderStatus,
      o.createdAt,
    ]);

    const csvContent =
      'data:text/csv;charset=utf-8,' +
      [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');

    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `annapurna_orders_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    toast.success('CSV Exported', 'Orders ledger downloaded successfully.');
  };

  return (
    <div className="space-y-6 pb-20">
      {/* Header with Date Range and CSV Export */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-line">
        <div>
          <h2 className="font-heading text-2xl font-normal text-ink">
            Analytics &amp; Reports
          </h2>
          <p className="text-xs text-muted font-mono mt-0.5">
            Real-time sales runs and category distribution
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* Date Range Selector */}
          <div className="flex items-center bg-white rounded-[10px] p-0.5 border border-line text-xs font-mono">
            {(['7', '30', 'all'] as const).map((r) => (
              <button
                key={r}
                onClick={() => setDateRange(r)}
                className={`px-3 py-1.5 rounded-[8px] transition-colors ${
                  dateRange === r ? 'bg-forest text-white' : 'text-muted hover:text-ink'
                }`}
              >
                {r === '7' ? '7 Days' : r === '30' ? '30 Days' : 'All Time'}
              </button>
            ))}
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={handleExportCSV}
            icon={<Download className="w-3.5 h-3.5" />}
          >
            Export CSV
          </Button>
        </div>
      </div>

      {/* Primary Revenue Area Chart */}
      <div className="bg-white rounded-card border border-line p-6 space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-line">
          <div>
            <h3 className="font-heading text-base font-normal text-ink">
              Revenue Run Rate
            </h3>
            <p className="text-xs text-muted font-mono mt-0.5">Dispatches breakdown</p>
          </div>
          <span className="font-mono font-bold text-lg text-forest tabular-nums">
            {formatCurrency(totalRevenue * multiplier)}
          </span>
        </div>

        <div className="h-72 w-full pt-2">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={revenueTrendData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
              <defs>
                <linearGradient id="analyticsGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#14612A" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#14612A" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#EAEFE7" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#6B7A6F', fontFamily: 'monospace' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: '#6B7A6F', fontFamily: 'monospace' }} axisLine={false} tickLine={false} />
              <Tooltip
                formatter={(val: number) => [formatCurrency(val), 'Revenue']}
                contentStyle={{
                  backgroundColor: '#FFFFFF',
                  borderRadius: '8px',
                  border: '1px solid #DDE6D6',
                  fontSize: '12px',
                  fontFamily: 'monospace',
                }}
              />
              <Area
                type="monotone"
                dataKey="revenue"
                stroke="#14612A"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#analyticsGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 2-Column Grid: Category Donut + Product Bar Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Sales by Category Donut Chart */}
        <div className="bg-white rounded-card border border-line p-6 space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-line">
            <h3 className="font-heading text-base font-normal text-ink">
              Sales by Category
            </h3>
            <span className="text-[11px] font-mono text-muted">Distribution</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categoryChartData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={85}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {categoryChartData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={FOREST_PALETTE[index % FOREST_PALETTE.length]} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(val: number) => [formatCurrency(val), 'Sales']}
                  contentStyle={{
                    backgroundColor: '#FFFFFF',
                    borderRadius: '8px',
                    border: '1px solid #DDE6D6',
                    fontSize: '12px',
                    fontFamily: 'monospace',
                  }}
                />
                <Legend iconType="circle" wrapperStyle={{ fontSize: '11px', paddingTop: '10px', fontFamily: 'monospace' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Top Selling Products Bar Chart */}
        <div className="bg-white rounded-card border border-line p-6 space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-line">
            <h3 className="font-heading text-base font-normal text-ink">
              Volume by Produce
            </h3>
            <span className="text-[11px] font-mono text-muted">Units Sold</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topProductsBarData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#EAEFE7" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#6B7A6F', fontFamily: 'monospace' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: '#6B7A6F', fontFamily: 'monospace' }} axisLine={false} tickLine={false} />
                <Tooltip
                  formatter={(val: number) => [`${val} packs`, 'Volume']}
                  contentStyle={{
                    backgroundColor: '#FFFFFF',
                    borderRadius: '8px',
                    border: '1px solid #DDE6D6',
                    fontSize: '12px',
                    fontFamily: 'monospace',
                  }}
                />
                <Bar dataKey="units" fill="#14612A" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Order Status Breakdown */}
      <div className="bg-white rounded-card border border-line p-6 space-y-4">
        <h3 className="font-heading text-base font-normal text-ink pb-2 border-b border-line">
          Fulfillment Distribution
        </h3>

        <div className="grid grid-cols-2 sm:grid-cols-6 gap-3">
          {statusCounts.map((st) => (
            <div key={st.name} className="p-3.5 rounded-card bg-cream/40 border border-line text-center">
              <span className="text-xs font-mono text-muted block truncate">{st.name}</span>
              <div className="text-2xl font-bold font-mono text-ink mt-1 tabular-nums">
                {st.count}
              </div>
              <span className="text-[11px] text-muted font-mono block mt-0.5">
                {orders.length > 0 ? `${Math.round((st.count / orders.length) * 100)}%` : '0%'}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
