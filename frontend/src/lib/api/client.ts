import { API_BASE_URL } from './config';
import type { ApiErrorDetail, ApiErrorResponse, HealthResponse } from './types';

export const DEFAULT_REQUEST_TIMEOUT_MS = 15_000;

export interface ApiRequestInit extends RequestInit {
  timeoutMs?: number;
}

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

async function fetchWithTimeout(
  url: string,
  init: ApiRequestInit = {}
): Promise<Response> {
  const { timeoutMs = DEFAULT_REQUEST_TIMEOUT_MS, signal: externalSignal, ...fetchInit } = init;
  const controller = new AbortController();
  let timedOut = false;

  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true });
    }
  }

  const timerId =
    timeoutMs > 0
      ? setTimeout(() => {
          timedOut = true;
          controller.abort();
        }, timeoutMs)
      : undefined;

  try {
    return await fetch(url, {
      ...fetchInit,
      credentials: 'include',
      signal: controller.signal,
    });
  } catch (err) {
    if (err instanceof ApiClientError) {
      throw err;
    }
    if (timedOut) {
      throw new ApiClientError(408, {
        code: 'request_timeout',
        message: 'Request timed out. Please try again.',
      });
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiClientError(0, {
        code: 'request_aborted',
        message: 'Request was cancelled.',
      });
    }
    throw new ApiClientError(0, {
      code: 'network_error',
      message: 'Network error. Please check your connection and try again.',
    });
  } finally {
    if (timerId !== undefined) {
      clearTimeout(timerId);
    }
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort);
    }
  }
}

export async function apiRequest<T>(
  path: string,
  init: ApiRequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL.replace(/\/+$/, '')}${path.startsWith('/') ? path : `/${path}`}`;
  const headers = new Headers(init.headers);

  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetchWithTimeout(url, {
    ...init,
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
  get: <T>(path: string, init?: ApiRequestInit) =>
    apiRequest<T>(path, { ...init, method: 'GET' }),

  post: <T>(path: string, body?: unknown, init?: ApiRequestInit) =>
    apiRequest<T>(path, {
      ...init,
      method: 'POST',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),

  put: <T>(path: string, body?: unknown, init?: ApiRequestInit) =>
    apiRequest<T>(path, {
      ...init,
      method: 'PUT',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),

  patch: <T>(path: string, body?: unknown, init?: ApiRequestInit) =>
    apiRequest<T>(path, {
      ...init,
      method: 'PATCH',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),

  delete: <T>(path: string, init?: ApiRequestInit) =>
    apiRequest<T>(path, { ...init, method: 'DELETE' }),

  getHealth: async (init?: ApiRequestInit): Promise<HealthResponse> => {
    const baseOrigin = API_BASE_URL.replace(/\/api\/v1\/?$/, '').replace(/\/+$/, '');
    const res = await fetchWithTimeout(`${baseOrigin}/health`, {
      ...init,
      method: 'GET',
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
