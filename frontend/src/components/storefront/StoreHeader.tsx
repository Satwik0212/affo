import React, { useState, useRef, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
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
} from 'lucide-react';
import { Modal } from '../ui/Modal';
import { Input } from '../ui/Input';
import { Button } from '../ui/Button';
import { pricingConfig } from '../../config/pricing';
import { Marquee } from '../ui/Marquee';

export const StoreHeader: React.FC = () => {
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
  const [currentPincode, setCurrentPincode] = useState(demoMode ? '122002 (Gurugram)' : 'Check Pincode');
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
      setPincodeError('Please enter a valid 6-digit PIN code.');
      return;
    }

    if (demoMode) {
      setCurrentPincode(`${trimmed} (NCR Service Hub)`);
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
        setCurrentPincode(locationLabel ? `${res.pincode} (${locationLabel})` : res.pincode);
      } else {
        setPincodeError(
          `Delivery is currently unavailable for PIN ${res.pincode}.${res.notes ? ` ${res.notes}` : ''}`
        );
      }
    } catch (err) {
      setPincodeResult(null);
      setPincodeError(
        formatServiceabilityError(err, 'Unable to check PIN serviceability right now.')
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
        { label: 'Shop All', to: '/shop' },
        { label: 'Fruits', to: '/category/fruits' },
        { label: 'Vegetables', to: '/category/vegetables' },
        { label: 'Organics', to: '/category/organics' },
        { label: 'Exotics', to: '/category/exotics' },
        { label: 'Juices', to: '/category/juices-beverages' },
        { label: 'Offers', to: '/shop?onOffer=true' },
        { label: 'Our Process', to: '/#our-process' },
        { label: 'News Reports', to: '/#news-reports' },
      ]
    : [
        { label: 'Shop All', to: '/shop' },
        ...apiCategories.slice(0, 4).map((cat) => ({
          label: cat.name,
          to: `/category/${encodeURIComponent(cat.slug)}`,
        })),
        { label: 'Our Process', to: '/#our-process' },
        { label: 'News Reports', to: '/#news-reports' },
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
                  <span>Free delivery above ₹{pricingConfig.freeDeliveryThreshold}</span>
                  <span className="text-white/30">•</span>
                </>
              ) : (
                <>
                  <span>Delivery availability and charges are checked at checkout</span>
                  <span className="text-white/30">•</span>
                </>
              )}
              <span>Serving Health</span>
              <span className="text-white/30">•</span>
              <span>Naturally • Scientifically • Responsibly</span>
              {demoMode && (
                <>
                  <span className="text-white/30">•</span>
                  <span>Refer a friend and earn ₹{pricingConfig.referralRewardAmount}</span>
                  <span className="text-white/30">•</span>
                  <span>Code ANNA10 for 10% off</span>
                </>
              )}
              <span className="text-white/30">•</span>
            </span>
          </Marquee>
        </div>

        {/* 2. MAIN NAVBAR */}
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
          <div className="flex items-center justify-between h-20 sm:h-22">
            {/* Left: Mobile Menu Button & Brand Logo */}
            <div className="flex items-center gap-4">
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="lg:hidden p-2 text-ink hover:text-forest"
                aria-label="Toggle navigation"
              >
                {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>

              <Link to="/" className="flex items-center shrink-0">
                <img
                  src="/brand/logo-full.png"
                  alt="Annapurna Farm Fresh & Organics"
                  className="h-14 sm:h-16 w-auto object-contain"
                />
              </Link>
            </div>

            {/* Center: Clean Nav Links with subtle underline on hover */}
            <nav className="hidden lg:flex items-center gap-7">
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
                    className={`text-[14px] font-medium transition-colors relative py-1 whitespace-nowrap ${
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

            {/* Right: Search, Location, Account, Wallet, Cart */}
            <div className="flex items-center gap-2 sm:gap-3">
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
                      placeholder="Search produce..."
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
                    title="Search catalog"
                    aria-label="Search"
                  >
                    <Search className="w-5 h-5 stroke-[1.5]" />
                  </button>
                )}

                {/* Live search dropdown results */}
                {isSearchExpanded && searchSuggestions.length > 0 && (
                  <div className="absolute right-0 top-full mt-2 w-72 bg-white border border-line rounded-[12px] shadow-soft p-2 z-50">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-muted px-2 py-1">
                      Quick Matches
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
                          {prod.price !== undefined ? formatCurrency(prod.price) : 'Options'}
                        </span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>

              {/* Location Pill (Quiet, minimal) */}
              <button
                onClick={() => setIsPincodeModalOpen(true)}
                className="hidden md:flex items-center gap-1.5 px-3 py-1.5 text-xs text-muted hover:text-forest rounded-[10px] hover:bg-cream transition-colors"
                title="Change delivery area"
              >
                <MapPin className="w-4 h-4 stroke-[1.5] text-forest" />
                <span className="truncate max-w-[120px] font-medium text-ink">
                  {currentPincode.split(' ')[0]}
                </span>
                <ChevronDown className="w-3 h-3 text-muted" />
              </button>

              {/* Wallet Link (demo mode only) */}
              {demoMode && (
                <Link
                  to="/wallet"
                  className="p-2 text-ink hover:text-forest rounded-[10px] hover:bg-cream transition-colors"
                  title="Annapurna Wallet"
                  aria-label="Wallet"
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
                    title="Notifications"
                    aria-label="Customer notifications"
                  >
                    <Bell className="w-5 h-5 stroke-[1.5]" />
                    {apiUnreadCount > 0 && (
                      <span
                        aria-label={`${apiUnreadCount} unread notifications`}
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
                          Notifications ({apiUnreadCount})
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
                          Mark all read
                        </button>
                      </div>

                      {!apiCustomer ? (
                        <div className="p-3 text-center text-muted space-y-2">
                          <p>Sign in to view your order and account notifications.</p>
                          <Link
                            to="/login"
                            onClick={() => setIsNotifOpen(false)}
                            className="inline-block font-semibold text-forest hover:underline"
                          >
                            Sign in
                          </Link>
                        </div>
                      ) : apiNotifications.length === 0 ? (
                        <div className="p-3 text-center text-muted">No notifications yet.</div>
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
                                    Mark read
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
                            {notifLoadingMore ? 'Loading...' : 'Load more'}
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
                  title="My Account"
                  aria-label="Account"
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
                        Sign in / Register
                      </Link>
                    )}
                    <Link
                      to="/account"
                      onClick={() => setIsAccountOpen(false)}
                      className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                    >
                      Dashboard
                    </Link>
                    <Link
                      to="/orders"
                      onClick={() => setIsAccountOpen(false)}
                      className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                    >
                      Orders &amp; Tracking
                    </Link>
                    {demoMode && (
                      <>
                        <Link
                          to="/wallet"
                          onClick={() => setIsAccountOpen(false)}
                          className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                        >
                          {`Wallet (${formatCurrency(demoCustomer.walletBalance)})`}
                        </Link>
                        <Link
                          to="/referrals"
                          onClick={() => setIsAccountOpen(false)}
                          className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                        >
                          Refer &amp; Earn
                        </Link>
                      </>
                    )}
                    <Link
                      to="/profile"
                      onClick={() => setIsAccountOpen(false)}
                      className="block px-3 py-2 rounded-[8px] hover:bg-cream text-ink"
                    >
                      Profile &amp; Addresses
                    </Link>
                  </div>
                )}
              </div>

              {/* Cart Button */}
              <button
                onClick={() => setIsCartOpen(true)}
                className="relative flex items-center gap-2 bg-cream hover:bg-mint/60 border border-line px-3.5 py-2 rounded-[10px] text-ink transition-colors"
                title="View cart"
                aria-label={`Cart with ${cartCount} items`}
              >
                <ShoppingBag className="w-4 h-4 stroke-[1.5] text-forest" />
                <span className="text-xs font-semibold tabular-nums">
                  {cartCount}
                </span>
                {cartCount > 0 && (
                  <span className="hidden sm:inline text-xs text-muted tabular-nums">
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
            <div className="flex items-center justify-between text-xs text-muted pt-1">
              <span>Delivery Pincode:</span>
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
        title="Check Delivery Serviceability"
        maxWidth="sm"
      >
        <form onSubmit={handlePincodeSubmit} className="space-y-4">
          <p className="text-xs text-muted leading-relaxed">
            {demoMode
              ? 'Enter your 6-digit postal code to check early morning sunrise delivery slots across Delhi NCR.'
              : 'Enter your 6-digit PIN code to check delivery serviceability.'}
          </p>
          <Input
            value={inputPincode}
            onChange={(e) => {
              setPincodeError(null);
              setPincodeResult(null);
              setPincodeCanRetry(false);
              setInputPincode(e.target.value.replace(/\D/g, '').slice(0, 6));
            }}
            placeholder="e.g. 560038"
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
                Serviceable: {pincodeResult.pincode}
                {[pincodeResult.city, pincodeResult.state].filter(Boolean).length > 0
                  ? ` — ${[pincodeResult.city, pincodeResult.state].filter(Boolean).join(', ')}`
                  : ''}
              </p>
              {(pincodeResult.min_order_minor != null ||
                pincodeResult.delivery_fee_minor != null) && (
                <p className="text-[11px] text-ink/80">
                  {[
                    pincodeResult.min_order_minor != null
                      ? `Min order: ${formatCurrency(pincodeResult.min_order_minor / 100)}`
                      : null,
                    pincodeResult.delivery_fee_minor != null
                      ? `Delivery fee: ${formatCurrency(pincodeResult.delivery_fee_minor / 100)}`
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
                Retry
              </Button>
            )}
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setIsPincodeModalOpen(false)}
            >
              {pincodeResult?.serviceable ? 'Done' : 'Cancel'}
            </Button>
            <Button type="submit" variant="primary" size="sm" isLoading={checkingPincode}>
              Check PIN
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
};
export default StoreHeader;
