// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it } from 'vitest';
import { FoodSafetyTabsSection } from './FoodSafetyTabsSection';

afterEach(() => {
  cleanup();
});

describe('FoodSafetyTabsSection', () => {
  it('defaults to News Reports tab at 1-3 of 4 with 4 clippings (no Sheopur) and supports slider + lightbox', async () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <FoodSafetyTabsSection />
      </MemoryRouter>
    );

    expect(screen.getByRole('tab', { name: /News Reports/i })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tab', { name: /Ozone Wash/i })).toHaveAttribute('aria-selected', 'false');
    expect(screen.getByRole('tab', { name: /Nitrate Guide/i })).toHaveAttribute('aria-selected', 'false');
    expect(screen.getByText('1–3 of 4')).toBeInTheDocument();

    const images = screen.getAllByRole('img');
    expect(images).toHaveLength(4);
    for (const img of images) {
      expect(img.getAttribute('src')).not.toMatch(/sheopur|unused-/i);
    }
    expect(screen.queryByText(/Sheopur/i)).not.toBeInTheDocument();

    expect(
      screen.getByText(/Published newspaper clippings are shared strictly for public food-safety awareness/i)
    ).toBeInTheDocument();

    // Advance slider
    fireEvent.click(screen.getByRole('button', { name: /Next news clippings/i }));
    expect(screen.getByText('2–4 of 4')).toBeInTheDocument();

    // Open lightbox on first clipping
    fireEvent.click(screen.getByRole('button', { name: /Drain-Water Vegetable Farming/i }));
    const dialog = screen.getByRole('dialog');
    expect(within(dialog).getByText('1 / 4')).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole('button', { name: 'Next clipping' }));
    expect(within(dialog).getByText('2 / 4')).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole('button', { name: 'Close' }));
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    });
  });

  it('activates Ozone Wash tab directly from #ozone-wash hash and switches tabs cleanly', () => {
    render(
      <MemoryRouter initialEntries={['/#ozone-wash']}>
        <FoodSafetyTabsSection />
      </MemoryRouter>
    );

    expect(screen.getByRole('tab', { name: /Ozone Wash/i })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('Filtered Pre-Rinse')).toBeInTheDocument();
    expect(screen.getByText('Dissolved Ozone Bubble Wash')).toBeInTheDocument();
    expect(screen.getByText('Sanitized Air-Dry & Pack')).toBeInTheDocument();
    expect(screen.getByText('Pesticide Residues')).toBeInTheDocument();
    expect(screen.getByText('Bacteria & Pathogens')).toBeInTheDocument();
    expect(screen.getByText('Molds & Fungi')).toBeInTheDocument();
    expect(screen.getByText('Waxes & Surface Coatings')).toBeInTheDocument();
    expect(document.body.textContent ?? '').not.toMatch(/\b(meat|fish|poultry|eggs?)\b/i);

    // Switch to Nitrate Guide
    fireEvent.click(screen.getByRole('tab', { name: /Nitrate Guide/i }));
    const table = screen.getByRole('table');
    expect(within(table).getByText(/Normal Natural Levels \(Benefits\)/i)).toBeInTheDocument();
    expect(within(table).getByText(/Excess Levels \(Risks\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Blue Baby Syndrome/i)).toBeInTheDocument();
    expect(screen.getByText(/nitrosamines/i)).toBeInTheDocument();
    expect(screen.getByText(/HACCP Certification — In Progress/i)).toBeInTheDocument();
  });
});
