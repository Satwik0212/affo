import { apiClient, ApiClientError } from './client';
import { API_BASE_URL, DATA_MODE, isDemoMode } from './config';
import { demoAdapter } from './demoAdapter';
import type {
  CatalogueCategory,
  CatalogueProduct,
  HealthResponse,
  PaginatedList,
} from './types';

export { apiClient, ApiClientError, API_BASE_URL, DATA_MODE, demoAdapter, isDemoMode };
export { adminApi } from './admin';
export { addressesApi } from './addresses';
export { authApi } from './auth';
export { catalogueApi } from './catalogue';
export { ordersApi } from './orders';
export { useCatalogueData } from './useCatalogueData';
export type * from './types';

/**
 * Unified data boundary: delegates to `demoAdapter` when `VITE_DATA_MODE=demo`
 * (default) and to `apiClient` when `VITE_DATA_MODE=api`.
 */
export const dataClient = {
  getHealth: (): Promise<HealthResponse> =>
    isDemoMode() ? demoAdapter.getHealth() : apiClient.getHealth(),

  getCategories: (): Promise<PaginatedList<CatalogueCategory>> =>
    isDemoMode()
      ? demoAdapter.getCategories()
      : apiClient.get<PaginatedList<CatalogueCategory>>('/categories'),

  getProducts: (params?: {
    q?: string;
    category_id?: string;
  }): Promise<PaginatedList<CatalogueProduct>> => {
    if (isDemoMode()) {
      return demoAdapter.getProducts(params);
    }
    const qs = new URLSearchParams();
    if (params?.q) qs.set('q', params.q);
    if (params?.category_id) qs.set('category_id', params.category_id);
    const query = qs.toString();
    return apiClient.get<PaginatedList<CatalogueProduct>>(
      `/products${query ? `?${query}` : ''}`
    );
  },
};
