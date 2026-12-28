import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { translateApiError } from '../../i18n/formatters';
import { ArrowRight, Lock, Mail } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { authApi } from '../../lib/api/auth';
import { isDemoMode } from '../../lib/api/config';

export const LoginPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname || '/account';

  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<{ identifier?: string; password?: string }>({});
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  const validate = (): boolean => {
    const nextErrors: { identifier?: string; password?: string } = {};
    if (!identifier.trim()) {
      nextErrors.identifier = t('auth.identifierRequired');
    }
    if (!password) {
      nextErrors.password = t('auth.passwordRequired');
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMessage(null);
    setApiError(null);
    if (!validate()) return;

    if (demoMode) {
      setStatusMessage(t('auth.loginDemoSubmitMsg'));
      return;
    }

    setSubmitting(true);
    try {
      await authApi.login({ identifier: identifier.trim(), password });
      navigate(from, { replace: true });
    } catch (err) {
      setApiError(translateApiError(err, t('auth.unableToSignIn'), t));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-12 pb-24 flex justify-center">
      <div className="w-full max-w-md bg-white rounded-card border border-line p-8 space-y-6 shadow-2xs">
        <div className="space-y-1.5">
          <h1 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
            {t('auth.loginTitle')}
          </h1>
          <p className="text-xs text-muted">
            {t('auth.loginSubtitle')}
          </p>
        </div>

        {demoMode && (
          <div
            role="note"
            className="p-3.5 rounded-[10px] border border-amber-200 bg-amber-50 text-xs text-amber-800"
          >
            {t('auth.loginDemoNote')}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <Input
            label={t('auth.identifierLabel')}
            type="text"
            name="identifier"
            autoComplete="username"
            placeholder={t('auth.identifierPlaceholder')}
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            error={errors.identifier}
            leftIcon={<Mail className="w-4 h-4" />}
            required
          />

          <Input
            label={t('auth.passwordLabel')}
            type="password"
            name="password"
            autoComplete="current-password"
            placeholder={t('auth.passwordPlaceholder')}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={errors.password}
            leftIcon={<Lock className="w-4 h-4" />}
            required
          />

          {apiError && (
            <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2">
              {apiError}
            </p>
          )}

          {statusMessage && (
            <p role="status" className="text-xs text-muted bg-cream border border-line rounded-lg px-3 py-2">
              {statusMessage}
            </p>
          )}

          <Button
            type="submit"
            variant="primary"
            size="lg"
            fullWidth
            isLoading={submitting}
            icon={<ArrowRight className="w-4 h-4" />}
          >
            {demoMode ? t('auth.continueDemo') : t('auth.signInCta')}
          </Button>
        </form>

        <div className="pt-2 border-t border-line flex items-center justify-between text-xs text-muted">
          <span>{t('auth.newToAnnapurna')}</span>
          <Link to="/register" className="font-semibold text-forest hover:underline">
            {t('auth.createAccountLink')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
