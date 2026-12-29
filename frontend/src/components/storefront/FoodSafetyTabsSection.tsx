import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import {
  ChevronLeft,
  ChevronRight,
  Droplets,
  FlaskConical,
  Leaf,
  Newspaper,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  ZoomIn,
} from 'lucide-react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';

type SafetyTab = 'news' | 'ozone' | 'nitrate';

interface NewsClipping {
  id: string;
  image: string;
  alt: string;
  source: string;
  dateLabel: string;
  title: string;
  summary: string;
}

const OZONE_BENEFITS = [
  {
    title: 'Pesticide Residues',
    description:
      'Helps break down common surface pesticide compounds such as organophosphates and carbamates, reaching crevices a plain water rinse often misses.',
    icon: Droplets,
  },
  {
    title: 'Bacteria & Pathogens',
    description:
      'Helps reduce up to 99.9% of common surface bacteria and pathogens such as E. coli, Salmonella, and Listeria on fresh fruits and vegetables.',
    icon: ShieldCheck,
  },
  {
    title: 'Molds & Fungi',
    description:
      'Targets surface mold spores and fungi that cause early spoilage and can be sources of mycotoxins on fresh produce.',
    icon: Leaf,
  },
  {
    title: 'Waxes & Surface Coatings',
    description:
      'Helps break down and wash away food-grade waxes and surface coatings commonly applied to conventionally grown fruits and vegetables.',
    icon: Sparkles,
  },
];

const WASH_STAGES = [
  {
    step: '01',
    title: 'Filtered Pre-Rinse',
    description: 'Chilled, filtered water removes field soil, grit, and loose surface debris before deep washing.',
  },
  {
    step: '02',
    title: 'Dissolved Ozone Bubble Wash',
    description: 'Food-grade ozone infused into clean water gently washes fruits and vegetables without harsh chemical residues.',
  },
  {
    step: '03',
    title: 'Sanitized Air-Dry & Pack',
    description: 'Produce is air-dried and sorted into clean, sanitized crates ready for dispatch in your selected slot.',
  },
];

const NEWS_CLIPPINGS: NewsClipping[] = [
  {
    id: 'db-star-drain-water',
    image: '/images/news/indore-drain-water-vegetables-db-star.jpg',
    alt: 'Dainik Bhaskar DB Star Indore newspaper report about drain-water vegetable cultivation',
    source: 'Dainik Bhaskar — DB Star, Indore',
    dateLabel: '20 Jan 2026',
    title: 'Drain-Water Vegetable Farming & Contamination Risks',
    summary:
      'Investigative report on vegetables irrigated with polluted drain water in Bhangarh, warning about heavy metals, bacteria such as E. coli and Salmonella, viruses, and pesticide residues entering local markets.',
  },
  {
    id: 'indore-prime-alert',
    image: '/images/news/indore-prime-patrika-drain-water-alert.jpg',
    alt: 'Indore Prime and Patrika Alert newspaper clipping on polluted water irrigation',
    source: 'Indore Prime — Patrika Alert',
    dateLabel: 'Public Health Alert',
    title: 'Polluted Irrigation Water Reaching Urban Markets',
    summary:
      'Report highlighting vegetable fields near urban drains along MR-4 and MR-10 where industrial effluents, heavy metals, and chemical residues pose long-term health concerns if sourcing and cleaning are ignored.',
  },
  {
    id: 'neemuch-spice-raid',
    image: '/images/news/neemuch-chemical-spice-raid.jpg',
    alt: 'Dainik Bhaskar Neemuch report on food safety raid seizing banned chemicals and synthetic colors',
    source: 'Dainik Bhaskar, Neemuch',
    dateLabel: 'Food Safety Raid',
    title: '186 Quintals Seized: Banned Chemicals & Synthetic Colors',
    summary:
      'District food-safety raid seizing 186 quintals of food material and 60 kg of banned chemicals and synthetic color used to artificially brighten methi, ajwain, and coriander seeds.',
  },
  {
    id: 'ai-organic-coating-machine',
    image: '/images/news/indore-bhopal-ai-organic-coating-machine.jpg',
    alt: 'DB Star Indore and Bhopal newspaper feature on a patented AI organic coating and sorting machine',
    source: 'Dainik Bhaskar — DB Star, Indore / Bhopal',
    dateLabel: '20 Sep 2025',
    title: 'Patented AI Organic Coating & Sorting Machine (Research Feature)',
    summary:
      'Newspaper feature highlighting a patented automated cleaning, sorting, organic coating, and drying machine developed by four professors from Indore and Bhopal colleges to reduce post-harvest spoilage and extend freshness.',
  },
];

export const FoodSafetyTabsSection: React.FC = () => {
  const { t } = useTranslation();
  const location = useLocation();
  const [activeTab, setActiveTab] = useState<SafetyTab>('news');
  const [slideIndex, setSlideIndex] = useState(0);
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const scrollContainerRef = React.useRef<HTMLDivElement | null>(null);

  const tabs: { id: SafetyTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: 'news', label: t('foodSafety.tabs.news'), icon: Newspaper },
    { id: 'ozone', label: t('foodSafety.tabs.ozone'), icon: Sparkles },
    { id: 'nitrate', label: t('foodSafety.tabs.nitrate'), icon: FlaskConical },
  ];

  const localizedClippings = NEWS_CLIPPINGS.map((clip) => ({
    ...clip,
    dateLabel: t(`foodSafety.clippings.${clip.id}.dateLabel`),
    title: t(`foodSafety.clippings.${clip.id}.title`),
    summary: t(`foodSafety.clippings.${clip.id}.summary`),
  }));

  const localizedStages = WASH_STAGES.map((stage) => ({
    ...stage,
    title: t(`foodSafety.ozoneStages.${stage.step}.title`),
    description: t(`foodSafety.ozoneStages.${stage.step}.description`),
  }));

  const benefitKeys = ['pesticide', 'bacteria', 'molds', 'waxes'] as const;
  const localizedBenefits = OZONE_BENEFITS.map((item, idx) => ({
    ...item,
    title: t(`foodSafety.ozoneBenefits.${benefitKeys[idx]}.title`),
    description: t(`foodSafety.ozoneBenefits.${benefitKeys[idx]}.description`),
  }));

  const localizedNitrateComparison = [
    {
      level: t('foodSafety.nitrateComparison.goodLevel'),
      tone: 'good' as const,
      effect: t('foodSafety.nitrateComparison.goodEffect'),
    },
    {
      level: t('foodSafety.nitrateComparison.riskLevel'),
      tone: 'risk' as const,
      effect: t('foodSafety.nitrateComparison.riskEffect'),
    },
  ];

  const localizedNitrateRisks = [
    {
      title: t('foodSafety.nitrateRisks.blueBabyTitle'),
      description: t('foodSafety.nitrateRisks.blueBabyDesc'),
    },
    {
      title: t('foodSafety.nitrateRisks.cancerTitle'),
      description: t('foodSafety.nitrateRisks.cancerDesc'),
    },
  ];

  useEffect(() => {
    if (location.hash === '#ozone-wash') {
      setActiveTab('ozone');
    } else if (location.hash === '#nitrate-guide') {
      setActiveTab('nitrate');
    } else if (location.hash === '#news-reports') {
      setActiveTab('news');
    }
  }, [location.hash]);

  const selectedClipping = selectedIndex !== null ? localizedClippings[selectedIndex] : null;
  const maxDesktopSlide = Math.max(0, localizedClippings.length - 3);

  const scrollToCard = (targetIndex: number) => {
    const container = scrollContainerRef.current;
    if (!container) return;
    const child = container.children[targetIndex] as HTMLElement | undefined;
    if (child) {
      if (typeof container.scrollTo === 'function') {
        container.scrollTo({ left: child.offsetLeft, behavior: 'smooth' });
      } else {
        container.scrollLeft = child.offsetLeft;
      }
    }
  };

  const handleSliderPrev = () => {
    const isDesktop = typeof window !== 'undefined' && window.innerWidth >= 1024;
    const nextIdx = isDesktop
      ? slideIndex <= 0
        ? maxDesktopSlide
        : slideIndex - 1
      : slideIndex <= 0
        ? NEWS_CLIPPINGS.length - 1
        : slideIndex - 1;
    setSlideIndex(nextIdx);
    scrollToCard(nextIdx);
  };

  const handleSliderNext = () => {
    const isDesktop = typeof window !== 'undefined' && window.innerWidth >= 1024;
    const nextIdx = isDesktop
      ? slideIndex >= maxDesktopSlide
        ? 0
        : slideIndex + 1
      : slideIndex >= NEWS_CLIPPINGS.length - 1
        ? 0
        : slideIndex + 1;
    setSlideIndex(nextIdx);
    scrollToCard(nextIdx);
  };

  const handlePrevClipping = () => {
    setSelectedIndex((prev) =>
      prev === null ? null : (prev - 1 + NEWS_CLIPPINGS.length) % NEWS_CLIPPINGS.length
    );
  };

  const handleNextClipping = () => {
    setSelectedIndex((prev) =>
      prev === null ? null : (prev + 1) % NEWS_CLIPPINGS.length
    );
  };

  // On desktop (2 visible), clamp start index cleanly for slide indicator;
  // on mobile (1 visible), slideIndex steps 0..3.
  const desktopStart = Math.min(slideIndex, maxDesktopSlide);

  return (
    <section
      id="news-reports"
      className="scroll-mt-28 max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
    >
      <div className="rounded-card border border-line bg-cream/70 p-6 sm:p-8 lg:p-10 space-y-6">
        {/* Section Header + Tabs */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-5 pb-5 border-b border-line">
          <div className="space-y-2 max-w-2xl">
            <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
              <span>{t('foodSafety.eyebrow')}</span>
            </div>
            <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
              {t('foodSafety.heading')}
            </h2>
            <p className="font-sans text-xs sm:text-sm text-muted leading-relaxed">
              {t('foodSafety.subheading')}
            </p>
          </div>

          {/* 3 Interactive Tabs */}
          <div
            role="tablist"
            aria-label={t('foodSafety.tabListAria')}
            className="flex w-full sm:w-auto sm:inline-flex flex-nowrap overflow-x-auto no-scrollbar items-center gap-1.5 rounded-[12px] bg-white border border-line p-1.5 self-start lg:self-auto"
          >
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  role="tab"
                  type="button"
                  id={`tab-${tab.id}`}
                  aria-selected={isActive}
                  aria-controls={`tabpanel-${tab.id}`}
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex items-center gap-1.5 rounded-[8px] px-3.5 py-2 min-h-[44px] sm:min-h-0 text-[13px] font-semibold whitespace-nowrap shrink-0 transition-colors cursor-pointer ${
                    isActive
                      ? 'bg-forest-deep text-white shadow-xs'
                      : 'text-ink/80 hover:text-forest-deep hover:bg-cream'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* TAB 1: NEWS REPORTS (Default, 4 Clippings Slider: 3 desktop / 1 mobile) */}
        {activeTab === 'news' && (
          <div
            role="tabpanel"
            id="tabpanel-news"
            aria-labelledby="tab-news"
            className="space-y-5"
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <p className="font-sans text-xs sm:text-sm text-muted leading-relaxed max-w-2xl">
                {t('foodSafety.newsDesc')}
              </p>
              <div className="flex items-center gap-2 shrink-0 self-end sm:self-auto">
                <button
                  type="button"
                  onClick={handleSliderPrev}
                  aria-label={t('foodSafety.prevClippings')}
                  className="w-9 h-9 rounded-full border border-line bg-white hover:bg-mint/40 flex items-center justify-center text-ink transition-colors cursor-pointer"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <span className="text-[13px] font-mono text-ink/80 px-1">
                  <span className="lg:hidden">
                    {t('foodSafety.mobileCounter', { current: slideIndex + 1, total: localizedClippings.length })}
                  </span>
                  <span className="hidden lg:inline">
                    {t('foodSafety.desktopCounter', {
                      start: desktopStart + 1,
                      end: Math.min(desktopStart + 3, localizedClippings.length),
                      total: localizedClippings.length,
                    })}
                  </span>
                </span>
                <button
                  type="button"
                  onClick={handleSliderNext}
                  aria-label={t('foodSafety.nextClippings')}
                  className="w-9 h-9 rounded-full border border-line bg-white hover:bg-mint/40 flex items-center justify-center text-ink transition-colors cursor-pointer"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Horizontal Scroll Slider: 3 desktop / 2 tablet / 1 mobile */}
            <div
              ref={scrollContainerRef}
              onScroll={(e) => {
                const el = e.currentTarget;
                const firstCard = el.children[0] as HTMLElement | undefined;
                if (!firstCard) return;
                const cardStep = firstCard.offsetWidth + 20;
                const idx = Math.round(el.scrollLeft / cardStep);
                const maxIdx =
                  typeof window !== 'undefined' && window.innerWidth >= 1024
                    ? maxDesktopSlide
                    : localizedClippings.length - 1;
                const clamped = Math.max(0, Math.min(maxIdx, idx));
                if (clamped !== slideIndex) setSlideIndex(clamped);
              }}
              className="flex items-stretch overflow-x-auto no-scrollbar snap-x snap-mandatory gap-5 pb-1 scroll-smooth"
            >
              {localizedClippings.map((clip, idx) => (
                <button
                  key={clip.id}
                  type="button"
                  onClick={() => setSelectedIndex(idx)}
                  className="group flex flex-col h-full shrink-0 snap-start w-full md:w-[calc(50%-0.625rem)] lg:w-[calc((100%-2.5rem)/3)] text-left rounded-card border border-line bg-white overflow-hidden shadow-soft hover:shadow-floating transition-shadow focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2 cursor-pointer"
                >
                  <div className="relative h-[clamp(180px,30vh,260px)] w-full shrink-0 bg-cream overflow-hidden border-b border-line">
                        <img
                          src={clip.image}
                          alt={clip.alt}
                          loading="lazy"
                          className="w-full h-full object-cover object-top transition-transform duration-500 group-hover:scale-105"
                        />
                        <span className="absolute bottom-2.5 right-2.5 max-w-[calc(100%-1.25rem)] truncate inline-flex items-center gap-1.5 rounded-full bg-forest-deep/90 text-white px-3 py-1.5 text-[12px] font-semibold backdrop-blur-xs">
                          <ZoomIn className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                          {t('foodSafety.readClipping')}
                        </span>
                      </div>
                      <div className="p-5 space-y-2 flex-1 flex flex-col">
                        <div className="flex items-center justify-between gap-2 text-[12px] font-semibold uppercase tracking-wider text-forest">
                          <span className="truncate">{clip.source}</span>
                          <span className="text-muted font-medium shrink-0">{clip.dateLabel}</span>
                        </div>
                        <h3 className="font-heading text-lg font-medium text-ink leading-snug">
                          {clip.title}
                        </h3>
                        <p className="font-sans text-[13px] text-muted leading-relaxed line-clamp-2">
                          {clip.summary}
                        </p>
                      </div>
                    </button>
              ))}
            </div>

            <p className="font-sans text-[12px] text-muted border-t border-line pt-4 leading-relaxed">
              {t('foodSafety.disclaimer')}
            </p>
          </div>
        )}

        {/* TAB 2: OZONE WASH (3 steps + 4 benefit cards) */}
        {activeTab === 'ozone' && (
          <div
            role="tabpanel"
            id="tabpanel-ozone"
            aria-labelledby="tab-ozone"
            className="space-y-6"
          >
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {localizedStages.map((stage) => (
                <div
                  key={stage.step}
                  className="rounded-card border border-line bg-white p-5 space-y-2 shadow-soft"
                >
                  <span className="inline-flex items-center justify-center rounded-full bg-mint px-2.5 py-0.5 text-[12px] font-mono font-semibold text-forest-deep">
                    {t('process.stepLabel', { step: stage.step })}
                  </span>
                  <h3 className="font-heading text-lg font-medium text-ink">
                    {stage.title}
                  </h3>
                  <p className="font-sans text-[13px] text-muted leading-relaxed">
                    {stage.description}
                  </p>
                </div>
              ))}
            </div>

            <div className="space-y-3">
              <h3 className="font-heading text-xl font-medium text-ink">
                {t('foodSafety.ozoneBenefitsHeading')}
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {localizedBenefits.map((item) => {
                  const Icon = item.icon;
                  return (
                    <div
                      key={item.title}
                      className="rounded-card border border-line bg-white p-5 space-y-2.5"
                    >
                      <div className="w-9 h-9 rounded-[10px] bg-cream border border-line flex items-center justify-center text-forest">
                        <Icon className="w-4 h-4" aria-hidden="true" />
                      </div>
                      <h4 className="font-heading text-base font-medium text-ink">
                        {item.title}
                      </h4>
                      <p className="font-sans text-[13px] text-muted leading-relaxed">
                        {item.description}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: NITRATE GUIDE (table + risk cards + HACCP note) */}
        {activeTab === 'nitrate' && (
          <div
            role="tabpanel"
            id="tabpanel-nitrate"
            aria-labelledby="tab-nitrate"
            className="space-y-6"
          >
            <div className="overflow-x-auto rounded-card border border-line bg-white shadow-soft">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-mint/40 border-b border-line">
                  <tr>
                    <th scope="col" className="px-5 py-3.5 font-semibold text-ink w-[34%]">
                      {t('foodSafety.nitrateLevelCol')}
                    </th>
                    <th scope="col" className="px-5 py-3.5 font-semibold text-ink">
                      {t('foodSafety.nitrateEffectCol')}
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {localizedNitrateComparison.map((row) => (
                    <tr key={row.level}>
                      <td
                        className={`px-5 py-4 align-top font-semibold ${
                          row.tone === 'good' ? 'text-forest' : 'text-amber-800'
                        }`}
                      >
                        {row.level}
                      </td>
                      <td className="px-5 py-4 align-top text-ink leading-relaxed">
                        {row.effect}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="rounded-card border border-amber-200 bg-amber-50/80 p-5 sm:p-6 space-y-3">
              <div className="flex items-center gap-2 text-amber-900">
                <ShieldAlert className="w-4 h-4 shrink-0" aria-hidden="true" />
                <h3 className="font-sans text-[13px] font-semibold uppercase tracking-wider">
                  {t('foodSafety.nitrateRisksHeading')}
                </h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {localizedNitrateRisks.map((risk) => (
                  <div
                    key={risk.title}
                    className="rounded-[12px] bg-white/90 border border-amber-200/80 p-4 space-y-1"
                  >
                    <h4 className="font-sans text-sm font-semibold text-amber-950">
                      {risk.title}
                    </h4>
                    <p className="font-sans text-[13px] text-amber-950/90 leading-relaxed">
                      {risk.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-card border border-line bg-white p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="space-y-1">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-[12px] font-semibold uppercase tracking-wider text-amber-800">
                  <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" />
                  {t('foodSafety.haccpBadge')}
                </span>
                <p className="font-sans text-[13px] text-muted leading-relaxed">
                  {t('foodSafety.haccpDesc')}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* LIGHTBOX MODAL */}
      <Modal
        isOpen={selectedClipping !== null}
        onClose={() => setSelectedIndex(null)}
        title={selectedClipping?.title}
        description={
          selectedClipping
            ? `${selectedClipping.source} • ${selectedClipping.dateLabel}`
            : undefined
        }
        maxWidth="2xl"
      >
        {selectedClipping && (
          <div className="space-y-4 font-sans">
            <div className="rounded-[12px] overflow-hidden border border-line bg-cream">
              <img
                src={selectedClipping.image}
                alt={selectedClipping.alt}
                className="w-full h-auto max-h-[65vh] object-contain mx-auto"
              />
            </div>
            <p className="text-[13px] text-ink leading-relaxed">
              {selectedClipping.summary}
            </p>
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handlePrevClipping}
                  aria-label={t('foodSafety.prevClipping')}
                >
                  <ChevronLeft className="w-4 h-4 mr-1" aria-hidden="true" />
                  {t('foodSafety.previous')}
                </Button>
                <span className="text-[12px] font-mono text-muted px-1">
                  {(selectedIndex ?? 0) + 1} / {localizedClippings.length}
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleNextClipping}
                  aria-label={t('foodSafety.nextClipping')}
                >
                  {t('foodSafety.next')}
                  <ChevronRight className="w-4 h-4 ml-1" aria-hidden="true" />
                </Button>
              </div>
              <Button
                type="button"
                variant="primary"
                size="sm"
                onClick={() => setSelectedIndex(null)}
              >
                {t('foodSafety.close')}
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </section>
  );
};
