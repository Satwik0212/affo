import { catalogueApi } from './catalogue';
import type { CartResponse } from './orders';

export interface CartVariantMeta {
  productId: string;
  productName: string;
  unit: string;
  image?: string;
}

/**
 * Best-effort client-side hydration of cart variant UUIDs using the existing
 * catalogue list endpoint. Returns an empty map if the lookup fails or a
 * variant is not present in the first catalogue page.
 */
export async function resolveCartVariantMeta(
  items: CartResponse['items']
): Promise<Record<string, CartVariantMeta>> {
  if (items.length === 0) return {};

  const needed = new Set(items.map((item) => item.variant_id));
  const resolved: Record<string, CartVariantMeta> = {};

  try {
    const page = await catalogueApi.getProducts({ limit: 100 });
    for (const product of page.items) {
      for (const variant of product.variants) {
        if (needed.has(variant.id)) {
          resolved[variant.id] = {
            productId: product.id,
            productName: product.name,
            unit: variant.unit || variant.label,
            image: product.images[0]?.url,
          };
        }
      }
    }
  } catch {
    // Graceful fallback: callers render an honest unavailable-details label.
  }

  return resolved;
}
