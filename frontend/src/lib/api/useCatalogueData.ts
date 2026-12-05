import { useCallback, useEffect, useState } from 'react';
import { catalogueApi, type CatalogueQueryParams } from './catalogue';
import { isDemoMode } from './config';
import type { CatalogueCategory, CatalogueProduct } from './types';

export interface UseCatalogueResult {
  products: CatalogueProduct[];
  categories: CatalogueCategory[];
  nextCursor: string | null;
  loading: boolean;
  error: string | null;
  retry: () => void;
}

/**
 * Loads catalogue categories and products via `catalogueApi`.
 * In `demo` mode, resolves immediately from `demoAdapter` without network calls.
 * In `api` mode, provides loading, error, and retry states for `/api/v1`.
 */
export function useCatalogueData(
  params?: CatalogueQueryParams
): UseCatalogueResult {
  const [products, setProducts] = useState<CatalogueProduct[]>([]);
  const [categories, setCategories] = useState<CatalogueCategory[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(!isDemoMode());
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const retry = useCallback(() => setTick((t) => t + 1), []);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      setError(null);
      setNextCursor(null);
      try {
        const [catsRes, prodsRes] = await Promise.all([
          catalogueApi.getCategories(),
          catalogueApi.getProducts(params),
        ]);
        if (!cancelled) {
          setCategories(catsRes.items);
          setProducts(prodsRes.items);
          setNextCursor(prodsRes.next_cursor);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : 'Failed to load catalogue'
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [params?.q, params?.category_id, params?.available_only, params?.sort, params?.cursor, params?.limit, tick]);

  return { products, categories, nextCursor, loading, error, retry };
}
