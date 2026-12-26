import { apiClient, ApiClientError, assertApiMode } from './client';
import { isDemoMode } from './config';
import { demoAdapter } from './demoAdapter';
import type {
  CatalogueCategory,
  CatalogueProduct,
  PaginatedList,
} from './types';

export interface CatalogueQueryParams {
  q?: string;
  category_id?: string;
  available_only?: boolean;
  sort?: 'featured' | 'price_asc' | 'price_desc';
  cursor?: string;
  limit?: number;
}

export interface AdminProductPayload {
  name: string;
  description: string;
  category_id: string;
  unit: string;
  price_minor: number;
  compare_at_price_minor?: number | null;
  is_active: boolean;
  image_url?: string;
}

export const catalogueApi = {
  getCategories(): Promise<PaginatedList<CatalogueCategory>> {
    if (isDemoMode()) {
      return demoAdapter.getCategories();
    }
    return apiClient.get<PaginatedList<CatalogueCategory>>('/categories');
  },

  async getProducts(
    params?: CatalogueQueryParams
  ): Promise<PaginatedList<CatalogueProduct>> {
    if (isDemoMode()) {
      const res = await demoAdapter.getProducts({
        q: params?.q,
        category_id: params?.category_id,
      });
      let items = res.items;
      if (params?.available_only) {
        items = items.filter((p) => p.variants.some((v) => v.available));
      }
      if (params?.limit && params.limit > 0) {
        items = items.slice(0, params.limit);
      }
      return { items, next_cursor: res.next_cursor };
    }
    const qs = new URLSearchParams();
    if (params?.q) qs.set('q', params.q);
    if (params?.category_id) qs.set('category_id', params.category_id);
    if (params?.available_only) qs.set('available_only', 'true');
    if (params?.sort) qs.set('sort', params.sort);
    if (params?.cursor) qs.set('cursor', params.cursor);
    if (params?.limit) qs.set('limit', String(params.limit));
    const query = qs.toString();
    return apiClient.get<PaginatedList<CatalogueProduct>>(
      `/products${query ? `?${query}` : ''}`
    );
  },

  async getProductById(id: string): Promise<CatalogueProduct> {
    if (isDemoMode()) {
      const list = await demoAdapter.getProducts();
      const found = list.items.find((p) => p.id === id);
      if (!found) {
        throw new ApiClientError(404, {
          code: 'not_found',
          message: `Product ${id} not found`,
        });
      }
      return found;
    }
    return apiClient.get<CatalogueProduct>(`/products/${encodeURIComponent(id)}`);
  },

  createAdminProduct(payload: AdminProductPayload): Promise<CatalogueProduct> {
    if (isDemoMode()) return assertApiMode('catalogueApi.createAdminProduct');
    return apiClient.post<CatalogueProduct>('/admin/products', payload);
  },

  updateAdminProduct(
    id: string,
    payload: Partial<AdminProductPayload>
  ): Promise<CatalogueProduct> {
    if (isDemoMode()) return assertApiMode('catalogueApi.updateAdminProduct');
    return apiClient.patch<CatalogueProduct>(
      `/admin/products/${encodeURIComponent(id)}`,
      payload
    );
  },
};
