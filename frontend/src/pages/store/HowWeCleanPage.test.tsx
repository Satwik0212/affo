// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it } from 'vitest';
import { HowWeCleanPage } from './HowWeCleanPage';

afterEach(() => {
  cleanup();
});

describe('HowWeCleanPage (Batch 3)', () => {
  it('renders slogans, veg-only ozonation benefits, nitrate comparison table, and HACCP In Progress note', () => {
    render(
      <MemoryRouter>
        <HowWeCleanPage />
      </MemoryRouter>
    );

    expect(screen.getByText('Serving Health')).toBeInTheDocument();
    expect(screen.getByText(/Naturally • Scientifically • Responsibly/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /How We Clean & Screen Fresh Produce/i })).toBeInTheDocument();

    // Pure veg ozone benefits + safe wording
    expect(screen.getByText('Pesticide Residues')).toBeInTheDocument();
    expect(screen.getByText('Bacteria & Pathogens')).toBeInTheDocument();
    expect(screen.getByText('Molds & Fungi')).toBeInTheDocument();
    expect(screen.getByText('Waxes & Surface Coatings')).toBeInTheDocument();
    expect(screen.getByText(/helps reduce up to 99\.9%/i)).toBeInTheDocument();
    expect(document.body.textContent ?? '').not.toMatch(/\b(meat|fish|poultry|eggs?)\b/i);

    // Nitrate table
    const table = screen.getByRole('table');
    expect(within(table).getByText(/Normal Natural Levels \(Benefits\)/i)).toBeInTheDocument();
    expect(within(table).getByText(/Excess Levels \(Risks\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Blue Baby Syndrome/i)).toBeInTheDocument();
    expect(screen.getByText(/nitrosamines/i)).toBeInTheDocument();

    // HACCP status
    expect(screen.getByText(/HACCP Certification — In Progress/i)).toBeInTheDocument();
  });

  it('displays the 5 selected news clippings and supports lightbox navigation', async () => {
    render(
      <MemoryRouter>
        <HowWeCleanPage />
      </MemoryRouter>
    );

    const images = screen.getAllByRole('img');
    expect(images).toHaveLength(5);
    for (const img of images) {
      expect(img.getAttribute('src')).not.toMatch(/unused-/);
    }

    expect(
      screen.getByRole('button', { name: /Patented AI Organic Coating & Sorting Machine/i })
    ).toBeInTheDocument();

    // Open first clipping lightbox
    fireEvent.click(screen.getByRole('button', { name: /Drain-Water Vegetable Farming/i }));
    const dialog = screen.getByRole('dialog');
    expect(within(dialog).getByText('1 / 5')).toBeInTheDocument();

    // Advance to next clipping
    fireEvent.click(within(dialog).getByRole('button', { name: 'Next clipping' }));
    expect(within(dialog).getByText('2 / 5')).toBeInTheDocument();

    // Close lightbox
    fireEvent.click(within(dialog).getByRole('button', { name: 'Close' }));
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    });
  });
});
