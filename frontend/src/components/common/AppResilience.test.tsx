// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useNavigate } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ErrorBoundary } from './ErrorBoundary';
import { ScrollToTop } from './ScrollToTop';
import { NotFoundPage } from '../../pages/NotFoundPage';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const ThrowingChild: React.FC = () => {
  throw new Error('Synthetic render crash');
};

describe('Frontend resilience and navigation (ErrorBoundary, ScrollToTop, Admin 404)', () => {
  it('ErrorBoundary catches child render errors and renders recovery actions', () => {
    const consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

    render(
      <ErrorBoundary>
        <ThrowingChild />
      </ErrorBoundary>
    );

    expect(screen.getByRole('alert')).toBeInTheDocument();
    expect(screen.getByText('Something went wrong')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Reload Page/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Return Home/i })).toBeInTheDocument();
    consoleErrorSpy.mockRestore();
  });

  it('ScrollToTop resets scroll position when route pathname changes', () => {
    const scrollSpy = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});

    const NavButton: React.FC = () => {
      const navigate = useNavigate();
      return (
        <button type="button" onClick={() => navigate('/product/prod-1')}>
          Go
        </button>
      );
    };

    render(
      <MemoryRouter initialEntries={['/shop']}>
        <ScrollToTop />
        <NavButton />
        <Routes>
          <Route path="/shop" element={<div>Shop</div>} />
          <Route path="/product/prod-1" element={<div>Product</div>} />
        </Routes>
      </MemoryRouter>
    );
    expect(scrollSpy).toHaveBeenCalledTimes(1);
    expect(scrollSpy).toHaveBeenCalledWith(0, 0);

    fireEvent.click(screen.getByRole('button', { name: 'Go' }));
    expect(scrollSpy).toHaveBeenCalledTimes(2);
    expect(scrollSpy).toHaveBeenLastCalledWith(0, 0);
  });

  it('renders NotFoundPage for unknown nested admin routes', () => {
    render(
      <MemoryRouter initialEntries={['/admin/unknown-section']}>
        <Routes>
          <Route path="/admin">
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Page Not Found (404)')).toBeInTheDocument();
  });
});
