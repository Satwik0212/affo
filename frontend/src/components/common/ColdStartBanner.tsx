import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { BACKEND_WAKEUP_EVENT, type BackendWakeupDetail } from '../../lib/api/client';

export const ColdStartBanner: React.FC = () => {
  const { t } = useTranslation();
  const [waking, setWaking] = useState(false);

  useEffect(() => {
    const handler = (event: Event) => {
      const detail = (event as CustomEvent<BackendWakeupDetail>).detail;
      setWaking(Boolean(detail?.waking));
    };
    window.addEventListener(BACKEND_WAKEUP_EVENT, handler);
    return () => window.removeEventListener(BACKEND_WAKEUP_EVENT, handler);
  }, []);

  if (!waking) {
    return null;
  }

  const label = t('common.serverFetching', 'Getting things ready… just a moment');

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-20 left-1/2 -translate-x-1/2 sm:bottom-6 sm:left-6 sm:translate-x-0 z-50 max-w-[calc(100vw-2rem)] overflow-hidden rounded-full bg-forest-deep/95 backdrop-blur-md text-cream px-4 py-2.5 text-xs sm:text-[13px] font-medium shadow-lg border border-white/15 flex items-center gap-2.5"
    >
      <span
        aria-hidden="true"
        className="w-2.5 h-2.5 rounded-[3px] bg-lime shrink-0 animate-box-jump"
      />
      <span className="whitespace-nowrap truncate">{label}</span>
      <span
        aria-hidden="true"
        className="absolute inset-x-0 bottom-0 h-[2px] bg-white/10 overflow-hidden"
      >
        <span className="block h-full w-1/3 bg-lime/80 animate-progress-indeterminate" />
      </span>
    </div>
  );
};
