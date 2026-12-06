import { apiClient, assertApiMode } from './client';
import { isDemoMode } from './config';
import type { Money } from './types';

export interface WalletSummaryDto {
  balance: Money;
}

export interface WalletTransactionDto {
  id: string;
  type: 'credit' | 'debit';
  amount: Money;
  reason: string;
  created_at: string;
}

export interface ReferralSummaryDto {
  referral_code: string;
  referrals: Array<{
    id: string;
    referred_name: string;
    status: string;
    reward: Money;
    created_at: string;
  }>;
}

export interface ProductReviewDto {
  id: string;
  author_name: string;
  rating: number;
  comment: string;
  created_at: string;
}

export interface ContactRequestPayload {
  name: string;
  contact: string;
  message: string;
}

export const engagementApi = {
  getWallet(): Promise<WalletSummaryDto> {
    if (isDemoMode()) return assertApiMode('engagementApi.getWallet');
    return apiClient.get<WalletSummaryDto>('/wallet');
  },

  getWalletTransactions(): Promise<WalletTransactionDto[]> {
    if (isDemoMode()) return assertApiMode('engagementApi.getWalletTransactions');
    return apiClient.get<WalletTransactionDto[]>('/wallet/transactions');
  },

  getReferrals(): Promise<ReferralSummaryDto> {
    if (isDemoMode()) return assertApiMode('engagementApi.getReferrals');
    return apiClient.get<ReferralSummaryDto>('/referrals');
  },

  getProductReviews(productId: string): Promise<ProductReviewDto[]> {
    if (isDemoMode()) return assertApiMode('engagementApi.getProductReviews');
    return apiClient.get<ProductReviewDto[]>(`/products/${encodeURIComponent(productId)}/reviews`);
  },

  createProductReview(
    productId: string,
    payload: { rating: number; comment: string }
  ): Promise<ProductReviewDto> {
    if (isDemoMode()) return assertApiMode('engagementApi.createProductReview');
    return apiClient.post<ProductReviewDto>(
      `/products/${encodeURIComponent(productId)}/reviews`,
      payload
    );
  },

  submitContactRequest(payload: ContactRequestPayload): Promise<{ id: string; status: string }> {
    if (isDemoMode()) return assertApiMode('engagementApi.submitContactRequest');
    return apiClient.post<{ id: string; status: string }>('/contact-requests', payload);
  },
};
