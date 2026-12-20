// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Drawer } from './Drawer';
import { Input } from './Input';
import { Modal } from './Modal';
import { Select } from './Select';

afterEach(() => {
  cleanup();
});

describe('UI accessibility', () => {
  it('Modal renders dialog semantics and closes on Escape', () => {
    const onClose = vi.fn();
    render(
      <Modal isOpen={true} onClose={onClose} title="Confirm Action">
        <p>Dialog content</p>
      </Modal>
    );

    const dialog = screen.getByRole('dialog');
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    const heading = screen.getByText('Confirm Action');
    expect(dialog).toHaveAttribute('aria-labelledby', heading.getAttribute('id'));

    fireEvent.keyDown(window, { key: 'Escape' });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('Drawer renders dialog semantics and closes on Escape', () => {
    const onClose = vi.fn();
    render(
      <Drawer isOpen={true} onClose={onClose} title="Shopping Basket">
        <p>Drawer content</p>
      </Drawer>
    );

    const dialog = screen.getByRole('dialog');
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    const heading = screen.getByText('Shopping Basket');
    expect(dialog).toHaveAttribute('aria-labelledby', heading.getAttribute('id'));

    fireEvent.keyDown(window, { key: 'Escape' });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('Select renders valid option elements for all options', () => {
    render(
      <Select
        label="Pack Unit"
        options={[
          { value: '500g', label: '500 g' },
          { value: '1kg', label: '1 kg' },
        ]}
      />
    );

    const select = screen.getByLabelText('Pack Unit');
    expect(select.tagName).toBe('SELECT');
    const options = screen.getAllByRole('option');
    expect(options).toHaveLength(2);
    expect(options[0]).toHaveValue('500g');
    expect(options[0]).toHaveTextContent('500 g');
    expect(options[1]).toHaveValue('1kg');
    expect(options[1]).toHaveTextContent('1 kg');
  });

  it('Input password field toggles visibility with accessible button', () => {
    render(<Input label="Password" type="password" defaultValue="secret123" />);

    const input = screen.getByLabelText('Password') as HTMLInputElement;
    expect(input.type).toBe('password');

    const toggle = screen.getByRole('button', { name: 'Show password' });
    expect(toggle).toHaveAttribute('aria-pressed', 'false');

    fireEvent.click(toggle);
    expect(input.type).toBe('text');
    expect(screen.getByRole('button', { name: 'Hide password' })).toHaveAttribute(
      'aria-pressed',
      'true'
    );

    fireEvent.click(screen.getByRole('button', { name: 'Hide password' }));
    expect(input.type).toBe('password');
  });
});
