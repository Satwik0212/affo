import React, { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  ArrowRight,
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
import { Modal } from '../../components/ui/Modal';
import { Button } from '../../components/ui/Button';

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

const NITRATE_COMPARISON = [
  {
    level: 'Normal Natural Levels (Benefits)',
    tone: 'good' as const,
    effect:
      'Natural nitrates found in fresh vegetables convert into Nitric Oxide in the body, helping relax blood vessels, support healthy blood pressure (BP), and promote heart health.',
  },
  {
    level: 'Excess Levels (Risks)',
    tone: 'risk' as const,
    effect:
      'When farms overuse urea or chemical fertilizers, or produce is stale and poorly stored, nitrate can convert into nitrite.',
  },
];

const NITRATE_RISKS = [
  {
    title: 'Blue Baby Syndrome (Methemoglobinemia)',
    description:
      'In infants (especially under 6 months), excess nitrate reduces the blood’s ability to carry oxygen, which can cause bluish skin.',
  },
  {
    title: 'Long-Term Cancer Risk',
    description:
      'Excess nitrite can combine with certain compounds in the stomach to form nitrosamines, linked to a higher long-term risk of stomach and intestinal cancers.',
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
    id: 'sheopur-watermelon-sampling',
    image: '/images/news/sheopur-watermelon-sampling-report.jpg',
    alt: 'Dainik Bhaskar Sheopur clipping about food department collecting watermelon samples',
    source: 'Dainik Bhaskar, Sheopur',
    dateLabel: 'Sampling Report',
    title: 'Precautionary Fruit Sampling by Food Department',
    summary:
      'Following a reported illness incident, the district food team collected watermelon and fruit samples for lab testing; doctors noted initial symptoms pointed toward a possible viral infection pending lab confirmation.',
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

export const HowWeCleanPage: React.FC = () => {
  const location = useLocation();
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const selectedClipping = selectedIndex !== null ? NEWS_CLIPPINGS[selectedIndex] : null;

  useEffect(() => {
    if (!location.hash) return;
    const id = location.hash.slice(1);
    const timer = window.setTimeout(() => {
      document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 50);
    return () => window.clearTimeout(timer);
  }, [location.hash]);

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

  return (
    <div className="pb-16 space-y-16 sm:space-y-20">
      {/* HERO HEADER */}
      <section className="bg-forest-deep text-white border-b border-forest/40">
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-14 sm:py-18 lg:py-20 space-y-6">
          <div className="space-y-3 max-w-3xl">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] sm:text-xs font-semibold uppercase tracking-[0.18em] text-lime">
              <span>Serving Health</span>
              <span className="text-white/40" aria-hidden="true">•</span>
              <span>Naturally • Scientifically • Responsibly</span>
            </div>
            <h1 className="font-heading text-3xl sm:text-4xl lg:text-5xl font-medium leading-tight text-white">
              How We Clean &amp; Screen Fresh Produce
            </h1>
            <p className="font-sans text-sm sm:text-base text-white/80 leading-relaxed max-w-2xl">
              Simple, transparent food-safety practices for pure fruits and vegetables — from chilled ozone bubble washing and batch-level nitrate screening to real newspaper reports showing why clean sourcing matters.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 pt-1">
            <a
              href="#ozone-cleaning"
              className="inline-flex items-center gap-1.5 rounded-full bg-white/10 hover:bg-white/20 border border-white/20 px-4 py-2 text-xs font-semibold text-white transition-colors"
            >
              <Sparkles className="w-3.5 h-3.5 text-lime" aria-hidden="true" />
              Ozonation Guide
            </a>
            <a
              href="#nitrate-guide"
              className="inline-flex items-center gap-1.5 rounded-full bg-white/10 hover:bg-white/20 border border-white/20 px-4 py-2 text-xs font-semibold text-white transition-colors"
            >
              <FlaskConical className="w-3.5 h-3.5 text-lime" aria-hidden="true" />
              Nitrate Guide
            </a>
            <a
              href="#news-reports"
              className="inline-flex items-center gap-1.5 rounded-full bg-white/10 hover:bg-white/20 border border-white/20 px-4 py-2 text-xs font-semibold text-white transition-colors"
            >
              <Newspaper className="w-3.5 h-3.5 text-lime" aria-hidden="true" />
              News Reports
            </a>
          </div>
        </div>
      </section>

      {/* SECTION 1: OZONATION GUIDE */}
      <section
        id="ozone-cleaning"
        className="max-w-[1280px] mx-auto px-4 sm:px-6 space-y-8 scroll-mt-24"
      >
        <div className="max-w-2xl space-y-2">
          <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
            Triple-Stage Wash
          </span>
          <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
            Ozone Bubble Cleaning for Fruits &amp; Vegetables
          </h2>
          <p className="font-sans text-sm text-muted leading-relaxed">
            Ozonated water infuses clean tap water with dissolved ozone for gentle bubble washing of fresh fruits and vegetables. It helps clean produce surfaces thoroughly and extends shelf life without harsh chemical residues.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {WASH_STAGES.map((stage) => (
            <div
              key={stage.step}
              className="rounded-card border border-line bg-white p-5 space-y-2 shadow-soft"
            >
              <span className="inline-flex items-center justify-center rounded-full bg-mint px-2.5 py-0.5 text-xs font-mono font-semibold text-forest-deep">
                Step {stage.step}
              </span>
              <h3 className="font-heading text-lg font-medium text-ink">
                {stage.title}
              </h3>
              <p className="font-sans text-xs sm:text-sm text-muted leading-relaxed">
                {stage.description}
              </p>
            </div>
          ))}
        </div>

        <div className="space-y-4">
          <h3 className="font-heading text-xl font-medium text-ink">
            What Ozonated Water Helps Reduce on Produce
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {OZONE_BENEFITS.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.title}
                  className="rounded-card border border-line bg-cream/70 p-5 space-y-2.5"
                >
                  <div className="w-9 h-9 rounded-[10px] bg-white border border-line flex items-center justify-center text-forest">
                    <Icon className="w-4 h-4" aria-hidden="true" />
                  </div>
                  <h4 className="font-heading text-base font-medium text-ink">
                    {item.title}
                  </h4>
                  <p className="font-sans text-xs sm:text-sm text-muted leading-relaxed">
                    {item.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* SECTION 2: NITRATE GUIDE */}
      <section
        id="nitrate-guide"
        className="bg-cream border-y border-line py-14 sm:py-16 scroll-mt-24"
      >
        <div className="max-w-[1280px] mx-auto px-4 sm:px-6 space-y-8">
          <div className="max-w-2xl space-y-2">
            <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
              Residue Screening
            </span>
            <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
              Benefits vs. Risks of Nitrate in Vegetables
            </h2>
            <p className="font-sans text-sm text-muted leading-relaxed">
              Incoming fruit and vegetable batches are sampled and screened before dispatch. Natural nitrates can support health in normal amounts, while excess levels from heavy fertilizer use or poor storage can be harmful.
            </p>
          </div>

          <div className="overflow-x-auto rounded-card border border-line bg-white shadow-soft">
            <table className="w-full text-left border-collapse text-sm">
              <thead className="bg-mint/40 border-b border-line">
                <tr>
                  <th scope="col" className="px-5 py-3.5 font-semibold text-ink w-[34%]">
                    Nitrate Level
                  </th>
                  <th scope="col" className="px-5 py-3.5 font-semibold text-ink">
                    Effect on the Body
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {NITRATE_COMPARISON.map((row) => (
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
              <h3 className="font-sans text-xs sm:text-sm font-semibold uppercase tracking-wider">
                Key Risks of Excess Nitrate / Nitrite
              </h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {NITRATE_RISKS.map((risk) => (
                <div
                  key={risk.title}
                  className="rounded-[12px] bg-white/80 border border-amber-200/80 p-4 space-y-1"
                >
                  <h4 className="font-sans text-sm font-semibold text-amber-950">
                    {risk.title}
                  </h4>
                  <p className="font-sans text-xs sm:text-sm text-amber-950/90 leading-relaxed">
                    {risk.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 3: PUBLISHED NEWS CLIPPINGS GALLERY */}
      <section
        id="news-reports"
        className="max-w-[1280px] mx-auto px-4 sm:px-6 space-y-8 scroll-mt-24"
      >
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
          <div className="max-w-2xl space-y-2">
            <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
              Public Food-Safety Reports
            </span>
            <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
              Why Clean Sourcing &amp; Washing Matter
            </h2>
            <p className="font-sans text-sm text-muted leading-relaxed">
              Recent local newspaper clippings showing why polluted irrigation water, chemical adulteration, and unscreened produce require careful handling. Click any clipping to read it full-size.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          {NEWS_CLIPPINGS.map((clip, idx) => {
            const isWideFeature =
              NEWS_CLIPPINGS.length % 2 === 1 && idx === NEWS_CLIPPINGS.length - 1;
            return (
            <button
              key={clip.id}
              type="button"
              onClick={() => setSelectedIndex(idx)}
              className={`group flex flex-col text-left rounded-card border border-line bg-white overflow-hidden shadow-soft hover:shadow-floating transition-shadow focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2 cursor-pointer ${
                isWideFeature ? 'sm:col-span-2 md:flex-row' : ''
              }`}
            >
              <div
                className={`relative bg-cream overflow-hidden border-line ${
                  isWideFeature
                    ? 'aspect-[4/3] md:w-1/2 md:aspect-auto md:min-h-[260px] border-b md:border-b-0 md:border-r'
                    : 'aspect-[4/3] border-b'
                }`}
              >
                <img
                  src={clip.image}
                  alt={clip.alt}
                  loading="lazy"
                  className="w-full h-full object-cover object-top transition-transform duration-500 group-hover:scale-105"
                />
                <span className="absolute bottom-3 right-3 inline-flex items-center gap-1.5 rounded-full bg-forest-deep/85 text-white px-3 py-1.5 text-[11px] font-semibold backdrop-blur-xs">
                  <ZoomIn className="w-3.5 h-3.5" aria-hidden="true" />
                  Read Clipping
                </span>
              </div>
              <div className={`p-5 space-y-2 flex-1 flex flex-col ${isWideFeature ? 'md:justify-center md:p-7' : ''}`}>
                <div className="flex items-center justify-between gap-2 text-[11px] font-semibold uppercase tracking-wider text-forest">
                  <span>{clip.source}</span>
                  <span className="text-muted font-medium">{clip.dateLabel}</span>
                </div>
                <h3 className="font-heading text-lg font-medium text-ink leading-snug">
                  {clip.title}
                </h3>
                <p className="font-sans text-xs sm:text-sm text-muted leading-relaxed">
                  {clip.summary}
                </p>
              </div>
            </button>
            );
          })}
        </div>

        <p className="font-sans text-xs text-muted border-t border-line pt-4 leading-relaxed">
          Note: Published newspaper clippings are shared strictly for public food-safety awareness and remain credited to their respective newspapers.
        </p>
      </section>

      {/* SECTION 4: HACCP STATUS & SHOP CTA */}
      <section className="max-w-[1280px] mx-auto px-4 sm:px-6">
        <div className="rounded-card border border-line bg-white p-6 sm:p-8 flex flex-col md:flex-row md:items-center justify-between gap-6 shadow-soft">
          <div className="space-y-2 max-w-2xl">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-amber-800">
              <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" />
              HACCP Certification — In Progress
            </span>
            <h2 className="font-heading text-xl sm:text-2xl font-medium text-ink">
              HACCP-aligned hygiene practices every step of the way
            </h2>
            <p className="font-sans text-xs sm:text-sm text-muted leading-relaxed">
              Our packing stations follow sanitized, gloved handling and freshness checkpoints while our formal HACCP certification process is currently underway.
            </p>
          </div>

          <Link
            to="/shop"
            className="inline-flex items-center justify-center gap-2 rounded-[10px] bg-forest hover:bg-primary-hover text-white text-sm font-semibold px-5 h-11 shrink-0 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2"
          >
            <span>Shop Fresh Harvest</span>
            <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
        </div>
      </section>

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
            <p className="text-xs sm:text-sm text-ink leading-relaxed">
              {selectedClipping.summary}
            </p>
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handlePrevClipping}
                  aria-label="Previous clipping"
                >
                  <ChevronLeft className="w-4 h-4 mr-1" aria-hidden="true" />
                  Previous
                </Button>
                <span className="text-xs font-mono text-muted px-1">
                  {(selectedIndex ?? 0) + 1} / {NEWS_CLIPPINGS.length}
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleNextClipping}
                  aria-label="Next clipping"
                >
                  Next
                  <ChevronRight className="w-4 h-4 ml-1" aria-hidden="true" />
                </Button>
              </div>
              <Button
                type="button"
                variant="primary"
                size="sm"
                onClick={() => setSelectedIndex(null)}
              >
                Close
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default HowWeCleanPage;
