import { initialCategories, initialProducts } from '../../data/seedData';
import type { Category, Product } from '../../types';
import type {
  CatalogueCategory,
  CatalogueProduct,
  HealthResponse,
  PaginatedList,
} from './types';

const STORAGE_KEY = 'ANNAPURNA_STORE_V1';

interface StoredSlice {
  categories?: Category[];
  products?: Product[];
}

function readDemoStore(): { categories: Category[]; products: Product[] } {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as StoredSlice;
      if (Array.isArray(parsed.categories) && Array.isArray(parsed.products)) {
        return { categories: parsed.categories, products: parsed.products };
      }
    }
  } catch {
    // Fall back to seed data if localStorage is unavailable or corrupted
  }
  return { categories: initialCategories, products: initialProducts };
}

export const demoAdapter = {
  async getHealth(): Promise<HealthResponse> {
    return { status: 'ok', mode: 'demo' };
  },

  async getCategories(): Promise<PaginatedList<CatalogueCategory>> {
    const { categories } = readDemoStore();
    return {
      items: categories.map((c) => ({
        id: c.id,
        name: c.name,
        slug: c.slug,
        parent_id: null,
      })),
      next_cursor: null,
    };
  },

  async getProducts(params?: {
    q?: string;
    category_id?: string;
  }): Promise<PaginatedList<CatalogueProduct>> {
    const { categories, products } = readDemoStore();
    const catMap = new Map(categories.map((c) => [c.id, c]));

    let filtered = products.filter((p) => p.isActive);
    if (params?.category_id) {
      filtered = filtered.filter((p) => p.categoryId === params.category_id);
    }
    if (params?.q) {
      const q = params.q.toLowerCase();
      filtered = filtered.filter(
        (p) =>
          p.name.toLowerCase().includes(q) ||
          p.description.toLowerCase().includes(q)
      );
    }

    return {
      items: filtered.map((p) => {
        const cat = catMap.get(p.categoryId);
        return {
          id: p.id,
          slug: p.id,
          name: p.name,
          description: p.description,
          category: {
            id: cat?.id ?? p.categoryId,
            name: cat?.name ?? 'Produce',
            slug: cat?.slug ?? 'produce',
            parent_id: null,
          },
          images: [{ url: p.image, alt: p.name }],
          variants: [
            {
              id: p.id,
              label: p.unitLabel,
              unit: p.unitLabel,
              price: { amount_minor: Math.round(p.price * 100), currency: 'INR' },
              available: p.stockQuantity > 0,
            },
          ],
        };
      }),
      next_cursor: null,
    };
  },
};
