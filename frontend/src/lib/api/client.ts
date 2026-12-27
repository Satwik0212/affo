import { API_BASE_URL } from './config';
import type { ApiErrorDetail, ApiErrorResponse, HealthResponse } from './types';

export const DEFAULT_REQUEST_TIMEOUT_MS = 15_000;
export const MAX_COLD_START_RETRIES = 1;
export const COLD_START_BACKOFF_MS = 2_000;
export const SLOW_REQUEST_NOTICE_MS = 3_000;
export const BACKEND_WAKEUP_EVENT = 'affo:backend-wakeup';

export interface BackendWakeupDetail {
  waking: boolean;
  attempt: number;
}

let activeWakeupCount = 0;

function emitWakeupState(waking: boolean, attempt: number): void {
  if (typeof window === 'undefined' || typeof window.dispatchEvent !== 'function') {
    return;
  }
  window.dispatchEvent(
    new CustomEvent<BackendWakeupDetail>(BACKEND_WAKEUP_EVENT, {
      detail: { waking, attempt },
    })
  );
}

export interface ApiRequestInit extends RequestInit {
  timeoutMs?: number;
  retryDelayMs?: number;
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

function isRetryableColdStartRequest(method: string, path: string, headers: Headers): boolean {
  const upperMethod = method.toUpperCase();
  if (upperMethod === 'GET' || upperMethod === 'HEAD') {
    return true;
  }
  if (upperMethod === 'POST' && path.replace(/\/+$/, '') === '/auth/login') {
    return true;
  }
  return headers.has('Idempotency-Key');
}

function isTransientStatus(status: number): boolean {
  return status === 502 || status === 503 || status === 504;
}

function isTransientColdStartError(err: unknown): boolean {
  if (!(err instanceof ApiClientError)) {
    return false;
  }
  return (
    err.status === 408 ||
    isTransientStatus(err.status) ||
    (err.status === 0 && err.code === 'network_error')
  );
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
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
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  const url = `${API_BASE_URL.replace(/\/+$/, '')}${normalizedPath}`;
  const headers = new Headers(init.headers);
  const method = (init.method || 'GET').toUpperCase();

  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const canRetry = isRetryableColdStartRequest(method, normalizedPath, headers);
  const maxAttempts = canRetry ? 1 + MAX_COLD_START_RETRIES : 1;
  const backoffBaseMs = init.retryDelayMs ?? COLD_START_BACKOFF_MS;

  let wakeupNotified = false;
  const slowTimer = setTimeout(() => {
    if (!wakeupNotified) {
      wakeupNotified = true;
      activeWakeupCount += 1;
      emitWakeupState(true, 1);
    }
  }, SLOW_REQUEST_NOTICE_MS);

  try {
    for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
      try {
        const res = await fetchWithTimeout(url, {
          ...init,
          method,
          headers,
        });

        if (!res.ok) {
          const parsedErr = await parseErrorResponse(res);
          if (attempt < maxAttempts && isTransientStatus(res.status)) {
            if (!wakeupNotified) {
              wakeupNotified = true;
              activeWakeupCount += 1;
            }
            emitWakeupState(true, attempt + 1);
            await sleep(backoffBaseMs * attempt);
            continue;
          }
          if (isTransientStatus(res.status)) {
            throw new ApiClientError(res.status, {
              code: parsedErr.code,
              message:
                'Backend service is waking up or temporarily unavailable. Please wait a moment and try again.',
              request_id: parsedErr.requestId,
            });
          }
          throw parsedErr;
        }

        if (res.status === 204) {
          return undefined as T;
        }

        return (await res.json()) as T;
      } catch (err) {
        if (attempt < maxAttempts && isTransientColdStartError(err)) {
          if (!wakeupNotified) {
            wakeupNotified = true;
            activeWakeupCount += 1;
          }
          emitWakeupState(true, attempt + 1);
          await sleep(backoffBaseMs * attempt);
          continue;
        }
        if (isTransientColdStartError(err) && err instanceof ApiClientError) {
          throw new ApiClientError(err.status, {
            code: err.code,
            message:
              'Backend service is waking up or temporarily unavailable. Please wait a moment and try again.',
            request_id: err.requestId,
          });
        }
        throw err;
      }
    }
  } finally {
    clearTimeout(slowTimer);
    if (wakeupNotified) {
      activeWakeupCount = Math.max(0, activeWakeupCount - 1);
      if (activeWakeupCount === 0) {
        emitWakeupState(false, 0);
      }
    }
  }

  throw new ApiClientError(503, {
    code: 'service_unavailable',
    message: 'Backend service is temporarily unavailable.',
  });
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
