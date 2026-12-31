// @vitest-environment jsdom
import React from 'react';
import { act, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ColdStartBanner } from './ColdStartBanner';
import { Loader, PageLoader } from '../ui/loader';
import { BACKEND_WAKEUP_EVENT } from '../../lib/api/client';

describe('ColdStartBanner and Loader', () => {
  it('stays hidden until a backend wakeup event fires and clears when done', () => {
    render(<ColdStartBanner />);
    expect(screen.queryByRole('status')).toBeNull();

    act(() => {
      window.dispatchEvent(
        new CustomEvent(BACKEND_WAKEUP_EVENT, { detail: { waking: true, attempt: 1 } })
      );
    });

    const banner = screen.getByRole('status');
    expect(banner.textContent).toContain('Getting things ready');
    expect(banner.textContent?.toLowerCase()).not.toContain('waking');

    act(() => {
      window.dispatchEvent(
        new CustomEvent(BACKEND_WAKEUP_EVENT, { detail: { waking: false, attempt: 0 } })
      );
    });

    expect(screen.queryByRole('status')).toBeNull();
  });

  it('renders accessible Loader and PageLoader with custom labels', () => {
    render(
      <>
        <Loader size="sm" label="Loading basket…" />
        <PageLoader label="Just a moment…" />
      </>
    );

    const statuses = screen.getAllByRole('status');
    expect(statuses).toHaveLength(2);
    expect(statuses[0]?.textContent).toContain('Loading basket…');
    expect(statuses[1]?.textContent).toContain('Just a moment…');
  });
});
