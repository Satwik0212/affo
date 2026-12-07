import { describe, expect, it, vi, afterEach } from 'vitest';
import { catalogueApi } from './catalogue';
import { resolveCartVariantMeta } from './cartDisplay';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('resolveCartVariantMeta', () => {
  it('returns empty map without calling catalogueApi when cart is empty', async () => {
    const spy = vi.spyOn(catalogueApi, 'getProducts');
    const result = await resolveCartVariantMeta([]);
    expect(result).toEqual({});
    expect(spy).not.toHaveBeenCalled();
  });

  it('hydrates matching variant_id entries from catalogueApi.getProducts', async () => {
    vi.spyOn(catalogueApi, 'getProducts').mockResolvedValue({
      items: [
        {
          id: 'prod-1',
          slug: 'shimla-apple',
          name: 'Shimla Apple',
          description: 'Fresh hill apples',
          category: { id: 'cat-1', slug: 'fruits', name: 'Fruits' },
          images: [{ url: '/images/products/apple.jpg', alt: 'Shimla Apple' }],
          variants: [
            {
              id: 'var-1',
              label: '1 kg',
              unit: '1 kg',
              price: { amount_minor: 18000, currency: 'INR' },
              available: true,
            },
          ],
        },
      ],
      next_cursor: null,
    });

    const result = await resolveCartVariantMeta([
      { variant_id: 'var-1', quantity: 2 },
      { variant_id: 'var-missing', quantity: 1 },
    ]);

    expect(result['var-1']).toEqual({
      productId: 'prod-1',
      productName: 'Shimla Apple',
      unit: '1 kg',
      image: '/images/products/apple.jpg',
    });
    expect(result['var-missing']).toBeUndefined();
  });

  it('returns empty map gracefully when catalogueApi.getProducts fails', async () => {
    vi.spyOn(catalogueApi, 'getProducts').mockRejectedValue(new Error('Network down'));
    const result = await resolveCartVariantMeta([{ variant_id: 'var-1', quantity: 1 }]);
    expect(result).toEqual({});
  });
});
