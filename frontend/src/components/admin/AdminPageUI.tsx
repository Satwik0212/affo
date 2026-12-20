import React, { useEffect, useState } from 'react';
import { cn } from '../../lib/utils';
import { Button } from '../ui/Button';
import { Skeleton, TableRowSkeleton } from '../ui/Skeleton';
import { PackageOpen } from 'lucide-react';

const DESKTOP_MEDIA_QUERY = '(min-width: 768px)';

export function useIsDesktop(query: string = DESKTOP_MEDIA_QUERY): boolean {
  const [isDesktop, setIsDesktop] = useState(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return true;
    }
    return window.matchMedia(query).matches;
  });

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return;
    }
    const mediaQuery = window.matchMedia(query);
    const handleChange = (event: MediaQueryListEvent) => setIsDesktop(event.matches);
    setIsDesktop(mediaQuery.matches);
    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, [query]);

  return isDesktop;
}

export const PRIMARY_GREEN_BTN_CLASS =
  'inline-flex items-center justify-center gap-1.5 h-9 px-3.5 rounded-[10px] bg-forest text-white font-sans text-xs font-semibold hover:bg-primary-hover active:scale-[0.99] transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2 whitespace-nowrap disabled:opacity-50 disabled:pointer-events-none';

export const ADMIN_FIELD_CLASS =
  'w-full bg-white border border-line rounded-[10px] px-3 py-2 font-sans text-sm text-ink placeholder:text-muted focus:outline-none focus:border-forest focus-visible:ring-2 focus-visible:ring-forest/30 transition-colors disabled:opacity-50';

export const ADMIN_SELECT_CLASS =
  'h-10 bg-white border border-line rounded-[10px] px-3 font-sans text-sm text-ink focus:outline-none focus:border-forest focus-visible:ring-2 focus-visible:ring-forest/30 cursor-pointer disabled:opacity-50';

export interface AdminPageHeaderProps {
  title: string;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
}

export const AdminPageHeader: React.FC<AdminPageHeaderProps> = ({
  title,
  subtitle,
  actions,
}) => (
  <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
    <div className="min-w-0">
      <h1 className="font-heading text-2xl sm:text-3xl font-normal text-ink">
        {title}
      </h1>
      {subtitle ? (
        <p className="font-sans text-sm text-muted mt-2 tabular-nums">
          {subtitle}
        </p>
      ) : null}
    </div>
    {actions ? (
      <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>
    ) : null}
  </header>
);

export type AdminTone = 'green' | 'amber' | 'red' | 'blue' | 'purple' | 'neutral';

const TONE_BADGE_CLASSES: Record<AdminTone, string> = {
  green: 'bg-mint text-forest-deep border-forest/20',
  amber: 'bg-amber-50 text-amber-800 border-amber-200',
  red: 'bg-red-light text-red-hover border-red/20',
  blue: 'bg-blue-50 text-blue-800 border-blue-200',
  purple: 'bg-purple-50 text-purple-800 border-purple-200',
  neutral: 'bg-stone-100 text-stone-700 border-stone-200',
};

const TONE_ICON_CLASSES: Record<AdminTone, string> = {
  green: 'bg-mint text-forest border border-forest/15',
  amber: 'bg-amber-50 text-amber-800 border border-amber-200',
  red: 'bg-red-light text-red-hover border border-red/20',
  blue: 'bg-blue-50 text-blue-800 border border-blue-200',
  purple: 'bg-purple-50 text-purple-800 border border-purple-200',
  neutral: 'bg-cream text-ink/80 border border-line',
};

export interface AdminStatusPillProps {
  label: string;
  tone?: AdminTone;
  className?: string;
}

export const AdminStatusPill: React.FC<AdminStatusPillProps> = ({
  label,
  tone = 'neutral',
  className,
}) => (
  <span
    className={cn(
      'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-sans text-xs font-medium leading-none whitespace-nowrap select-none',
      TONE_BADGE_CLASSES[tone],
      className
    )}
  >
    <span aria-hidden="true" className="w-1.5 h-1.5 rounded-full bg-current" />
    {label}
  </span>
);

export interface AdminSummaryCardItem {
  label: string;
  value: React.ReactNode;
  hint?: string;
  icon: React.ElementType;
  tone?: AdminTone;
}

export interface AdminSummaryStripProps {
  items: AdminSummaryCardItem[];
  loading?: boolean;
  ariaLabel?: string;
  columnsClassName?: string;
}

export const AdminSummaryStrip: React.FC<AdminSummaryStripProps> = ({
  items,
  loading = false,
  ariaLabel = 'Summary',
  columnsClassName,
}) => (
  <section
    aria-label={ariaLabel}
    className={cn(
      'grid grid-cols-1 gap-4',
      columnsClassName ||
        (items.length === 4
          ? 'sm:grid-cols-2 lg:grid-cols-4'
          : items.length === 5
          ? 'sm:grid-cols-2 lg:grid-cols-5'
          : 'sm:grid-cols-3')
    )}
  >
    {items.map((card) => {
      const Icon = card.icon;
      const tone = card.tone ?? 'green';
      return (
        <div
          key={card.label}
          className="bg-white rounded-card border border-line p-4 flex items-center justify-between gap-4"
        >
          <div className="min-w-0 space-y-1">
            <p className="font-sans text-xs font-medium text-muted">{card.label}</p>
            {loading ? (
              <Skeleton className="h-8 w-20 rounded-md" />
            ) : (
              <p className="font-sans text-2xl font-semibold text-ink tabular-nums leading-tight">
                {card.value}
              </p>
            )}
            {card.hint ? (
              <p className="font-sans text-xs text-muted">{card.hint}</p>
            ) : null}
          </div>
          <div
            className={cn(
              'w-10 h-10 rounded-[10px] flex items-center justify-center shrink-0',
              TONE_ICON_CLASSES[tone]
            )}
          >
            <Icon aria-hidden="true" className="w-5 h-5 stroke-[1.75]" />
          </div>
        </div>
      );
    })}
  </section>
);

export interface AdminToggleSwitchProps {
  id: string;
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}

export const AdminToggleSwitch: React.FC<AdminToggleSwitchProps> = ({
  id,
  label,
  checked,
  onChange,
  disabled = false,
}) => (
  <div className="inline-flex items-center gap-2 shrink-0">
    <button
      id={id}
      type="button"
      role="switch"
      aria-checked={checked}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={cn(
        'relative inline-flex h-6 w-10 shrink-0 cursor-pointer items-center rounded-full p-0.5 transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed',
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
      className={cn(
        'font-sans text-sm font-medium text-ink select-none whitespace-nowrap',
        disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
      )}
    >
      {label}
    </label>
  </div>
);

export interface AdminEmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  icon?: React.ElementType;
}

export const AdminEmptyState: React.FC<AdminEmptyStateProps> = ({
  title,
  description,
  actionLabel,
  onAction,
  icon: Icon = PackageOpen,
}) => (
  <div className="bg-white rounded-card border border-line px-6 py-12 text-center flex flex-col items-center gap-4">
    <div className="w-12 h-12 rounded-full bg-mint text-forest flex items-center justify-center">
      <Icon aria-hidden="true" className="w-6 h-6 stroke-[1.75]" />
    </div>
    <div className="space-y-1 max-w-sm">
      <h2 className="font-heading text-lg font-normal text-ink">{title}</h2>
      <p className="font-sans text-sm text-muted">{description}</p>
    </div>
    {actionLabel && onAction ? (
      <Button
        variant="outline"
        size="sm"
        type="button"
        onClick={onAction}
        className="font-sans"
      >
        {actionLabel}
      </Button>
    ) : null}
  </div>
);

export interface AdminTableSkeletonProps {
  isDesktop: boolean;
  headers: string[];
  rows?: number;
  label?: string;
}

export const AdminTableSkeleton: React.FC<AdminTableSkeletonProps> = ({
  isDesktop,
  headers,
  rows = 5,
  label = 'Loading records',
}) => (
  <div role="status" aria-busy="true" aria-label={label} className="space-y-4">
    {isDesktop ? (
      <div className="bg-white rounded-card border border-line overflow-hidden">
        <table className="w-full text-left font-sans text-sm">
          <thead className="bg-cream border-b border-line">
            <tr>
              {headers.map((header) => (
                <th key={header} className="px-4 py-3 text-xs font-semibold text-ink/80">
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: rows }).map((_, idx) => (
              <TableRowSkeleton key={idx} columns={headers.length} />
            ))}
          </tbody>
        </table>
      </div>
    ) : (
      <div className="space-y-4">
        {Array.from({ length: Math.min(3, rows) }).map((_, idx) => (
          <div key={idx} className="bg-white rounded-card border border-line p-4 space-y-4">
            <div className="flex items-start justify-between gap-4">
              <div className="space-y-2 flex-1">
                <Skeleton className="h-4 w-2/3 rounded-md" />
                <Skeleton className="h-3 w-1/3 rounded-md" />
              </div>
              <Skeleton className="h-6 w-20 rounded-full" />
            </div>
            <Skeleton className="h-10 w-full rounded-[10px]" />
          </div>
        ))}
      </div>
    )}
  </div>
);

export function formatAdminStatusLabel(status: string): string {
  return status
    .replace(/_/g, ' ')
    .replace(/\b\w/, (ch) => ch.toUpperCase());
}

export function getOrderStatusTone(status: string): AdminTone {
  switch (status.toLowerCase()) {
    case 'delivered':
    case 'captured':
    case 'active':
    case 'paid':
      return 'green';
    case 'out_for_delivery':
    case 'out for delivery':
    case 'packed':
    case 'confirmed':
      return 'blue';
    case 'processing':
      return 'purple';
    case 'pending':
    case 'pending_payment':
    case 'cod_pending':
    case 'pending_deletion':
    case 'draft':
      return 'amber';
    case 'cancelled':
    case 'failed':
    case 'suspended':
    case 'deleted':
      return 'red';
    default:
      return 'neutral';
  }
}
