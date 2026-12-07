import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiClientError, apiRequest } from './client';
import { getCategoryImageUrl, getProductImageUrl } from '../images';

describe('apiRequest transport reliability (F39)', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  it('includes credentials and parses JSON responses', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    const res = await apiRequest<{ ok: boolean }>('/health');
    expect(res).toEqual({ ok: true });
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const [, init] = fetchSpy.mock.calls[0];
    expect(init?.credentials).toBe('include');
  });

  it('maps API error envelopes to ApiClientError', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          error: {
            code: 'unauthorized',
            message: 'Authentication required.',
            request_id: 'req-123',
          },
        }),
        { status: 401, headers: { 'Content-Type': 'application/json' } }
      )
    );

    await expect(apiRequest('/me')).rejects.toMatchObject({
      name: 'ApiClientError',
      status: 401,
      code: 'unauthorized',
      message: 'Authentication required.',
      requestId: 'req-123',
    });
  });

  it('produces request_timeout ApiClientError when timeoutMs elapses', async () => {
    vi.useFakeTimers();
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      (_url, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => {
            reject(new DOMException('The operation was aborted.', 'AbortError'));
          });
        })
    );

    const promise = apiRequest('/products', { timeoutMs: 50 });
    const assertion = expect(promise).rejects.toMatchObject({
      name: 'ApiClientError',
      status: 408,
      code: 'request_timeout',
    });
    await vi.advanceTimersByTimeAsync(60);
    await assertion;
  });

  it('produces request_aborted when external AbortController cancels', async () => {
    const controller = new AbortController();
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      (_url, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => {
            reject(new DOMException('Aborted', 'AbortError'));
          });
        })
    );

    const promise = apiRequest('/products', { signal: controller.signal });
    controller.abort();
    await expect(promise).rejects.toBeInstanceOf(ApiClientError);
    await expect(promise).rejects.toMatchObject({
      status: 0,
      code: 'request_aborted',
    });
  });

  it('produces network_error on fetch rejection', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'));

    await expect(apiRequest('/products')).rejects.toMatchObject({
      name: 'ApiClientError',
      status: 0,
      code: 'network_error',
    });
  });
});

describe('image URL helpers (F01)', () => {
  it('preserves valid local /images/... paths', () => {
    expect(getProductImageUrl('prod-apple', '/images/products/custom.jpg')).toBe(
      '/images/products/custom.jpg'
    );
    expect(getCategoryImageUrl('fruits', '/images/categories/custom.jpg')).toBe(
      '/images/categories/custom.jpg'
    );
  });

  it('falls back to curated map for juices-beverages and salads-dips', () => {
    expect(getCategoryImageUrl('juices-beverages')).toContain('https://');
    expect(getCategoryImageUrl('salads-dips')).toContain('https://');
  });
});
