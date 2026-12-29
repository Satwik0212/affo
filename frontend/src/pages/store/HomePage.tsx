import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { motion } from 'framer-motion';
import { isDemoMode } from '../../lib/api/config';
import { useCatalogueData } from '../../lib/api/useCatalogueData';
import type { CatalogueProduct } from '../../lib/api/types';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { GridSkeleton } from '../../components/ui/Skeleton';
import { ProductCard, type StorefrontCardProduct } from '../../components/storefront/ProductCard';
import { HeroSection } from '../../components/storefront/HeroSection';
import { CategorySpotlightSection } from '../../components/storefront/CategorySpotlightSection';
import { SeasonalRecipesSection } from '../../components/storefront/SeasonalRecipesSection';
import { HarvestBeltSection } from '../../components/storefront/HarvestBeltSection';
import { ProcessTimelineSection } from '../../components/storefront/ProcessTimelineSection';
import { FoodSafetyTabsSection } from '../../components/storefront/FoodSafetyTabsSection';
import { UspShowcaseSection } from '../../components/storefront/UspShowcaseSection';
import { Button } from '../../components/ui/Button';
import { Marquee } from '../../components/ui/Marquee';
import { pricingConfig } from '../../config/pricing';
import { getProductImageUrl } from '../../lib/images';
import {
  ShieldCheck,
  Leaf,
  Gift,
  Wallet,
  Clock,
  Star,
  Check,
} from 'lucide-react';

export const HomePage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    if (!location.hash) return;
    const rawId = location.hash.slice(1);
    const targetId = rawId === 'ozone-wash' || rawId === 'nitrate-guide' ? 'news-reports' : rawId;
    const timer = window.setTimeout(() => {
      document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 80);
    return () => window.clearTimeout(timer);
  }, [location.hash]);
  const {
    products: catalogueProducts,
    categories: catalogueCategories,
    loading: catalogueLoading,
    error: catalogueError,
    retry: retryCatalogue,
  } = useCatalogueData();

  const activeProducts: StorefrontCardProduct[] = React.useMemo(
    () =>
      catalogueProducts.map((p: CatalogueProduct) => ({
        id: p.id,
        name: p.name,
        slug: p.slug,
        categoryId: p.category.id,
        description: p.description,
        price:
          p.variants.length === 1
            ? p.variants[0].price.amount_minor / 100
            : undefined,
        compareAtPrice:
          p.variants.length === 1 && p.variants[0].compare_at_price
            ? p.variants[0].compare_at_price.amount_minor / 100
            : undefined,
        unitLabel: p.variants.length === 1 ? (p.variants[0].unit || p.variants[0].label) : `${p.variants.length} options`,
        image: p.images[0]?.url || getProductImageUrl(p.id),
        isActive: true,
        createdAt: '',
        updatedAt: '',
      })),
    [catalogueProducts]
  );

  const catalogueMetaById = React.useMemo(() => {
    const map = new Map<
      string,
      { isAvailable: boolean; categoryName: string; hasMultipleVariants: boolean; singleVariantId?: string }
    >();
    for (const p of catalogueProducts) {
      map.set(p.id, {
        isAvailable: p.variants.some((v) => v.available),
        categoryName: p.category.name,
        hasMultipleVariants: p.variants.length > 1,
        singleVariantId: p.variants.length === 1 ? p.variants[0].id : undefined,
      });
    }
    return map;
  }, [catalogueProducts]);

  const [activeTab, setActiveTab] = useState<'best-sellers' | 'new-arrivals' | 'offers'>('best-sellers');
  const [newsletterEmail, setNewsletterEmail] = useState('');
  const [newsletterSubscribed, setNewsletterSubscribed] = useState(false);

  const getPriceLabel = React.useCallback(
    (productId: string): string | undefined => {
      const item = catalogueProducts.find((p) => p.id === productId);
      if (!item || item.variants.length === 0) return 'Unavailable';
      if (item.variants.length > 1) return 'View options';
      return undefined;
    },
    [catalogueProducts]
  );

  // Tabbed products (8 products per grid per spec, no carousel)
  const tabProducts = React.useMemo(() => {
    if (activeTab === 'offers') {
      const discounted = activeProducts.filter(
        (p) => p.compareAtPrice && p.price !== undefined && p.compareAtPrice > p.price
      );
      return discounted.length >= 4 ? discounted.slice(0, 8) : activeProducts.slice(0, 8);
    }
    if (activeTab === 'new-arrivals') {
      return [...activeProducts].reverse().slice(0, 8);
    }
    // best-sellers default
    return activeProducts.slice(0, 8);
  }, [activeProducts, activeTab]);

  // Sourcing & Partner farms list for marquee
  const partnerFarms = [
    'Kangra Valley Orchards',
    'Malwa Organic Growers',
    'Kullu Apple Collective',
    'Alwar Bio-Farms',
    'Yamuna Khadir Cooperative',
    'Kotgarh Highland Growers',
    'Doaba Natural Produce',
  ];

  // Testimonials data (concise, realistic quote cards)
  const testimonialsRow1 = [
    {
      name: 'Shalini M.',
      location: 'DLF Phase 5, Gurugram',
      text: 'The spinach and coriander arrived crisp with natural farm freshness. Exactly what morning grocery should be.',
      rating: 5,
    },
    {
      name: 'Raghav K.',
      location: 'Vasant Vihar',
      text: 'Their A2 Bilona Ghee and mustard oils have authentic aroma and purity. Outstanding quality control.',
      rating: 5,
    },
    {
      name: 'Dr. Vivek S.',
      location: 'Sector 62, Noida',
      text: 'The 6 to 9 AM morning dispatch is reliable. Fresh produce on the kitchen counter before breakfast.',
      rating: 5,
    },
    {
      name: 'Ananya P.',
      location: 'GK-II, New Delhi',
      text: 'Clean root vegetables without synthetic wax or chemical smell. Our weekly basket is sorted.',
      rating: 5,
    },
  ];

  const testimonialsRow2 = [
    {
      name: 'Sunil Mehta',
      location: 'Cyber City, Gurugram',
      text: 'Hydroponic butterhead lettuce and heirloom tomatoes in pristine condition. Impressive cold packing.',
      rating: 5,
    },
    {
      name: 'Pooja Iyer',
      location: 'Indirapuram',
      text: 'Wallet checkout takes one tap and morning deliveries are always on time. Highly recommended.',
      rating: 5,
    },
    {
      name: 'Vikram Joshi',
      location: 'Chanakyapuri',
      text: 'Fresh hand-picked Kinnow and Himachal apples. Taste differs noticeably from cold-stored warehouse fruit.',
      rating: 5,
    },
    {
      name: 'Meenakshi R.',
      location: 'Sohna Road',
      text: 'The breathable crates keep greens fresh for days in the refrigerator. Genuine care in packing.',
      rating: 5,
    },
  ];

  const handleNewsletterSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!demoMode) return;
    if (newsletterEmail.trim()) {
      setNewsletterSubscribed(true);
    }
  };

  // Smooth, calm section-by-section scroll reveal (not abrupt or complicated)
  const sectionReveal = {
    initial: { opacity: 0, y: 22 },
    whileInView: { opacity: 1, y: 0 },
    viewport: { once: true, amount: 0.12 },
    transition: { duration: 0.85, ease: [0.22, 1, 0.36, 1] },
  };

  return (
    <div className="space-y-20 sm:space-y-24 pb-16">
      {/* ============================================================ */}
      {/* 1. HERO + CATEGORIES                                         */}
      {/* ============================================================ */}
      <div>
        <HeroSection />

        {/* 2. CATEGORY SPOTLIGHT */}
        <motion.div {...sectionReveal} className="pt-8 sm:pt-10">
          <CategorySpotlightSection categories={catalogueCategories} />
        </motion.div>
      </div>

      {/* ============================================================ */}
      {/* 3. USP SHOWCASE (24h Fresh, Ozone Clean, Nitrate, HACCP)    */}
      {/* ============================================================ */}
      <motion.div {...sectionReveal}>
        <UspShowcaseSection />
      </motion.div>

      {/* ============================================================ */}
      {/* 4. FRESH HARVEST BELT (Dish Orbit Carousel, demo mode only)  */}
      {/* ============================================================ */}
      {demoMode && (
        <motion.div {...sectionReveal} className="!mt-4 sm:!mt-6">
          <HarvestBeltSection apiProducts={catalogueProducts} />
        </motion.div>
      )}

      {/* ============================================================ */}
      {/* 4. FEATURED PRODUCTS (Clean 4-column grid with tabs, no carousel) */}
      {/* ============================================================ */}
      <motion.section
        {...sectionReveal}
        className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
      >
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
              {t('home.collectionEyebrow')}
            </span>
            <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink mt-1">
              {t('home.collectionHeading')}
            </h2>
          </div>

          {/* Tabs: Best sellers, New arrivals (and Offers in demo mode only) */}
          <div className="flex items-center gap-1 bg-cream p-1 rounded-[10px] border border-line self-start sm:self-auto">
            {(
              [
                { id: 'best-sellers', label: t('home.tabs.bestSellers') },
                { id: 'new-arrivals', label: t('home.tabs.newArrivals') },
                ...(demoMode ? [{ id: 'offers' as const, label: t('home.tabs.offers') }] : []),
              ] as const
            ).map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`px-3.5 py-1.5 text-xs font-medium rounded-[8px] transition-colors ${activeTab === t.id
                  ? 'bg-white text-ink shadow-xs font-semibold'
                  : 'text-muted hover:text-ink'
                  }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        {/* 4-Column Product Grid (8 products) */}
        {catalogueLoading ? (
          <GridSkeleton count={4} />
        ) : catalogueError ? (
          <ErrorState message={catalogueError} onRetry={retryCatalogue} />
        ) : tabProducts.length === 0 ? (
          <EmptyState
            title={t('shop.emptyTitle', 'No products found')}
            description={t('shop.emptyDesc', 'Please check back soon for fresh harvest stock.')}
            actionLabel={t('common.retry', 'Retry')}
            onAction={retryCatalogue}
          />
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 sm:gap-5 lg:gap-6">
            {tabProducts.map((product) => {
              const meta = catalogueMetaById.get(product.id);
              return (
                <ProductCard
                  key={product.id}
                  product={product}
                  layout="grid"
                  priceLabel={getPriceLabel(product.id)}
                  isAvailable={meta?.isAvailable}
                  categoryName={meta?.categoryName}
                  hasMultipleVariants={meta?.hasMultipleVariants}
                  singleVariantId={meta?.singleVariantId}
                />
              );
            })}
          </div>
        )}

        {!catalogueLoading && !catalogueError && activeProducts.length > 0 && (
          <div className="text-center mt-10">
            <Button
              variant="outline"
              size="md"
              onClick={() => navigate('/shop')}
            >
              {t('home.exploreAll', { count: activeProducts.length })}
            </Button>
          </div>
        )}
      </motion.section>

      {/* ============================================================ */}
      {/* 5. FARM KITCHEN: SEASONAL RECIPES CONVEYOR BELT (demo only)  */}
      {/* ============================================================ */}
      {demoMode && (
        <motion.div {...sectionReveal}>
          <SeasonalRecipesSection apiProducts={catalogueProducts} />
        </motion.div>
      )}

      {/* ============================================================ */}
      {/* 6. FULL-BLEED PROMO BAND (21:9 ratio photo banner)           */}
      {/* ============================================================ */}
      <motion.section
        {...sectionReveal}
        className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
      >
        <div className="relative rounded-card overflow-hidden bg-forest-deep text-white border border-line sm:aspect-[21/9] flex items-center">
          <img
            src="/images/banners/hero-harvest.jpg"
            alt={t('home.seasonalAlt')}
            className="absolute inset-0 w-full h-full object-cover opacity-55"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-forest-deep/95 via-forest-deep/75 to-forest-deep/15" aria-hidden="true" />
          <div className="relative z-10 w-full px-6 py-7 sm:p-10 lg:p-12 flex flex-col justify-center">
            <span className="inline-flex w-fit items-center gap-2 rounded-full border border-lime/35 bg-forest-deep/70 backdrop-blur-sm px-3 py-0.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-lime">
              <span className="w-1.5 h-1.5 rounded-full bg-lime" aria-hidden="true" />
              {t('home.seasonalEyebrow')}
            </span>
            <h3 className="font-heading text-xl sm:text-2xl lg:text-3xl font-medium max-w-xl mt-2.5 leading-snug tracking-tight text-white">
              {t('home.seasonalHeading')}
            </h3>
            <p className="font-sans text-[13px] sm:text-[14px] text-white/90 max-w-lg mt-2.5 leading-relaxed">
              {t('home.seasonalDesc')}
            </p>
            <div className="flex flex-wrap items-center gap-2 mt-3.5">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/12 border border-white/20 backdrop-blur-sm px-2.5 py-1 text-[12px] font-medium text-white">
                <Leaf className="w-3.5 h-3.5 text-lime" aria-hidden="true" />
                {t('home.seasonalBadgeOzone')}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/12 border border-white/20 backdrop-blur-sm px-2.5 py-1 text-[12px] font-medium text-white">
                <ShieldCheck className="w-3.5 h-3.5 text-lime" aria-hidden="true" />
                {t('home.seasonalBadgeNitrate')}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-3 pt-5">
              <Button
                variant="primary"
                size="md"
                className="min-h-[44px]"
                onClick={() => navigate('/shop')}
              >
                {t('home.seasonalCta')}
              </Button>
              <a
                href="#ozone-wash"
                className="inline-flex items-center justify-center min-h-[44px] px-5 rounded-full border border-white/50 bg-black/20 hover:bg-black/35 backdrop-blur-sm text-white text-sm font-semibold transition-colors"
              >
                {t('home.seasonalSecondaryCta')}
              </a>
            </div>
          </div>
        </div>
      </motion.section>

      {/* ============================================================ */}
      {/* 6. OUR PROCESS: ANIMATED TIMELINE (Sequential 1->2->3->4)    */}
      {/* ============================================================ */}
      <ProcessTimelineSection />

      {/* ============================================================ */}
      {/* 6B. INLINE FOOD-SAFETY & NEWS REPORTS (3-TAB SECTION)        */}
      {/* ============================================================ */}
      <FoodSafetyTabsSection />

      {/* ============================================================ */}
      {/* 7. DARK SECTION (Forest-Deep): "Why Annapurna"               */}
      {/* ============================================================ */}
      <motion.section
        {...sectionReveal}
        className="bg-forest-deep text-white py-16 lg:py-20"
      >
        <div className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12">
          <div className="max-w-xl mb-12">
            <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-lime">
              {t('home.whyEyebrow')}
            </span>
            <h2 className="font-heading text-3xl sm:text-4xl font-medium mt-1">
              {t('home.whyHeading')}
            </h2>
            <p className="text-[14px] sm:text-[15px] text-white/85 mt-2">
              {t('home.whySubheading')}
            </p>
          </div>

          {/* 3 Columns */}
          <div className={`grid grid-cols-1 md:grid-cols-3 gap-8 ${demoMode ? 'pb-12 border-b border-white/10' : ''}`}>
            <div className="space-y-2">
              <Leaf className="w-5 h-5 stroke-[1.5] text-lime" />
              <h3 className="font-heading text-lg font-medium text-white">{t('home.pillars.sourcingTitle')}</h3>
              <p className="text-[14px] text-white/85 leading-relaxed">
                {t('home.pillars.sourcingDesc')}
              </p>
            </div>

            <div className="space-y-2">
              <ShieldCheck className="w-5 h-5 stroke-[1.5] text-lime" />
              <h3 className="font-heading text-lg font-medium text-white">{t('home.pillars.screenedTitle')}</h3>
              <p className="text-[14px] text-white/85 leading-relaxed">
                {t('home.pillars.screenedDesc')}
              </p>
            </div>

            <div className="space-y-2">
              <Clock className="w-5 h-5 stroke-[1.5] text-lime" />
              <h3 className="font-heading text-lg font-medium text-white">{t('home.pillars.freshTitle')}</h3>
              <p className="text-[14px] text-white/85 leading-relaxed">
                {t('home.pillars.freshDesc')}
              </p>
            </div>
          </div>

          {/* Partner Farms Marquee (demo mode only) */}
          {demoMode && (
            <div className="pt-8">
              <div className="text-[12px] uppercase tracking-wider text-white/70 mb-4 text-center sm:text-left">
                {t('home.partnerOrchards')}
              </div>
              <Marquee speed="slow" pauseOnHover={true} gap="gap-8" fadeColor="from-forest-deep">
                <div className="flex items-center gap-8 text-[13px] text-white/90 font-medium">
                  {partnerFarms.map((farm, idx) => (
                    <span
                      key={idx}
                      className="px-3.5 py-1.5 rounded-[8px] bg-white/5 border border-white/10"
                    >
                      {farm}
                    </span>
                  ))}
                </div>
              </Marquee>
            </div>
          )}
        </div>
      </motion.section>

      {/* ============================================================ */}
      {/* 8. TWO-UP FEATURE CARDS: Wallet & Referrals (demo mode only) */}
      {/* ============================================================ */}
      {demoMode && (
        <motion.section
          {...sectionReveal}
          className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Card 1: Wallet */}
            <div className="bg-white rounded-card border border-line p-6 sm:p-8 flex flex-col justify-between">
              <div className="space-y-3">
                <div className="w-10 h-10 rounded-[10px] bg-cream flex items-center justify-center text-forest border border-line">
                  <Wallet className="w-5 h-5 stroke-[1.5]" />
                </div>
                <span className="text-[11px] font-semibold uppercase tracking-wider text-forest">
                  {t('home.walletEyebrow')}
                </span>
                <h3 className="font-heading text-xl font-medium text-ink">
                  {t('home.walletHeading')}
                </h3>
                <p className="text-xs text-muted leading-relaxed">
                  {t('home.walletDesc')}
                </p>
              </div>
              <div className="pt-6">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate('/wallet')}
                >
                  {t('home.walletCta')}
                </Button>
              </div>
            </div>

            {/* Card 2: Refer & Earn */}
            <div className="bg-white rounded-card border border-line p-6 sm:p-8 flex flex-col justify-between">
              <div className="space-y-3">
                <div className="w-10 h-10 rounded-[10px] bg-cream flex items-center justify-center text-forest border border-line">
                  <Gift className="w-5 h-5 stroke-[1.5]" />
                </div>
                <span className="text-[11px] font-semibold uppercase tracking-wider text-forest">
                  {t('home.referEyebrow')}
                </span>
                <h3 className="font-heading text-xl font-medium text-ink">
                  {t('home.referHeading')}
                </h3>
                <p className="text-xs text-muted leading-relaxed">
                  {t('home.referDesc', { amount: pricingConfig.referralRewardAmount })}
                </p>
              </div>
              <div className="pt-6">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate('/referrals')}
                >
                  {t('home.referCta')}
                </Button>
              </div>
            </div>
          </div>
        </motion.section>
      )}

      {/* ============================================================ */}
      {/* 9. TESTIMONIALS: DUAL-ROW MARQUEE (demo mode only)          */}
      {/* ============================================================ */}
      {demoMode && (
        <motion.section
          {...sectionReveal}
          className="py-12 bg-cream border-y border-line overflow-hidden space-y-4"
        >
          <div className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12 mb-4 text-center">
            <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
              {t('home.testimonialsEyebrow')}
            </span>
            <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink mt-1">
              {t('home.testimonialsHeading')}
            </h2>
          </div>

          {/* Row 1: Left */}
          <Marquee speed="slow" pauseOnHover={true} gap="gap-4" fadeColor="from-cream">
            <div className="flex items-center gap-4">
              {testimonialsRow1.map((t, idx) => (
                <div
                  key={idx}
                  className="w-72 sm:w-80 bg-white rounded-card border border-line p-4 space-y-2 text-xs shrink-0"
                >
                  <div className="flex text-forest">
                    {Array.from({ length: t.rating }).map((_, i) => (
                      <Star key={i} className="w-3.5 h-3.5 fill-current" />
                    ))}
                  </div>
                  <p className="text-ink leading-relaxed">&ldquo;{t.text}&rdquo;</p>
                  <div className="pt-2 border-t border-line text-[11px] text-muted">
                    <span className="font-semibold text-ink">{t.name}</span> • {t.location}
                  </div>
                </div>
              ))}
            </div>
          </Marquee>

          {/* Row 2: Right (Reverse) */}
          <Marquee speed="slow" direction="right" pauseOnHover={true} gap="gap-4" fadeColor="from-cream">
            <div className="flex items-center gap-4">
              {testimonialsRow2.map((t, idx) => (
                <div
                  key={idx}
                  className="w-72 sm:w-80 bg-white rounded-card border border-line p-4 space-y-2 text-xs shrink-0"
                >
                  <div className="flex text-forest">
                    {Array.from({ length: t.rating }).map((_, i) => (
                      <Star key={i} className="w-3.5 h-3.5 fill-current" />
                    ))}
                  </div>
                  <p className="text-ink leading-relaxed">&ldquo;{t.text}&rdquo;</p>
                  <div className="pt-2 border-t border-line text-[11px] text-muted">
                    <span className="font-semibold text-ink">{t.name}</span> • {t.location}
                  </div>
                </div>
              ))}
            </div>
          </Marquee>
        </motion.section>
      )}

      {/* ============================================================ */}
      {/* 11. COMPACT NEWSLETTER STRIP (demo mode only)                */}
      {/* ============================================================ */}
      {demoMode && (
        <motion.section
          {...sectionReveal}
          className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
        >
          <div className="bg-white rounded-card border border-line p-8 sm:p-10 flex flex-col md:flex-row items-center justify-between gap-6">
            <div className="space-y-1 text-center md:text-left">
              <h3 className="font-heading text-xl sm:text-2xl font-medium text-ink">
                {t('home.newsletterHeading')}
              </h3>
              <p className="text-[14px] text-ink/75">
                {t('home.newsletterDesc')}
              </p>
            </div>

            <div className="w-full md:w-auto">
              {newsletterSubscribed ? (
                <div className="flex items-center gap-2 text-[13px] font-semibold text-forest bg-mint px-4 py-3 rounded-[10px] border border-line">
                  <Check className="w-4 h-4 stroke-[2]" />
                  <span>{t('home.newsletterSuccess')}</span>
                </div>
              ) : (
                <form onSubmit={handleNewsletterSubmit} className="flex items-center gap-2 max-w-sm w-full">
                  <input
                    type="email"
                    required
                    value={newsletterEmail}
                    onChange={(e) => setNewsletterEmail(e.target.value)}
                    placeholder={t('home.newsletterPlaceholder')}
                    className="bg-cream text-ink text-[13px] px-4 py-2.5 rounded-[10px] border border-line focus:outline-none focus:border-forest w-full h-11"
                  />
                  <Button type="submit" variant="primary" size="sm" className="shrink-0 h-11">
                    {t('home.newsletterSubmit')}
                  </Button>
                </form>
              )}
            </div>
          </div>
        </motion.section>
      )}
      {/* ============================================================ */}
      {/* 12. PRE-FOOTER ORDERING CONFIDENCE & CTA BAND                */}
      {/* ============================================================ */}
      <motion.section
        {...sectionReveal}
        className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
      >
        <div className="rounded-card border border-line bg-cream p-6 sm:p-10 lg:p-12 flex flex-col lg:flex-row lg:items-center justify-between gap-8 shadow-soft">
          <div className="space-y-3 max-w-2xl">
            <span className="inline-flex items-center gap-2 text-[12px] font-semibold uppercase tracking-[0.16em] text-forest">
              {t('home.preFooterSlogan')}
            </span>
            <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink leading-tight">
              {t('home.preFooterHeading')}
            </h2>
            <p className="font-sans text-sm text-ink/80 leading-relaxed">
              {t('home.preFooterDesc')}
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white border border-line px-3 py-1 text-[12px] font-medium text-ink">
                <ShieldCheck className="w-3.5 h-3.5 text-forest" aria-hidden="true" />
                {t('home.preFooterPillOzone')}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white border border-line px-3 py-1 text-[12px] font-medium text-ink">
                <Leaf className="w-3.5 h-3.5 text-forest" aria-hidden="true" />
                {t('home.preFooterPillNitrate')}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white border border-line px-3 py-1 text-[12px] font-medium text-ink">
                <Clock className="w-3.5 h-3.5 text-forest" aria-hidden="true" />
                {t('home.preFooterPillFresh')}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <Button
              variant="primary"
              size="lg"
              onClick={() => navigate('/shop')}
            >
              {t('home.preFooterShopCta')}
            </Button>
            <Button
              variant="outline"
              size="lg"
              onClick={() => navigate('/#ozone-wash')}
            >
              {t('home.preFooterCleanCta')}
            </Button>
          </div>
        </div>
      </motion.section>
    </div>
  );
};
export default HomePage;
