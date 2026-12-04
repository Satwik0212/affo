import { apiClient, assertApiMode } from './client';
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

  getProducts(
    params?: CatalogueQueryParams
  ): Promise<PaginatedList<CatalogueProduct>> {
    if (isDemoMode()) {
      return demoAdapter.getProducts({
        q: params?.q,
        category_id: params?.category_id,
      });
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

  async getProductById(id: string): Promise<CatalogueProduct | null> {
    if (isDemoMode()) {
      const list = await demoAdapter.getProducts();
      return list.items.find((p) => p.id === id) ?? null;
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
