/**
 * Minimal API contract types based on the shared handover specification.
 * Keep aligned with the backend OpenAPI schemas; do not add speculative fields.
 */

export interface Money {
  amount_minor: number;
  currency: string;
}

export interface PaginatedList<T> {
  items: T[];
  next_cursor: string | null;
}

export interface ApiErrorField {
  field: string;
  message: string;
}

export interface ApiErrorDetail {
  code: string;
  message: string;
  fields?: ApiErrorField[];
  request_id?: string;
}

export interface ApiErrorResponse {
  error: ApiErrorDetail;
}

export interface HealthResponse {
  status: string;
  mode?: string;
}

export interface CatalogueCategory {
  id: string;
  name: string;
  slug: string;
  parent_id?: string | null;
}

export interface CatalogueProductVariant {
  id: string;
  sku?: string;
  label: string;
  unit: string;
  price: Money;
  compare_at_price?: Money | null;
  available: boolean;
}

export interface CatalogueProduct {
  id: string;
  slug: string;
  name: string;
  description: string;
  category: CatalogueCategory;
  images: Array<{ url: string; alt: string }>;
  media_video_url?: string | null;
  variants: CatalogueProductVariant[];
}
