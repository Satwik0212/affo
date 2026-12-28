import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Product } from '../../types';
import { useAppStore } from '../../store/AppStoreContext';
import { adminApi } from '../../lib/api/admin';
import { catalogueApi } from '../../lib/api/catalogue';
import { isDemoMode } from '../../lib/api/config';
import { uploadImageToImageKit } from '../../lib/imagekit';
import { Button } from '../ui/Button';
import { Input } from '../ui/Input';
import { ProductCard } from '../storefront/ProductCard';
import { useToast } from '../ui/Toast';
import { Upload, ArrowLeft } from 'lucide-react';

const productSchema = z
  .object({
    name: z.string().min(2, 'Produce name must be at least 2 characters'),
    description: z.string().min(10, 'Description must be at least 10 characters'),
    categoryId: z.string().min(1, 'Category selection is required'),
    price: z.coerce.number().min(1, 'Selling price must be at least ₹1'),
    compareAtPrice: z.coerce.number().optional().nullable(),
    unitLabel: z.string().min(1, 'Pack unit label required (e.g. 1 kg, 500 g)'),
    stockQuantity: z.coerce
      .number()
      .int('Stock quantity must be a whole number')
      .min(0, 'Stock cannot be negative'),
    isActive: z.boolean(),
  })
  .refine(
    (data) => {
      if (data.compareAtPrice && data.compareAtPrice > 0) {
        return data.compareAtPrice > data.price;
      }
      return true;
    },
    {
      message: 'Original Compare-At Price must be strictly higher than Selling Price',
      path: ['compareAtPrice'],
    }
  );

type ProductFormData = z.infer<typeof productSchema>;

export interface ProductFormProps {
  initialProduct?: Product;
  isEditing?: boolean;
}

export const ProductForm: React.FC<ProductFormProps> = ({
  initialProduct,
  isEditing = false,
}) => {
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const { categories, dispatch } = useAppStore();
  const toast = useToast();

  const [apiCategories, setApiCategories] = useState<Array<{ id: string; name: string }>>([]);
  const [categoriesLoading, setCategoriesLoading] = useState(!demoMode);
  const [categoriesError, setCategoriesError] = useState<string | null>(null);
  const [categoriesRetryTick, setCategoriesRetryTick] = useState(0);
  const [showNewCategory, setShowNewCategory] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState('');
  const [creatingCategory, setCreatingCategory] = useState(false);
  const [newCategoryError, setNewCategoryError] = useState<string | null>(null);

  const [imagePreview, setImagePreview] = useState<string>(
    initialProduct?.image || (demoMode ? '/images/products/apple.jpg' : '')
  );
  const [imageError, setImageError] = useState<string | null>(null);
  const [imageUploading, setImageUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);

  const availableCategories = demoMode ? categories : apiCategories;

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<ProductFormData>({
    resolver: zodResolver(productSchema),
    defaultValues: {
      name: initialProduct?.name || '',
      description: initialProduct?.description || '',
      categoryId: initialProduct?.categoryId || (demoMode ? categories[0]?.id || '' : ''),
      price: initialProduct?.price || 100,
      compareAtPrice: initialProduct?.compareAtPrice ?? null,
      unitLabel: initialProduct?.unitLabel || '1 kg',
      stockQuantity: demoMode ? initialProduct?.stockQuantity ?? 25 : initialProduct?.stockQuantity ?? 0,
      isActive: initialProduct?.isActive ?? true,
    },
  });

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function loadCategories() {
      setCategoriesLoading(true);
      setCategoriesError(null);
      try {
        const res = await catalogueApi.getCategories();
        if (!cancelled) {
          const mapped = res.items.map((c) => ({ id: c.id, name: c.name }));
          setApiCategories(mapped);
          if (mapped.length === 0) {
            setShowNewCategory(true);
          } else if (!initialProduct?.categoryId || !mapped.some((c) => c.id === initialProduct.categoryId)) {
            setValue('categoryId', mapped[0].id, { shouldValidate: true });
          }
        }
      } catch (err) {
        if (!cancelled) {
          setCategoriesError(err instanceof Error ? err.message : 'Failed to load categories');
        }
      } finally {
        if (!cancelled) {
          setCategoriesLoading(false);
        }
      }
    }
    loadCategories();
    return () => {
      cancelled = true;
    };
  }, [demoMode, categoriesRetryTick, initialProduct?.categoryId, setValue]);

  const formValues = watch();

  const handleCreateCategory = async () => {
    const trimmed = newCategoryName.trim();
    if (!trimmed) {
      setNewCategoryError('Category name is required');
      return;
    }
    setCreatingCategory(true);
    setNewCategoryError(null);
    try {
      const created = await adminApi.createCategory({ name: trimmed });
      setApiCategories((prev) => {
        const next = prev.filter((c) => c.id !== created.id);
        return [...next, { id: created.id, name: created.name }];
      });
      setValue('categoryId', created.id, { shouldValidate: true, shouldDirty: true });
      setNewCategoryName('');
      setShowNewCategory(false);
      toast.success('Category Created', `"${created.name}" is now selected.`);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to create category';
      setNewCategoryError(message);
      toast.error('Category Creation Failed', message);
    } finally {
      setCreatingCategory(false);
    }
  };

  const handleImageFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    if (demoMode) {
      const localUrl = URL.createObjectURL(file);
      setImageError(null);
      setImagePreview(localUrl);
      return;
    }

    setImageError(null);
    setImageUploading(true);
    setUploadProgress(0);
    try {
      const uploadedUrl = await uploadImageToImageKit(file, (pct) => {
        setUploadProgress(pct);
      });
      setImagePreview(uploadedUrl);
      toast.success('Image Uploaded', 'ImageKit HTTPS URL attached to product.');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Image upload failed.';
      setImageError(msg);
      toast.error('Image Upload Failed', msg);
    } finally {
      setImageUploading(false);
    }
  };

  const onSubmit = async (data: ProductFormData) => {
    if (!demoMode) {
      const trimmedImage = imagePreview.trim();
      if (trimmedImage.startsWith('blob:')) {
        const msg = 'Temporary blob: image URLs cannot be saved in API mode. Use a hosted HTTPS or /images/ URL.';
        setImageError(msg);
        toast.error('Invalid Image URL', msg);
        return;
      }
      if (
        trimmedImage &&
        !/^(https?:\/\/|\/)/i.test(trimmedImage)
      ) {
        const msg = 'Enter a valid HTTPS URL (https://...) or a site path starting with /images/.';
        setImageError(msg);
        toast.error('Invalid Image URL', msg);
        return;
      }
      if (categoriesLoading || categoriesError || apiCategories.length === 0) {
        toast.error('Categories Unavailable', 'Wait for live categories to load before saving.');
        return;
      }
      try {
        const compareAtMinor =
          data.compareAtPrice && data.compareAtPrice > 0
            ? Math.round(data.compareAtPrice * 100)
            : isEditing
              ? null
              : undefined;
        const payload = {
          name: data.name,
          description: data.description,
          category_id: data.categoryId,
          unit: data.unitLabel,
          price_minor: Math.round(data.price * 100),
          compare_at_price_minor: compareAtMinor,
          is_active: data.isActive,
          image_url: trimmedImage || undefined,
        };
        if (isEditing && initialProduct) {
          await catalogueApi.updateAdminProduct(initialProduct.id, payload);
          toast.success('Product Updated', `${data.name} saved.`);
        } else {
          const created = await catalogueApi.createAdminProduct(payload);
          const initialStock = Math.trunc(data.stockQuantity);
          if (initialStock > 0) {
            const variantId = created.variants?.[0]?.id;
            if (!variantId) {
              toast.error(
                'Product Created, Stock Not Added',
                `${data.name} was created, but no variant was returned. Please add stock in Farm Inventory.`
              );
              navigate('/admin/inventory');
              return;
            }
            try {
              await adminApi.adjustInventory({
                variant_id: variantId,
                delta: initialStock,
                reason: 'Initial stock on product creation',
              });
              toast.success(
                'Product Added',
                `${data.name} created with ${initialStock} units in stock.`
              );
            } catch (stockErr) {
              toast.error(
                'Product Created, Stock Failed',
                `${data.name} was saved, but initial stock could not be added (${
                  stockErr instanceof Error ? stockErr.message : 'error'
                }). Adjust stock in Farm Inventory.`
              );
              navigate('/admin/inventory');
              return;
            }
          } else {
            toast.success('Product Added', `${data.name} created.`);
          }
        }
        navigate('/admin/products');
      } catch (err) {
        toast.error('Save Failed', err instanceof Error ? err.message : 'Unable to save product.');
      }
      return;
    }

    if (isEditing && initialProduct) {
      dispatch({
        type: 'UPDATE_PRODUCT',
        payload: {
          id: initialProduct.id,
          updates: {
            ...data,
            compareAtPrice: data.compareAtPrice || undefined,
            image: imagePreview,
          },
        },
      });
      toast.success('Product Updated', `${data.name} saved. Customer storefront reflects it now.`);
    } else {
      dispatch({
        type: 'ADD_PRODUCT',
        payload: {
          ...data,
          compareAtPrice: data.compareAtPrice || undefined,
          image: imagePreview,
        },
      });
      toast.success('Product Added', `${data.name} is now live in the store.`);
    }

    navigate('/admin/products');
  };

  // Construct a live mock product object for the right-hand Storefront preview
  const livePreviewProduct: Product = {
    id: initialProduct?.id || 'prod-preview',
    name: formValues.name || 'Produce Name Preview',
    description: formValues.description || 'Description preview...',
    categoryId: formValues.categoryId || availableCategories[0]?.id || '',
    image: imagePreview,
    price: formValues.price || 99,
    compareAtPrice:
      formValues.compareAtPrice && formValues.compareAtPrice > 0
        ? formValues.compareAtPrice
        : undefined,
    unitLabel: formValues.unitLabel || '1 kg',
    stockQuantity: demoMode ? formValues.stockQuantity ?? 10 : 1,
    isActive: formValues.isActive ?? true,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  };

  const unitSuggestions = ['250 g bunch', '500 g', '1 kg', '1 dozen', '1 box (6 pcs)', '200 ml bottle', '1 Litre'];

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div>
        <button
          type="button"
          onClick={() => navigate('/admin/products')}
          className="text-xs font-mono text-muted hover:text-forest flex items-center gap-1 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Catalog
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left: Product Form */}
        <div className="lg:col-span-8 bg-white rounded-card border border-line p-6 space-y-6">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
            <div className="pb-3 border-b border-line">
              <h3 className="font-heading text-xl font-normal text-ink">
                {isEditing ? `Edit ${initialProduct?.name}` : 'New Produce Item'}
              </h3>
              <p className="text-xs text-muted font-mono mt-0.5">
                Update harvest specifications, pricing, and stock count
              </p>
            </div>

            {/* Produce Name */}
            <Input
              label="Produce Name"
              placeholder="e.g. Organic Seedless Watermelon"
              {...register('name')}
              error={errors.name?.message}
              required
            />

            {/* Description */}
            <div>
              <label className="block text-xs font-medium text-ink mb-1.5">
                Description &amp; Origin Notes <span className="text-red">*</span>
              </label>
              <textarea
                rows={3}
                placeholder="Cultivation notes, taste profile, and harvest details..."
                {...register('description')}
                className="w-full bg-cream/40 text-ink rounded-[10px] border border-line p-3 text-xs transition-colors focus:outline-none focus:border-forest"
              />
              {errors.description && (
                <p className="mt-1 text-xs text-red font-mono">{errors.description.message}</p>
              )}
            </div>

            {/* Category & Unit */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-xs font-medium text-ink">
                    Category <span className="text-red">*</span>
                  </label>
                  {!demoMode && (
                    <button
                      type="button"
                      onClick={() => {
                        setShowNewCategory((prev) => !prev);
                        setNewCategoryError(null);
                      }}
                      className="text-xs font-medium text-forest hover:underline"
                    >
                      {showNewCategory && availableCategories.length > 0 ? 'Cancel' : '+ New Category'}
                    </button>
                  )}
                </div>
                <select
                  {...register('categoryId')}
                  disabled={!demoMode && categoriesLoading}
                  className="w-full bg-cream/40 text-ink rounded-[10px] border border-line px-3 h-12 text-xs focus:outline-none focus:border-forest disabled:opacity-60"
                >
                  {!demoMode && categoriesLoading && (
                    <option value="">Loading categories...</option>
                  )}
                  {!demoMode && !categoriesLoading && !categoriesError && availableCategories.length === 0 && (
                    <option value="">No categories yet — create one below</option>
                  )}
                  {availableCategories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                {!demoMode && showNewCategory && (
                  <div className="mt-2 p-2.5 rounded-[10px] border border-line bg-cream/30 space-y-2">
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={newCategoryName}
                        onChange={(e) => {
                          setNewCategoryName(e.target.value);
                          if (newCategoryError) setNewCategoryError(null);
                        }}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') {
                            e.preventDefault();
                            void handleCreateCategory();
                          }
                        }}
                        placeholder="e.g. Fresh Fruits"
                        aria-label="New category name"
                        disabled={creatingCategory}
                        className="flex-1 bg-white text-ink rounded-lg border border-line px-3 h-9 text-xs focus:outline-none focus:border-forest"
                      />
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        disabled={creatingCategory}
                        onClick={() => void handleCreateCategory()}
                      >
                        {creatingCategory ? 'Adding...' : 'Add Category'}
                      </Button>
                    </div>
                    {newCategoryError && (
                      <p className="text-xs text-red font-mono">{newCategoryError}</p>
                    )}
                  </div>
                )}
                {!demoMode && categoriesError && (
                  <div className="mt-1 flex items-center gap-2 text-xs text-red font-mono">
                    <span>{categoriesError}</span>
                    <button
                      type="button"
                      onClick={() => setCategoriesRetryTick((t) => t + 1)}
                      className="underline text-forest"
                    >
                      Retry
                    </button>
                  </div>
                )}
                {errors.categoryId && (
                  <p className="mt-1 text-xs text-red font-mono">{errors.categoryId.message}</p>
                )}
              </div>

              <div>
                <Input
                  label="Pack Unit"
                  placeholder="e.g. 1 kg, 500 g, 1 dozen"
                  {...register('unitLabel')}
                  error={errors.unitLabel?.message}
                  required
                />
                <div className="flex flex-wrap gap-1 mt-1.5">
                  {unitSuggestions.slice(0, 4).map((u) => (
                    <button
                      key={u}
                      type="button"
                      onClick={() => setValue('unitLabel', u)}
                      className="text-[10px] font-mono bg-cream px-2 py-0.5 rounded-[6px] border border-line hover:border-forest text-muted hover:text-ink transition-colors"
                    >
                      {u}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Pricing Row */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Selling Price (₹)"
                type="number"
                min="1"
                {...register('price')}
                error={errors.price?.message}
                required
              />

              <Input
                label="Compare-At Price / MRP (₹) - Optional"
                type="number"
                min="0"
                placeholder="Shows strike-through if higher"
                {...register('compareAtPrice')}
                error={errors.compareAtPrice?.message}
              />
            </div>

            {/* Stock Quantity & Active Status */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-center">
              {demoMode || !isEditing ? (
                <Input
                  label={demoMode ? 'Stock Quantity (Units)' : 'Initial Stock Quantity (Units)'}
                  type="number"
                  min="0"
                  step="1"
                  {...register('stockQuantity')}
                  error={errors.stockQuantity?.message}
                  helperText={
                    demoMode
                      ? '≤ 10 triggers low stock warning'
                      : 'Saved to the inventory ledger right after creating the product.'
                  }
                  required={demoMode}
                />
              ) : (
                <div className="rounded-[10px] border border-line bg-cream/40 px-3 py-2.5 flex flex-col justify-center">
                  <span className="text-xs font-medium text-ink">
                    Stock Quantity{initialProduct ? ` (On hand: ${initialProduct.stockQuantity})` : ''}
                  </span>
                  <span className="text-[11px] text-muted mt-0.5">
                    Read-only here in API mode; manage stock in{' '}
                    <Link
                      to="/admin/inventory"
                      className="font-semibold text-forest hover:text-forest-deep underline underline-offset-2"
                    >
                      Farm Inventory →
                    </Link>
                  </span>
                </div>
              )}

              <div className="pt-2">
                <label className="flex items-start gap-3 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    {...register('isActive')}
                    className="w-4 h-4 rounded mt-0.5 text-forest focus:ring-forest accent-forest cursor-pointer"
                  />
                  <div>
                    <span className="text-xs font-medium text-ink block">
                      Active on Storefront
                    </span>
                    <span className="text-[11px] text-muted block">
                      Uncheck to hide item from customer catalog.
                    </span>
                  </div>
                </label>
              </div>
            </div>

            {/* Image Upload Simulator / URL */}
            <div>
              <label className="block text-xs font-medium text-ink mb-1.5">
                Produce Photograph
              </label>
              <div className="flex items-center gap-4 p-4 bg-cream/40 rounded-card border border-dashed border-line">
                <img
                  src={imagePreview || '/images/products/apple.jpg'}
                  alt="Preview"
                  className="w-16 h-16 rounded-[8px] object-cover bg-white border border-line shrink-0"
                />
                {demoMode ? (
                  <div className="space-y-1">
                    <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[8px] bg-white border border-line hover:border-forest text-xs font-medium text-ink cursor-pointer transition-colors">
                      <Upload className="w-3.5 h-3.5 text-forest" />
                      <span>Upload Local Image</span>
                      <input
                        type="file"
                        accept="image/*"
                        onChange={handleImageFileChange}
                        className="hidden"
                      />
                    </label>
                    <p className="text-[11px] text-muted font-mono">
                      Local preview object for browser demo
                    </p>
                  </div>
                ) : (
                  <div className="flex-1 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[8px] bg-white border border-line hover:border-forest text-xs font-medium text-ink cursor-pointer transition-colors">
                        <Upload className="w-3.5 h-3.5 text-forest" />
                        <span>{imageUploading ? `Uploading (${uploadProgress ?? 0}%)...` : 'Upload Image via ImageKit'}</span>
                        <input
                          type="file"
                          accept="image/jpeg,image/png,image/webp,image/avif"
                          onChange={handleImageFileChange}
                          disabled={imageUploading}
                          className="hidden"
                        />
                      </label>
                      <span className="text-[11px] text-muted font-mono">
                        JPEG/PNG/WebP/AVIF, max 5 MB
                      </span>
                    </div>
                    <input
                      type="text"
                      inputMode="url"
                      value={imagePreview}
                      onChange={(e) => {
                        const val = e.target.value;
                        setImagePreview(val);
                        if (val.trim().startsWith('blob:')) {
                          setImageError('Temporary blob: URLs are not supported in API mode.');
                        } else if (val.trim() && !/^(https?:\/\/|\/)/i.test(val.trim())) {
                          setImageError('Enter a valid https:// URL or a path starting with /images/.');
                        } else {
                          setImageError(null);
                        }
                      }}
                      placeholder="https://... or /images/products/apple.jpg"
                      className="w-full bg-white text-ink rounded-[8px] border border-line px-3 py-2 text-xs focus:outline-none focus:border-forest"
                    />
                    <p className="text-[11px] text-muted font-mono">
                      Upload directly to ImageKit or paste an existing HTTPS or /images/ URL.
                    </p>
                    {imageError && (
                      <p className="text-xs text-red font-mono">{imageError}</p>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Form Action Buttons */}
            <div className="flex gap-3 justify-end pt-4 border-t border-line">
              <Button
                type="button"
                variant="outline"
                size="md"
                onClick={() => navigate('/admin/products')}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                size="md"
                isLoading={isSubmitting}
              >
                {isEditing ? 'Save Changes' : 'Create Product'}
              </Button>
            </div>
          </form>
        </div>

        {/* Right: Live Storefront Card Preview */}
        <div className="lg:col-span-4 sticky top-24 space-y-3">
          <div className="text-xs font-mono uppercase tracking-wider text-muted">
            Storefront Card Preview
          </div>
          <div className="max-w-[280px]">
            <ProductCard product={livePreviewProduct} />
          </div>
        </div>
      </div>
    </div>
  );
};
