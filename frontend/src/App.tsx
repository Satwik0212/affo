import React, { Suspense, lazy, useState } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { AnimatePresence } from 'framer-motion';
import { StorefrontLayout } from './components/storefront/StorefrontLayout';
import { AdminLayout } from './components/admin/AdminLayout';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import { ColdStartBanner } from './components/common/ColdStartBanner';
import { ScrollToTop } from './components/common/ScrollToTop';
import { getConfigError } from './lib/api/config';
import { ToastProvider } from './components/ui/Toast';
import { PageLoader } from './components/ui/loader';
import { AppStoreProvider } from './store/AppStoreContext';
import Preloader from './components/Preloader';

// Customer Pages (Lazy loaded for optimal performance)
const HomePage = lazy(() => import('./pages/store/HomePage').then((m) => ({ default: m.HomePage })));
const ShopPage = lazy(() => import('./pages/store/ShopPage').then((m) => ({ default: m.ShopPage })));
const CategoryPage = lazy(() => import('./pages/store/CategoryPage').then((m) => ({ default: m.CategoryPage })));
const ProductDetailPage = lazy(() => import('./pages/store/ProductDetailPage').then((m) => ({ default: m.ProductDetailPage })));
const CartPage = lazy(() => import('./pages/store/CartPage').then((m) => ({ default: m.CartPage })));
const CheckoutPage = lazy(() => import('./pages/store/CheckoutPage').then((m) => ({ default: m.CheckoutPage })));
const OrderSuccessPage = lazy(() => import('./pages/store/OrderSuccessPage').then((m) => ({ default: m.OrderSuccessPage })));
const AccountPage = lazy(() => import('./pages/store/AccountPage').then((m) => ({ default: m.AccountPage })));
const LoginPage = lazy(() => import('./pages/store/LoginPage').then((m) => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./pages/store/RegisterPage').then((m) => ({ default: m.RegisterPage })));
const OrdersPage = lazy(() => import('./pages/store/OrdersPage').then((m) => ({ default: m.OrdersPage })));
const OrderDetailPage = lazy(() => import('./pages/store/OrderDetailPage').then((m) => ({ default: m.OrderDetailPage })));
const WalletPage = lazy(() => import('./pages/store/WalletPage').then((m) => ({ default: m.WalletPage })));
const ReferralsPage = lazy(() => import('./pages/store/ReferralsPage').then((m) => ({ default: m.ReferralsPage })));
const ProfilePage = lazy(() => import('./pages/store/ProfilePage').then((m) => ({ default: m.ProfilePage })));
const NotFoundPage = lazy(() => import('./pages/NotFoundPage').then((m) => ({ default: m.NotFoundPage })));

// Admin Pages (Lazy loaded)
const AdminLoginPage = lazy(() => import('./pages/admin/AdminLoginPage').then((m) => ({ default: m.AdminLoginPage })));
const AdminDashboardPage = lazy(() => import('./pages/admin/AdminDashboardPage').then((m) => ({ default: m.AdminDashboardPage })));
const AdminProductsPage = lazy(() => import('./pages/admin/AdminProductsPage').then((m) => ({ default: m.AdminProductsPage })));
const AdminProductNewPage = lazy(() => import('./pages/admin/AdminProductNewPage').then((m) => ({ default: m.AdminProductNewPage })));
const AdminProductEditPage = lazy(() => import('./pages/admin/AdminProductEditPage').then((m) => ({ default: m.AdminProductEditPage })));
const AdminOrdersPage = lazy(() => import('./pages/admin/AdminOrdersPage').then((m) => ({ default: m.AdminOrdersPage })));
const AdminOrderDetailPage = lazy(() => import('./pages/admin/AdminOrderDetailPage').then((m) => ({ default: m.AdminOrderDetailPage })));
const AdminInventoryPage = lazy(() => import('./pages/admin/AdminInventoryPage').then((m) => ({ default: m.AdminInventoryPage })));
const AdminCustomersPage = lazy(() => import('./pages/admin/AdminCustomersPage').then((m) => ({ default: m.AdminCustomersPage })));
const AdminWalletPage = lazy(() => import('./pages/admin/AdminWalletPage').then((m) => ({ default: m.AdminWalletPage })));
const AdminReferralsPage = lazy(() => import('./pages/admin/AdminReferralsPage').then((m) => ({ default: m.AdminReferralsPage })));
const AdminAnalyticsPage = lazy(() => import('./pages/admin/AdminAnalyticsPage').then((m) => ({ default: m.AdminAnalyticsPage })));
const AdminAuditPage = lazy(() => import('./pages/admin/AdminAuditPage').then((m) => ({ default: m.AdminAuditPage })));
const AdminDeliveryPage = lazy(() => import('./pages/admin/AdminDeliveryPage').then((m) => ({ default: m.AdminDeliveryPage })));
const AdminPaymentSettingsPage = lazy(() => import('./pages/admin/AdminPaymentSettingsPage').then((m) => ({ default: m.AdminPaymentSettingsPage })));

export const ConfigurationErrorView: React.FC<{ message: string }> = ({ message }) => (
  <main
    role="alert"
    className="min-h-screen bg-cream text-ink flex items-center justify-center p-6"
  >
    <div className="max-w-lg w-full bg-white rounded-card border border-line p-8 space-y-3 shadow-soft">
      <h1 className="font-heading text-2xl font-normal text-ink">
        Application Configuration Error
      </h1>
      <p className="font-sans text-sm text-muted leading-relaxed">{message}</p>
      <p className="font-sans text-xs text-muted">
        Please check your deployment build settings and try again.
      </p>
    </div>
  </main>
);

const PRELOADER_SESSION_KEY = 'annapurna_preloader_seen';

function shouldShowPreloader(): boolean {
  try {
    return window.sessionStorage.getItem(PRELOADER_SESSION_KEY) !== '1';
  } catch {
    return false;
  }
}

export const App: React.FC = () => {
  const [loading, setLoading] = useState(shouldShowPreloader);
  const configError = getConfigError();

  if (configError) {
    return <ConfigurationErrorView message={configError} />;
  }

  return (
    <>
      <AnimatePresence>
        {loading && (
          <Preloader
            onDone={() => {
              try {
                window.sessionStorage.setItem(PRELOADER_SESSION_KEY, '1');
              } catch {
                // Ignore storage errors (private mode / restricted context)
              }
              setLoading(false);
            }}
          />
        )}
      </AnimatePresence>

      <AppStoreProvider>
        <ToastProvider>
          <ColdStartBanner />
          <ErrorBoundary>
            <ScrollToTop />
            <Suspense fallback={<PageLoader fullScreen />}>
              <Routes>
              {/* Customer Storefront Routes */}
              <Route path="/" element={<StorefrontLayout />}>
                <Route index element={<HomePage />} />
                <Route path="shop" element={<ShopPage />} />
                <Route path="category/:slug" element={<CategoryPage />} />
                <Route path="product/:productId" element={<ProductDetailPage />} />
                <Route path="cart" element={<CartPage />} />
                <Route path="checkout" element={<CheckoutPage />} />
                <Route path="order-success/:orderId" element={<OrderSuccessPage />} />
                <Route path="account" element={<AccountPage />} />
                <Route path="login" element={<LoginPage />} />
                <Route path="register" element={<RegisterPage />} />
                <Route path="orders" element={<OrdersPage />} />
                <Route path="orders/:orderId" element={<OrderDetailPage />} />
                <Route path="wallet" element={<WalletPage />} />
                <Route path="referrals" element={<ReferralsPage />} />
                <Route path="profile" element={<ProfilePage />} />
                <Route path="how-we-clean" element={<Navigate to="/#news-reports" replace />} />
                <Route path="*" element={<NotFoundPage />} />
              </Route>

              {/* Admin Login */}
              <Route path="/admin/login" element={<AdminLoginPage />} />

              {/* Admin Dashboard Protected Routes */}
              <Route path="/admin" element={<AdminLayout />}>
                <Route index element={<AdminDashboardPage />} />
                <Route path="products" element={<AdminProductsPage />} />
                <Route path="products/new" element={<AdminProductNewPage />} />
                <Route path="products/:productId/edit" element={<AdminProductEditPage />} />
                <Route path="orders" element={<AdminOrdersPage />} />
                <Route path="orders/:orderId" element={<AdminOrderDetailPage />} />
                <Route path="inventory" element={<AdminInventoryPage />} />
                <Route path="customers" element={<AdminCustomersPage />} />
                <Route path="wallet" element={<AdminWalletPage />} />
                <Route path="referrals" element={<AdminReferralsPage />} />
                <Route path="analytics" element={<AdminAnalyticsPage />} />
                <Route path="audit" element={<AdminAuditPage />} />
                <Route path="delivery" element={<AdminDeliveryPage />} />
                <Route path="settings" element={<AdminPaymentSettingsPage />} />
                <Route path="*" element={<NotFoundPage />} />
              </Route>
            </Routes>
            </Suspense>
          </ErrorBoundary>
        </ToastProvider>
      </AppStoreProvider>
    </>
  );
};

export default App;
