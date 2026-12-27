import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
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

export const UspShowcaseSection: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [activeCardId, setActiveCardId] = useState<string | null>(null);

  const cards: UspCard[] = [
    {
      id: 'fresh-24h',
      tag: t('usp.cards.fresh-24h.tag'),
      title: t('usp.cards.fresh-24h.title'),
      subtitle: t('usp.cards.fresh-24h.subtitle'),
      image: '/images/banners/hero-harvest.jpg',
      alt: 'Fresh farm harvest packed within 24 hours',
      icon: Clock,
      detailTitle: t('usp.cards.fresh-24h.detailTitle'),
      detailSummary: t('usp.cards.fresh-24h.detailSummary'),
      highlights: t('usp.cards.fresh-24h.highlights', { returnObjects: true }) as string[],
    },
    {
      id: 'ozone-clean',
      tag: t('usp.cards.ozone-clean.tag'),
      title: t('usp.cards.ozone-clean.title'),
      subtitle: t('usp.cards.ozone-clean.subtitle'),
      image: '/images/hero/fresh-vegetable-basket.jpg',
      alt: 'Clean ozone-washed fresh fruits and vegetables',
      icon: Sparkles,
      detailTitle: t('usp.cards.ozone-clean.detailTitle'),
      detailSummary: t('usp.cards.ozone-clean.detailSummary'),
      removalBenefits: [
        {
          title: t('usp.cards.ozone-clean.benefits.pesticide.title'),
          description: t('usp.cards.ozone-clean.benefits.pesticide.description'),
          icon: Droplets,
        },
        {
          title: t('usp.cards.ozone-clean.benefits.bacteria.title'),
          description: t('usp.cards.ozone-clean.benefits.bacteria.description'),
          icon: ShieldCheck,
        },
        {
          title: t('usp.cards.ozone-clean.benefits.molds.title'),
          description: t('usp.cards.ozone-clean.benefits.molds.description'),
          icon: Leaf,
        },
        {
          title: t('usp.cards.ozone-clean.benefits.waxes.title'),
          description: t('usp.cards.ozone-clean.benefits.waxes.description'),
          icon: Sparkles,
        },
      ],
      highlightsHeading: t('usp.cards.ozone-clean.highlightsHeading'),
      highlights: t('usp.cards.ozone-clean.highlights', { returnObjects: true }) as string[],
    },
    {
      id: 'nitrate-tested',
      tag: t('usp.cards.nitrate-tested.tag'),
      title: t('usp.cards.nitrate-tested.title'),
      subtitle: t('usp.cards.nitrate-tested.subtitle'),
      image: '/images/categories/organics.jpg',
      alt: 'Nitrate and residue tested organic fruits and vegetables',
      icon: FlaskConical,
      detailTitle: t('usp.cards.nitrate-tested.detailTitle'),
      detailSummary: t('usp.cards.nitrate-tested.detailSummary'),
      nitrateComparison: [
        {
          level: t('usp.cards.nitrate-tested.comparison.goodLevel'),
          tone: 'good',
          effect: t('usp.cards.nitrate-tested.comparison.goodEffect'),
        },
        {
          level: t('usp.cards.nitrate-tested.comparison.riskLevel'),
          tone: 'risk',
          effect: t('usp.cards.nitrate-tested.comparison.riskEffect'),
        },
      ],
      nitrateRisks: [
        {
          title: t('usp.cards.nitrate-tested.risks.blueBabyTitle'),
          description: t('usp.cards.nitrate-tested.risks.blueBabyDesc'),
        },
        {
          title: t('usp.cards.nitrate-tested.risks.cancerTitle'),
          description: t('usp.cards.nitrate-tested.risks.cancerDesc'),
        },
      ],
      highlightsHeading: t('usp.cards.nitrate-tested.highlightsHeading'),
      highlights: t('usp.cards.nitrate-tested.highlights', { returnObjects: true }) as string[],
    },
    {
      id: 'haccp-hygiene',
      tag: t('usp.cards.haccp-hygiene.tag'),
      title: t('usp.cards.haccp-hygiene.title'),
      subtitle: t('usp.cards.haccp-hygiene.subtitle'),
      image: '/images/categories/vegetables.jpg',
      alt: 'Hygienic farm produce handling and HACCP quality checks',
      icon: ShieldCheck,
      detailTitle: t('usp.cards.haccp-hygiene.detailTitle'),
      detailSummary: t('usp.cards.haccp-hygiene.detailSummary'),
      highlights: t('usp.cards.haccp-hygiene.highlights', { returnObjects: true }) as string[],
    },
  ];

  const activeCard = activeCardId ? cards.find((c) => c.id === activeCardId) ?? null : null;

  return (
    <section
      aria-label={t('usp.ariaLabel')}
      className="max-w-[1536px] w-full mx-auto px-4 sm:px-6 lg:px-8 xl:px-12"
    >
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 mb-6">
        <div>
          <span className="text-[12px] font-semibold uppercase tracking-eyebrow text-forest">
            {t('usp.eyebrow')}
          </span>
          <h2 className="font-heading text-2xl sm:text-3xl font-medium text-ink mt-1">
            {t('usp.heading')}
          </h2>
        </div>
        <p className="font-sans text-[14px] text-ink/75">
          {t('usp.subheading')}
        </p>
      </div>

      <div className="flex sm:grid sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 overflow-x-auto sm:overflow-visible snap-x snap-mandatory no-scrollbar pb-1">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <button
              key={card.id}
              type="button"
              onClick={() => setActiveCardId(card.id)}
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
        onClose={() => setActiveCardId(null)}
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
                  {t('usp.ozonationHeading')}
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
                  {t('usp.nitrateTableHeading')}
                </h4>
                <div className="overflow-x-auto rounded-[12px] border border-line">
                  <table className="w-full text-left border-collapse text-xs sm:text-sm">
                    <thead className="bg-cream border-b border-line">
                      <tr>
                        <th scope="col" className="px-3.5 py-2.5 font-semibold text-ink w-[38%]">
                          {t('usp.nitrateLevelCol')}
                        </th>
                        <th scope="col" className="px-3.5 py-2.5 font-semibold text-ink">
                          {t('usp.nitrateEffectCol')}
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
                    {t('usp.nitrateRisksHeading')}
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
                onClick={() => setActiveCardId(null)}
              >
                {t('usp.close')}
              </Button>
              <button
                type="button"
                onClick={() => {
                  setActiveCardId(null);
                  navigate('/shop');
                }}
                className="inline-flex items-center justify-center gap-1.5 h-9 px-4 rounded-[10px] bg-forest text-white text-xs font-semibold hover:bg-primary-hover transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-forest focus-visible:ring-offset-2"
              >
                <span>{t('usp.shopFreshHarvest')}</span>
                <ArrowRight aria-hidden="true" className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </Modal>
    </section>
  );
};
