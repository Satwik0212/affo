// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it } from 'vitest';
import { UspShowcaseSection } from './UspShowcaseSection';

afterEach(() => {
  cleanup();
});

describe('UspShowcaseSection educational modals (Batch 2)', () => {
  it('shows 4 veg-only ozonation benefits with safer 99.9% wording and zero meat/fish/poultry/egg claims', () => {
    render(
      <MemoryRouter>
        <UspShowcaseSection />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /Ozone Clean/i }));
    const dialog = screen.getByRole('dialog');

    expect(within(dialog).getByText('Ozone Clean — Triple-Stage Wash')).toBeInTheDocument();
    expect(within(dialog).getByText('Pesticide Residues')).toBeInTheDocument();
    expect(within(dialog).getByText('Bacteria & Pathogens')).toBeInTheDocument();
    expect(within(dialog).getByText('Molds & Fungi')).toBeInTheDocument();
    expect(within(dialog).getByText('Waxes & Surface Coatings')).toBeInTheDocument();
    expect(within(dialog).getByText(/Helps reduce common surface bacteria/i)).toBeInTheDocument();

    const text = dialog.textContent ?? '';
    expect(text).not.toMatch(/\b(meat|fish|poultry|eggs?)\b/i);
    expect(text).not.toMatch(/99\.9%/i);
  });

  it('shows the simple-English Nitrate Good vs Excess table and key health risks', () => {
    render(
      <MemoryRouter>
        <UspShowcaseSection />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /Nitrate Tested/i }));
    const dialog = screen.getByRole('dialog');
    const table = within(dialog).getByRole('table');

    expect(within(table).getByText(/Normal Natural Levels \(Benefits\)/i)).toBeInTheDocument();
    expect(within(table).getByText(/Nitric Oxide/i)).toBeInTheDocument();
    expect(within(table).getByText(/Excess Levels \(Risks\)/i)).toBeInTheDocument();
    expect(within(table).getByText(/nitrite/i)).toBeInTheDocument();

    expect(within(dialog).getByText(/Blue Baby Syndrome/i)).toBeInTheDocument();
    expect(within(dialog).getByText(/Methemoglobinemia/i)).toBeInTheDocument();
    expect(within(dialog).getByText(/nitrosamines/i)).toBeInTheDocument();
  });

  it('keeps HACCP clearly marked as In Progress', () => {
    render(
      <MemoryRouter>
        <UspShowcaseSection />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /HACCP/i }));
    const dialog = screen.getByRole('dialog');

    expect(within(dialog).getByText('HACCP-Aligned Quality & Hygiene')).toBeInTheDocument();
    expect(within(dialog).getByText('In Progress')).toBeInTheDocument();
    expect(within(dialog).getByText(/certification process currently underway/i)).toBeInTheDocument();
  });
});
