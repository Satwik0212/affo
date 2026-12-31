import React from 'react';
import { cn } from '../../lib/utils';

export interface LoaderProps {
  size?: 'sm' | 'md' | 'lg';
  tone?: 'forest' | 'light';
  label?: string;
  className?: string;
}

const BOX_SIZE_MAP = {
  sm: 'w-6 h-6',
  md: 'w-11 h-11',
  lg: 'w-14 h-14',
} as const;

const SHADOW_GAP_MAP = {
  sm: 'mt-3 w-6 h-[2px]',
  md: 'mt-5 w-11 h-[3px]',
  lg: 'mt-6 w-14 h-[3px]',
} as const;

/**
 * Jumping-box Loader adapted from @ruixen.ui (21st.dev) to the Annapurna palette.
 * Keyframes live in index.css with prefers-reduced-motion support.
 */
export function Loader({
  size = 'md',
  tone = 'forest',
  label,
  className,
}: LoaderProps) {
  const boxTone =
    tone === 'light'
      ? 'bg-cream shadow-sm'
      : 'bg-forest shadow-[0_6px_18px_-6px_rgba(20,97,42,0.45)]';
  const shadowTone = tone === 'light' ? 'bg-cream/35' : 'bg-forest/25';

  return (
    <div
      role="status"
      aria-live="polite"
      aria-label={label || 'Loading'}
      className={cn('inline-flex flex-col items-center justify-center', className)}
    >
      <div className={cn('relative mx-auto', BOX_SIZE_MAP[size])}>
        <div
          aria-hidden="true"
          className={cn('w-full h-full rounded-[8px] animate-box-jump', boxTone)}
        />
      </div>
      <div
        aria-hidden="true"
        className={cn('rounded-full animate-shadow-jump', shadowTone, SHADOW_GAP_MAP[size])}
      />
      {label && (
        <span
          className={cn(
            'mt-4 font-sans text-sm font-medium tracking-wide',
            tone === 'light' ? 'text-cream/90' : 'text-ink/75'
          )}
        >
          {label}
        </span>
      )}
    </div>
  );
}

export interface PageLoaderProps {
  label?: string;
  fullScreen?: boolean;
  className?: string;
}

export const PageLoader: React.FC<PageLoaderProps> = ({
  label = 'Just a moment…',
  fullScreen = false,
  className,
}) => (
  <div
    className={cn(
      'w-full flex flex-col items-center justify-center px-6 py-12 bg-cream',
      fullScreen ? 'min-h-screen' : 'min-h-[50vh]',
      className
    )}
  >
    <Loader size="md" tone="forest" label={label} />
  </div>
);

export default Loader;
