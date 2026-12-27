import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  CheckCircle2,
  Clock,
  Droplets,
  FlaskConical,
  Leaf,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';

interface RemovalBenefit {
  title: string;
  description: string;
  icon: React.ElementType;
}

interface ComparisonRow {
  level: string;
  tone: 'good' | 'risk';
  effect: string;
}

interface UspCard {
  id: string;
  tag: string;
  title: string;
  subtitle: string;
  image: string;
  alt: string;
  icon: React.ElementType;
  detailTitle: string;
  detailSummary: string;
  highlightsHeading?: string;
  highlights: string[];
  removalBenefits?: RemovalBenefit[];
  nitrateComparison?: ComparisonRow[];
  nitrateRisks?: { title: string; description: string }[];
}

const USP_CARDS: UspCard[] = [
  {
    id: 'fresh-24h',
    tag: 'Farm to Door',
    title: 'Fresh',
    subtitle: 'Harvested & delivered within 24 hours',
    image: '/images/banners/hero-harvest.jpg',
    alt: 'Fresh farm harvest packed within 24 hours',
    icon: Clock,
    detailTitle: 'Fresh — Delivered Within 24 Hours',
    detailSummary:
      'Produce is harvested in the morning and routed quickly through our cold-sorting hub so it reaches your kitchen at peak freshness.',
    highlights: [
      'Early-morning harvest from partner farms',
      'Same-day sorting, grading, and hygienic packing',
      'Delivered in your chosen Asia/Kolkata time slot within 24 hours',
    ],
  },
  {
    id: 'ozone-clean',
    tag: 'Triple-Stage Wash',
    title: 'Ozone Clean',
    subtitle: 'Triple-stage chilled ozone bubble wash',
    image: '/images/hero/fresh-vegetable-basket.jpg',
    alt: 'Clean ozone-washed fresh fruits and vegetables',
    icon: Sparkles,
    detailTitle: 'Ozone Clean — Triple-Stage Wash',
    detailSummary:
      'Ozonated water infuses clean tap water with dissolved ozone for gentle bubble washing of fresh fruits and vegetables. It helps clean produce surfaces thoroughly and extends freshness without leaving harsh chemical residues.',
    removalBenefits: [
      {
        title: 'Pesticide Residues',
        description:
          'Helps break down common surface pesticide compounds such as organophosphates and carbamates, reaching crevices a plain water rinse often misses.',
        icon: Droplets,
      },
      {
        title: 'Bacteria & Pathogens',
        description:
          'Helps reduce common surface bacteria and pathogens such as E. coli, Salmonella, and Listeria on fresh produce.',
        icon: ShieldCheck,
      },
      {
        title: 'Molds & Fungi',
        description:
          'Targets surface mold spores and fungi that cause early spoilage and can be sources of mycotoxins on fresh fruits and vegetables.',
        icon: Leaf,
      },
      {
        title: 'Waxes & Surface Coatings',
        description:
          'Helps break down and wash away food-grade waxes and surface coatings commonly applied to conventionally grown produce.',
        icon: Sparkles,
      },
    ],
    highlightsHeading: 'Our 3-Stage Washing Process',
    highlights: [
      'Pre-rinse in filtered chilled water to remove soil and field debris',
      'Food-grade dissolved ozone bubble wash stage for fruits and vegetables',
      'Clean air-drying in sanitized crates before hygienic packing',
    ],
  },
  {
    id: 'nitrate-tested',
    tag: 'Residue Screening',
    title: 'Nitrate Tested',
    subtitle: 'Batch-checked for safe nitrate levels',
    image: '/images/categories/organics.jpg',
    alt: 'Nitrate and residue tested organic fruits and vegetables',
    icon: FlaskConical,
    detailTitle: 'Nitrate & Residue Screening',
    detailSummary:
      'Incoming fruit and vegetable batches are sampled and screened before dispatch. Natural nitrates can support health in normal amounts, while excess levels from heavy fertilizer use or poor storage can turn harmful.',
    nitrateComparison: [
      {
        level: 'Normal Natural Levels (Benefits)',
        tone: 'good',
        effect:
          'Natural nitrates in fresh vegetables convert to Nitric Oxide in the body, which helps relax blood vessels, support healthy blood pressure (BP), and promote heart health.',
      },
      {
        level: 'Excess Levels (Risks)',
        tone: 'risk',
        effect:
          'When farms overuse urea or chemical fertilizers, or produce is stale and poorly stored, nitrate can convert into nitrite.',
      },
    ],
    nitrateRisks: [
      {
        title: 'Blue Baby Syndrome (Methemoglobinemia)',
        description:
          'In infants (especially under 6 months), excess nitrate reduces the blood’s ability to carry oxygen, which can cause bluish skin.',
      },
      {
        title: 'Long-Term Cancer Risk',
        description:
          'Excess nitrite can combine with certain compounds in the stomach to form nitrosamines, which are linked to a higher long-term risk of stomach and intestinal cancers.',
      },
    ],
    highlightsHeading: 'How We Screen Produce',
    highlights: [
      'Batch-level nitrate and surface residue screening before dispatch',
      'Non-compliant lots held back from customer orders',
      'Focused on safer everyday fruits and vegetables for families',
    ],
  },
  {
    id: 'haccp-hygiene',
    tag: 'In Progress',
    title: 'HACCP',
    subtitle: 'HACCP-aligned hygiene & quality checks',
    image: '/images/categories/vegetables.jpg',
    alt: 'Hygienic farm produce handling and HACCP quality checks',
    icon: ShieldCheck,
    detailTitle: 'HACCP-Aligned Quality & Hygiene',
    detailSummary:
      'Our handling workflow follows Hazard Analysis and Critical Control Points (HACCP) hygiene practices, with formal certification currently in progress.',
    highlights: [
      'Sanitized packing stations and gloved produce handling',
      'Temperature and freshness checkpoints across sorting',
      'Formal HACCP certification process currently underway',
    ],
  },
];

export const UspShowcaseSection: React.FC = () => {
  const navigate = useNavigate();
  const [activeCard, setActiveCard] = useState<UspCard | null>(null);

  return (
    <section
      aria-label="Our Quality Standards"
      className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
    >
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 mb-6">
        <div>
          <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
            Our Quality Promise
          </span>
          <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink mt-1">
            Clean, tested &amp; delivered within 24 hours
          </h2>
        </div>
        <p className="font-sans text-[14px] text-ink/75">
          Click any card to view how we handle your harvest
        </p>
      </div>

      <div className="flex sm:grid sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 overflow-x-auto sm:overflow-visible snap-x snap-mandatory no-scrollbar pb-1">
        {USP_CARDS.map((card) => {
          const Icon = card.icon;
          return (
            <button
              key={card.id}
              type="button"
              onClick={() => setActiveCard(card)}
              className="group relative w-[75vw] max-w-[290px] sm:w-auto sm:max-w-none shrink-0 snap-start aspect-[4/4.2] sm:aspect-[4/4.5] rounded-[16px] overflow-hidden border border-line bg-forest-deep shadow-soft text-left cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2"
            >
              <img
                src={card.image}
                alt={card.alt}
                loading="lazy"
                className="absolute inset-0 w-full h-full object-cover object-center transition-transform duration-500 group-hover:scale-105"
              />
              <div
                aria-hidden="true"
                className="absolute inset-0 bg-gradient-to-t from-black/85 via-black/35 to-black/10"
              />

              <div className="relative h-full p-3.5 sm:p-5 flex flex-col justify-between text-white">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 backdrop-blur-sm border border-white/25 px-2.5 py-1 text-[12px] font-semibold uppercase tracking-wider text-white">
                    {card.tag}
                  </span>
                  <span
                    aria-hidden="true"
                    className="w-7 h-7 rounded-full bg-white/15 backdrop-blur-sm border border-white/25 flex items-center justify-center opacity-80 group-hover:opacity-100 group-hover:bg-white/25 transition-all"
                  >
                    <ArrowRight className="w-3.5 h-3.5 text-white transition-transform group-hover:translate-x-0.5" />
                  </span>
                </div>

                <div className="flex items-start gap-2.5 sm:gap-3">
                  <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-[10px] bg-white/15 backdrop-blur-sm border border-white/25 flex items-center justify-center shrink-0 mt-0.5">
                    <Icon aria-hidden="true" className="w-4 h-4 sm:w-5 sm:h-5 text-lime stroke-[1.75]" />
                  </div>
                  <div className="min-w-0">
                    <h3 className="font-heading text-base sm:text-xl font-medium leading-tight text-white">
                      {card.title}
                    </h3>
                    <p className="font-sans text-[13px] sm:text-[14px] text-white/95 leading-snug mt-0.5">
                      {card.subtitle}
                    </p>
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      <Modal
        isOpen={Boolean(activeCard)}
        onClose={() => setActiveCard(null)}
        title={activeCard?.detailTitle}
        maxWidth={
          activeCard?.id === 'ozone-clean' || activeCard?.id === 'nitrate-tested'
            ? 'lg'
            : 'md'
        }
      >
        {activeCard && (
          <div className="space-y-4 font-sans">
            <div className="relative h-40 rounded-[12px] overflow-hidden border border-line">
              <img
                src={activeCard.image}
                alt={activeCard.alt}
                className="w-full h-full object-cover"
              />
              <div
                aria-hidden="true"
                className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent"
              />
              <span className="absolute bottom-3 left-3 inline-flex items-center rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-forest-deep">
                {activeCard.tag}
              </span>
            </div>

            <p className="text-sm text-ink leading-relaxed">
              {activeCard.detailSummary}
            </p>

            {activeCard.removalBenefits && (
              <div className="space-y-2.5">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-forest">
                  What Ozonated Water Helps Reduce on Fruits &amp; Vegetables
                </h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {activeCard.removalBenefits.map((benefit) => {
                    const BenefitIcon = benefit.icon;
                    return (
                      <div
                        key={benefit.title}
                        className="rounded-[12px] border border-line bg-cream/70 p-3 space-y-1"
                      >
                        <div className="flex items-center gap-2 text-forest-deep">
                          <BenefitIcon
                            aria-hidden="true"
                            className="w-4 h-4 text-forest shrink-0"
                          />
                          <h5 className="text-sm font-semibold leading-snug">
                            {benefit.title}
                          </h5>
                        </div>
                        <p className="text-xs text-muted leading-relaxed">
                          {benefit.description}
                        </p>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {activeCard.nitrateComparison && (
              <div className="space-y-2.5">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-forest">
                  Benefits vs. Risks: Normal vs. Excess Nitrate
                </h4>
                <div className="overflow-x-auto rounded-[12px] border border-line">
                  <table className="w-full text-left border-collapse text-xs sm:text-sm">
                    <thead className="bg-cream border-b border-line">
                      <tr>
                        <th scope="col" className="px-3.5 py-2.5 font-semibold text-ink w-[38%]">
                          Level
                        </th>
                        <th scope="col" className="px-3.5 py-2.5 font-semibold text-ink">
                          Effect on the Body
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line bg-surface">
                      {activeCard.nitrateComparison.map((row) => (
                        <tr key={row.level}>
                          <td
                            className={`px-3.5 py-3 align-top font-semibold ${
                              row.tone === 'good' ? 'text-forest' : 'text-amber-800'
                            }`}
                          >
                            {row.level}
                          </td>
                          <td className="px-3.5 py-3 align-top text-ink leading-relaxed">
                            {row.effect}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {activeCard.nitrateRisks && (
              <div className="rounded-[12px] border border-amber-200 bg-amber-50/70 p-4 space-y-2.5">
                <div className="flex items-center gap-2 text-amber-900">
                  <ShieldAlert aria-hidden="true" className="w-4 h-4 shrink-0" />
                  <h4 className="text-xs font-semibold uppercase tracking-wider">
                    Key Risks of Excess Nitrate / Nitrite
                  </h4>
                </div>
                <ul className="space-y-2">
                  {activeCard.nitrateRisks.map((risk) => (
                    <li key={risk.title} className="text-xs sm:text-sm text-amber-950 leading-relaxed">
                      <span className="font-semibold">{risk.title}:</span>{' '}
                      {risk.description}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="space-y-2">
              {activeCard.highlightsHeading && (
                <h4 className="text-xs font-semibold uppercase tracking-wider text-forest">
                  {activeCard.highlightsHeading}
                </h4>
              )}
              <ul className="space-y-2.5 bg-cream rounded-[12px] border border-line p-4">
                {activeCard.highlights.map((point) => (
                  <li key={point} className="flex items-start gap-2.5 text-sm text-ink">
                    <CheckCircle2
                      aria-hidden="true"
                      className="w-4 h-4 text-forest shrink-0 mt-0.5"
                    />
                    <span>{point}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="flex items-center justify-end gap-2 pt-1">
              <Button
                variant="outline"
                size="sm"
                type="button"
                onClick={() => setActiveCard(null)}
              >
                Close
              </Button>
              <button
                type="button"
                onClick={() => {
                  setActiveCard(null);
                  navigate('/shop');
                }}
                className="inline-flex items-center justify-center gap-1.5 h-9 px-4 rounded-[10px] bg-forest text-white text-xs font-semibold hover:bg-primary-hover transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2"
              >
                <span>Shop Fresh Harvest</span>
                <ArrowRight aria-hidden="true" className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </Modal>
    </section>
  );
};
