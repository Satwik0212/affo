import React, { useEffect, useState } from 'react';
import { NavLink } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Home, Compass, ShoppingBag, Wallet, User } from 'lucide-react';
import '../../i18n';
import { isDemoMode } from '../../lib/api/config';
import { ordersApi } from '../../lib/api/orders';
import { useAppStore } from '../../store/AppStoreContext';
import { cn } from '../../lib/utils';

export const MobileBottomTabBar: React.FC = () =>
  isDemoMode() ? <DemoMobileBottomTabBar /> : <ApiMobileBottomTabBar />;

const DemoMobileBottomTabBar: React.FC = () => {
  const { t } = useTranslation();
  const { cartCount } = useAppStore();
  const tabs = [
    { to: '/', label: t('mobileNav.home'), icon: Home },
    { to: '/shop', label: t('mobileNav.shop'), icon: Compass },
    { to: '/cart', label: t('mobileNav.cart'), icon: ShoppingBag, badge: cartCount },
    { to: '/wallet', label: t('mobileNav.wallet'), icon: Wallet },
    { to: '/account', label: t('mobileNav.account'), icon: User },
  ];
  return <MobileTabBarView tabs={tabs} />;
};

const ApiMobileBottomTabBar: React.FC = () => {
  const { t } = useTranslation();
  const [apiCartCount, setApiCartCount] = useState(0);

  useEffect(() => {
    let cancelled = false;
    ordersApi
      .getCart()
      .then((res) => {
        if (!cancelled) {
          setApiCartCount(res.items.reduce((sum, item) => sum + item.quantity, 0));
        }
      })
      .catch(() => {
        if (!cancelled) setApiCartCount(0);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const tabs = [
    { to: '/', label: t('mobileNav.home'), icon: Home },
    { to: '/shop', label: t('mobileNav.shop'), icon: Compass },
    { to: '/cart', label: t('mobileNav.cart'), icon: ShoppingBag, badge: apiCartCount },
    { to: '/account', label: t('mobileNav.account'), icon: User },
  ];
  return <MobileTabBarView tabs={tabs} />;
};

interface TabItem {
  to: string;
  label: string;
  icon: React.ElementType;
  badge?: number;
}

const MobileTabBarView: React.FC<{ tabs: TabItem[] }> = ({ tabs }) => {
  const { t } = useTranslation();

  return (
    <nav
      aria-label={t('mobileNav.ariaLabel')}
      className="fixed bottom-0 left-0 right-0 z-40 bg-white border-t border-line sm:hidden flex items-center justify-around py-2 px-1 safe-bottom"
    >
      {tabs.map((tab) => {
        const Icon = tab.icon;
        return (
          <NavLink
            key={tab.to}
            to={tab.to}
            className={({ isActive }) =>
              cn(
                'flex flex-col items-center justify-center py-1 px-2 text-[11px] font-medium transition-colors relative min-w-[56px]',
                isActive ? 'text-forest font-semibold' : 'text-muted hover:text-ink'
              )
            }
          >
            {({ isActive }) => (
              <>
                <div className="relative">
                  <Icon className={cn('w-5 h-5 mb-0.5 stroke-[1.5]', isActive && 'text-forest')} />
                  {tab.badge && tab.badge > 0 ? (
                    <span className="absolute -top-1.5 -right-2 bg-red text-white text-[9px] font-semibold w-4 h-4 rounded-full flex items-center justify-center">
                      {tab.badge}
                    </span>
                  ) : null}
                </div>
                <span className="whitespace-nowrap">{tab.label}</span>
              </>
            )}
          </NavLink>
        );
      })}
    </nav>
  );
};
export default MobileBottomTabBar;
