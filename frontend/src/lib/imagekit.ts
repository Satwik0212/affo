import { adminApi } from './api/admin';
import { ApiClientError } from './api/client';

export const MAX_IMAGEKIT_FILE_BYTES = 5 * 1024 * 1024;
export const ALLOWED_IMAGEKIT_MIME_TYPES = new Set([
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/avif',
]);

export const IMAGEKIT_UPLOAD_ENDPOINT = 'https://upload.imagekit.io/api/v1/files/upload';

export function validateImageFile(file: File): string | null {
  if (!file.type || !ALLOWED_IMAGEKIT_MIME_TYPES.has(file.type)) {
    return 'Unsupported file type. Select a JPEG, PNG, WebP, or AVIF image.';
  }
  if (file.size <= 0) {
    return 'Selected image file is empty.';
  }
  if (file.size > MAX_IMAGEKIT_FILE_BYTES) {
    return 'Image file is too large. Maximum allowed size is 5 MB.';
  }
  return null;
}

function formatAuthError(err: unknown): string {
  if (err instanceof ApiClientError) {
    if (err.status === 401) {
      return 'Admin session expired. Please sign in again before uploading.';
    }
    if (err.status === 403) {
      return 'Only authenticated administrators can upload product images.';
    }
    if (err.status === 413) {
      return 'Image file exceeds the server size limit.';
    }
    if (err.status === 422 || err.status === 503) {
      return err.message;
    }
    return err.message || 'Failed to authorize image upload.';
  }
  return err instanceof Error ? err.message : 'Failed to authorize image upload.';
}

export async function uploadImageToImageKit(
  file: File,
  onProgress?: (percent: number) => void
): Promise<string> {
  const validationError = validateImageFile(file);
  if (validationError) {
    throw new Error(validationError);
  }

  let auth;
  try {
    auth = await adminApi.getImageKitUploadAuth();
  } catch (err) {
    throw new Error(formatAuthError(err));
  }

  const formData = new FormData();
  formData.append('file', file);
  formData.append('fileName', file.name || 'product-image');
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
