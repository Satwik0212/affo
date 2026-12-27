// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  apiClient,
  ApiClientError,
  BACKEND_WAKEUP_EVENT,
  type BackendWakeupDetail,
} from './client';

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('apiClient cold-start resilience', () => {
  it('retries safe GET requests once on 503 and emits waking-service events', async () => {
    const events: BackendWakeupDetail[] = [];
    const listener = (e: Event) => events.push((e as CustomEvent<BackendWakeupDetail>).detail);
    window.addEventListener(BACKEND_WAKEUP_EVENT, listener);

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ error: { code: 'unavailable', message: 'Booting' } }), {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
        })
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ items: [] }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      );
    vi.stubGlobal('fetch', fetchMock);

    const data = await apiClient.get<{ items: unknown[] }>('/products', { retryDelayMs: 1 });
    expect(data).toEqual({ items: [] });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(events.some((e) => e.waking)).toBe(true);
    expect(events[events.length - 1]?.waking).toBe(false);

    window.removeEventListener(BACKEND_WAKEUP_EVENT, listener);
  });

  it('does not retry non-idempotent POST without Idempotency-Key', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ error: { code: 'unavailable', message: 'Booting' } }), {
        status: 503,
        headers: { 'Content-Type': 'application/json' },
      })
    );
    vi.stubGlobal('fetch', fetchMock);

    await expect(
      apiClient.post('/orders', { address_id: 'addr-1' }, { retryDelayMs: 1 })
    ).rejects.toMatchObject({
      status: 503,
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('retries POST with Idempotency-Key once and preserves the exact key', async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new TypeError('Failed to fetch'))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ id: 'ord-1' }), {
          status: 201,
          headers: { 'Content-Type': 'application/json' },
        })
      );
    vi.stubGlobal('fetch', fetchMock);

    const res = await apiClient.post<{ id: string }>(
      '/orders',
      { address_id: 'addr-1' },
      { headers: { 'Idempotency-Key': 'idem-key-123' }, retryDelayMs: 1 }
    );
    expect(res).toEqual({ id: 'ord-1' });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    const secondHeaders = fetchMock.mock.calls[1][1].headers as Headers;
    expect(secondHeaders.get('Idempotency-Key')).toBe('idem-key-123');
  });

  it.each([401, 403, 404, 422])(
    'does not retry or mask HTTP %i errors',
    async (status) => {
      const fetchMock = vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({ error: { code: `err_${status}`, message: `Explicit ${status}` } }),
          { status, headers: { 'Content-Type': 'application/json' } }
        )
      );
      vi.stubGlobal('fetch', fetchMock);

      let caught: unknown;
      try {
        await apiClient.get('/me', { retryDelayMs: 1 });
      } catch (err) {
        caught = err;
      }
      expect(caught).toBeInstanceOf(ApiClientError);
      expect((caught as ApiClientError).status).toBe(status);
      expect((caught as ApiClientError).message).toBe(`Explicit ${status}`);
      expect(fetchMock).toHaveBeenCalledTimes(1);
    }
  );
});
