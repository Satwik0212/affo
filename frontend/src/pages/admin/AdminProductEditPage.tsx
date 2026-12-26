import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAppStore } from '../../store/AppStoreContext';
import { adminApi } from '../../lib/api/admin';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ProductForm } from '../../components/admin/ProductForm';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import type { Product } from '../../types';

export const AdminProductEditPage: React.FC = () => {
  const demoMode = isDemoMode();
  const { productId } = useParams<{ productId: string }>();
  const navigate = useNavigate();
  const { getProductById } = useAppStore();

  const [apiProduct, setApiProduct] = useState<Product | null>(null);
  const [loading, setLoading] = useState(!demoMode);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);

  useEffect(() => {
    if (demoMode || !productId) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      setNotFound(false);
      setError(null);
      try {
        const res = await adminApi.getProductById(productId!);
        if (!cancelled) {
          setApiProduct({
            id: res.id,
            name: res.name,
            description: res.description,
            categoryId: res.category.id,
            image: res.images[0]?.url || '',
            price: (res.variants[0]?.price.amount_minor ?? 0) / 100,
            compareAtPrice: res.variants[0]?.compare_at_price
              ? res.variants[0].compare_at_price.amount_minor / 100
              : undefined,
            unitLabel: res.variants[0]?.unit || res.variants[0]?.label || '',
            stockQuantity: res.total_on_hand,
            isActive: res.status === 'active',
            createdAt: res.created_at,
            updatedAt: res.updated_at,
          });
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 404) {
            setNotFound(true);
          } else {
            setError(err instanceof Error ? err.message : 'Failed to load product');
          }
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
  }, [demoMode, productId, retryTick]);

  const product = demoMode ? getProductById(productId || '') : apiProduct;

  if (!demoMode && loading) {
    return <Skeleton className="h-72 w-full rounded-card" />;
  }
  if (!demoMode && error) {
    return <ErrorState message={error} onRetry={() => setRetryTick((t) => t + 1)} />;
  }
  if ((demoMode && !product) || (!demoMode && (notFound || !product))) {
    return (
      <div className="py-12 text-center">
        <EmptyState
          title="Product Not Found"
          description={`Product ID "${productId}" was not found in the catalog.`}
          actionLabel="Back to Products"
          onAction={() => navigate('/admin/products')}
        />
      </div>
    );
  }

  return <ProductForm initialProduct={product!} isEditing={true} />;
};

