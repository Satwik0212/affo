import { ordersApi, type QuoteRequest, type QuoteResponse } from './orders';

export type { QuoteRequest, QuoteResponse };

export const checkoutApi = {
  quote(payload: QuoteRequest, idempotencyKey?: string): Promise<QuoteResponse> {
    return ordersApi.getCheckoutQuote(payload, idempotencyKey);
  },
};
