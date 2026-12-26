import React from 'react';
import { Link } from 'react-router-dom';
import { isDemoMode } from '../../lib/api/config';
import { getApprovedBusinessInfo, businessInfo } from '../../config/business';
import { Mail, Phone, MapPin } from 'lucide-react';

export const StoreFooter: React.FC = () => {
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
              {demoMode
                ? 'Seasonal fruits and cold-pressed kitchen essentials, harvested from regional partner growers and delivered to your doorstep across Delhi NCR.'
                : 'Seasonal fruits and cold-pressed kitchen essentials, harvested from regional partner growers. Delivery availability and charges are checked at checkout.'}
            </p>
            <div className="space-y-1 pt-1">
              <p className="text-[13px] font-semibold uppercase tracking-[0.16em] text-white">
                Serving Health
              </p>
              <p className="text-[13px] font-medium uppercase tracking-[0.14em] text-lime">
                Naturally • Scientifically • Responsibly
              </p>
              <p className="font-hindi text-[13px] text-lime/90 font-medium pt-0.5">
                अन्नपूर्णा – सबके लिए स्वस्थ और शुद्ध भोजन
              </p>
            </div>
          </div>

          {/* Column 2: Shop Produce (2 cols) */}
          <div className="lg:col-span-2 space-y-3">
            <h4 className="text-[13px] font-semibold uppercase tracking-wider text-white">
              Produce
            </h4>
            <ul className="space-y-2.5 text-sm text-white/85">
              <li>
                <Link to="/shop" className="hover:text-white transition-colors">
                  All Harvests
                </Link>
              </li>
              <li>
                <Link to="/category/fruits" className="hover:text-white transition-colors">
                  Fresh Fruits
                </Link>
              </li>
              <li>
                <Link to="/category/vegetables" className="hover:text-white transition-colors">
                  Farm Vegetables
                </Link>
              </li>
              <li>
                <Link to="/category/organics" className="hover:text-white transition-colors">
                  Pure Organics
                </Link>
              </li>
              <li>
                <Link to="/category/exotics" className="hover:text-white transition-colors">
                  Hydroponics &amp; Exotics
                </Link>
              </li>
              <li>
                <Link to="/category/juices-beverages" className="hover:text-white transition-colors">
                  Cold-Pressed Juices
                </Link>
              </li>
            </ul>
          </div>

          {/* Column 3: Company & Service (3 cols) */}
          <div className="lg:col-span-3 space-y-3">
            <h4 className="text-[13px] font-semibold uppercase tracking-wider text-white">
              Customer Care
            </h4>
            <ul className="space-y-2.5 text-sm text-white/85">
              <li>
                <Link to="/orders" className="hover:text-white transition-colors">
                  Track Existing Order
                </Link>
              </li>
              {demoMode && (
                <>
                  <li>
                    <Link to="/wallet" className="hover:text-white transition-colors">
                      Annapurna Wallet
                    </Link>
                  </li>
                  <li>
                    <Link to="/referrals" className="hover:text-white transition-colors">
                      Refer Friends &amp; Earn
                    </Link>
                  </li>
                </>
              )}
              <li>
                <Link to="/#news-reports" className="hover:text-white transition-colors">
                  How We Clean &amp; News Reports
                </Link>
              </li>
              <li>
                <Link to="/profile" className="hover:text-white transition-colors">
                  Delivery Addresses
                </Link>
              </li>
              {demoMode && (
                <li>
                  <span className="text-white/40">Delivery Timings: 6:00 AM – 9:00 AM</span>
                </li>
              )}
            </ul>
          </div>

          {/* Column 4: Contact & Hubs (3 cols) */}
          <div className="lg:col-span-3 space-y-3">
            <h4 className="text-[13px] font-semibold uppercase tracking-wider text-white">
              Contact &amp; Hubs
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
                  FSSAI Lic. {approvedBusiness.fssaiNumber.split(' ')[0]}
                </div>
              </div>
            ) : (
              <p className="text-sm text-white/85 leading-relaxed">
                Support contact details and registered business credentials will appear once finalized.
              </p>
            )}
          </div>
        </div>

        {/* BOTTOM BAR: Copyright, Payment Icons & Owner Demo */}
        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between text-[13px] text-white/80 gap-4">
          <div>
            &copy; {new Date().getFullYear()} Annapurna Farm Fresh &amp; Organics. All rights reserved.
          </div>

          <div className="flex items-center gap-4 sm:gap-6">
            {demoMode && (
              <button
                onClick={() => window.dispatchEvent(new CustomEvent('annapurna:open-demo-guide'))}
                className="text-[13px] text-white/80 hover:text-white transition-colors"
              >
                Demo Guide
              </button>
            )}

            <div className="text-[13px] text-white/80 hidden md:flex items-center gap-2">
              {demoMode ? (
                <>
                  <span>UPI</span>
                  <span>•</span>
                  <span>Cards</span>
                  <span>•</span>
                  <span>NetBanking</span>
                  <span>•</span>
                  <span>Cash on Delivery</span>
                </>
              ) : (
                <span>Cash on Delivery</span>
              )}
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
};
export default StoreFooter;
