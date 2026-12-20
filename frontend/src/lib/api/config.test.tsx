// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ConfigurationErrorView } from '../../App';
import { resolveRuntimeConfig } from './config';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.resetModules();
});

describe('API-mode runtime configuration (Scope 1)', () => {
  it('selects explicit API mode with valid HTTPS URL in production', () => {
    const cfg = resolveRuntimeConfig({
      PROD: true,
      MODE: 'production',
      VITE_DATA_MODE: 'api',
      VITE_API_BASE_URL: 'https://api.annapurna.example/api/v1',
    });
    expect(cfg).toEqual({
      mode: 'api',
      apiBaseUrl: 'https://api.annapurna.example/api/v1',
      configError: null,
    });
  });

  it('allows explicit demo mode only in non-production development builds', () => {
    const devCfg = resolveRuntimeConfig({
      PROD: false,
      DEV: true,
      MODE: 'development',
      VITE_DATA_MODE: 'demo',
    });
    expect(devCfg.mode).toBe('demo');
    expect(devCfg.configError).toBeNull();

    const prodCfg = resolveRuntimeConfig({
      PROD: true,
      MODE: 'production',
      VITE_DATA_MODE: 'demo',
    });
    expect(prodCfg.mode).toBe('api');
    expect(prodCfg.apiBaseUrl).toBe('');
    expect(prodCfg.configError).toMatch(/Demo mode .* disabled in production/i);
  });

  it('preserves intentional local dev API fallback only in non-production', () => {
    const cfg = resolveRuntimeConfig({
      PROD: false,
      DEV: true,
      MODE: 'development',
      VITE_DATA_MODE: 'api',
    });
    expect(cfg).toEqual({
      mode: 'api',
      apiBaseUrl: 'http://localhost:8000/api/v1',
      configError: null,
    });
  });

  it('fails clearly on missing or invalid VITE_DATA_MODE without falling back to demo mode', () => {
    const missingProd = resolveRuntimeConfig({
      PROD: true,
      MODE: 'production',
      VITE_API_BASE_URL: 'https://api.annapurna.example/api/v1',
    });
    expect(missingProd.mode).toBe('api');
    expect(missingProd.configError).toMatch(/VITE_DATA_MODE is missing/i);

    const missingDev = resolveRuntimeConfig({
      PROD: false,
      DEV: true,
      MODE: 'development',
    });
    expect(missingDev.mode).toBe('api');
    expect(missingDev.configError).toMatch(/VITE_DATA_MODE is missing/i);

    const invalidProd = resolveRuntimeConfig({
      PROD: true,
      MODE: 'production',
      VITE_DATA_MODE: 'staging',
      VITE_API_BASE_URL: 'https://api.annapurna.example/api/v1',
    });
    expect(invalidProd.mode).toBe('api');
    expect(invalidProd.configError).toMatch(/invalid VITE_DATA_MODE/i);
  });

  it('rejects missing VITE_API_BASE_URL and localhost URLs in production API mode', () => {
    const missingUrl = resolveRuntimeConfig({
      PROD: true,
      MODE: 'production',
      VITE_DATA_MODE: 'api',
    });
    expect(missingUrl.apiBaseUrl).toBe('');
    expect(missingUrl.configError).toMatch(/VITE_API_BASE_URL must be configured/i);

    for (const badUrl of [
      'http://localhost:8000/api/v1',
      'http://127.0.0.1:8000/api/v1',
      'http://[::1]:8000/api/v1',
    ]) {
      const localhostProd = resolveRuntimeConfig({
        PROD: true,
        MODE: 'production',
        VITE_DATA_MODE: 'api',
        VITE_API_BASE_URL: badUrl,
      });
      expect(localhostProd.apiBaseUrl).toBe('');
      expect(localhostProd.configError).toMatch(/cannot point to localhost/i);
    }
  });

  it('renders visible and understandable configuration error in App without exposing secrets', () => {
    const cfg = resolveRuntimeConfig({
      PROD: true,
      MODE: 'production',
      VITE_DATA_MODE: 'api',
    });

    expect(cfg.configError).not.toBeNull();
    render(<ConfigurationErrorView message={cfg.configError!} />);

    const alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent('Application Configuration Error');
    expect(alert).toHaveTextContent(/VITE_API_BASE_URL must be configured/i);
    expect(alert.textContent).not.toMatch(/secret|password|token/i);
  });
});
