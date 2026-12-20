/// <reference types="vite/client" />

/**
 * Configuration boundary between Demo mode (localStorage/AppStoreContext)
 * and live FastAPI backend mode.
 */

export type DataMode = 'demo' | 'api';

export interface RuntimeEnvInput {
  VITE_DATA_MODE?: string;
  VITE_API_BASE_URL?: string;
  PROD?: boolean;
  DEV?: boolean;
  MODE?: string;
}

export interface RuntimeConfig {
  mode: DataMode;
  apiBaseUrl: string;
  configError: string | null;
}

const LOCAL_DEV_API_BASE_URL = 'http://localhost:8000/api/v1';

function isLocalhostUrl(rawUrl: string): boolean {
  try {
    const parsed = new URL(rawUrl);
    const host = parsed.hostname.toLowerCase();
    return (
      host === 'localhost' ||
      host === '127.0.0.1' ||
      host === '::1' ||
      host === '[::1]' ||
      host === '0.0.0.0'
    );
  } catch {
    return false;
  }
}

export function resolveRuntimeConfig(env: RuntimeEnvInput): RuntimeConfig {
  const isProduction = Boolean(env.PROD) || env.MODE === 'production';
  const isTest = env.MODE === 'test';
  const rawMode = env.VITE_DATA_MODE?.trim();
  const rawApiBaseUrl = env.VITE_API_BASE_URL?.trim() || '';

  if (rawMode === 'api') {
    if (isProduction) {
      if (!rawApiBaseUrl) {
        return {
          mode: 'api',
          apiBaseUrl: '',
          configError:
            'Production API configuration error: VITE_API_BASE_URL must be configured when VITE_DATA_MODE=api.',
        };
      }
      if (isLocalhostUrl(rawApiBaseUrl)) {
        return {
          mode: 'api',
          apiBaseUrl: '',
          configError:
            'Production API configuration error: VITE_API_BASE_URL cannot point to localhost in a production build.',
        };
      }
      return {
        mode: 'api',
        apiBaseUrl: rawApiBaseUrl,
        configError: null,
      };
    }

    return {
      mode: 'api',
      apiBaseUrl: rawApiBaseUrl || LOCAL_DEV_API_BASE_URL,
      configError: null,
    };
  }

  if (rawMode === 'demo') {
    if (isProduction) {
      return {
        mode: 'api',
        apiBaseUrl: '',
        configError:
          'Production configuration error: Demo mode (VITE_DATA_MODE=demo) is disabled in production builds. Set VITE_DATA_MODE=api and VITE_API_BASE_URL.',
      };
    }

    return {
      mode: 'demo',
      apiBaseUrl: rawApiBaseUrl || LOCAL_DEV_API_BASE_URL,
      configError: null,
    };
  }

  if (!rawMode) {
    if (isTest && !isProduction) {
      return {
        mode: 'api',
        apiBaseUrl: rawApiBaseUrl || LOCAL_DEV_API_BASE_URL,
        configError: null,
      };
    }
    return {
      mode: 'api',
      apiBaseUrl: isProduction ? '' : rawApiBaseUrl || LOCAL_DEV_API_BASE_URL,
      configError: isProduction
        ? 'Production configuration error: VITE_DATA_MODE is missing. Set VITE_DATA_MODE=api and VITE_API_BASE_URL.'
        : 'Development configuration error: VITE_DATA_MODE is missing. Explicitly set VITE_DATA_MODE=api or VITE_DATA_MODE=demo.',
    };
  }

  return {
    mode: 'api',
    apiBaseUrl: isProduction ? '' : rawApiBaseUrl || LOCAL_DEV_API_BASE_URL,
    configError: isProduction
      ? `Production configuration error: invalid VITE_DATA_MODE "${rawMode}". Set VITE_DATA_MODE=api and VITE_API_BASE_URL.`
      : `Development configuration error: invalid VITE_DATA_MODE "${rawMode}". Set VITE_DATA_MODE=api or VITE_DATA_MODE=demo.`,
  };
}

const runtimeConfig = resolveRuntimeConfig(import.meta.env);

export const DATA_MODE: DataMode = runtimeConfig.mode;

export const API_BASE_URL: string = runtimeConfig.apiBaseUrl;

export const CONFIG_ERROR: string | null = runtimeConfig.configError;

export const getConfigError = (): string | null => CONFIG_ERROR;

export const isDemoMode = (): boolean => DATA_MODE === 'demo' && CONFIG_ERROR === null;
