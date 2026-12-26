import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

/** Scrolls the viewport back to the top whenever the active pathname changes. */
export const ScrollToTop: React.FC = () => {
  const { pathname, hash } = useLocation();

  useEffect(() => {
    if (hash) return;
    window.scrollTo(0, 0);
  }, [pathname, hash]);

  return null;
};
