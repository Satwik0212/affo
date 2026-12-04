/// <reference types="vite/client" />

/**
 * Configuration boundary between Demo mode (localStorage/AppStoreContext)
 * and live FastAPI backend mode.
 */

export type DataMode = 'demo' | 'api';

const rawMode = import.meta.env.VITE_DATA_MODE;

export const DATA_MODE: DataMode = rawMode === 'api' ? 'api' : 'demo';

export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export const isDemoMode = (): boolean => DATA_MODE === 'demo';
