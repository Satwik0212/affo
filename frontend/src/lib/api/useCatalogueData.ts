import { useCallback, useEffect, useState } from 'react';
import { catalogueApi, type CatalogueQueryParams } from './catalogue';
import { isDemoMode } from './config';
import type { CatalogueCategory, CatalogueProduct } from './types';

export interface UseCatalogueOptions {
  skipProducts?: boolean;
}

export interface UseCatalogueResult {
  products: CatalogueProduct[];
  categories: CatalogueCategory[];
  nextCursor: string | null;
  loading: boolean;
  loadingMore: boolean;
  error: string | null;
  retry: () => void;
  loadMore: () => Promise<void>;
}

/**
 * Loads catalogue categories and products via `catalogueApi`.
 * In `demo` mode, resolves immediately from `demoAdapter` without network calls.
 * In `api` mode, provides loading, cursor pagination (`loadMore`), error, and retry states for `/api/v1`.
 */
export function useCatalogueData(
  params?: CatalogueQueryParams,
  options?: UseCatalogueOptions
): UseCatalogueResult {
  const skipProducts = Boolean(options?.skipProducts);
  const [products, setProducts] = useState<CatalogueProduct[]>([]);
  const [categories, setCategories] = useState<CatalogueCategory[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(!isDemoMode());
  const [loadingMore, setLoadingMore] = useState<boolean>(false);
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
        const catsPromise = catalogueApi.getCategories();
        const prodsPromise = skipProducts
          ? Promise.resolve({ items: [] as CatalogueProduct[], next_cursor: null })
          : catalogueApi.getProducts({
              q: params?.q,
              category_id: params?.category_id,
              available_only: params?.available_only,
              sort: params?.sort,
              limit: params?.limit,
            });

        const [catsRes, prodsRes] = await Promise.all([catsPromise, prodsPromise]);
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
  }, [
    skipProducts,
    params?.q,
    params?.category_id,
    params?.available_only,
    params?.sort,
    params?.limit,
    tick,
  ]);

  const loadMore = useCallback(async () => {
    if (skipProducts || !nextCursor || loadingMore) return;
    setLoadingMore(true);
    try {
      const res = await catalogueApi.getProducts({
        q: params?.q,
        category_id: params?.category_id,
        available_only: params?.available_only,
        sort: params?.sort,
        cursor: nextCursor,
        limit: params?.limit,
      });
      setProducts((prev) => {
        const seen = new Set(prev.map((p) => p.id));
        const merged = [...prev];
        for (const item of res.items) {
          if (!seen.has(item.id)) {
            merged.push(item);
          }
        }
        return merged;
      });
      setNextCursor(res.next_cursor);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load more products');
    } finally {
      setLoadingMore(false);
    }
  }, [
    skipProducts,
    nextCursor,
    loadingMore,
    params?.q,
    params?.category_id,
    params?.available_only,
    params?.sort,
    params?.limit,
  ]);

  return {
    products,
    categories,
    nextCursor,
    loading,
    loadingMore,
    error,
    retry,
    loadMore,
  };
}
