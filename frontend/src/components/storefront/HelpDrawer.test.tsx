// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { ToastProvider } from '../ui/Toast';
import { HelpDrawer } from './HelpDrawer';

afterEach(() => {
  cleanup();
});

describe('HelpDrawer contact links (F32)', () => {
  it('renders valid tel:, mailto:, and wa.me links without placeholder text in tel URI', () => {
    render(
      <ToastProvider>
        <HelpDrawer />
      </ToastProvider>
    );
    fireEvent.click(screen.getByRole('button', { name: /Open support drawer/i }));

    const phoneLink = screen.getByRole('link', { name: /\+91 98765 43210/i });
    expect(phoneLink).toHaveAttribute('href', 'tel:+919876543210');

    const emailLink = screen.getByRole('link', { name: /care@annapurnafarmfresh\.demo/i });
    expect(emailLink).toHaveAttribute('href', 'mailto:care@annapurnafarmfresh.demo');

    const waLink = screen.getByRole('link', { name: /Chat on WhatsApp/i });
    expect(waLink.getAttribute('href')).toMatch(/^https:\/\/wa\.me\/919876543210/);
    expect(waLink).toHaveAttribute('target', '_blank');
    expect(waLink).toHaveAttribute('rel', 'noopener noreferrer');
  });
});
