import React from 'react';
import { NavLink, Link } from 'react-router-dom';
import {
  LayoutDashboard,
  Package,
  ShoppingBag,
  Boxes,
  Users,
  Wallet,
  Gift,
  BarChart3,
  ShieldCheck,
  MapPin,
  QrCode,
  X,
  ArrowUpRight,
} from 'lucide-react';
import { useAppStore } from '../../store/AppStoreContext';
import { isDemoMode } from '../../lib/api/config';
import { cn } from '../../lib/utils';

export interface AdminSidebarProps {
  onCloseMobile?: () => void;
}

interface AdminNavItem {
  to: string;
  label: string;
  icon: React.ElementType;
  exact?: boolean;
  badge?: number;
}

export const AdminSidebar: React.FC<AdminSidebarProps> = ({ onCloseMobile }) =>
  isDemoMode() ? (
    <DemoAdminSidebar onCloseMobile={onCloseMobile} />
  ) : (
    <ApiAdminSidebar onCloseMobile={onCloseMobile} />
  );

const DemoAdminSidebar: React.FC<AdminSidebarProps> = ({ onCloseMobile }) => {
  const { lowStockProducts, pendingOrdersCount } = useAppStore();

  const navItems: AdminNavItem[] = [
    { to: '/admin', label: 'Dashboard', icon: LayoutDashboard, exact: true },
    { to: '/admin/products', label: 'Produce Catalog', icon: Package },
    {
      to: '/admin/orders',
      label: 'Orders',
      icon: ShoppingBag,
      badge: pendingOrdersCount > 0 ? pendingOrdersCount : undefined,
    },
    {
      to: '/admin/inventory',
      label: 'Inventory',
      icon: Boxes,
      badge: lowStockProducts.length > 0 ? lowStockProducts.length : undefined,
    },
    { to: '/admin/customers', label: 'Customers', icon: Users },
    { to: '/admin/wallet', label: 'Wallet Ledger', icon: Wallet },
    { to: '/admin/referrals', label: 'Referrals', icon: Gift },
    { to: '/admin/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/admin/delivery', label: 'Delivery & PINs', icon: MapPin },
    { to: '/admin/settings', label: 'Payment & UPI QR', icon: QrCode },
    { to: '/admin/audit', label: 'Audit & Alerts', icon: ShieldCheck },
  ];

  return <AdminSidebarView navItems={navItems} onCloseMobile={onCloseMobile} />;
};

const ApiAdminSidebar: React.FC<AdminSidebarProps> = ({ onCloseMobile }) => {
  const navItems: AdminNavItem[] = [
    { to: '/admin', label: 'Dashboard', icon: LayoutDashboard, exact: true },
    { to: '/admin/products', label: 'Produce Catalog', icon: Package },
    { to: '/admin/orders', label: 'Orders', icon: ShoppingBag },
    { to: '/admin/inventory', label: 'Inventory', icon: Boxes },
    { to: '/admin/customers', label: 'Customers', icon: Users },
    { to: '/admin/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/admin/delivery', label: 'Delivery & PINs', icon: MapPin },
    { to: '/admin/settings', label: 'Payment & UPI QR', icon: QrCode },
    { to: '/admin/audit', label: 'Audit & Alerts', icon: ShieldCheck },
  ];

  return <AdminSidebarView navItems={navItems} onCloseMobile={onCloseMobile} />;
};

const AdminSidebarView: React.FC<{
  navItems: AdminNavItem[];
  onCloseMobile?: () => void;
}> = ({ navItems, onCloseMobile }) => {

  return (
    <aside className="w-[240px] bg-forest-deep text-[#DDE6D6] h-full flex flex-col shrink-0 select-none">
      {/* Admin Header with Brand Logo */}
      <div className="h-16 px-4 bg-white border-b border-r border-line flex items-center justify-center relative shrink-0">
        <Link to="/admin" className="flex items-center justify-center">
          <img
            src="/brand/logo-simple.png"
            alt="Annapurna Farm Fresh & Organics"
            className="h-11 w-auto object-contain"
          />
        </Link>

        {onCloseMobile && (
          <button
            onClick={onCloseMobile}
            className="lg:hidden absolute right-3 p-1.5 rounded text-ink/70 hover:text-ink hover:bg-black/5"
            aria-label="Close sidebar"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      <div className="flex-1 flex flex-col justify-between border-r border-[#144723]">
        {/* Navigation List */}
        <nav className="p-3 space-y-0.5">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.exact}
                onClick={onCloseMobile}
                className={({ isActive }) =>
                  cn(
                    'relative flex items-center justify-between min-h-[44px] lg:min-h-0 lg:h-9 px-3 rounded-[8px] text-[13px] font-normal transition-colors group',
                    isActive
                      ? 'bg-[#C6E08D]/12 text-white font-medium before:absolute before:left-0 before:top-1.5 before:bottom-1.5 before:w-[3px] before:rounded-r before:bg-lime'
                      : 'text-[#DDE6D6]/80 hover:bg-white/5 hover:text-white'
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <div className="flex items-center gap-2.5">
                      <Icon
                        className={cn(
                          'w-4 h-4 stroke-[1.75]',
                          isActive ? 'text-lime' : 'text-[#DDE6D6]/70 group-hover:text-white'
                        )}
                      />
                      <span>{item.label}</span>
                    </div>

                    {item.badge !== undefined && (
                      <span
                        className={cn(
                          'text-[10px] font-mono font-medium px-1.5 py-0.2 rounded-full border',
                          isActive
                            ? 'bg-lime text-forest-deep border-lime font-bold'
                            : 'bg-white/10 text-white border-white/20'
                        )}
                      >
                        {item.badge}
                      </span>
                    )}
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        {/* Sidebar Footer Link */}
        <div className="p-3 border-t border-[#144723] space-y-2">
          <Link
            to="/"
            className="w-full flex items-center justify-between h-9 px-3 rounded-[8px] text-[12px] text-[#DDE6D6]/80 hover:text-white hover:bg-white/5 transition-colors font-mono group"
          >
            <span>View Storefront</span>
            <ArrowUpRight className="w-3.5 h-3.5 text-[#DDE6D6]/60 group-hover:text-lime" />
          </Link>
          <p className="text-[10px] text-[#DDE6D6]/40 text-center font-mono">
            Annapurna v1.0 · Owner
          </p>
        </div>
      </div>
    </aside>
  );
};
