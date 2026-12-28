import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import i18n from '../../i18n';
import { translateApiError } from '../../i18n/formatters';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion, AnimatePresence } from 'framer-motion';
import { useAppStore } from '../../store/AppStoreContext';
import { apiClient, ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi, type QuoteResponse } from '../../lib/api/orders';
import {
  checkoutApi,
  DEFAULT_PUBLIC_PAYMENT_CONFIG,
  normalizePublicPaymentConfig,
  type PublicPaymentConfig,
} from '../../lib/api/checkout';
import {
  serviceabilityApi,
  formatServiceabilityError,
  type ServiceabilityCheckResponse,
} from '../../lib/api/serviceability';
import { deliveryApi, type DeliverySlotPublic } from '../../lib/api/delivery';
import { Address, PaymentMethod } from '../../types';
import { Button } from '../../components/ui/Button';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Input } from '../../components/ui/Input';
import { Skeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/Toast';
import { formatCurrency } from '../../lib/utils';
import { pricingConfig } from '../../config/pricing';
import {
  Plus,
  CreditCard,
  Wallet,
  Banknote,
  Smartphone,
  ChevronRight,
  Check,
  Sun,
  Moon,
  ShieldCheck,
  Lock,
  ArrowRight,
  Edit2,
  ShoppingBag,
} from 'lucide-react';

const createIdempotencyKey = (): string =>
  typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
    ? crypto.randomUUID()
    : `order-${Date.now()}-${Math.random().toString(36).slice(2)}`;

type AddressFormData = {
  name: string;
  mobile: string;
  line: string;
  locality: string;
  city: string;
  pinCode: string;
  deliveryNote?: string;
};

export const CheckoutPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();

  const addressSchema = useMemo(
    () =>
      z.object({
        name: z.string().min(2, t('checkout.validation.nameMin')),
        mobile: z.string().regex(/^[6-9]\d{9}$/, t('checkout.validation.mobileInvalid')),
        line: z.string().min(5, t('checkout.validation.lineRequired')),
        locality: z.string().min(3, t('checkout.validation.localityRequired')),
        city: z.string().min(2, t('checkout.validation.cityRequired')),
        pinCode: z.string().regex(/^\d{6}$/, t('checkout.validation.pinInvalid')),
        deliveryNote: z.string().optional(),
      }),
    [t]
  );
  const navigate = useNavigate();
  const {
    detailedCart,
    currentCustomer,
    cartSubtotal,
    cartDeliveryFee,
    cartDiscount,
    cartTotal,
    selectedDeliverySlot,
    setDeliverySlot,
    placeOrder,
    dispatch,
  } = useAppStore();
  const toast = useToast();

  // Active step flow: 1 = Address, 2 = Slot, 3 = Payment
  const [activeStep, setActiveStep] = useState<1 | 2 | 3>(1);

  const [selectedAddressId, setSelectedAddressId] = useState<string>(
    currentCustomer.addresses[0]?.id || 'new'
  );
  const [isAddingNewAddress, setIsAddingNewAddress] = useState(
    currentCustomer.addresses.length === 0
  );
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('upi');
  const [useWalletBalance, setUseWalletBalance] = useState(false);
  const [upiIdInput, setUpiIdInput] = useState('user@upi');
  const [cardNumberInput, setCardNumberInput] = useState('4532 •••• •••• 8821');
  const [cardExpiryInput, setCardExpiryInput] = useState('08/28');
  const [cardCvvInput, setCardCvvInput] = useState('•••');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<AddressFormData>({
    resolver: zodResolver(addressSchema),
    defaultValues: {
      name: currentCustomer.name,
      mobile: currentCustomer.mobile,
      city: 'Gurugram',
      pinCode: '122002',
    },
  });

interface CheckoutAddressItem {
  id: string;
  recipient_name: string;
  phone: string;
  line1: string;
  locality: string;
  city: string;
  pincode: string;
  is_default: boolean;
}

  const [apiAddresses, setApiAddresses] = useState<CheckoutAddressItem[]>([]);
  const [apiAddressId, setApiAddressId] = useState<string>('');
  const [apiQuote, setApiQuote] = useState<QuoteResponse | null>(null);
  const [apiServiceability, setApiServiceability] =
    useState<ServiceabilityCheckResponse | null>(null);
  const [apiServiceabilityLoading, setApiServiceabilityLoading] = useState(false);
  const [apiServiceabilityError, setApiServiceabilityError] = useState<string | null>(null);
  const [serviceabilityTick, setServiceabilityTick] = useState(0);
  const [apiSlots, setApiSlots] = useState<DeliverySlotPublic[]>([]);
  const [apiSlotId, setApiSlotId] = useState<string>('');
  const [apiSlotsTimezone, setApiSlotsTimezone] = useState<string>('Asia/Kolkata');
  const [apiSlotsLoading, setApiSlotsLoading] = useState(!demoMode);
  const [apiSlotsError, setApiSlotsError] = useState<string | null>(null);
  const [slotsTick, setSlotsTick] = useState(0);
  const [apiAddrLoading, setApiAddrLoading] = useState(!demoMode);
  const [apiQuoteLoading, setApiQuoteLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [apiQuoteError, setApiQuoteError] = useState<string | null>(null);
  const [apiRetryTick, setApiRetryTick] = useState(0);
  const [quoteTick, setQuoteTick] = useState(0);
  const [submittingOrder, setSubmittingOrder] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState<string>(createIdempotencyKey);
  const [apiPaymentMethod, setApiPaymentMethod] = useState<'cod' | 'upi_qr'>('cod');
  const [paymentConfig, setPaymentConfig] = useState<PublicPaymentConfig>(
    DEFAULT_PUBLIC_PAYMENT_CONFIG
  );

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    checkoutApi
      .getPaymentConfig()
      .then((raw) => {
        if (cancelled) return;
        const normalized = normalizePublicPaymentConfig(raw);
        setPaymentConfig(normalized);
        if (!normalized.upi_qr_enabled) {
          setApiPaymentMethod((prev) => {
            if (prev !== 'cod') {
              setIdempotencyKey(createIdempotencyKey());
            }
            return 'cod';
          });
        }
      })
      .catch(() => {
        if (!cancelled) {
          setPaymentConfig({ ...DEFAULT_PUBLIC_PAYMENT_CONFIG });
          setApiPaymentMethod('cod');
        }
      });
    return () => {
      cancelled = true;
    };
  }, [demoMode]);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function loadAddresses() {
      setApiAddrLoading(true);
      setApiError(null);
      try {
        const list = await apiClient.get<CheckoutAddressItem[]>('/addresses');
        if (!cancelled) {
          setApiAddresses(list);
          const def = list.find((a) => a.is_default) ?? list[0];
          setApiAddressId(def?.id ?? '');
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 401) {
            navigate('/login', { replace: true });
            return;
          }
          setApiError(translateApiError(err, '__FAILED_LOAD_ADDR__', i18n.t.bind(i18n)));
        }
      } finally {
        if (!cancelled) {
          setApiAddrLoading(false);
        }
      }
    }
    loadAddresses();
    return () => {
      cancelled = true;
    };
  }, [demoMode, navigate, apiRetryTick]);

  const isSlotRejectionError = (err: unknown): boolean => {
    if (!(err instanceof ApiClientError)) return false;
    const msg = `${err.code} ${err.message}`.toLowerCase();
    const hasSlotField = (err.fields ?? []).some((f) => f.field === 'slot_id');
    return hasSlotField || msg.includes('slot');
  };

  const formatCheckoutError = React.useCallback(
    (err: unknown, fallback: string): string => {
      const tFn = i18n.t.bind(i18n);
      if (err instanceof ApiClientError) {
        if (err.status === 401) {
          return translateApiError(err, tFn('checkout.authRequired'), tFn);
        }
        if (err.status === 503) {
          return translateApiError(err, tFn('checkout.serviceUnavailable'), tFn);
        }
        return translateApiError(err, fallback, tFn);
      }
      return err instanceof Error && err.message ? err.message : fallback;
    },
    []
  );

  useEffect(() => {
    if (demoMode || !apiAddressId || apiSlotsLoading) return;
    let cancelled = false;
    async function loadQuote() {
      setApiQuoteLoading(true);
      setApiQuoteError(null);
      const quoteKey =
        typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
          ? crypto.randomUUID()
          : `quote-${Date.now()}-${Math.random().toString(36).slice(2)}`;
      try {
        const quotePayload = apiSlotId
          ? { address_id: apiAddressId, slot_id: apiSlotId }
          : { address_id: apiAddressId };
        const quote = await checkoutApi.quote(quotePayload, quoteKey);
        if (!cancelled) {
          setApiQuote(quote);
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 401) {
            navigate('/login', { replace: true });
            return;
          }
          if (isSlotRejectionError(err)) {
            setApiSlotId('');
            setSlotsTick((t) => t + 1);
          }
          setApiQuote(null);
          setApiQuoteError(formatCheckoutError(err, i18n.t('checkout.failedComputeQuote')));
        }
      } finally {
        if (!cancelled) {
          setApiQuoteLoading(false);
        }
      }
    }
    loadQuote();
    return () => {
      cancelled = true;
    };
  }, [demoMode, apiAddressId, apiSlotId, apiSlotsLoading, navigate, quoteTick, formatCheckoutError]);

  useEffect(() => {
    if (demoMode || !apiAddressId) {
      setApiServiceability(null);
      setApiServiceabilityLoading(false);
      setApiServiceabilityError(null);
      return;
    }
    const selectedAddr = apiAddresses.find((a) => a.id === apiAddressId);
    if (!selectedAddr?.pincode) {
      setApiServiceability(null);
      setApiServiceabilityLoading(false);
      setApiServiceabilityError(i18n.t('checkout.invalidAddressPin'));
      return;
    }
    let cancelled = false;
    setApiServiceabilityLoading(true);
    setApiServiceabilityError(null);
    setApiServiceability(null);
    serviceabilityApi
      .check(selectedAddr.pincode)
      .then((res) => {
        if (!cancelled) setApiServiceability(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setApiServiceability(null);
          setApiServiceabilityError(
            formatServiceabilityError(err, i18n.t('checkout.unableToVerifyPin'))
          );
        }
      })
      .finally(() => {
        if (!cancelled) setApiServiceabilityLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [demoMode, apiAddressId, apiAddresses, serviceabilityTick]);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    setApiSlotsLoading(true);
    setApiSlotsError(null);
    deliveryApi
      .getAvailableSlots()
      .then((res) => {
        if (!cancelled) {
          const slots = Array.isArray(res?.slots) ? res.slots : [];
          setApiSlots(slots);
          setApiSlotsTimezone(res?.timezone || 'Asia/Kolkata');
          setApiSlotId((prev) => {
            if (prev && slots.some((s) => s.id === prev && s.remaining_capacity > 0)) {
              return prev;
            }
            return slots.find((s) => s.remaining_capacity > 0)?.id ?? '';
          });
        }
      })
      .catch((err) => {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 401) {
            navigate('/login', { replace: true });
            return;
          }
          setApiSlots([]);
          setApiSlotId('');
          setApiSlotsError(
            formatCheckoutError(err, i18n.t('checkout.unableToLoadSlots'))
          );
        }
      })
      .finally(() => {
        if (!cancelled) setApiSlotsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [demoMode, navigate, slotsTick, formatCheckoutError]);

  if (!demoMode) {
    if (apiAddrLoading) {
      return (
        <div className="max-w-4xl mx-auto px-4 py-12">
          <Skeleton className="h-72 w-full rounded-card" />
        </div>
      );
    }
    if (apiError) {
      return (
        <div className="max-w-4xl mx-auto px-4 py-12">
          <ErrorState
            message={apiError === '__FAILED_LOAD_ADDR__' ? t('checkout.failedToLoadAddresses') : apiError}
            onRetry={() => {
              setApiRetryTick((t) => t + 1);
              setQuoteTick((t) => t + 1);
            }}
          />
        </div>
      );
    }
    if (apiAddresses.length === 0) {
      return (
        <div className="max-w-md mx-auto px-4 py-16 text-center">
          <EmptyState
            title={t('checkout.addAddressTitle')}
            description={t('checkout.addAddressDesc')}
            actionLabel={t('checkout.manageAddresses')}
            onAction={() => navigate('/profile')}
          />
        </div>
      );
    }
    const isQuoteExpired = apiQuote ? new Date(apiQuote.expires_at).getTime() <= Date.now() : false;
    const hasUnavailableItems = (apiQuote?.items ?? []).some(
      (it) => it.available === false || Boolean(it.issue)
    );
    const selectedApiAddr = apiAddresses.find((a) => a.id === apiAddressId);
    const isServiceabilityVerified =
      Boolean(selectedApiAddr?.pincode) &&
      !apiServiceabilityLoading &&
      !apiServiceabilityError &&
      apiServiceability !== null &&
      apiServiceability.serviceable === true &&
      apiServiceability.pincode === selectedApiAddr?.pincode.trim();
    const isSlotSelected =
      !apiSlotsLoading &&
      !apiSlotsError &&
      Boolean(apiSlotId) &&
      apiSlots.some((s) => s.id === apiSlotId && s.remaining_capacity > 0);
    const canPlaceApiOrder =
      Boolean(apiQuote) &&
      !apiQuoteLoading &&
      !apiQuoteError &&
      !isQuoteExpired &&
      !hasUnavailableItems &&
      isServiceabilityVerified &&
      isSlotSelected &&
      (apiQuote?.issues.length ?? 0) === 0 &&
      !submittingOrder;

    const isUpiQrConfigured = Boolean(
      paymentConfig.upi_qr_enabled && paymentConfig.upi_qr_image_url
    );
    const effectiveApiPaymentMethod: 'cod' | 'upi_qr' = isUpiQrConfigured
      ? apiPaymentMethod
      : 'cod';

    const handleSelectApiPaymentMethod = (method: 'cod' | 'upi_qr') => {
      if (method === apiPaymentMethod) return;
      setApiPaymentMethod(method);
      setSubmitError(null);
      setIdempotencyKey(createIdempotencyKey());
    };

    const handlePlaceApiOrder = async () => {
      if (!canPlaceApiOrder || !apiAddressId || !apiSlotId || !apiQuote?.quote_id) return;
      setSubmittingOrder(true);
      setSubmitError(null);
      try {
        const order = await ordersApi.createOrder(
          {
            address_id: apiAddressId,
            slot_id: apiSlotId,
            payment_method: effectiveApiPaymentMethod,
            quote_id: apiQuote.quote_id,
          },
          idempotencyKey
        );
        navigate(`/order-success/${encodeURIComponent(order.id)}`, { replace: true });
      } catch (err) {
        if (err instanceof ApiClientError && err.status === 401) {
          navigate('/login');
          return;
        }
        const slotRejected = isSlotRejectionError(err);
        if (slotRejected) {
          setApiSlotId('');
          setSlotsTick((t) => t + 1);
          setQuoteTick((t) => t + 1);
          setIdempotencyKey(createIdempotencyKey());
          setSubmitError(
            formatCheckoutError(err, t('checkout.slotRejected'))
          );
          return;
        }
        const isConflict = err instanceof ApiClientError && err.status === 409;
        if (isConflict) {
          if (err.code === 'upi_qr_not_configured') {
            checkoutApi
              .getPaymentConfig()
              .then((raw) => {
                const normalized = normalizePublicPaymentConfig(raw);
                setPaymentConfig(normalized);
                if (!normalized.upi_qr_enabled) {
                  setApiPaymentMethod('cod');
                }
              })
              .catch(() => {
                setPaymentConfig({ ...DEFAULT_PUBLIC_PAYMENT_CONFIG });
                setApiPaymentMethod('cod');
              });
          }
          setSubmitError(
            translateApiError(err, t('checkout.quoteExpiredConflict'), t)
          );
          setQuoteTick((t) => t + 1);
          setIdempotencyKey(createIdempotencyKey());
          return;
        }
        setSubmitError(formatCheckoutError(err, t('checkout.unableToPlaceOrder')));
        // Preserve idempotency key on network/timeout/5xx errors so safe retries do not duplicate orders.
        const isClientError = err instanceof ApiClientError && err.status >= 400 && err.status < 500;
        if (isClientError) {
          setIdempotencyKey(createIdempotencyKey());
        }
      } finally {
        setSubmittingOrder(false);
      }
    };

    return (
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-8 space-y-8 pb-20">
        <div>
          <h1 className="font-heading text-3xl font-medium text-ink">{t('checkout.heading')}</h1>
          <p className="text-xs text-muted mt-1">
            {t('checkout.apiSubtitle')}
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-7 bg-white rounded-card border border-line p-6 space-y-4">
            <h2 className="font-heading text-lg font-medium text-ink">{t('checkout.deliveryAddress')}</h2>
            <div className="space-y-3">
              {apiAddresses.map((addr) => (
                <label
                  key={addr.id}
                  className={`block p-4 rounded-xl border cursor-pointer transition-colors ${
                    apiAddressId === addr.id ? 'border-forest bg-mint/15' : 'border-line bg-white'
                  }`}
                >
                  <input
                    type="radio"
                    name="apiAddress"
                    value={addr.id}
                    checked={apiAddressId === addr.id}
                    onChange={() => {
                      setApiAddressId(addr.id);
                      setApiQuote(null);
                      setSubmitError(null);
                      setIdempotencyKey(createIdempotencyKey());
                    }}
                    className="sr-only"
                  />
                  <div className="flex items-center justify-between text-sm font-semibold text-ink">
                    <span>{addr.recipient_name}</span>
                    {addr.is_default && (
                      <span className="text-[10px] bg-forest text-white px-2 py-0.5 rounded-full font-mono uppercase">
                        {t('checkout.defaultBadge')}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-muted mt-1">
                    {addr.line1}, {addr.locality}, {addr.city} - {addr.pincode}
                  </p>
                  <p className="text-xs text-muted mt-0.5">{addr.phone}</p>
                </label>
              ))}
            </div>

            {/* Available Delivery Slots (F13) */}
            <div className="pt-4 border-t border-line space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-heading text-base font-medium text-ink">
                  {t('checkout.availableSlots')}
                </h3>
                <span className="text-[11px] font-mono text-muted">{apiSlotsTimezone}</span>
              </div>
              {apiSlotsLoading ? (
                <Skeleton className="h-24 w-full rounded-xl" />
              ) : apiSlotsError ? (
                <div
                  role="alert"
                  className="p-3 rounded-lg border border-red/20 bg-red/10 text-red text-xs flex items-center justify-between gap-3"
                >
                  <span>{apiSlotsError}</span>
                  <button
                    type="button"
                    onClick={() => setSlotsTick((t) => t + 1)}
                    className="font-semibold underline shrink-0"
                  >
                    {t('checkout.retry')}
                  </button>
                </div>
              ) : apiSlots.length === 0 ? (
                <p className="text-xs text-muted">
                  {t('checkout.noOpenSlots')}
                </p>
              ) : (
                <>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    {apiSlots.map((slot) => (
                      <label
                        key={slot.id}
                        className={`block p-3 rounded-xl border cursor-pointer text-xs transition-colors ${
                          apiSlotId === slot.id ? 'border-forest bg-mint/15' : 'border-line bg-white'
                        }`}
                      >
                        <input
                          type="radio"
                          name="apiDeliverySlot"
                          value={slot.id}
                          checked={apiSlotId === slot.id}
                          onChange={() => {
                            setApiSlotId(slot.id);
                            setSubmitError(null);
                          }}
                          className="sr-only"
                        />
                        <p className="font-semibold text-ink">{slot.label}</p>
                        <p className="text-[11px] text-muted mt-0.5">
                          {slot.slot_date} • {slot.start_time}–{slot.end_time}
                        </p>
                        <p className="text-[11px] text-forest mt-0.5">
                          {t('checkout.slotsLeft', { count: slot.remaining_capacity })}
                        </p>
                      </label>
                    ))}
                  </div>
                  {!apiSlotId && (
                    <p role="alert" className="text-xs text-red">
                      {t('checkout.selectSlotPrompt')}
                    </p>
                  )}
                </>
              )}
            </div>
          </div>

          <div className="lg:col-span-5 bg-white rounded-card border border-line p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-heading text-lg font-medium text-ink">{t('checkout.serverQuoteSummary')}</h2>
              <button
                type="button"
                onClick={() => setQuoteTick((t) => t + 1)}
                className="text-xs font-semibold text-forest hover:underline"
              >
                {t('checkout.refreshQuote')}
              </button>
            </div>

            {apiQuoteLoading ? (
              <Skeleton className="h-44 w-full rounded-xl" />
            ) : apiQuoteError ? (
              <div role="alert" className="p-3 rounded-lg bg-red/10 border border-red/20 text-red text-xs space-y-2">
                <p>{apiQuoteError}</p>
                <button
                  type="button"
                  onClick={() => setQuoteTick((t) => t + 1)}
                  className="font-semibold underline"
                >
                  {t('checkout.retryQuote')}
                </button>
              </div>
            ) : apiQuote ? (
              <div className="space-y-3 text-xs">
                {apiServiceabilityLoading ? (
                  <div
                    role="status"
                    className="p-3 rounded-lg border border-line bg-mist/40 text-xs text-muted"
                  >
                    {t('checkout.checkingServiceability', { pincode: selectedApiAddr?.pincode ?? '' })}
                  </div>
                ) : apiServiceabilityError ? (
                  <div
                    role="alert"
                    className="p-3 rounded-lg border border-red/20 bg-red/10 text-red text-xs flex items-center justify-between gap-3"
                  >
                    <span>{apiServiceabilityError}</span>
                    <button
                      type="button"
                      onClick={() => setServiceabilityTick((t) => t + 1)}
                      className="font-semibold underline shrink-0"
                    >
                      {t('checkout.retry')}
                    </button>
                  </div>
                ) : apiServiceability ? (
                  <div
                    role={apiServiceability.serviceable ? 'status' : 'alert'}
                    className={`p-3 rounded-lg border text-xs space-y-0.5 ${
                      apiServiceability.serviceable
                        ? 'bg-mint/30 border-forest/20 text-forest'
                        : 'bg-red/10 border-red/20 text-red'
                    }`}
                  >
                    {apiServiceability.serviceable ? (
                      <>
                        <p className="font-semibold">
                          {t('checkout.serviceablePin', { pincode: apiServiceability.pincode })}
                          {[apiServiceability.city, apiServiceability.state]
                            .filter(Boolean)
                            .length > 0
                            ? ` (${[apiServiceability.city, apiServiceability.state]
                                .filter(Boolean)
                                .join(', ')})`
                            : ''}
                        </p>
                        {apiServiceability.min_order_minor != null && (
                          <p className="text-[11px] text-ink/80">
                            {t('checkout.minOrder', {
                              amount: formatCurrency(apiServiceability.min_order_minor / 100),
                            })}
                          </p>
                        )}
                        {apiServiceability.notes && (
                          <p className="text-[11px] text-ink/80">{apiServiceability.notes}</p>
                        )}
                      </>
                    ) : (
                      <p className="font-semibold">
                        {t('checkout.unserviceablePin', { pincode: apiServiceability.pincode })}
                        {apiServiceability.notes ? ` ${apiServiceability.notes}` : ''}
                      </p>
                    )}
                  </div>
                ) : (
                  <div
                    role="status"
                    className="p-3 rounded-lg border border-line bg-mist/40 text-xs text-muted"
                  >
                    {t('checkout.verifyServiceabilityPrompt')}
                  </div>
                )}
                {apiQuote.issues.length > 0 && (
                  <div role="alert" className="p-3 rounded-lg bg-red/10 border border-red/20 text-red space-y-1">
                    {apiQuote.issues.map((issue, idx) => (
                      <p key={idx}>{issue}</p>
                    ))}
                  </div>
                )}
                {isQuoteExpired && (
                  <div role="alert" className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-800">
                    {t('checkout.quoteExpired')}
                  </div>
                )}
                <div className="divide-y divide-line">
                  {apiQuote.items.map((it) => (
                    <div key={it.variant_id} className="py-2 space-y-0.5">
                      <div className="flex justify-between gap-2">
                        <span>{it.name} x {it.quantity}</span>
                        <span className="font-medium tabular-nums">
                          {formatCurrency(it.line_total.amount_minor / 100)}
                        </span>
                      </div>
                      {(it.available === false || it.issue) && (
                        <p className="text-[11px] text-red">
                          {it.issue || t('checkout.itemUnavailable')}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
                <div className="space-y-1.5 pt-2 border-t border-line">
                  <div className="flex justify-between text-muted">
                    <span>{t('checkout.subtotal')}</span>
                    <span className="tabular-nums">{formatCurrency(apiQuote.subtotal.amount_minor / 100)}</span>
                  </div>
                  <div className="flex justify-between text-muted">
                    <span>{t('checkout.discount')}</span>
                    <span className="tabular-nums">-{formatCurrency(apiQuote.discount.amount_minor / 100)}</span>
                  </div>
                  <div className="flex justify-between text-muted">
                    <span>{t('checkout.deliveryFee')}</span>
                    <span className="tabular-nums">{formatCurrency(apiQuote.delivery_fee.amount_minor / 100)}</span>
                  </div>
                  <div className="flex justify-between text-muted">
                    <span>{t('checkout.tax')}</span>
                    <span className="tabular-nums">{formatCurrency(apiQuote.tax.amount_minor / 100)}</span>
                  </div>
                  <div className="flex justify-between text-muted">
                    <span>{t('checkout.walletApplied')}</span>
                    <span className="tabular-nums">-{formatCurrency(apiQuote.wallet_applied.amount_minor / 100)}</span>
                  </div>
                  <div className="flex justify-between text-sm font-semibold text-ink pt-2 border-t border-line">
                    <span>{t('checkout.amountDue')}</span>
                    <span className="tabular-nums">{formatCurrency(apiQuote.amount_due.amount_minor / 100)}</span>
                  </div>
                </div>
                <p className="text-[11px] text-muted">
                  {t('checkout.serverSideNote')}
                </p>
                {apiQuote.slot_snapshot && (
                  <div className="p-2.5 rounded-lg bg-cream border border-line text-[11px] text-ink space-y-0.5">
                    <p className="font-semibold">
                      {t('checkout.selectedSlotLabel', { label: apiQuote.slot_snapshot.label })}
                    </p>
                    <p className="text-muted">
                      {apiQuote.slot_snapshot.slot_date} • {apiQuote.slot_snapshot.start_time}–
                      {apiQuote.slot_snapshot.end_time} ({apiQuote.slot_snapshot.timezone})
                    </p>
                  </div>
                )}
                <p className="text-[11px] text-muted">
                  {t('checkout.quoteIdLabel')} <span className="font-mono">{apiQuote.quote_id}</span>
                </p>
                {isUpiQrConfigured ? (
                  <div className="space-y-3 pt-2 border-t border-line">
                    <p className="text-xs font-semibold text-ink">
                      {t('checkout.paymentMethodLabel')}
                    </p>
                    <div role="radiogroup" aria-label={t('checkout.paymentMethodLabel')} className="space-y-2">
                      <label
                        className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${
                          effectiveApiPaymentMethod === 'cod'
                            ? 'border-forest bg-mint/15'
                            : 'border-line bg-white hover:bg-cream/40'
                        }`}
                      >
                        <input
                          type="radio"
                          name="apiPaymentMethod"
                          value="cod"
                          checked={effectiveApiPaymentMethod === 'cod'}
                          onChange={() => handleSelectApiPaymentMethod('cod')}
                          className="mt-0.5 accent-forest"
                        />
                        <div className="space-y-0.5">
                          <span className="font-semibold text-ink block">
                            {t('checkout.codOptionTitle')}
                          </span>
                          <span className="text-[11px] text-muted block">
                            {t('checkout.codOptionDesc')}
                          </span>
                        </div>
                      </label>

                      <label
                        className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${
                          effectiveApiPaymentMethod === 'upi_qr'
                            ? 'border-forest bg-mint/15'
                            : 'border-line bg-white hover:bg-cream/40'
                        }`}
                      >
                        <input
                          type="radio"
                          name="apiPaymentMethod"
                          value="upi_qr"
                          checked={effectiveApiPaymentMethod === 'upi_qr'}
                          onChange={() => handleSelectApiPaymentMethod('upi_qr')}
                          className="mt-0.5 accent-forest"
                        />
                        <div className="space-y-0.5">
                          <span className="font-semibold text-ink block">
                            {t('checkout.upiQrOptionTitle')}
                          </span>
                          <span className="text-[11px] text-muted block">
                            {t('checkout.upiQrOptionDesc')}
                          </span>
                        </div>
                      </label>
                    </div>

                    {effectiveApiPaymentMethod === 'upi_qr' && paymentConfig.upi_qr_image_url && (
                      <div className="p-3.5 rounded-xl bg-cream/70 border border-line space-y-3">
                        <p className="text-xs font-semibold text-ink">
                          {t('checkout.upiQrPreviewTitle')}
                        </p>
                        <div className="flex flex-col sm:flex-row items-center gap-3">
                          <img
                            src={paymentConfig.upi_qr_image_url}
                            alt={t('checkout.upiQrAlt')}
                            className="w-32 h-32 rounded-lg border border-line bg-white object-contain p-1 shrink-0"
                          />
                          <div className="space-y-1 text-[11px] text-ink min-w-0">
                            <p className="font-semibold">
                              {t('checkout.upiPayableLabel')}{' '}
                              <span className="tabular-nums">
                                {formatCurrency(apiQuote.amount_due.amount_minor / 100)}
                              </span>
                            </p>
                            {paymentConfig.upi_payee_name && (
                              <p className="text-muted">
                                {t('checkout.upiPayeeLabel')}{' '}
                                <span className="text-ink font-medium">{paymentConfig.upi_payee_name}</span>
                              </p>
                            )}
                            {paymentConfig.upi_id && (
                              <p className="text-muted">
                                {t('checkout.upiIdLabel')}{' '}
                                <span className="font-mono text-ink font-medium">{paymentConfig.upi_id}</span>
                              </p>
                            )}
                          </div>
                        </div>
                        <p className="text-[11px] text-muted leading-relaxed">
                          {t('checkout.upiHoldNote', {
                            minutes: paymentConfig.reservation_hold_minutes ?? 15,
                          })}
                        </p>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-[11px] text-muted bg-cream border border-line rounded-lg px-3 py-2">
                    {t('checkout.codOnlyNote')}
                  </p>
                )}
                {submitError && (
                  <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2">
                    {submitError}
                  </p>
                )}
                <Button
                  variant="primary"
                  size="lg"
                  fullWidth
                  disabled={!canPlaceApiOrder}
                  isLoading={submittingOrder}
                  onClick={handlePlaceApiOrder}
                >
                  {effectiveApiPaymentMethod === 'upi_qr'
                    ? t('checkout.placeUpiOrder')
                    : t('checkout.placeCodOrder')}
                </Button>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    );
  }

  const maxWalletDeduction = useWalletBalance
    ? Math.min(currentCustomer.walletBalance, cartTotal)
    : 0;
  const finalPayable = Math.max(0, cartTotal - maxWalletDeduction);

  const hasOutOfStockItems = detailedCart.some(
    (item) => item.product.stockQuantity < item.quantity
  );

  const deliverySlots = [
    {
      id: 'Morning (6 AM - 9 AM)',
      title: t('checkout.morningSlotTitle'),
      time: t('checkout.morningSlotTime'),
      description: t('checkout.morningSlotDesc'),
      icon: Sun,
      tag: t('checkout.morningSlotTag'),
    },
    {
      id: 'Evening (5 PM - 8 PM)',
      title: t('checkout.eveningSlotTitle'),
      time: t('checkout.eveningSlotTime'),
      description: t('checkout.eveningSlotDesc'),
      icon: Moon,
      tag: t('checkout.eveningSlotTag'),
    },
  ];

  const selectedAddress = currentCustomer.addresses.find((a) => a.id === selectedAddressId) || currentCustomer.addresses[0];
  const selectedSlotObj = deliverySlots.find((s) => s.id === selectedDeliverySlot) || deliverySlots[0];

  const onSubmitAddress = (data: AddressFormData) => {
    dispatch({
      type: 'ADD_CUSTOMER_ADDRESS',
      payload: {
        ...data,
        isDefault: false,
      },
    });
    setIsAddingNewAddress(false);
    toast.success(t('checkout.addressAdded'));
  };

  const handlePlaceOrder = () => {
    if (detailedCart.length === 0) {
      toast.error(t('checkout.basketEmptyError'));
      navigate('/shop');
      return;
    }

    if (hasOutOfStockItems) {
      toast.error(t('checkout.stockExceededError'));
      navigate('/cart');
      return;
    }

    let deliveryAddress: Address | undefined;
    if (selectedAddressId !== 'new') {
      deliveryAddress = currentCustomer.addresses.find((a) => a.id === selectedAddressId);
    }
    if (!deliveryAddress) {
      deliveryAddress = currentCustomer.addresses[0];
    }
    if (!deliveryAddress) {
      toast.error(t('checkout.addressRequiredError'));
      setIsAddingNewAddress(true);
      setActiveStep(1);
      return;
    }

    setIsSubmitting(true);

    setTimeout(() => {
      try {
        const orderId = placeOrder(
          deliveryAddress!,
          paymentMethod,
          deliveryAddress?.deliveryNote,
          useWalletBalance
        );
        navigate(`/order-success/${orderId}`);
      } catch (err: any) {
        toast.error(t('checkout.orderErrorTitle'), err?.message || t('checkout.unableCompleteOrder'));
      } finally {
        setIsSubmitting(false);
      }
    }, 600);
  };

  if (detailedCart.length === 0) {
    return (
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-16 text-center space-y-4">
        <div className="w-16 h-16 rounded-full bg-mint text-forest mx-auto flex items-center justify-center">
          <ShoppingBag className="w-8 h-8 stroke-[1.5]" />
        </div>
        <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
          {t('checkout.emptyTitle')}
        </h2>
        <p className="text-sm text-muted max-w-md mx-auto">
          {t('checkout.emptyDesc')}
        </p>
        <div className="pt-2">
          <Link
            to="/shop"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-forest text-white hover:bg-forest-deep text-sm font-semibold transition-all shadow-soft"
          >
            <span>{t('checkout.browseFreshProduce')}</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-[1440px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12 py-6 sm:py-8 space-y-7 pb-28">
      {/* ============================================================ */}
      {/* 1. QUIET BREADCRUMBS & HEADING                               */}
      {/* ============================================================ */}
      <div className="space-y-1">
        <nav className="flex items-center gap-1.5 text-xs text-muted">
          <Link to="/" className="hover:text-forest transition-colors">
            {t('checkout.home')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
          <Link to="/cart" className="hover:text-forest transition-colors">
            {t('checkout.basket')}
          </Link>
          <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
          <span className="font-semibold text-ink">{t('checkout.breadcrumb')}</span>
        </nav>

        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 pt-1">
          <div>
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-forest animate-pulse" />
              <span className="text-[11.5px] font-mono uppercase tracking-wider text-forest font-semibold">
                {t('checkout.eyebrow')}
              </span>
            </div>
            <h1 className="font-heading text-3xl sm:text-4xl font-medium text-ink mt-1 tracking-tight">
              {t('checkout.demoHeading')}
            </h1>
          </div>
          <div className="flex items-center gap-2 text-xs text-muted font-mono bg-white/70 border border-line/70 px-3 py-1.5 rounded-full shadow-2xs">
            <Lock className="w-3.5 h-3.5 text-forest" />
            <span>{t('checkout.encryptedBadge')}</span>
          </div>
        </div>
      </div>

      {/* ============================================================ */}
      {/* 2. TWO-COLUMN LAYOUT: GUIDED 3 STEPS + STICKY SUMMARY         */}
      {/* ============================================================ */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-start">
        {/* Left Column: Guided Three Steps (8 cols) */}
        <div className="lg:col-span-8 space-y-6">
          {/* ============================================================ */}
          {/* STEP 1: DELIVERY ADDRESS                                     */}
          {/* ============================================================ */}
          <section
            className={`rounded-2xl bg-white/90 border transition-all duration-300 p-5 sm:p-7 shadow-xs ${activeStep === 1
              ? 'border-forest/50 ring-2 ring-forest/10 shadow-soft'
              : 'border-line/80'
              }`}
          >
            {/* Step Header */}
            <div className="flex items-center justify-between pb-4 border-b border-line/70">
              <div className="flex items-center gap-3">
                <div
                  className={`w-7 h-7 rounded-full flex items-center justify-center font-bold text-xs transition-colors ${activeStep > 1 && selectedAddress
                    ? 'bg-forest text-white'
                    : activeStep === 1
                      ? 'bg-forest text-white'
                      : 'bg-cream text-muted border border-line'
                    }`}
                >
                  {activeStep > 1 && selectedAddress ? (
                    <Check className="w-4 h-4 stroke-[2.5]" />
                  ) : (
                    '1'
                  )}
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="font-heading text-lg sm:text-xl font-medium text-ink">
                      {t('checkout.step1Title')}
                    </h2>
                    <span className="text-[11px] font-mono text-muted uppercase">{t('checkout.step1Of3')}</span>
                  </div>
                  {activeStep !== 1 && selectedAddress && (
                    <p className="text-xs text-muted mt-0.5 font-sans">
                      {selectedAddress.name} • {selectedAddress.line}, {selectedAddress.locality},{' '}
                      {selectedAddress.city} ({selectedAddress.mobile})
                    </p>
                  )}
                </div>
              </div>

              {/* Action: Change or Add */}
              {activeStep !== 1 ? (
                <button
                  type="button"
                  onClick={() => setActiveStep(1)}
                  className="text-xs font-semibold text-forest hover:text-forest-deep flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-mint/60 transition-colors cursor-pointer"
                >
                  <Edit2 className="w-3.5 h-3.5" />
                  <span>{t('checkout.change')}</span>
                </button>
              ) : (
                !isAddingNewAddress &&
                currentCustomer.addresses.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setIsAddingNewAddress(true)}
                    className="text-xs font-semibold text-forest hover:underline flex items-center gap-1.5 px-2 py-1 rounded-md transition-colors cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>{t('checkout.addNewAddress')}</span>
                  </button>
                )
              )}
            </div>

            {/* Step Content: Expanded when activeStep === 1 */}
            <AnimatePresence>
              {activeStep === 1 && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.25 }}
                  className="pt-5 space-y-4"
                >
                  {/* Saved Address Cards */}
                  {!isAddingNewAddress && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                      {currentCustomer.addresses.map((addr) => {
                        const isSelected = selectedAddressId === addr.id;
                        return (
                          <div
                            key={addr.id}
                            onClick={() => setSelectedAddressId(addr.id)}
                            className={`p-4 rounded-xl border text-xs cursor-pointer transition-all duration-200 select-none ${isSelected
                              ? 'border-forest bg-mint/35 ring-2 ring-forest/20 shadow-xs'
                              : 'border-line/80 hover:border-forest/40 hover:bg-cream/40'
                              }`}
                          >
                            <div className="flex items-start justify-between">
                              <div className="flex items-center gap-2">
                                <span className="font-semibold text-ink text-sm">
                                  {addr.name}
                                </span>
                                {addr.isDefault && (
                                  <span className="text-[10px] font-mono uppercase bg-white border border-line px-1.5 py-0.2 rounded text-muted">
                                    {t('checkout.defaultBadge')}
                                  </span>
                                )}
                              </div>
                              <div
                                className={`w-4 h-4 rounded-full border flex items-center justify-center ${isSelected
                                  ? 'border-forest bg-forest text-white'
                                  : 'border-line bg-white'
                                  }`}
                              >
                                {isSelected && <Check className="w-3 h-3 stroke-[2.5]" />}
                              </div>
                            </div>
                            <p className="text-muted mt-2 leading-relaxed">
                              {addr.line}, {addr.locality}
                            </p>
                            <p className="text-muted font-medium">
                              {addr.city} – {addr.pinCode}
                            </p>
                            <div className="mt-2 pt-2 border-t border-line/60 flex items-center justify-between text-[11px] text-muted font-mono">
                              <span>{t('checkout.mobilePrefix', { mobile: addr.mobile })}</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Add New Address Form */}
                  {isAddingNewAddress && (
                    <form
                      onSubmit={handleSubmit(onSubmitAddress)}
                      className="space-y-4 p-4 rounded-xl bg-cream/40 border border-line/80"
                    >
                      <div className="flex items-center justify-between pb-2 border-b border-line/60">
                        <span className="text-xs font-semibold text-ink font-mono uppercase">
                          {t('checkout.newAddressHeading')}
                        </span>
                        {currentCustomer.addresses.length > 0 && (
                          <button
                            type="button"
                            onClick={() => setIsAddingNewAddress(false)}
                            className="text-xs text-muted hover:text-ink underline"
                          >
                            {t('checkout.cancel')}
                          </button>
                        )}
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <Input
                          label={t('checkout.recipientName')}
                          placeholder={t('checkoutPlaceholders.recipientName')}
                          error={errors.name?.message}
                          {...register('name')}
                        />
                        <Input
                          label={t('checkout.recipientMobile')}
                          placeholder={t('checkoutPlaceholders.recipientMobile')}
                          error={errors.mobile?.message}
                          {...register('mobile')}
                        />
                      </div>

                      <Input
                        label={t('checkout.flatLine')}
                        placeholder={t('checkoutPlaceholders.flatLine')}
                        error={errors.line?.message}
                        {...register('line')}
                      />

                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                        <Input
                          label={t('checkout.areaLocality')}
                          placeholder={t('checkoutPlaceholders.areaLocality')}
                          error={errors.locality?.message}
                          {...register('locality')}
                        />
                        <Input
                          label={t('checkout.city')}
                          placeholder={t('checkoutPlaceholders.city')}
                          error={errors.city?.message}
                          {...register('city')}
                        />
                        <Input
                          label={t('checkout.pinCode')}
                          placeholder={t('checkoutPlaceholders.pinCode')}
                          error={errors.pinCode?.message}
                          {...register('pinCode')}
                        />
                      </div>

                      <Input
                        label={t('checkout.deliveryNote')}
                        placeholder={t('checkoutPlaceholders.deliveryNote')}
                        {...register('deliveryNote')}
                      />

                      <div className="flex gap-3 pt-2">
                        <Button type="submit" variant="primary" size="sm">
                          {t('checkout.saveSelectAddress')}
                        </Button>
                      </div>
                    </form>
                  )}

                  {/* Continue Button to Step 2 */}
                  <div className="pt-2 flex justify-end">
                    <button
                      type="button"
                      onClick={() => setActiveStep(2)}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-forest text-white hover:bg-forest-deep text-xs sm:text-sm font-semibold transition-all shadow-xs cursor-pointer"
                    >
                      <span>{t('checkout.continueToSlot')}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </section>

          {/* ============================================================ */}
          {/* STEP 2: DELIVERY SLOT                                        */}
          {/* ============================================================ */}
          <section
            className={`rounded-2xl bg-white/90 border transition-all duration-300 p-5 sm:p-7 shadow-xs ${activeStep === 2
              ? 'border-forest/50 ring-2 ring-forest/10 shadow-soft'
              : 'border-line/80'
              }`}
          >
            {/* Step Header */}
            <div className="flex items-center justify-between pb-4 border-b border-line/70">
              <div className="flex items-center gap-3">
                <div
                  className={`w-7 h-7 rounded-full flex items-center justify-center font-bold text-xs transition-colors ${activeStep > 2
                    ? 'bg-forest text-white'
                    : activeStep === 2
                      ? 'bg-forest text-white'
                      : 'bg-cream text-muted border border-line'
                    }`}
                >
                  {activeStep > 2 ? <Check className="w-4 h-4 stroke-[2.5]" /> : '2'}
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="font-heading text-lg sm:text-xl font-medium text-ink">
                      {t('checkout.step2Title')}
                    </h2>
                    <span className="text-[11px] font-mono text-muted uppercase">{t('checkout.step2Of3')}</span>
                  </div>
                  {activeStep !== 2 && (
                    <p className="text-xs text-muted mt-0.5 font-sans">
                      {selectedSlotObj.title} ({selectedSlotObj.time})
                    </p>
                  )}
                </div>
              </div>

              {activeStep !== 2 && activeStep > 2 && (
                <button
                  type="button"
                  onClick={() => setActiveStep(2)}
                  className="text-xs font-semibold text-forest hover:text-forest-deep flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-mint/60 transition-colors cursor-pointer"
                >
                  <Edit2 className="w-3.5 h-3.5" />
                  <span>{t('checkout.change')}</span>
                </button>
              )}
            </div>

            {/* Step Content: Expanded when activeStep === 2 */}
            <AnimatePresence>
              {activeStep === 2 && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.25 }}
                  className="pt-5 space-y-4"
                >
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {deliverySlots.map((slot) => {
                      const isSelected = selectedDeliverySlot === slot.id;
                      const SlotIcon = slot.icon;

                      return (
                        <div
                          key={slot.id}
                          onClick={() => setDeliverySlot(slot.id)}
                          className={`p-4 sm:p-5 rounded-xl border text-xs cursor-pointer transition-all duration-200 select-none flex flex-col justify-between ${isSelected
                            ? 'border-forest bg-mint/35 ring-2 ring-forest/20 shadow-xs'
                            : 'border-line/80 hover:border-forest/40 hover:bg-cream/40'
                            }`}
                        >
                          <div>
                            <div className="flex items-center justify-between mb-2">
                              <span
                                className={`inline-flex items-center gap-1.5 text-[11px] font-semibold font-mono uppercase px-2.5 py-0.5 rounded-full ${isSelected
                                  ? 'bg-forest text-white'
                                  : 'bg-cream text-muted border border-line'
                                  }`}
                              >
                                <SlotIcon className="w-3 h-3" />
                                {slot.title}
                              </span>

                              <div
                                className={`w-4 h-4 rounded-full border flex items-center justify-center ${isSelected
                                  ? 'border-forest bg-forest text-white'
                                  : 'border-line bg-white'
                                  }`}
                              >
                                {isSelected && <Check className="w-3 h-3 stroke-[2.5]" />}
                              </div>
                            </div>

                            <div className="font-heading text-lg font-medium text-ink mt-2">
                              {slot.time}
                            </div>

                            <p className="text-muted mt-1 leading-relaxed">{slot.description}</p>
                          </div>

                          <div className="mt-4 pt-3 border-t border-line/60 flex items-center justify-between text-[11px] font-mono text-leaf font-medium">
                            <span>{slot.tag}</span>
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {/* Continue Button to Step 3 */}
                  <div className="pt-2 flex justify-between items-center">
                    <button
                      type="button"
                      onClick={() => setActiveStep(1)}
                      className="text-xs text-muted hover:text-ink font-semibold"
                    >
                      {t('checkout.backToAddress')}
                    </button>
                    <button
                      type="button"
                      onClick={() => setActiveStep(3)}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-forest text-white hover:bg-forest-deep text-xs sm:text-sm font-semibold transition-all shadow-xs cursor-pointer"
                    >
                      <span>{t('checkout.continueToPayment')}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </section>

          {/* ============================================================ */}
          {/* STEP 3: PAYMENT METHOD                                       */}
          {/* ============================================================ */}
          <section
            className={`rounded-2xl bg-white/90 border transition-all duration-300 p-5 sm:p-7 shadow-xs ${activeStep === 3
              ? 'border-forest/50 ring-2 ring-forest/10 shadow-soft'
              : 'border-line/80'
              }`}
          >
            {/* Step Header */}
            <div className="flex items-center justify-between pb-4 border-b border-line/70">
              <div className="flex items-center gap-3">
                <div
                  className={`w-7 h-7 rounded-full flex items-center justify-center font-bold text-xs transition-colors ${activeStep === 3
                    ? 'bg-forest text-white'
                    : 'bg-cream text-muted border border-line'
                    }`}
                >
                  3
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="font-heading text-lg sm:text-xl font-medium text-ink">
                      {t('checkout.step3Title')}
                    </h2>
                    <span className="text-[11px] font-mono text-muted uppercase">{t('checkout.step3Of3')}</span>
                  </div>
                  {activeStep !== 3 && (
                    <p className="text-xs text-muted mt-0.5 font-sans">
                      {paymentMethod === 'upi'
                        ? t('checkout.upiShort')
                        : paymentMethod === 'card_netbanking'
                          ? t('checkout.cardShort')
                          : t('checkout.codShort')}
                    </p>
                  )}
                </div>
              </div>

              {activeStep !== 3 && (
                <button
                  type="button"
                  onClick={() => setActiveStep(3)}
                  className="text-xs font-semibold text-forest hover:text-forest-deep flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-mint/60 transition-colors cursor-pointer"
                >
                  <Edit2 className="w-3.5 h-3.5" />
                  <span>{t('checkout.choose')}</span>
                </button>
              )}
            </div>

            {/* Step Content: Expanded when activeStep === 3 */}
            <AnimatePresence>
              {activeStep === 3 && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.25 }}
                  className="pt-5 space-y-4"
                >
                  {/* Optional Annapurna Wallet Deduction Toggle */}
                  {currentCustomer.walletBalance > 0 && (
                    <div className="p-4 rounded-xl bg-gradient-to-r from-cream via-sand/30 to-cream border border-line flex items-center justify-between text-xs">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-mint text-forest flex items-center justify-center shrink-0">
                          <Wallet className="w-5 h-5 stroke-[1.75]" />
                        </div>
                        <div>
                          <span className="font-semibold text-ink text-sm block">
                            {t('checkout.applyWallet', { balance: formatCurrency(currentCustomer.walletBalance) })}
                          </span>
                          <p className="text-muted text-[11.5px]">
                            {useWalletBalance
                              ? t('checkout.deductingWallet', { amount: formatCurrency(maxWalletDeduction) })
                              : t('checkout.tapWallet')}
                          </p>
                        </div>
                      </div>
                      <input
                        type="checkbox"
                        checked={useWalletBalance}
                        onChange={(e) => setUseWalletBalance(e.target.checked)}
                        className="w-5 h-5 rounded text-forest accent-forest cursor-pointer"
                        aria-label={t('checkout.useWalletAria')}
                      />
                    </div>
                  )}

                  {/* Payment Choices Rows */}
                  <div className="space-y-3">
                    {/* 1. UPI */}
                    <div
                      onClick={() => setPaymentMethod('upi')}
                      className={`p-4 rounded-xl border text-xs cursor-pointer transition-all duration-200 ${paymentMethod === 'upi'
                        ? 'border-forest bg-mint/35 ring-2 ring-forest/20 shadow-xs'
                        : 'border-line/80 hover:border-forest/40 hover:bg-cream/40'
                        }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-9 h-9 rounded-lg bg-white border border-line/70 flex items-center justify-center text-forest">
                            <Smartphone className="w-5 h-5 stroke-[1.75]" />
                          </div>
                          <div>
                            <span className="font-semibold text-ink text-sm block">
                              {t('checkout.upiTitle')}
                            </span>
                            <span className="text-[11.5px] text-muted">
                              {t('checkout.upiSubtitle')}
                            </span>
                          </div>
                        </div>

                        <div
                          className={`w-4 h-4 rounded-full border flex items-center justify-center ${paymentMethod === 'upi'
                            ? 'border-forest bg-forest text-white'
                            : 'border-line bg-white'
                            }`}
                        >
                          {paymentMethod === 'upi' && <Check className="w-3 h-3 stroke-[2.5]" />}
                        </div>
                      </div>

                      {/* Smooth Expanded UPI input */}
                      {paymentMethod === 'upi' && (
                        <div className="mt-4 pt-3 border-t border-line/60 space-y-2">
                          <label className="block text-[11px] font-mono uppercase tracking-wider text-muted font-semibold">
                            {t('checkout.enterUpiId')}
                          </label>
                          <input
                            type="text"
                            value={upiIdInput}
                            onChange={(e) => setUpiIdInput(e.target.value)}
                            placeholder={t('checkoutPlaceholders.upiId')}
                            className="w-full bg-white border border-line rounded-lg px-3.5 py-2 text-xs font-mono text-ink placeholder:text-muted focus:outline-none focus:border-forest focus:ring-2 focus:ring-forest/20"
                          />
                          <p className="text-[11px] text-muted">
                            {t('checkout.upiHint')}
                          </p>
                        </div>
                      )}
                    </div>

                    {/* 2. Card / NetBanking */}
                    <div
                      onClick={() => setPaymentMethod('card_netbanking')}
                      className={`p-4 rounded-xl border text-xs cursor-pointer transition-all duration-200 ${paymentMethod === 'card_netbanking'
                        ? 'border-forest bg-mint/35 ring-2 ring-forest/20 shadow-xs'
                        : 'border-line/80 hover:border-forest/40 hover:bg-cream/40'
                        }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-9 h-9 rounded-lg bg-white border border-line/70 flex items-center justify-center text-forest">
                            <CreditCard className="w-5 h-5 stroke-[1.75]" />
                          </div>
                          <div>
                            <span className="font-semibold text-ink text-sm block">
                              {t('checkout.cardTitle')}
                            </span>
                            <span className="text-[11.5px] text-muted">
                              {t('checkout.cardSubtitle')}
                            </span>
                          </div>
                        </div>

                        <div
                          className={`w-4 h-4 rounded-full border flex items-center justify-center ${paymentMethod === 'card_netbanking'
                            ? 'border-forest bg-forest text-white'
                            : 'border-line bg-white'
                            }`}
                        >
                          {paymentMethod === 'card_netbanking' && (
                            <Check className="w-3 h-3 stroke-[2.5]" />
                          )}
                        </div>
                      </div>

                      {/* Smooth Expanded Card Form */}
                      {paymentMethod === 'card_netbanking' && (
                        <div className="mt-4 pt-3 border-t border-line/60 space-y-3">
                          <div>
                            <label className="block text-[11px] font-mono uppercase tracking-wider text-muted font-semibold mb-1">
                              {t('checkout.cardNumber')}
                            </label>
                            <input
                              type="text"
                              value={cardNumberInput}
                              onChange={(e) => setCardNumberInput(e.target.value)}
                              placeholder={t('checkout.cardNumberPlaceholder')}
                              className="w-full bg-white border border-line rounded-lg px-3.5 py-2 text-xs font-mono text-ink focus:outline-none focus:border-forest"
                            />
                          </div>
                          <div className="grid grid-cols-2 gap-3">
                            <div>
                              <label className="block text-[11px] font-mono uppercase tracking-wider text-muted font-semibold mb-1">
                                {t('checkout.expiryDate')}
                              </label>
                              <input
                                type="text"
                                value={cardExpiryInput}
                                onChange={(e) => setCardExpiryInput(e.target.value)}
                                placeholder={t('checkoutPlaceholders.expiry')}
                                className="w-full bg-white border border-line rounded-lg px-3.5 py-2 text-xs font-mono text-ink focus:outline-none focus:border-forest"
                              />
                            </div>
                            <div>
                              <label className="block text-[11px] font-mono uppercase tracking-wider text-muted font-semibold mb-1">
                                {t('checkout.cvv')}
                              </label>
                              <input
                                type="password"
                                value={cardCvvInput}
                                onChange={(e) => setCardCvvInput(e.target.value)}
                                placeholder="•••"
                                maxLength={4}
                                className="w-full bg-white border border-line rounded-lg px-3.5 py-2 text-xs font-mono text-ink focus:outline-none focus:border-forest"
                              />
                            </div>
                          </div>
                          <p className="text-[11px] text-muted">
                            {t('checkout.demoSandboxNote')}
                          </p>
                        </div>
                      )}
                    </div>

                    {/* 3. Cash on Delivery */}
                    <div
                      onClick={() => setPaymentMethod('cod')}
                      className={`p-4 rounded-xl border text-xs cursor-pointer transition-all duration-200 ${paymentMethod === 'cod'
                        ? 'border-forest bg-mint/35 ring-2 ring-forest/20 shadow-xs'
                        : 'border-line/80 hover:border-forest/40 hover:bg-cream/40'
                        }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-9 h-9 rounded-lg bg-white border border-line/70 flex items-center justify-center text-forest">
                            <Banknote className="w-5 h-5 stroke-[1.75]" />
                          </div>
                          <div>
                            <span className="font-semibold text-ink text-sm block">
                              {t('checkout.codTitle')}
                            </span>
                            <span className="text-[11.5px] text-muted">
                              {t('checkout.codSubtitle')}
                            </span>
                          </div>
                        </div>

                        <div
                          className={`w-4 h-4 rounded-full border flex items-center justify-center ${paymentMethod === 'cod'
                            ? 'border-forest bg-forest text-white'
                            : 'border-line bg-white'
                            }`}
                        >
                          {paymentMethod === 'cod' && <Check className="w-3 h-3 stroke-[2.5]" />}
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="pt-2 flex justify-start">
                    <button
                      type="button"
                      onClick={() => setActiveStep(2)}
                      className="text-xs text-muted hover:text-ink font-semibold"
                    >
                      {t('checkout.backToSlot')}
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </section>
        </div>

        {/* Right Column: Sticky Order Summary (4 cols) */}
        <div className="lg:col-span-4 sticky top-24 space-y-4">
          <div className="rounded-2xl bg-white/95 border border-line/80 shadow-soft p-5 sm:p-6 space-y-5">
            <div className="flex items-center justify-between pb-3 border-b border-line/70">
              <h3 className="font-heading text-lg font-medium text-ink">
                {t('checkout.harvestBasket')}
              </h3>
              <span className="text-xs font-mono text-muted">
                {t('checkout.itemsCount', { count: detailedCart.reduce((sum, item) => sum + item.quantity, 0) })}
              </span>
            </div>

            {/* Item Mini List */}
            <div className="space-y-3 max-h-56 overflow-y-auto pr-1 divide-y divide-line/60">
              {detailedCart.map((item) => (
                <div
                  key={item.productId}
                  className="pt-2.5 first:pt-0 flex items-center justify-between text-xs"
                >
                  <div className="min-w-0 pr-3">
                    <p className="font-medium text-ink truncate text-[13px]">{item.product.name}</p>
                    <p className="text-[11px] text-muted font-mono">
                      {item.quantity} × {formatCurrency(item.product.price)} / {item.product.unitLabel}
                    </p>
                  </div>
                  <span className="font-semibold text-ink tabular-nums shrink-0 text-sm">
                    {formatCurrency(item.product.price * item.quantity)}
                  </span>
                </div>
              ))}
            </div>

            {/* Price Calculations */}
            <div className="space-y-2.5 text-xs pt-3.5 border-t border-line/70">
              <div className="flex justify-between text-muted">
                <span>{t('checkout.itemsSubtotal')}</span>
                <span className="font-semibold text-ink tabular-nums">
                  {formatCurrency(cartSubtotal)}
                </span>
              </div>

              <div className="flex justify-between text-muted">
                <span className="flex items-center gap-1.5">
                  <span>{t('checkout.sunriseDelivery')}</span>
                  {cartSubtotal >= pricingConfig.freeDeliveryThreshold && (
                    <span className="text-[10px] font-mono text-leaf bg-mint px-1.5 py-0.2 rounded font-semibold">
                      {t('checkout.thresholdReached')}
                    </span>
                  )}
                </span>
                <span>
                  {cartDeliveryFee === 0 ? (
                    <span className="text-forest font-bold tracking-wider">{t('checkout.free')}</span>
                  ) : (
                    formatCurrency(cartDeliveryFee)
                  )}
                </span>
              </div>

              {cartDiscount > 0 && (
                <div className="flex justify-between text-forest font-medium">
                  <span>{t('checkout.couponDiscount')}</span>
                  <span>-{formatCurrency(cartDiscount)}</span>
                </div>
              )}

              {maxWalletDeduction > 0 && (
                <div className="flex justify-between text-forest font-medium">
                  <span>{t('checkout.walletCreditsApplied')}</span>
                  <span>-{formatCurrency(maxWalletDeduction)}</span>
                </div>
              )}

              <div className="pt-3.5 border-t border-line/80 flex justify-between items-baseline">
                <div>
                  <span className="font-heading text-base font-medium text-ink block">
                    {t('checkout.totalPayable')}
                  </span>
                  <span className="text-[11px] text-muted font-mono">
                    {t('checkout.taxesNote')}
                  </span>
                </div>
                <span className="font-heading text-2xl font-semibold text-ink tabular-nums">
                  {formatCurrency(finalPayable)}
                </span>
              </div>
            </div>

            {/* Place Order CTA Button */}
            <div className="pt-2 space-y-2">
              <Button
                variant="primary"
                size="lg"
                fullWidth
                onClick={handlePlaceOrder}
                isLoading={isSubmitting}
                className="py-3.5 text-sm font-bold shadow-soft"
              >
                {t('checkout.placeOrderCta', { amount: formatCurrency(finalPayable) })}
              </Button>

              <p className="text-[11px] text-muted text-center leading-normal">
                {t('checkout.demoNoCharge')}
              </p>
            </div>
          </div>

          {/* Guarantee / Trust Cue */}
          <div className="p-4 rounded-xl bg-cream/60 border border-line/70 flex items-center gap-3 text-xs text-muted">
            <ShieldCheck className="w-5 h-5 text-forest shrink-0" />
            <p className="leading-snug">
              {t('checkout.trustGuarantee')}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CheckoutPage;
