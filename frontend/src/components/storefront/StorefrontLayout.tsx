import React, { Suspense, useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import i18n, { getSavedStorefrontLanguage, syncDocumentLanguage } from '../../i18n';
import { StoreHeader } from './StoreHeader';
import { StoreFooter } from './StoreFooter';
import { MobileBottomTabBar } from './MobileBottomTabBar';
import { HelpDrawer } from './HelpDrawer';
import { DemoGuideModal } from '../common/DemoGuideModal';
import { TopProgressBar } from '../common/TopProgressBar';
import { PageTransition } from '../common/PageTransition';
import { PageLoader } from '../ui/loader';

export const StorefrontLayout: React.FC = () => {
  const { t } = useTranslation();
  useEffect(() => {
    document.documentElement.classList.add('storefront-scale');
    const lang = getSavedStorefrontLanguage();
    syncDocumentLanguage(lang);
    if (i18n.language !== lang) {
      void i18n.changeLanguage(lang);
    }
    return () => {
      document.documentElement.classList.remove('storefront-scale');
    };
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-cream text-app-text selection:bg-mint-dark selection:text-primary-dark">
      <TopProgressBar />

      <StoreHeader />

      <main className="flex-1 flex flex-col">
        <PageTransition>
          <Suspense fallback={<PageLoader label={t('common.pageLoading')} />}>
            <Outlet />
          </Suspense>
        </PageTransition>
      </main>

      <StoreFooter />

      {/* Floating Helpers */}
      <HelpDrawer />
      <DemoGuideModal />
      <MobileBottomTabBar />
    </div>
  );
};

