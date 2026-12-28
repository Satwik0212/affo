import { type ClassValue, clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import i18n from '../i18n';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount);
}

export function getStorefrontDateLocale(): string {
  return i18n.language === 'hi' ? 'hi-IN' : 'en-IN';
}

export function formatDate(dateString: string, locale?: string): string {
  try {
    const d = new Date(dateString);
    return new Intl.DateTimeFormat(locale ?? getStorefrontDateLocale(), {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    }).format(d);
  } catch {
    return dateString;
  }
}

export function formatDateTime(dateString: string, locale?: string): string {
  try {
    const d = new Date(dateString);
    return new Intl.DateTimeFormat(locale ?? getStorefrontDateLocale(), {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      hour: 'numeric',
      minute: 'numeric',
      hour12: true,
    }).format(d);
  } catch {
    return dateString;
  }
}

export function generateId(prefix: string = 'ANN'): string {
  const year = new Date().getFullYear();
  const randomPart = Math.floor(1000 + Math.random() * 9000);
  return `${prefix}-${year}-${randomPart}`;
}

export function truncateText(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength) + '...';
}

