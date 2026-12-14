import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

/** Scrolls the viewport back to the top whenever the active pathname changes. */
export const ScrollToTop: React.FC = () => {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return null;
};
