import React, { useState, useRef, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { isHindiEnabled, setStorefrontLanguage } from '../../i18n';
import { authApi, type AuthCustomer } from '../../lib/api/auth';
import { catalogueApi } from '../../lib/api/catalogue';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi, subscribeCartUpdated } from '../../lib/api/orders';
import {
  serviceabilityApi,
  formatServiceabilityError,
  type ServiceabilityCheckResponse,
} from '../../lib/api/serviceability';
import {
  notificationsApi,
  type CustomerNotificationItem,
} from '../../lib/api/notifications';
import type { CatalogueCategory, CatalogueProduct } from '../../lib/api/types';
import { useAppStore } from '../../store/AppStoreContext';
import { CartDrawer } from './CartDrawer';
import { formatCurrency } from '../../lib/utils';
import {
  Bell,
  Search,
  ShoppingBag,
  Wallet,
  User,
  MapPin,
  ChevronDown,
  Menu,
  X,
  LogOut,
} from 'lucide-react';
import { Modal } from '../ui/Modal';
import { Input } from '../ui/Input';
import { Button } from '../ui/Button';
import { pricingConfig } from '../../config/pricing';
import { Marquee } from '../ui/Marquee';

export const StoreHeader: React.FC = () => {
  const { t, i18n: activeI18n } = useTranslation();
  const hindiEnabled = isHindiEnabled();
  const activeLang = activeI18n.language === 'hi' ? 'hi' : 'en';
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const location = useLocation();
  const {
    cartCount: demoCartCount,
    cartTotal: demoCartTotal,
    currentCustomer: demoCustomer,
    products: demoProducts,
  } = useAppStore();

  const [apiCartCount, setApiCartCount] = useState(0);
  const [apiCartTotal, setApiCartTotal] = useState(0);
  const [apiCustomer, setApiCustomer] = useState<AuthCustomer | null>(null);
  const [apiCategories, setApiCategories] = useState<CatalogueCategory[]>([]);
  const [apiSearchResults, setApiSearchResults] = useState<CatalogueProduct[]>([]);

  const [isCartOpen, setIsCartOpen] = useState(false);
  const [isSearchExpanded, setIsSearchExpanded] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [isAccountOpen, setIsAccountOpen] = useState(false);
  const [isNotifOpen, setIsNotifOpen] = useState(false);
  const [apiNotifications, setApiNotifications] = useState<CustomerNotificationItem[]>([]);
  const [apiUnreadCount, setApiUnreadCount] = useState(0);
  const [notifNextCursor, setNotifNextCursor] = useState<string | null>(null);
  const [notifLoadingMore, setNotifLoadingMore] = useState(false);
  const [isPincodeModalOpen, setIsPincodeModalOpen] = useState(false);
  const [selectedPincodeLabel, setSelectedPincodeLabel] = useState<string | null>(
    demoMode ? '122002 (Gurugram)' : null
  );
  const currentPincode = selectedPincodeLabel ?? t('header.pincode.checkPrompt');
  const [inputPincode, setInputPincode] = useState('');
  const [checkingPincode, setCheckingPincode] = useState(false);
  const [pincodeError, setPincodeError] = useState<string | null>(null);
  const [pincodeResult, setPincodeResult] = useState<ServiceabilityCheckResponse | null>(null);
  const [pincodeCanRetry, setPincodeCanRetry] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const searchRef = useRef<HTMLDivElement>(null);
  const accountRef = useRef<HTMLDivElement>(null);
  const notifRef = useRef<HTMLDivElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    const applyCart = (items: Array<{ quantity: number; display_price?: { amount_minor: number } | null }>) => {
      if (cancelled) return;
      setApiCartCount(items.reduce((sum, i) => sum + i.quantity, 0));
      setApiCartTotal(
        items.reduce(
          (sum, i) => sum + ((i.display_price?.amount_minor ?? 0) / 100) * i.quantity,
          0
        )
      );
    };
    const unsubscribeCart = subscribeCartUpdated(({ cart }) => {
      if (cart) {
        applyCart(cart.items);
        return;
      }
      ordersApi
        .getCart()
        .then((res) => applyCart(res.items))
        .catch(() => {
          if (!cancelled) {
            setApiCartCount(0);
            setApiCartTotal(0);
          }
        });
    });
    catalogueApi
      .getCategories()
      .then((res) => {
        if (!cancelled) setApiCategories(res.items);
      })
      .catch(() => {});
    ordersApi
      .getCart()
      .then((res) => applyCart(res.items))
      .catch(() => {
        if (!cancelled) {
          setApiCartCount(0);
          setApiCartTotal(0);
        }
      });
    authApi
      .getMe()
      .then((me) => {
        if (cancelled) return;
        setApiCustomer(me);
        notificationsApi
          .list({ limit: 10 })
          .then((res) => {
            if (!cancelled) {
              setApiNotifications(res.items);
              setApiUnreadCount(res.unread_count);
              setNotifNextCursor(res.next_cursor ?? null);
            }
          })
          .catch(() => {
            if (!cancelled) {
              setApiNotifications([]);
              setApiUnreadCount(0);
              setNotifNextCursor(null);
            }
          });
      })
      .catch(() => {
        if (!cancelled) {
          setApiCustomer(null);
          setApiNotifications([]);
          setApiUnreadCount(0);
          setNotifNextCursor(null);
        }
      });
    return () => {
      cancelled = true;
      unsubscribeCart();
    };
  }, [demoMode, location.pathname]);

  useEffect(() => {
    if (demoMode || !isSearchExpanded) return;
    const q = searchQuery.trim();
    if (!q) {
      setApiSearchResults([]);
      return;
    }
    let cancelled = false;
    const timer = setTimeout(() => {
      catalogueApi
        .getProducts({ q, limit: 5 })
        .then((res) => {
          if (!cancelled) setApiSearchResults(res.items);
        })
        .catch(() => {
          if (!cancelled) setApiSearchResults([]);
        });
    }, 200);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [demoMode, isSearchExpanded, searchQuery]);

  const cartCount = demoMode ? demoCartCount : apiCartCount;
  const cartTotal = demoMode ? demoCartTotal : apiCartTotal;

  // Close search and account popovers when clicking outside
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) {
        setIsSearchExpanded(false);
      }
      if (accountRef.current && !accountRef.current.contains(e.target as Node)) {
        setIsAccountOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Focus search input when expanded
  useEffect(() => {
    if (isSearchExpanded && searchInputRef.current) {
      searchInputRef.current.focus();
    }
  }, [isSearchExpanded]);

  // Close mobile drawer and cart drawer on route change
  useEffect(() => {
    setMobileMenuOpen(false);
    setIsCartOpen(false);
  }, [location.pathname]);

  const searchSuggestions: Array<{ id: string; name: string; price?: number }> = demoMode
    ? searchQuery.trim()
      ? demoProducts
          .filter(
            (p) =>
              p.isActive &&
              p.name.toLowerCase().includes(searchQuery.toLowerCase())
          )
          .slice(0, 5)
          .map((p) => ({ id: p.id, name: p.name, price: p.price }))
      : []
    : apiSearchResults.map((p) => ({
        id: p.id,
        name: p.name,
        price:
          p.variants.length === 1
            ? p.variants[0].price.amount_minor / 100
            : undefined,
      }));

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      setIsSearchExpanded(false);
      navigate(`/shop?q=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  const runPincodeCheck = async (rawPin: string) => {
    const trimmed = rawPin.trim();
    if (!/^\d{6}$/.test(trimmed)) {
      setPincodeResult(null);
      setPincodeCanRetry(false);
      setPincodeError(t('header.pincode.invalidPin'));
      return;
    }

    if (demoMode) {
      setSelectedPincodeLabel(t('header.pincode.demoHub', { pin: trimmed }));
      setIsPincodeModalOpen(false);
      return;
    }

    setCheckingPincode(true);
    setPincodeError(null);
    setPincodeCanRetry(false);
    try {
      const res = await serviceabilityApi.check(trimmed);
      setPincodeResult(res);
      if (res.serviceable) {
        const locationLabel = [res.city, res.state].filter(Boolean).join(', ');
        setSelectedPincodeLabel(locationLabel ? `${res.pincode} (${locationLabel})` : res.pincode);
      } else {
        setPincodeError(
          `${t('header.pincode.unavailable', { pin: res.pincode })}${res.notes ? ` ${res.notes}` : ''}`
        );
      }
    } catch (err) {
      setPincodeResult(null);
      setPincodeError(
        formatServiceabilityError(err, t('header.pincode.checkFailed'))
      );
      setPincodeCanRetry(true);
    } finally {
      setCheckingPincode(false);
    }
  };

  const handlePincodeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await runPincodeCheck(inputPincode);
  };

  // Nav links per specification: Shop, categories (from API in API mode when available), Offers
  const navLinks = demoMode
    ? [
        { label: t('header.nav.shopAll'), to: '/shop' },
        { label: t('header.nav.fruits'), to: '/category/fruits' },
        { label: t('header.nav.vegetables'), to: '/category/vegetables' },
        { label: t('header.nav.organics'), to: '/category/organics' },
        { label: t('header.nav.exotics'), to: '/category/exotics' },
        { label: t('header.nav.juices'), to: '/category/juices-beverages' },
        { label: t('header.nav.offers'), to: '/shop?onOffer=true' },
        { label: t('header.nav.ourProcess'), to: '/#our-process' },
        { label: t('header.nav.newsReports'), to: '/#news-reports' },
      ]
    : [
        { label: t('header.nav.shopAll'), to: '/shop' },
        ...apiCategories.slice(0, 4).map((cat) => ({
          label: cat.name,
          to: `/category/${encodeURIComponent(cat.slug)}`,
        })),
        { label: t('header.nav.ourProcess'), to: '/#our-process' },
        { label: t('header.nav.newsReports'), to: '/#news-reports' },
      ];

  return (
    <>
      <header className="sticky top-0 z-40 bg-white border-b border-line">
        {/* 1. SLIM 36PX ANNOUNCEMENT MARQUEE */}
        <div className="bg-forest-deep text-white text-[12px] h-9 flex items-center overflow-hidden">
          <Marquee speed="slow" pauseOnHover={true} gap="gap-12" fadeEdges={false}>
            <span className="flex items-center gap-12 font-medium tracking-wide">
              {demoMode ? (
                <>
                  <span>{t('header.marquee.freeDelivery', { amount: pricingConfig.freeDeliveryThreshold })}</span>
                  <span className="text-white/30">•</span>
                </>
              ) : (
                <>
                  <span>{t('header.marquee.deliveryAtCheckout')}</span>
                  <span className="text-white/30">•</span>
                </>
              )}
              <span>{t('header.marquee.servingHealth')}</span>
              <span className="text-white/30">•</span>
              <span>{t('header.marquee.principles')}</span>
              {demoMode && (
                <>
                  <span className="text-white/30">•</span>
                  <span>{t('header.marquee.referEarn', { amount: pricingConfig.referralRewardAmount })}</span>
                  <span className="text-white/30">•</span>
                  <span>{t('header.marquee.promoCode')}</span>
                </>
              )}
              <span className="text-white/30">•</span>
            </span>
          </Marquee>
        </div>

        {/* 2. MAIN NAVBAR */}
        <div className="max-w-[1280px] mx-auto px-3 sm:px-6">
          <div className="flex items-center justify-between h-18 sm:h-22 gap-1.5 sm:gap-2">
            {/* Left: Mobile Menu Button & Brand Logo */}
            <div className="flex items-center gap-1.5 sm:gap-4 shrink-0">
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="lg:hidden p-1.5 sm:p-2 text-ink hover:text-forest"
                aria-label={t('header.nav.toggleNavigation')}
              >
                {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>

              <Link to="/" className="flex items-center shrink-0">
                <img
                  src="/brand/logo-full.png"
                  alt="Annapurna Farm Fresh & Organics"
                  className="h-11 sm:h-16 w-auto object-contain"
                />
              </Link>
            </div>

            {/* Center: Clean Nav Links with subtle underline on hover */}
            <nav className="hidden lg:flex items-center lg:gap-3.5 xl:gap-7">
              {navLinks.map((link) => {
                const basePath = link.to.split('#')[0];
                const isActive = link.to.startsWith('/#')
                  ? location.pathname === '/' && location.hash === link.to.slice(1)
                  : link.to.includes('?')
                    ? location.pathname + location.search === link.to
                    : location.pathname === basePath;
                return (
                  <Link
                    key={link.to}
                    to={link.to}
                    onClick={() => {
                      if (link.to.startsWith('/#') && location.pathname === '/') {
                        const targetId = link.to.slice(2);
                        document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
                      }
                    }}
                    className={`text-[13px] xl:text-[14px] font-medium transition-colors relative py-1 whitespace-nowrap ${
                      isActive
                        ? 'text-forest font-semibold'
                        : 'text-ink/85 hover:text-forest'
                    }`}
                  >
                    {link.label}
                    {isActive && (
                      <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-forest rounded-full" />
                    )}
                  </Link>
                );
              })}
            </nav>

            {/* Right: Search, Location, Language Switcher, Account, Wallet, Cart */}
            <div className="flex items-center gap-1 sm:gap-1.5 xl:gap-2.5 shrink-0">
              {/* Expandable Search */}
              <div ref={searchRef} className="relative">
                {isSearchExpanded ? (
                  <form
                    onSubmit={handleSearchSubmit}
                    className="flex items-center bg-cream border border-forest rounded-[10px] px-3 py-1.5 w-60 sm:w-72"
                  >
                    <Search className="w-4 h-4 text-forest shrink-0 mr-2" />
                    <input
                      ref={searchInputRef}
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder={t('header.search.placeholder')}
                      className="bg-transparent text-xs text-ink placeholder:text-muted focus:outline-none w-full"
                    />
                    <button
                      type="button"
                      onClick={() => setIsSearchExpanded(false)}
                      className="text-muted hover:text-ink p-1"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </form>
                ) : (
                  <button
                    onClick={() => setIsSearchExpanded(true)}
                    className="p-2 text-ink hover:text-forest rounded-[10px] hover:bg-cream transition-colors"
                    title={t('header.search.title')}
                    aria-label={t('header.search.ariaLabel')}
                  >
                    <Search className="w-5 h-5 stroke-[1.5]" />
                  </button>
                )}

                {/* Live search dropdown results */}
                {isSearchExpanded && searchSuggestions.length > 0 && (
                  <div className="absolute right-0 top-full mt-2 w-72 bg-white border border-line rounded-[12px] shadow-soft p-2 z-50">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-muted px-2 py-1">
                      {t('header.search.quickMatches')}
                    </div>
                    {searchSuggestions.map((prod) => (
                      <Link
                        key={prod.id}
                        to={`/product/${prod.id}`}
                        onClick={() => setIsSearchExpanded(false)}
                        className="flex items-center justify-between p-2 rounded-[8px] hover:bg-cream text-xs text-ink transition-colors"
                      >
                        <span className="truncate">{prod.name}</span>
                        <span className="font-semibold tabular-nums text-forest ml-2">
                          {prod.price !== undefined ? formatCurrency(prod.price) : t('header.search.options')}
                        </span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>

              {/* Location Pill (Quiet, minimal) */}
              <button
                onClick={() => setIsPincodeModalOpen(true)}
                className="hidden md:flex items-center gap-1.5 px-2.5 py-1.5 text-xs text-muted hover:text-forest rounded-[10px] hover:bg-cream transition-colors"
                title={t('header.pincode.changeTitle')}
              >
                <MapPin className="w-4 h-4 stroke-[1.5] text-forest" />
                <span className="truncate max-w-[120px] font-medium text-ink">
                  {currentPincode.split(' ')[0]}
                </span>
                <ChevronDown className="w-3 h-3 text-muted" />
              </button>

              {/* Language Switcher (Only shown when VITE_ENABLE_HINDI=true) */}
              {hindiEnabled && (
                <div
                  role="group"
                  aria-label={t('language.label')}
                  className="hidden sm:inline-flex items-center rounded-[8px] border border-line bg-cream p-0.5 text-[11px] font-semibold shrink-0"
                >
                  <button
                    type="button"
                    onClick={() => void setStorefrontLanguage('en')}
                    aria-label={t('language.switchToEnglish')}
                    aria-pressed={activeLang === 'en'}
                    className={`px-2 py-1 rounded-[6px] transition-colors cursor-pointer ${
                      activeLang === 'en'
                        ? 'bg-forest text-white'
                        : 'text-ink/75 hover:text-ink'
                    }`}
                  >
                    {t('language.enShort')}
                  </button>
                  <button
                    type="button"
                    onClick={() => void setStorefrontLanguage('hi')}
                    aria-label={t('language.switchToHindi')}
                    aria-pressed={activeLang === 'hi'}
                    className={`px-2 py-1 rounded-[6px] transition-colors cursor-pointer ${
                      activeLang === 'hi'
                        ? 'bg-forest text-white'
                        : 'text-ink/75 hover:text-ink'
                    }`}
                  >
                    {t('language.hiShort')}
                  </button>
                </div>
              )}

              {/* Wallet Link (demo mode only) */}
              {demoMode && (
                <Link
                  to="/wallet"
                  className="p-2 text-ink hover:text-forest rounded-[10px] hover:bg-cream transition-colors"
                  title={t('header.wallet.title')}
                  aria-label={t('header.wallet.ariaLabel')}
                >
                  <Wallet className="w-5 h-5 stroke-[1.5]" />
                </Link>
              )}

              {/* Customer Website Notifications (F31, API mode) */}
              {!demoMode && (
                <div ref={notifRef} className="relative">
                  <button
                    type="button"
                    onClick={() => setIsNotifOpen((o) => !o)}
                    className="relative p-2 text-ink hover:text-forest rounded-[10px] hover:bg-cream transition-colors"
                    title={t('header.notifications.title')}
                    aria-label={t('header.notifications.ariaLabel')}
                  >
                    <Bell className="w-5 h-5 stroke-[1.5]" />
                    {apiUnreadCount > 0 && (
                      <span
                        aria-label={t('header.notifications.unreadAria', { count: apiUnreadCount })}
                        className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 rounded-full bg-forest text-white text-[10px] font-mono flex items-center justify-center"
                      >
                        {apiUnreadCount}
                      </span>
                    )}
                  </button>

                  {isNotifOpen && (
                    <div className="absolute right-0 top-full mt-2 w-80 bg-white border border-line rounded-[12px] shadow-soft p-2 z-50 text-xs space-y-2">
                      <div className="flex items-center justify-between px-2 py-1 border-b border-line">
                        <span className="font-semibold text-ink">
                          {t('header.notifications.headerCount', { count: apiUnreadCount })}
                        </span>
                        <button
                          type="button"
                          disabled={apiUnreadCount === 0}
                          onClick={async () => {
                            try {
                              const res = await notificationsApi.markAllRead();
                              setApiNotifications((prev) =>
                                prev.map((n) => ({ ...n, is_read: true }))
                              );
                              setApiUnreadCount(res.unread_count);
                            } catch {
                              // Keep UI stable on error
                            }
                          }}
                          className="text-[11px] font-medium text-forest hover:underline disabled:opacity-40"
                        >
                          {t('header.notifications.markAllRead')}
                        </button>
                      </div>

                      {!apiCustomer ? (
                        <div className="p-3 text-center text-muted space-y-2">
                          <p>{t('header.notifications.signInPrompt')}</p>
                          <Link
                            to="/login"
                            onClick={() => setIsNotifOpen(false)}
                            className="inline-block font-semibold text-forest hover:underline"
                          >
                            {t('header.notifications.signIn')}
                          </Link>
                        </div>
                      ) : apiNotifications.length === 0 ? (
                        <div className="p-3 text-center text-muted">{t('header.notifications.empty')}</div>
                      ) : (
                        <div className="max-h-72 overflow-y-auto divide-y divide-line/60">
                          {apiNotifications.map((item) => (
                            <div
                              key={item.id}
                              className={`py-2 px-2 space-y-1 ${item.is_read ? 'opacity-70' : 'bg-cream/40 rounded'}`}
                            >
                              <div className="flex items-start justify-between gap-2">
                                <p className="font-semibold text-ink">{item.title}</p>
                                {!item.is_read && (
                                  <button
                                    type="button"
                                    onClick={async () => {
                                      try {
                                        const updated = await notificationsApi.markRead(item.id);
                                        setApiNotifications((prev) =>
                                          prev.map((n) => (n.id === item.id ? updated : n))
                                        );
                                        setApiUnreadCount((c) => Math.max(0, c - 1));
                                      } catch {
                                        // Keep UI stable on error
                                      }
                                    }}
                                    className="text-[11px] text-forest hover:underline shrink-0"
                                  >
                                    {t('header.notifications.markRead')}
                                  </button>
                                )}
                              </div>
                              <p className="text-[11px] text-muted">{item.body}</p>
                            </div>
                          ))}
                        </div>
                      )}

                      {notifNextCursor && (
                        <div className="pt-1 border-t border-line text-center">
                          <button
                            type="button"
                            disabled={notifLoadingMore}
                            onClick={async () => {
                              if (!notifNextCursor) return;
                              setNotifLoadingMore(true);
                              try {
                                const res = await notificationsApi.list({
                                  cursor: notifNextCursor,
                                  limit: 10,
                                });
                                setApiNotifications((prev) => [...prev, ...res.items]);
                                setNotifNextCursor(res.next_cursor ?? null);
                              } finally {
                                setNotifLoadingMore(false);
                              }
                            }}
                            className="text-[11px] font-medium text-forest hover:underline disabled:opacity-50"
                          >
                            {notifLoadingMore ? t('header.notifications.loading') : t('header.notifications.loadMore')}
                          </button>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Account Dropdown */}
              <div ref={accountRef} className="relative">
                <button
                  onClick={() => setIsAccountOpen(!isAccountOpen)}
                  className="p-2 text-ink hover:text-forest rounded-[10px] hover:bg-cream transition-colors"
                  title={t('header.account.title')}
                  aria-label={t('header.account.ariaLabel')}
                >
                  <User className="w-5 h-5 stroke-[1.5]" />
                </button>

                {isAccountOpen && (
                  <div className="absolute right-0 top-full mt-2 w-48 bg-white border border-line rounded-[12px] shadow-soft p-1.5 z-50 text-xs">
                    {demoMode ? (
                      <div className="px-3 py-2 border-b border-line mb-1">
                        <div className="font-semibold text-ink">{demoCustomer.name}</div>
                        <div className="text-[11px] text-muted">{demoCustomer.mobile}</div>
                      </div>
                    ) : apiCustomer ? (
                      <div className="px-3 py-2 border-b border-line mb-1">
                        <div className="font-semibold text-ink">{apiCustomer.name}</div>
                        <div className="text-[11px] text-muted">{apiCustomer.phone}</div>
                      </div>
                    ) : (
                      <Link
                        to="/login"
                        onClick={() => setIsAccountOpen(false)}
                        className="block px-3 py-2 rounded-[8px] bg-cream font-semibold text-forest mb-1"
                      >
                        {t('header.account.signInRegister')}
                      </Link>
                    )}
                    <Link
                      to="/account"
                      onClick={() => setIsAccountOpen(false)}
                      className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                    >
                      {t('header.account.dashboard')}
                    </Link>
                    <Link
                      to="/orders"
                      onClick={() => setIsAccountOpen(false)}
                      className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                    >
                      {t('header.account.ordersTracking')}
                    </Link>
                    {demoMode && (
                      <>
                        <Link
                          to="/wallet"
                          onClick={() => setIsAccountOpen(false)}
                          className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                        >
                          {t('header.account.walletLabel', { amount: formatCurrency(demoCustomer.walletBalance) })}
                        </Link>
                        <Link
                          to="/referrals"
                          onClick={() => setIsAccountOpen(false)}
                          className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                        >
                          {t('header.account.referEarn')}
                        </Link>
                      </>
                    )}
                    <Link
                      to="/profile"
                      onClick={() => setIsAccountOpen(false)}
                      className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                    >
                      {t('header.account.profileAddresses')}
                    </Link>
                    {!demoMode && apiCustomer && (
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await authApi.logout();
                          } catch {
                            // Clear local header state even if session already expired
                          }
                          setApiCustomer(null);
                          setApiCartCount(0);
                          setApiCartTotal(0);
                          setApiNotifications([]);
                          setApiUnreadCount(0);
                          setIsAccountOpen(false);
                          navigate('/login', { replace: true });
                        }}
                        className="w-full text-left flex items-center gap-2 px-3 py-2 mt-1 pt-2 border-t border-line rounded-b-[8px] hover:bg-red/5 text-red font-medium cursor-pointer"
                      >
                        <LogOut className="w-3.5 h-3.5" />
                        <span>{t('header.account.signOut')}</span>
                      </button>
                    )}
                  </div>
                )}
              </div>

              {/* Cart Button */}
              <button
                onClick={() => setIsCartOpen(true)}
                className="relative flex items-center gap-1.5 sm:gap-2 bg-cream hover:bg-mint/60 border border-line px-2.5 sm:px-3.5 py-1.5 sm:py-2 rounded-[10px] text-ink transition-colors"
                title={t('header.cart.title')}
                aria-label={t('header.cart.ariaLabel', { count: cartCount })}
              >
                <ShoppingBag className="w-4 h-4 stroke-[1.5] text-forest" />
                <span className="text-xs font-semibold tabular-nums">
                  {cartCount}
                </span>
                {cartCount > 0 && (
                  <span className="hidden xl:inline text-xs text-muted tabular-nums">
                    • {formatCurrency(cartTotal)}
                  </span>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* MOBILE NAVIGATION DRAWER */}
        {mobileMenuOpen && (
          <div className="lg:hidden border-t border-line bg-white px-4 py-4 space-y-3">
            <div className="grid grid-cols-2 gap-2 pb-3 border-b border-line">
              {navLinks.map((link) => (
                <Link
                  key={link.to}
                  to={link.to}
                  className="px-3 py-2 rounded-[8px] text-xs font-medium text-ink hover:bg-cream"
                >
                  {link.label}
                </Link>
              ))}
            </div>
            {hindiEnabled && (
              <div className="flex items-center justify-between text-xs text-muted pb-2 border-b border-line">
                <span>{t('language.label')}:</span>
                <div
                  role="group"
                  aria-label={t('language.label')}
                  className="inline-flex items-center rounded-[8px] border border-line bg-cream p-0.5 text-[11px] font-semibold"
                >
                  <button
                    type="button"
                    onClick={() => void setStorefrontLanguage('en')}
                    aria-pressed={activeLang === 'en'}
                    className={`px-2.5 py-1 rounded-[6px] transition-colors cursor-pointer ${
                      activeLang === 'en' ? 'bg-forest text-white' : 'text-ink/75'
                    }`}
                  >
                    {t('language.enShort')}
                  </button>
                  <button
                    type="button"
                    onClick={() => void setStorefrontLanguage('hi')}
                    aria-pressed={activeLang === 'hi'}
                    className={`px-2.5 py-1 rounded-[6px] transition-colors cursor-pointer ${
                      activeLang === 'hi' ? 'bg-forest text-white' : 'text-ink/75'
                    }`}
                  >
                    {t('language.hiShort')}
                  </button>
                </div>
              </div>
            )}
            <div className="flex items-center justify-between text-xs text-muted pt-1">
              <span>{t('header.pincode.mobileLabel')}</span>
              <button
                onClick={() => {
                  setMobileMenuOpen(false);
                  setIsPincodeModalOpen(true);
                }}
                className="font-semibold text-forest underline"
              >
                {currentPincode}
              </button>
            </div>
          </div>
        )}
      </header>

      {/* Cart Drawer */}
      <CartDrawer isOpen={isCartOpen} onClose={() => setIsCartOpen(false)} />

      {/* Pincode Modal */}
      <Modal
        isOpen={isPincodeModalOpen}
        onClose={() => setIsPincodeModalOpen(false)}
        title={t('header.pincode.modalTitle')}
        maxWidth="sm"
      >
        <form onSubmit={handlePincodeSubmit} className="space-y-4">
          <p className="text-xs text-muted leading-relaxed">
            {demoMode ? t('header.pincode.demoDesc') : t('header.pincode.apiDesc')}
          </p>
          <Input
            value={inputPincode}
            onChange={(e) => {
              setPincodeError(null);
              setPincodeResult(null);
              setPincodeCanRetry(false);
              setInputPincode(e.target.value.replace(/\D/g, '').slice(0, 6));
            }}
            placeholder={t('header.pincode.inputPlaceholder')}
            maxLength={6}
            error={pincodeError ?? undefined}
            autoFocus
          />
          {pincodeResult && pincodeResult.serviceable && (
            <div
              role="status"
              className="p-3 rounded-lg border border-forest/20 bg-mint/30 text-forest text-xs space-y-1"
            >
              <p className="font-semibold">
                {t('header.pincode.serviceablePrefix', { pin: pincodeResult.pincode })}
                {[pincodeResult.city, pincodeResult.state].filter(Boolean).length > 0
                  ? ` — ${[pincodeResult.city, pincodeResult.state].filter(Boolean).join(', ')}`
                  : ''}
              </p>
              {(pincodeResult.min_order_minor != null ||
                pincodeResult.delivery_fee_minor != null) && (
                <p className="text-[11px] text-ink/80">
                  {[
                    pincodeResult.min_order_minor != null
                      ? t('header.pincode.minOrder', { amount: formatCurrency(pincodeResult.min_order_minor / 100) })
                      : null,
                    pincodeResult.delivery_fee_minor != null
                      ? t('header.pincode.deliveryFee', { amount: formatCurrency(pincodeResult.delivery_fee_minor / 100) })
                      : null,
                  ]
                    .filter(Boolean)
                    .join(' • ')}
                </p>
              )}
              {pincodeResult.notes && (
                <p className="text-[11px] text-ink/80">{pincodeResult.notes}</p>
              )}
            </div>
          )}
          <div className="flex justify-end gap-2 pt-2">
            {pincodeCanRetry && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void runPincodeCheck(inputPincode)}
                disabled={checkingPincode}
              >
                {t('header.pincode.retry')}
              </Button>
            )}
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setIsPincodeModalOpen(false)}
            >
              {pincodeResult?.serviceable ? t('header.pincode.done') : t('header.pincode.cancel')}
            </Button>
            <Button type="submit" variant="primary" size="sm" isLoading={checkingPincode}>
              {t('header.pincode.submit')}
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
};
export default StoreHeader;
