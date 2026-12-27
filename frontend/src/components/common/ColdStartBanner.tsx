import React, { useEffect, useState } from 'react';
import { BACKEND_WAKEUP_EVENT, type BackendWakeupDetail } from '../../lib/api/client';

export const ColdStartBanner: React.FC = () => {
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

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-4 right-4 z-50 rounded-full bg-forest text-white px-4 py-2 text-xs font-medium shadow-lg border border-white/15 flex items-center gap-2"
    >
      <span className="w-2 h-2 rounded-full bg-amber-300 animate-pulse" />
      <span>Waking the service…</span>
    </div>
  );
};
