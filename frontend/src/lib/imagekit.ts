import { adminApi } from './api/admin';
import { ApiClientError } from './api/client';
import { ordersApi, type ImageKitUploadAuth } from './api/orders';

export const MAX_IMAGEKIT_FILE_BYTES = 5 * 1024 * 1024;
export const MAX_PAYMENT_PROOF_DIMENSION = 1600;
export const ALLOWED_IMAGEKIT_MIME_TYPES = new Set([
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/avif',
]);

export const IMAGEKIT_UPLOAD_ENDPOINT = 'https://upload.imagekit.io/api/v1/files/upload';

const MIME_TO_EXT: Record<string, string> = {
  'image/webp': 'webp',
  'image/jpeg': 'jpg',
  'image/png': 'png',
  'image/avif': 'avif',
};

export function validateImageTypeAndSize(file: File): string | null {
  if (!file.type || !ALLOWED_IMAGEKIT_MIME_TYPES.has(file.type)) {
    return 'Unsupported file type. Select a JPEG, PNG, WebP, or AVIF image.';
  }
  if (file.size <= 0) {
    return 'Selected image file is empty.';
  }
  return null;
}

export function validateImageFile(file: File): string | null {
  const baseError = validateImageTypeAndSize(file);
  if (baseError) {
    return baseError;
  }
  if (file.size > MAX_IMAGEKIT_FILE_BYTES) {
    return 'Image file is too large. Maximum allowed size is 5 MB.';
  }
  return null;
}

function replaceFileExtension(fileName: string, ext: string): string {
  const trimmed = fileName.trim();
  const base = (trimmed || 'payment-proof').replace(/\.[^/.]+$/, '');
  return `${base || 'payment-proof'}.${ext}`;
}

async function loadImageSource(
  file: File
): Promise<{ source: CanvasImageSource; width: number; height: number; cleanup: () => void } | null> {
  if (typeof createImageBitmap === 'function') {
    try {
      const bitmap = await createImageBitmap(file);
      if (bitmap.width > 0 && bitmap.height > 0) {
        return {
          source: bitmap,
          width: bitmap.width,
          height: bitmap.height,
          cleanup: () => {
            if (typeof bitmap.close === 'function') {
              bitmap.close();
            }
          },
        };
      }
      if (typeof bitmap.close === 'function') {
        bitmap.close();
      }
    } catch {
      // Fall back to HTMLImageElement below
    }
  }

  if (typeof Image === 'undefined' || typeof URL === 'undefined' || typeof URL.createObjectURL !== 'function') {
    return null;
  }

  const objectUrl = URL.createObjectURL(file);
  return new Promise((resolve) => {
    const img = new Image();
    const timer = setTimeout(() => {
      URL.revokeObjectURL(objectUrl);
      resolve(null);
    }, 2000);

    img.onload = () => {
      clearTimeout(timer);
      const width = img.naturalWidth || img.width;
      const height = img.naturalHeight || img.height;
      if (width > 0 && height > 0) {
        resolve({
          source: img,
          width,
          height,
          cleanup: () => URL.revokeObjectURL(objectUrl),
        });
      } else {
        URL.revokeObjectURL(objectUrl);
        resolve(null);
      }
    };
    img.onerror = () => {
      clearTimeout(timer);
      URL.revokeObjectURL(objectUrl);
      resolve(null);
    };
    img.src = objectUrl;
  });
}

function encodeCanvasBlob(
  canvas: HTMLCanvasElement,
  mimeType: string,
  quality: number
): Promise<Blob | null> {
  return new Promise((resolve) => {
    if (typeof canvas.toBlob !== 'function') {
      resolve(null);
      return;
    }
    canvas.toBlob((blob) => resolve(blob), mimeType, quality);
  });
}

export async function compressPaymentProofImage(file: File): Promise<File> {
  const preError = validateImageTypeAndSize(file);
  if (preError) {
    throw new Error(preError);
  }

  if (typeof document === 'undefined') {
    const fallbackError = validateImageFile(file);
    if (fallbackError) throw new Error(fallbackError);
    return file;
  }

  const canvas = document.createElement('canvas');
  const ctx = typeof canvas.getContext === 'function' ? canvas.getContext('2d') : null;
  if (!ctx) {
    const fallbackError = validateImageFile(file);
    if (fallbackError) throw new Error(fallbackError);
    return file;
  }

  const loaded = await loadImageSource(file);
  if (!loaded) {
    const fallbackError = validateImageFile(file);
    if (fallbackError) throw new Error(fallbackError);
    return file;
  }

  try {
    const scale = Math.min(1, MAX_PAYMENT_PROOF_DIMENSION / Math.max(loaded.width, loaded.height));
    const targetWidth = Math.max(1, Math.round(loaded.width * scale));
    const targetHeight = Math.max(1, Math.round(loaded.height * scale));
    canvas.width = targetWidth;
    canvas.height = targetHeight;
    ctx.drawImage(loaded.source, 0, 0, targetWidth, targetHeight);

    let blob = await encodeCanvasBlob(canvas, 'image/webp', 0.82);
    if (!blob || blob.size <= 0) {
      blob = await encodeCanvasBlob(canvas, 'image/jpeg', 0.85);
    }

    if (!blob || blob.size <= 0) {
      const fallbackError = validateImageFile(file);
      if (fallbackError) throw new Error(fallbackError);
      return file;
    }

    if (blob.size > MAX_IMAGEKIT_FILE_BYTES) {
      throw new Error('Image file is too large. Maximum allowed size is 5 MB.');
    }

    const outputMime = blob.type && MIME_TO_EXT[blob.type] ? blob.type : 'image/webp';
    const ext = MIME_TO_EXT[outputMime] || 'webp';
    const outputName = replaceFileExtension(file.name, ext);

    return new File([blob], outputName, {
      type: outputMime,
      lastModified: Date.now(),
    });
  } finally {
    loaded.cleanup();
  }
}

function formatAuthError(err: unknown, context: 'admin' | 'customer' = 'admin'): string {
  if (err instanceof ApiClientError) {
    if (err.status === 401) {
      return context === 'customer'
        ? 'Session expired. Please sign in again before uploading.'
        : 'Admin session expired. Please sign in again before uploading.';
    }
    if (err.status === 403) {
      return context === 'customer'
        ? 'You are not authorized to upload payment proof for this order.'
        : 'Only authenticated administrators can upload images.';
    }
    if (err.status === 413) {
      return 'Image file exceeds the server size limit.';
    }
    if (err.status === 409 || err.status === 422 || err.status === 503) {
      return err.message;
    }
    return err.message || 'Failed to authorize image upload.';
  }
  return err instanceof Error ? err.message : 'Failed to authorize image upload.';
}

function uploadFileWithAuth(
  file: File,
  auth: ImageKitUploadAuth,
  fallbackFileName: string,
  onProgress?: (percent: number) => void
): Promise<string> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('fileName', file.name || fallbackFileName);
  formData.append('publicKey', auth.public_key);
  formData.append('signature', auth.signature);
  formData.append('expire', String(auth.expire));
  formData.append('token', auth.token);
  formData.append('folder', auth.folder);
  formData.append('useUniqueFileName', 'true');

  return new Promise<string>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', IMAGEKIT_UPLOAD_ENDPOINT);

    if (xhr.upload) {
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && event.total > 0 && onProgress) {
          const pct = Math.min(100, Math.round((event.loaded / event.total) * 100));
          onProgress(pct);
        }
      };
    }

    xhr.onload = () => {
      if (xhr.status === 413) {
        reject(new Error('Image file exceeds ImageKit upload size limit (413).'));
        return;
      }
      if (xhr.status < 200 || xhr.status >= 300) {
        let msg = `ImageKit upload failed (${xhr.status}).`;
        try {
          const parsed = JSON.parse(xhr.responseText) as { message?: string };
          if (parsed?.message) {
            msg = parsed.message;
          }
        } catch {
          // Keep default status message
        }
        reject(new Error(msg));
        return;
      }

      try {
        const data = JSON.parse(xhr.responseText) as { url?: string };
        if (!data?.url || !data.url.startsWith('https://')) {
          reject(new Error('ImageKit did not return a valid HTTPS image URL.'));
          return;
        }
        onProgress?.(100);
        resolve(data.url);
      } catch {
        reject(new Error('Invalid JSON response from ImageKit upload.'));
      }
    };

    xhr.onerror = () => {
      reject(new Error('Network error while uploading image to ImageKit.'));
    };

    xhr.send(formData);
  });
}

export async function uploadImageToImageKit(
  file: File,
  onProgress?: (percent: number) => void
): Promise<string> {
  const validationError = validateImageFile(file);
  if (validationError) {
    throw new Error(validationError);
  }

  let auth: ImageKitUploadAuth;
  try {
    auth = await adminApi.getImageKitUploadAuth();
  } catch (err) {
    throw new Error(formatAuthError(err, 'admin'));
  }

  return uploadFileWithAuth(file, auth, 'product-image', onProgress);
}

export async function uploadAdminQrToImageKit(
  file: File,
  onProgress?: (percent: number) => void
): Promise<string> {
  const validationError = validateImageFile(file);
  if (validationError) {
    throw new Error(validationError);
  }

  let auth: ImageKitUploadAuth;
  try {
    auth = await adminApi.getImageKitUploadAuth('payment_qr');
  } catch (err) {
    throw new Error(formatAuthError(err, 'admin'));
  }

  return uploadFileWithAuth(file, auth, 'upi-qr', onProgress);
}

export async function uploadCustomerProofToImageKit(
  orderId: string,
  file: File,
  onProgress?: (percent: number) => void
): Promise<string> {
  const compressedFile = await compressPaymentProofImage(file);

  let auth: ImageKitUploadAuth;
  try {
    auth = await ordersApi.getPaymentProofUploadAuth(orderId);
  } catch (err) {
    if (err instanceof ApiClientError && err.status === 409) {
      throw err;
    }
    throw new Error(formatAuthError(err, 'customer'));
  }

  return uploadFileWithAuth(compressedFile, auth, 'payment-proof', onProgress);
}
