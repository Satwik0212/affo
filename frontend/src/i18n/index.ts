import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import en from './locales/en.json';
import hi from './locales/hi.json';

export type StorefrontLanguage = 'en' | 'hi';

export const STOREFRONT_LANG_STORAGE_KEY = 'annapurna_storefront_lang';

export function isHindiEnabled(): boolean {
  return import.meta.env.VITE_ENABLE_HINDI === 'true';
}

export function getSavedStorefrontLanguage(): StorefrontLanguage {
  if (!isHindiEnabled() || typeof window === 'undefined') {
    return 'en';
  }
  try {
    const saved = window.localStorage.getItem(STOREFRONT_LANG_STORAGE_KEY);
    return saved === 'hi' ? 'hi' : 'en';
  } catch {
    return 'en';
  }
}

export function saveStorefrontLanguage(lang: StorefrontLanguage): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(STOREFRONT_LANG_STORAGE_KEY, lang);
  } catch {
    // Ignore storage errors in restricted contexts
  }
}

export function syncDocumentLanguage(lang: StorefrontLanguage): void {
  if (typeof document !== 'undefined') {
    document.documentElement.lang = lang;
  }
}

export async function setStorefrontLanguage(lang: StorefrontLanguage): Promise<void> {
  const next: StorefrontLanguage = lang === 'hi' && isHindiEnabled() ? 'hi' : 'en';
  saveStorefrontLanguage(next);
  syncDocumentLanguage(next);
  await i18n.changeLanguage(next);
}

if (!i18n.isInitialized) {
  i18n.use(initReactI18next).init({
    resources: {
      en: { translation: en },
      hi: { translation: hi },
    },
    lng: 'en',
    fallbackLng: 'en',
    interpolation: {
      escapeValue: false,
    },
  });
}

export default i18n;
