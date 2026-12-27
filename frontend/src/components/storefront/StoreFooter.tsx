import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { isDemoMode } from '../../lib/api/config';
import { getApprovedBusinessInfo, businessInfo } from '../../config/business';
import { Mail, Phone, MapPin } from 'lucide-react';

export const StoreFooter: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const approvedBusiness = demoMode ? businessInfo : getApprovedBusinessInfo();
  return (
    <footer className="bg-forest-deep text-white mt-auto border-t border-forest/40">
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-16 lg:py-20">
        {/* 4-COLUMN EDITORIAL FOOTER */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-12 gap-10 lg:gap-8 pb-12 border-b border-white/10">
          {/* Column 1: Brand & Note (4 cols) */}
          <div className="lg:col-span-4 space-y-4">
            <Link
              to="/"
              className="inline-flex items-center rounded-[12px] bg-white px-3 py-1.5 shadow-sm"
            >
              <img
                src="/brand/logo-full.png"
                alt="Annapurna Farm Fresh & Organics"
                className="h-11 w-auto object-contain"
              />
            </Link>
            <p className="text-sm text-white/85 max-w-sm leading-relaxed">
              {demoMode ? t('footer.demoDesc') : t('footer.apiDesc')}
            </p>
            <div className="space-y-1 pt-1">
              <p className="text-[13px] font-semibold uppercase tracking-[0.16em] text-white">
                {t('footer.servingHealth')}
              </p>
              <p className="text-[13px] font-medium uppercase tracking-[0.14em] text-lime">
                {t('footer.principles')}
              </p>
              <p className="font-hindi text-[13px] text-lime/90 font-medium pt-0.5">
                {t('footer.hindiLine')}
              </p>
            </div>
          </div>

          {/* Column 2: Shop Produce (2 cols) */}
          <div className="lg:col-span-2 space-y-3">
            <h4 className="text-[13px] font-semibold uppercase tracking-wider text-white">
              {t('footer.produceHeading')}
            </h4>
            <ul className="space-y-2.5 text-sm text-white/85">
              <li>
                <Link to="/shop" className="hover:text-white transition-colors">
                  {t('footer.allHarvests')}
                </Link>
              </li>
              <li>
                <Link to="/category/fruits" className="hover:text-white transition-colors">
                  {t('footer.freshFruits')}
                </Link>
              </li>
              <li>
                <Link to="/category/vegetables" className="hover:text-white transition-colors">
                  {t('footer.farmVegetables')}
                </Link>
              </li>
              <li>
                <Link to="/category/organics" className="hover:text-white transition-colors">
                  {t('footer.pureOrganics')}
                </Link>
              </li>
              <li>
                <Link to="/category/exotics" className="hover:text-white transition-colors">
                  {t('footer.hydroponicsExotics')}
                </Link>
              </li>
              <li>
                <Link to="/category/juices-beverages" className="hover:text-white transition-colors">
                  {t('footer.coldPressedJuices')}
                </Link>
              </li>
            </ul>
          </div>

          {/* Column 3: Company & Service (3 cols) */}
          <div className="lg:col-span-3 space-y-3">
            <h4 className="text-[13px] font-semibold uppercase tracking-wider text-white">
              {t('footer.careHeading')}
            </h4>
            <ul className="space-y-2.5 text-sm text-white/85">
              <li>
                <Link to="/orders" className="hover:text-white transition-colors">
                  {t('footer.trackOrder')}
                </Link>
              </li>
              {demoMode && (
                <>
                  <li>
                    <Link to="/wallet" className="hover:text-white transition-colors">
                      {t('footer.wallet')}
                    </Link>
                  </li>
                  <li>
                    <Link to="/referrals" className="hover:text-white transition-colors">
                      {t('footer.referEarn')}
                    </Link>
                  </li>
                </>
              )}
              <li>
                <Link to="/#news-reports" className="hover:text-white transition-colors">
                  {t('footer.howWeClean')}
                </Link>
              </li>
              <li>
                <Link to="/profile" className="hover:text-white transition-colors">
                  {t('footer.addresses')}
                </Link>
              </li>
              {demoMode && (
                <li>
                  <span className="text-white/40">{t('footer.deliveryTimings')}</span>
                </li>
              )}
            </ul>
          </div>

          {/* Column 4: Contact & Hubs (3 cols) */}
          <div className="lg:col-span-3 space-y-3">
            <h4 className="text-[13px] font-semibold uppercase tracking-wider text-white">
              {t('footer.contactHeading')}
            </h4>
            {approvedBusiness ? (
              <div className="space-y-2.5 text-sm text-white/85">
                <div className="flex items-start gap-2">
                  <MapPin className="w-4 h-4 text-lime/90 shrink-0 mt-0.5" />
                  <span>{approvedBusiness.registeredAddress}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Mail className="w-4 h-4 text-lime/90 shrink-0" />
                  <span className="text-white/85">{approvedBusiness.supportEmail}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Phone className="w-4 h-4 text-lime/90 shrink-0" />
                  <span className="text-white/85">{approvedBusiness.supportPhone}</span>
                </div>
                <div className="pt-1 text-[13px] text-white/75 font-mono">
                  {t('footer.fssaiPrefix', { lic: approvedBusiness.fssaiNumber.split(' ')[0] })}
                </div>
              </div>
            ) : (
              <p className="text-sm text-white/85 leading-relaxed">
                {t('footer.contactPlaceholder')}
              </p>
            )}
          </div>
        </div>

        {/* BOTTOM BAR: Copyright, Payment Icons & Owner Demo */}
        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between text-[13px] text-white/80 gap-4">
          <div>
            {t('footer.copyright', { year: new Date().getFullYear() })}
          </div>

          <div className="flex items-center gap-4 sm:gap-6">
            {demoMode && (
              <button
                onClick={() => window.dispatchEvent(new CustomEvent('annapurna:open-demo-guide'))}
                className="text-[13px] text-white/80 hover:text-white transition-colors"
              >
                {t('footer.demoGuide')}
              </button>
            )}

            <div className="text-[13px] text-white/80 hidden md:flex items-center gap-2">
              {demoMode ? (
                <>
                  <span>{t('footer.upi')}</span>
                  <span>•</span>
                  <span>{t('footer.cards')}</span>
                  <span>•</span>
                  <span>{t('footer.netBanking')}</span>
                  <span>•</span>
                  <span>{t('footer.cod')}</span>
                </>
              ) : (
                <span>{t('footer.cod')}</span>
              )}
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
};
export default StoreFooter;
