import { API_BASE_URL } from './config';
import type { ApiErrorDetail, ApiErrorResponse, HealthResponse } from './types';

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId?: string;
  readonly fields?: ApiErrorDetail['fields'];

  constructor(status: number, detail: ApiErrorDetail) {
    super(detail.message);
    this.name = 'ApiClientError';
    this.status = status;
    this.code = detail.code;
    this.requestId = detail.request_id;
    this.fields = detail.fields;
  }
}

async function parseErrorResponse(res: Response): Promise<ApiClientError> {
  try {
    const body = (await res.json()) as Partial<ApiErrorResponse>;
    if (body?.error?.code && body?.error?.message) {
      return new ApiClientError(res.status, body.error);
    }
  } catch {
    // Non-JSON error response; fall through to generic normalized error
  }

  return new ApiClientError(res.status, {
    code: `http_${res.status}`,
    message: res.statusText || 'Request failed',
  });
}

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL.replace(/\/+$/, '')}${path.startsWith('/') ? path : `/${path}`}`;
  const headers = new Headers(init.headers);

  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(url, {
    ...init,
    credentials: 'include',
    headers,
  });

  if (!res.ok) {
    throw await parseErrorResponse(res);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return (await res.json()) as T;
}

export const apiClient = {
  get: <T>(path: string, init?: RequestInit) =>
    apiRequest<T>(path, { ...init, method: 'GET' }),

  post: <T>(path: string, body?: unknown, init?: RequestInit) =>
    apiRequest<T>(path, {
      ...init,
      method: 'POST',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),

  put: <T>(path: string, body?: unknown, init?: RequestInit) =>
    apiRequest<T>(path, {
      ...init,
      method: 'PUT',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),

  patch: <T>(path: string, body?: unknown, init?: RequestInit) =>
    apiRequest<T>(path, {
      ...init,
      method: 'PATCH',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),

  delete: <T>(path: string, init?: RequestInit) =>
    apiRequest<T>(path, { ...init, method: 'DELETE' }),

  getHealth: async (): Promise<HealthResponse> => {
    const baseOrigin = API_BASE_URL.replace(/\/api\/v1\/?$/, '').replace(/\/+$/, '');
    const res = await fetch(`${baseOrigin}/health`, {
      method: 'GET',
      credentials: 'include',
    });
    if (!res.ok) {
      throw await parseErrorResponse(res);
    }
    return (await res.json()) as HealthResponse;
  },
};

export function assertApiMode(operation: string): Promise<never> {
  return Promise.reject(
    new ApiClientError(501, {
      code: 'api_only_in_demo_mode',
      message: `${operation} is API-only and disabled in demo mode. Use AppStoreContext for demo state or set VITE_DATA_MODE=api.`,
    })
  );
}
