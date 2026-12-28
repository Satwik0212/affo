// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProductForm } from './ProductForm';
import { adminApi } from '../../lib/api/admin';
import { catalogueApi } from '../../lib/api/catalogue';

const mockToastSuccess = vi.fn();
const mockToastError = vi.fn();

vi.mock('../../lib/api/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api/config')>();
  return {
    ...actual,
    isDemoMode: () => false,
  };
});

vi.mock('../../store/AppStoreContext', () => ({
  useAppStore: () => ({
    categories: [{ id: 'cat-demo', name: 'Demo Category' }],
    cart: [],
    addToCart: vi.fn(),
    updateCartQty: vi.fn(),
    removeFromCart: vi.fn(),
    getCategoryById: () => undefined,
    dispatch: vi.fn(),
  }),
}));

vi.mock('../ui/Toast', () => ({
  useToast: () => ({
    success: mockToastSuccess,
    error: mockToastError,
    info: vi.fn(),
  }),
}));

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  mockToastSuccess.mockReset();
  mockToastError.mockReset();
});

describe('ProductForm API mode validation', () => {
  it('loads real API categories, enables Initial Stock on new products, and rejects blob URLs', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [{ id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' }],
      next_cursor: null,
    });
    const createSpy = vi.spyOn(catalogueApi, 'createAdminProduct').mockResolvedValue({
      id: 'prod-new',
      slug: 'organic-spinach',
      name: 'Organic Spinach',
      description: 'Freshly harvested baby spinach leaves.',
      category: { id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' },
      images: [],
      variants: [],
    });

    const { container } = render(
      <MemoryRouter>
        <ProductForm isEditing={false} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('option', { name: 'Fresh Vegetables' })).toHaveValue('cat-uuid-1');
    });

    expect(screen.getByLabelText(/Compare-At Price \/ MRP/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Initial Stock Quantity \(Units\)/i)).toBeInTheDocument();

    // Submit too-short name/description to verify Zod validation messages
    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'A' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Too short' },
    });
    fireEvent.submit(container.querySelector('form')!);
    await waitFor(() => {
      expect(screen.getByText(/Produce name must be at least 2 characters/i)).toBeInTheDocument();
      expect(screen.getByText(/Description must be at least 10 characters/i)).toBeInTheDocument();
    });

    // Fill valid fields but enter a blob: URL and confirm submission is blocked
    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'Organic Spinach' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Freshly harvested baby spinach leaves.' },
    });
    fireEvent.change(screen.getByPlaceholderText(/https:\/\/\.\.\. or \/images\//i), {
      target: { value: 'blob:http://localhost:5173/abc-123' },
    });

    fireEvent.submit(container.querySelector('form')!);
    await waitFor(() => {
      expect(screen.getByText(/Temporary blob:.*not supported|cannot be saved/i)).toBeInTheDocument();
    });
    expect(createSpy).not.toHaveBeenCalled();
  });

  it('creates product and adds initial stock via inventory ledger when Initial Stock > 0', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [{ id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' }],
      next_cursor: null,
    });
    const createSpy = vi.spyOn(catalogueApi, 'createAdminProduct').mockResolvedValue({
      id: 'prod-new',
      slug: 'fresh-tomato',
      name: 'Fresh Tomato',
      description: 'Fresh ozone-washed farm tomatoes.',
      category: { id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' },
      images: [],
      variants: [
        {
          id: 'var-uuid-1',
          sku: 'AFFO-1234',
          label: '1 kg',
          unit: '1 kg',
          price: { amount_minor: 3000, currency: 'INR' },
          available: false,
        },
      ],
    });
    const adjustSpy = vi.spyOn(adminApi, 'adjustInventory').mockResolvedValue({
      movement_id: 'mov-1',
      variant_id: 'var-uuid-1',
      on_hand: 50,
      reserved: 0,
      available: 50,
    });

    const { container } = render(
      <MemoryRouter initialEntries={['/admin/products/new']}>
        <Routes>
          <Route path="/admin/products/new" element={<ProductForm isEditing={false} />} />
          <Route path="/admin/products" element={<div>Products List</div>} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('option', { name: 'Fresh Vegetables' })).toHaveValue('cat-uuid-1');
    });

    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'Fresh Tomato' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Fresh ozone-washed farm tomatoes.' },
    });
    fireEvent.change(screen.getByLabelText(/Initial Stock Quantity \(Units\)/i), {
      target: { value: '50' },
    });

    fireEvent.submit(container.querySelector('form')!);
    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledTimes(1);
      expect(adjustSpy).toHaveBeenCalledWith({
        variant_id: 'var-uuid-1',
        delta: 50,
        reason: 'Initial stock on product creation',
      });
      expect(screen.getByText('Products List')).toBeInTheDocument();
    });
  });

  it('redirects to Farm Inventory with an error toast if product creation succeeds but stock adjustment fails', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [{ id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' }],
      next_cursor: null,
    });
    vi.spyOn(catalogueApi, 'createAdminProduct').mockResolvedValue({
      id: 'prod-new',
      slug: 'fresh-tomato',
      name: 'Fresh Tomato',
      description: 'Fresh ozone-washed farm tomatoes.',
      category: { id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' },
      images: [],
      variants: [
        {
          id: 'var-uuid-1',
          sku: 'AFFO-1234',
          label: '1 kg',
          unit: '1 kg',
          price: { amount_minor: 3000, currency: 'INR' },
          available: false,
        },
      ],
    });
    vi.spyOn(adminApi, 'adjustInventory').mockRejectedValue(new Error('Service unavailable'));

    const { container } = render(
      <MemoryRouter initialEntries={['/admin/products/new']}>
        <Routes>
          <Route path="/admin/products/new" element={<ProductForm isEditing={false} />} />
          <Route path="/admin/inventory" element={<div>Farm Inventory Page</div>} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('option', { name: 'Fresh Vegetables' })).toHaveValue('cat-uuid-1');
    });

    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'Fresh Tomato' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Fresh ozone-washed farm tomatoes.' },
    });
    fireEvent.change(screen.getByLabelText(/Initial Stock Quantity \(Units\)/i), {
      target: { value: '25' },
    });

    fireEvent.submit(container.querySelector('form')!);
    await waitFor(() => {
      expect(mockToastError).toHaveBeenCalledWith(
        'Product Created, Stock Failed',
        expect.stringContaining('Service unavailable')
      );
      expect(screen.getByText('Farm Inventory Page')).toBeInTheDocument();
    });
  });

  it('keeps stock read-only on edit page and links directly to Farm Inventory', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [{ id: 'cat-uuid-1', slug: 'dairy', name: 'Farm Dairy & Ghee' }],
      next_cursor: null,
    });

    render(
      <MemoryRouter>
        <ProductForm
          isEditing={true}
          initialProduct={{
            id: 'prod-1',
            name: 'Dev A2 Bilona Ghee',
            description: 'Developer-only sample product.',
            categoryId: 'cat-uuid-1',
            image: '',
            price: 100,
            unitLabel: '500 ml',
            stockQuantity: 11,
            isActive: true,
            createdAt: '',
            updatedAt: '',
          }}
        />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/On hand: 11/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Read-only here in API mode/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Farm Inventory/i })).toHaveAttribute(
      'href',
      '/admin/inventory'
    );
  });

  it('validates, submits, pre-fills, and explicitly clears compare_at_price_minor in API mode', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [{ id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' }],
      next_cursor: null,
    });
    const createSpy = vi.spyOn(catalogueApi, 'createAdminProduct').mockResolvedValue({
      id: 'prod-mrp',
      slug: 'mrp-tomatoes',
      name: 'MRP Tomatoes',
      description: 'Fresh red tomatoes with MRP.',
      category: { id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' },
      images: [],
      variants: [
        {
          id: 'var-mrp',
          label: '1 kg',
          unit: '1 kg',
          price: { amount_minor: 6000, currency: 'INR' },
          compare_at_price: { amount_minor: 8000, currency: 'INR' },
          available: true,
        },
      ],
    });

    const { container, unmount } = render(
      <MemoryRouter>
        <ProductForm isEditing={false} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('option', { name: 'Fresh Vegetables' })).toHaveValue('cat-uuid-1');
    });

    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'MRP Tomatoes' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Fresh red tomatoes with MRP.' },
    });
    fireEvent.change(screen.getByLabelText(/Selling Price/i), {
      target: { value: '60' },
    });
    fireEvent.change(screen.getByLabelText(/Compare-At Price \/ MRP/i), {
      target: { value: '50' },
    });
    fireEvent.submit(container.querySelector('form')!);

    await waitFor(() => {
      expect(
        screen.getByText(/Original Compare-At Price must be strictly higher than Selling Price/i)
      ).toBeInTheDocument();
    });
    expect(createSpy).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText(/Compare-At Price \/ MRP/i), {
      target: { value: '80' },
    });
    fireEvent.submit(container.querySelector('form')!);

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          price_minor: 6000,
          compare_at_price_minor: 8000,
        })
      );
    });

    unmount();

    const updateSpy = vi.spyOn(catalogueApi, 'updateAdminProduct').mockResolvedValue({
      id: 'prod-mrp',
      slug: 'mrp-tomatoes',
      name: 'MRP Tomatoes',
      description: 'Fresh red tomatoes with MRP.',
      category: { id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' },
      images: [],
      variants: [],
    });

    const editRender = render(
      <MemoryRouter>
        <ProductForm
          isEditing={true}
          initialProduct={{
            id: 'prod-mrp',
            name: 'MRP Tomatoes',
            description: 'Fresh red tomatoes with MRP.',
            categoryId: 'cat-uuid-1',
            image: '',
            price: 60,
            compareAtPrice: 80,
            unitLabel: '1 kg',
            stockQuantity: 10,
            isActive: true,
            createdAt: '',
            updatedAt: '',
          }}
        />
      </MemoryRouter>
    );

    const mrpInput = screen.getByLabelText(/Compare-At Price \/ MRP/i) as HTMLInputElement;
    expect(mrpInput.value).toBe('80');

    await waitFor(() => {
      expect(editRender.getByRole('option', { name: 'Fresh Vegetables' })).toHaveValue('cat-uuid-1');
    });

    fireEvent.change(mrpInput, { target: { value: '' } });
    fireEvent.submit(editRender.container.querySelector('form')!);

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(
        'prod-mrp',
        expect.objectContaining({
          price_minor: 6000,
          compare_at_price_minor: null,
        })
      );
    });
  });

  it('uploads valid image via ImageKit, rejects invalid/oversized files, and surfaces upload errors without blob URLs', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [{ id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' }],
      next_cursor: null,
    });
    const authSpy = vi.spyOn(adminApi, 'getImageKitUploadAuth').mockResolvedValue({
      token: 'tok-123',
      expire: 1800000000,
      signature: 'sig-abc',
      public_key: 'pub-key',
      url_endpoint: 'https://ik.imagekit.io/annapurna',
      folder: '/annapurna/products',
    });
    const createSpy = vi.spyOn(catalogueApi, 'createAdminProduct').mockResolvedValue({
      id: 'prod-ik',
      slug: 'ik-okra',
      name: 'Fresh Okra',
      description: 'Tender green okra pods.',
      category: { id: 'cat-uuid-1', slug: 'vegetables', name: 'Fresh Vegetables' },
      images: [{ url: 'https://ik.imagekit.io/annapurna/okra.jpg', alt: 'Fresh Okra' }],
      variants: [],
    });

    class MockXHR {
      status = 200;
      responseText = JSON.stringify({ url: 'https://ik.imagekit.io/annapurna/okra.jpg' });
      upload: { onprogress?: (ev: { lengthComputable: boolean; loaded: number; total: number }) => void } = {};
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;
      open = vi.fn();
      send = vi.fn(() => {
        this.upload.onprogress?.({ lengthComputable: true, loaded: 50, total: 100 });
        this.onload?.();
      });
    }
    vi.stubGlobal('XMLHttpRequest', MockXHR);

    const { container } = render(
      <MemoryRouter>
        <ProductForm isEditing={false} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('option', { name: 'Fresh Vegetables' })).toHaveValue('cat-uuid-1');
    });

    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;

    // 1. Reject non-image file without calling backend
    const txtFile = new File(['hello'], 'notes.txt', { type: 'text/plain' });
    fireEvent.change(fileInput, { target: { files: [txtFile] } });
    await waitFor(() => {
      expect(screen.getByText(/Unsupported file type/i)).toBeInTheDocument();
    });
    expect(authSpy).not.toHaveBeenCalled();

    // 2. Reject oversized (> 5 MB) image file without calling backend
    const bigFile = new File([new Uint8Array(6 * 1024 * 1024)], 'huge.png', { type: 'image/png' });
    fireEvent.change(fileInput, { target: { files: [bigFile] } });
    await waitFor(() => {
      expect(screen.getByText(/Maximum allowed size is 5 MB/i)).toBeInTheDocument();
    });
    expect(authSpy).not.toHaveBeenCalled();

    // 3. Valid JPEG upload -> receives HTTPS ImageKit URL and saves with product
    const validFile = new File(['img-bytes'], 'okra.jpg', { type: 'image/jpeg' });
    fireEvent.change(fileInput, { target: { files: [validFile] } });
    await waitFor(() => {
      expect(authSpy).toHaveBeenCalledTimes(1);
      expect(screen.getByPlaceholderText(/https:\/\/\.\.\. or/i)).toHaveValue(
        'https://ik.imagekit.io/annapurna/okra.jpg'
      );
    });

    fireEvent.change(screen.getByPlaceholderText(/Organic Seedless Watermelon/i), {
      target: { value: 'Fresh Okra' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Cultivation notes/i), {
      target: { value: 'Tender green okra pods.' },
    });
    fireEvent.submit(container.querySelector('form')!);

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          image_url: 'https://ik.imagekit.io/annapurna/okra.jpg',
        })
      );
    });

    // 4. Upload auth failure (e.g. 503 unconfigured) surfaces error and never sets blob: URL
    authSpy.mockRejectedValueOnce(new Error('ImageKit upload is not configured.'));
    fireEvent.change(fileInput, { target: { files: [validFile] } });
    await waitFor(() => {
      expect(screen.getByText(/ImageKit upload is not configured/i)).toBeInTheDocument();
    });
    expect(
      (screen.getByPlaceholderText(/https:\/\/\.\.\. or/i) as HTMLInputElement).value
    ).not.toMatch(/^blob:/);

    vi.unstubAllGlobals();
  });

  it('shows inline category creator when no categories exist and selects the newly created category', async () => {
    vi.spyOn(catalogueApi, 'getCategories').mockResolvedValue({
      items: [],
      next_cursor: null,
    });
    const createCatSpy = vi.spyOn(adminApi, 'createCategory').mockResolvedValue({
      id: 'cat-created-1',
      slug: 'fresh-fruits',
      name: 'Fresh Fruits',
      parent_id: null,
    });

    render(
      <MemoryRouter initialEntries={['/admin/products/new']}>
        <Routes>
          <Route path="/admin/products/new" element={<ProductForm />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/No categories yet — create one below/i)).toBeInTheDocument();
    });

    const catInput = screen.getByLabelText(/New category name/i);
    fireEvent.change(catInput, { target: { value: 'Fresh Fruits' } });
    fireEvent.click(screen.getByRole('button', { name: /Add Category/i }));

    await waitFor(() => {
      expect(createCatSpy).toHaveBeenCalledWith({ name: 'Fresh Fruits' });
      expect(screen.getByRole('option', { name: 'Fresh Fruits' })).toBeInTheDocument();
      expect(mockToastSuccess).toHaveBeenCalledWith(
        'Category Created',
        '"Fresh Fruits" is now selected.'
      );
    });
  });
});
